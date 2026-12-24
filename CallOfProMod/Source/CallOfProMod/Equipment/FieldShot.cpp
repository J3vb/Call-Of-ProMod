#include "Equipment/FieldShot.h"

#include "Algo/Contains.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/Breaking/FieldBreakables.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldHandling.h"
#include "Equipment/FieldHitbox.h"
#include "Equipment/FieldPracticeTarget.h"
#include "Equipment/FieldSmoke.h"
#include "Equipment/FieldTuning.h"
#include "Equipment/PracticeEquipment.h"
#include "GameFramework/Character.h"
#include "GameFramework/Controller.h"
#include "GameFramework/PlayerState.h"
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

	/** Other players as this shooter saw them, or the targets of the range. Their capsules take no direct hits. */
	struct FBodies
	{
		struct FBody
		{
			AActor* Actor;
			UPrimitiveComponent* Capsule;
			FieldHitbox::FPose Pose;
		};
		TArray<FBody, TInlineAllocator<10>> All;

		FBodies(const ASearchDestroyGameState& Match, const APawn& Shooter, FCollisionQueryParams& Query)
		{
			const double Delay = USearchDestroyCombat::ShotDelay(Shooter);
			for (const APlayerState* Player : Match.PlayerArray)
			{
				auto* Pawn = IsValid(Player) ? Cast<ACharacter>(Player->GetPawn()) : nullptr;
				if (!IsValid(Pawn) || Pawn == &Shooter) continue;
				Query.AddIgnoredActor(Pawn);
				const auto* Combat = Pawn->FindComponentByClass<USearchDestroyCombat>();
				FieldHitbox::FPose Pose;
				if (Combat && Combat->GetHitPose(Delay, Pose)) All.Add({ Pawn, Pawn->GetCapsuleComponent(), Pose });
			}
		}

		FBodies(const UWorld& World, FCollisionQueryParams& Query)
		{
			for (TActorIterator<AFieldPracticeTarget> It(&World); It; ++It)
			{
				FieldHitbox::FPose Pose;
				if (!It->GetHitPose(Pose)) continue;
				Query.AddIgnoredActor(*It);
				All.Add({ *It, It->FindComponentByClass<UCapsuleComponent>(), Pose });
			}
		}

		bool Hit(const FVector& Eye, const FVector& Direction, double Reach, FHitResult& Out) const
		{
			const FBody* Nearest = nullptr;
			FieldHitbox::FImpact Impact;
			for (const FBody& Body : All)
			{
				FieldHitbox::FImpact Next;
				if (!FieldHitbox::Trace(Body.Pose, Eye, Direction, Nearest ? Impact.Distance : Reach, Next)) continue;
				Nearest = &Body;
				Impact = Next;
			}
			if (!Nearest) return false;
			Out = FHitResult(Nearest->Actor, Nearest->Capsule, Eye + Direction * Impact.Distance, -Direction);
			Out.bBlockingHit = true;
			Out.Distance = float(Impact.Distance);
			Out.Time = float(Impact.Distance / Range);
			Out.TraceStart = Eye;
			Out.TraceEnd = Eye + Direction * Range;
			Out.BoneName = FieldTuning::ZoneName(Impact.Zone);
			return true;
		}
	};

	static FResult Trace(const APawn& Shooter, const FVector& Eye, FVector Direction)
	{
		FResult Result;
		const UWorld* World = Shooter.GetWorld();
		if (!World || !Shooter.HasAuthority() || World->GetNetMode() == NM_Client ||
			Eye.ContainsNaN() || Direction.ContainsNaN() || !Direction.IsNormalized()) return Result;
		Direction.Normalize();

		FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldShot), false, &Shooter);
		const auto* Match = World->GetGameState<ASearchDestroyGameState>();
		const FBodies Bodies = Match ? FBodies(*Match, Shooter, Query) : FBodies(*World, Query);
		if (World->LineTraceTestByChannel(Shooter.GetActorLocation(), Eye, ECC_Visibility, Query)) return Result;
		const FVector End = Eye + Direction * Range;
		const bool bScenery = World->LineTraceSingleByChannel(Result.Contact, Eye, End, ECC_Visibility, Query);
		if (bScenery && !ValidImpact(Result.Contact)) return Result;
		FHitResult Body;
		if (Bodies.Hit(Eye, Direction, bScenery ? Result.Contact.Distance : Range, Body))
		{
			Result.Contact = Result.Hit = Body;
			return Result;
		}
		if (!bScenery)
		{
			// A clear path to the sky still has an end, for the smoke on its way.
			Result.Contact.TraceStart = Eye;
			Result.Contact.TraceEnd = End;
			return Result;
		}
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
		const bool bBehind = World->LineTraceSingleByChannel(Next, Eye, End, ECC_Visibility, Behind);
		if (bBehind && !ValidImpact(Next)) return Result;
		const double Reach = bBehind ? Next.Distance : Range;
		if (!Bodies.Hit(Eye, Direction, Reach, Next) &&
			(Match || !bBehind || !Next.GetComponent()->IsA<UCapsuleComponent>())) return Result;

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

	static void Ring(APawn& Shooter, const FVector& Direction, int32 Pellets, TArray<FResult, TInlineAllocator<8>>& Out)
	{
		Out.Add(Resolve(Shooter, Direction));
		// One central ray and the other pellets in a ring around it. The server owns the entire pattern.
		FVector Right, Up;
		Direction.FindBestAxisVectors(Right, Up);
		for (int32 I = 1; I < Pellets; ++I)
		{
			const double Angle = (I - 1) * (2. * UE_DOUBLE_PI / (Pellets - 1));
			const FVector Offset = (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * .037;
			Out.Add(Resolve(Shooter, (Direction + Offset).GetSafeNormal()));
		}
	}

	/** A blocked muzzle leaves the smoke alone. The pellets of a shotgun share one wide tunnel. */
	static void PierceSmoke(const APawn& Shooter, const FVector& Direction, TConstArrayView<FResult> Shots)
	{
		const FVector Eye = Shooter.GetPawnViewLocation();
		FVector End = Eye;
		for (const FResult& Shot : Shots)
		{
			const FHitResult& Last = Shot.Hit.bBlockingHit ? Shot.Hit : Shot.Contact;
			if (!Last.bBlockingHit && Last.TraceStart == Last.TraceEnd) continue;
			const FVector Point = Last.bBlockingHit ? FVector(Last.ImpactPoint) : FVector(Last.TraceEnd);
			if (FVector::DistSquared(Eye, Point) > FVector::DistSquared(Eye, End)) End = Point;
		}
		const bool bPellets = Shots.Num() > 1;
		if (bPellets) End = Eye + Direction * FVector::Dist(Eye, End);
		FieldSmoke::Pierce(*Shooter.GetWorld(), Eye, End, bPellets ? FieldSmoke::ECut::Pellets : FieldSmoke::ECut::Bullet);
	}

	void Fire(APawn& Shooter, const FVector& Direction, int32 Slot, TArray<FResult, TInlineAllocator<8>>& Out, float Cone)
	{
		const int32 Pellets = FieldTuning::Weapon(Slot).Pellets;
		Out.Reset();
		if (!Shooter.HasAuthority() || !FieldTuning::IsWeapon(Slot) ||
			Direction.ContainsNaN() || !Direction.IsNormalized()) return;
		if (Cone > 0.f)
		{
			for (int32 I = 0; I < Pellets; ++I)
			{
				Out.Add(Resolve(Shooter, FieldTuning::Scatter(Direction, Cone, FMath::FRand(), FMath::FRand())));
			}
		}
		else Ring(Shooter, Direction, Pellets, Out);
		PierceSmoke(Shooter, Direction, Out);
		// Only a real shot breaks things. Glass never changes where it ends.
		for (const FResult& Result : Out) AFieldBreakables::Shot(Shooter.GetWorld(), Result.Contact);
	}

	int32 FResult::Damage(int32 Slot, bool bProMod) const
	{
		if (!Hit.bBlockingHit) return 0;
		const int32 Direct = FieldTuning::BulletDamage(Slot, Hit.Distance, FieldTuning::HitZone(Hit), bProMod);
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
		if (const auto* Match = Shooter.GetWorld()->GetGameState<ASearchDestroyGameState>())
		{
			const auto* Combat = Shooter.FindComponentByClass<USearchDestroyCombat>();
			return Combat && Damage == Result.Damage(Combat->GetWeaponIndex(), Match->bProMod);
		}
		const auto* Controller = Shooter.GetController();
		const auto* Kit = Controller ? Controller->FindComponentByClass<UPracticeEquipment>() : nullptr;
		return Kit && Kit->IsFieldRange() && Damage == Result.Damage(Kit->GetEquippedIndex());
	}
}
