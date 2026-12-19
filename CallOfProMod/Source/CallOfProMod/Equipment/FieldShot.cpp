#include "Equipment/FieldShot.h"

#include "Algo/Contains.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Equipment/FieldTuning.h"
#include "Equipment/PracticeEquipment.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyState.h"
#include "PhysicsEngine/BodySetup.h"
#include "UObject/TopLevelAssetPath.h"

namespace FieldShot
{
	constexpr double Range = 10000.;
	constexpr double MaxWoodDepth = 220.;
	constexpr int32 MaxCoveredDamage = 80;

	static bool IsThinWood(const UPrimitiveComponent* Component)
	{
		// Exact asset identities are the material opt-in for these existing single-box props.
		// An instanced component or multi-shape mesh could hide a second layer when ignored.
		if (!Component || Component->GetClass() != UStaticMeshComponent::StaticClass()) return false;
		const UStaticMesh* Mesh = CastChecked<UStaticMeshComponent>(Component)->GetStaticMesh();
		if (!Mesh) return false;
		static const FTopLevelAssetPath Wood[] = {
			FTopLevelAssetPath(TEXT("/Game/ProMod/Maps/Wawa/Meshes/SM_PineCrate.SM_PineCrate")),
			FTopLevelAssetPath(TEXT("/Game/ProMod/Maps/Wawa/Meshes/SM_PineStep.SM_PineStep")),
			FTopLevelAssetPath(TEXT("/Game/ProMod/Maps/Crash/Meshes/SM_Pallets.SM_Pallets"))
		};
		if (!Algo::Contains(Wood, FTopLevelAssetPath(Mesh))) return false;
		const UBodySetup* Body = Mesh->GetBodySetup();
		return Body && Body->GetCollisionTraceFlag() != CTF_UseComplexAsSimple &&
			Body->AggGeom.BoxElems.Num() == 1 && Body->AggGeom.GetElementCount() == 1;
	}

	static bool ValidImpact(const FHitResult& Impact)
	{
		return Impact.IsValidBlockingHit() && Impact.Distance > 0.f && Impact.Distance <= Range &&
			!Impact.ImpactPoint.ContainsNaN() && IsValid(Impact.GetComponent());
	}

	static FResult Trace(const APawn& Shooter, const FVector& Eye, FVector Direction)
	{
		FResult Result;
		const UWorld* World = Shooter.GetWorld();
		if (!World || !Shooter.HasAuthority() || World->GetNetMode() == NM_Client ||
			Eye.ContainsNaN() || Direction.ContainsNaN() || !Direction.IsNormalized()) return Result;
		Direction.Normalize();

		FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldShot), false, &Shooter);
		if (World->LineTraceTestByChannel(Shooter.GetActorLocation(), Eye, ECC_Visibility, Query)) return Result;
		const FVector End = Eye + Direction * Range;
		if (!World->LineTraceSingleByChannel(Result.Contact, Eye, End, ECC_Visibility, Query) ||
			!ValidImpact(Result.Contact)) return Result;
		auto* First = Result.Contact.GetComponent();
		if (First->IsA<UCapsuleComponent>())
		{
			Result.Hit = Result.Contact;
			return Result;
		}
		if (!IsThinWood(First)) return Result;

		// Repeat the entire original segment, ignoring only the first component. This preserves
		// falloff and catches even an overlapping wall or a second component on the same actor.
		FCollisionQueryParams Behind = Query;
		Behind.AddIgnoredComponent(First);
		FHitResult Next;
		if (!World->LineTraceSingleByChannel(Next, Eye, End, ECC_Visibility, Behind) ||
			!ValidImpact(Next) || !Next.GetComponent()->IsA<UCapsuleComponent>()) return Result;

		// Confirm a distinct exit before the receiver. Reject embedded capsules and deep diagonals.
		Query.AddIgnoredComponent(Next.GetComponent());
		FHitResult Exit;
		if (!World->LineTraceSingleByChannel(Exit, Next.ImpactPoint, Eye, ECC_Visibility, Query) ||
			!ValidImpact(Exit) || Exit.GetComponent() != First) return Result;
		const double Depth = FVector::DotProduct(Exit.ImpactPoint - Result.Contact.ImpactPoint, Direction);
		if (Depth > UE_KINDA_SMALL_NUMBER && Depth <= MaxWoodDepth) Result.Hit = Next;
		return Result;
	}

	FResult Resolve(const APawn& Shooter, const FVector& Direction)
	{
		return Trace(Shooter, Shooter.GetPawnViewLocation(), Direction);
	}

	void Fire(APawn& Shooter, const FVector& Direction, int32 Slot, TArray<FResult, TInlineAllocator<8>>& Out)
	{
		Out.Reset();
		if (!Shooter.HasAuthority() || !FieldTuning::IsWeapon(Slot) ||
			Direction.ContainsNaN() || !Direction.IsNormalized()) return;
		Out.Add(Resolve(Shooter, Direction));
		if (Slot != 4) return;

		// Seven peripheral pellets and a central ray. The server owns the entire pattern.
		FVector Right, Up;
		Direction.FindBestAxisVectors(Right, Up);
		for (int32 I = 0; I < 7; ++I)
		{
			const double Angle = I * (2. * UE_DOUBLE_PI / 7.);
			const FVector Offset = (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * .037;
			Out.Add(Resolve(Shooter, (Direction + Offset).GetSafeNormal()));
		}
	}

	int32 FResult::Damage(int32 Slot) const
	{
		if (!Hit.bBlockingHit) return 0;
		const int32 Direct = FieldTuning::BulletDamage(Slot, Hit.Distance, FieldTuning::HitZone(Hit));
		return ThroughCover() ? FMath::Min(Direct / 2, MaxCoveredDamage) : Direct;
	}

	bool Revalidate(const APawn& Shooter, const UPrimitiveComponent& Component, const FVector& Point, float Damage)
	{
		if (Point.ContainsNaN() || !FMath::IsFinite(Damage) || Damage <= 0.f) return false;
		const FVector Eye = Shooter.GetPawnViewLocation();
		const FResult Result = Trace(Shooter, Eye, (Point - Eye).GetSafeNormal());
		if (Result.Hit.GetComponent() != &Component || !Result.Hit.ImpactPoint.Equals(Point, .5)) return false;
		if (!Result.ThroughCover()) return true;

		// A stale direct hit must never carry its original damage through newly inserted wood.
		if (Shooter.GetWorld()->GetGameState<ASearchDestroyGameState>())
		{
			const auto* Combat = Shooter.FindComponentByClass<USearchDestroyCombat>();
			return Combat && Damage == Result.Damage(Combat->GetWeaponIndex());
		}
		const auto* Controller = Shooter.GetController();
		const auto* Kit = Controller ? Controller->FindComponentByClass<UPracticeEquipment>() : nullptr;
		return Kit && Kit->IsFieldRange() && Damage == Result.Damage(Kit->GetEquippedIndex());
	}
}
