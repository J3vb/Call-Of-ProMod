#include "Equipment/FieldShot.h"

#include "Audio/Footsteps.h"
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

namespace FieldShot
{
	constexpr double Range = 10000.;
	constexpr int32 MaxCoveredDamage = 80;
	/** Bodies one bullet can reach. */
	constexpr int32 MaxBodies = 3;

	EPower Power(int32 Slot)
	{
		if (!FieldTuning::IsWeapon(Slot)) return EPower::None;
		const auto& Weapon = FieldTuning::Weapon(Slot);
		if (Weapon.Pellets > 1) return EPower::None;
		if (Weapon.bScope || Weapon.Action == FieldTuning::EAction::Bolt) return EPower::Sniper;
		const FAnsiStringView Type(Weapon.Type);
		return Type == "SMG" || Type == "PISTOL" || Type == "REVOLVER" ? EPower::Light : EPower::Rifle;
	}

	/** The longest way through one wall or prop, in centimetres. Zero stops every bullet. */
	static double MaxDepth(const UPrimitiveComponent& Component, const FHitResult& Impact, const FVector& Direction,
		EPower Power, const APawn& Shooter)
	{
		// Only single static meshes with simple shapes have an exit that can be measured.
		if (Component.GetClass() != UStaticMeshComponent::StaticClass()) return 0.;
		const UStaticMesh* Mesh = CastChecked<UStaticMeshComponent>(&Component)->GetStaticMesh();
		const UBodySetup* Body = Mesh ? Mesh->GetBodySetup() : nullptr;
		if (!Body || Body->GetCollisionTraceFlag() == CTF_UseComplexAsSimple) return 0.;
		const FName Name = Mesh->GetFName();
		if (Name == TEXT("SM_Sacks") || Name == TEXT("SM_SandBasket")) return 0.;
		// Hollow boards, modelled as one solid box. Every weapon gets through them.
		if (Name == TEXT("SM_PineCrate") || Name == TEXT("SM_PineStep") || Name == TEXT("SM_Pallets")) return 220.;

		// The box knows no material. Look at the triangle under the contact.
		FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldShotSurface), true, &Shooter);
		Query.bReturnFaceIndex = true;
		FHitResult Face;
		const bool bFace = Shooter.GetWorld()->LineTraceSingleByChannel(Face, Impact.ImpactPoint - Direction * 4.,
			Impact.ImpactPoint + Direction * 12., ECC_Visibility, Query) && Face.GetComponent() == &Component;
		const FString Surface = ProMod::FieldAudio::StepSurface(bFace ? Face : Impact);
		// None, light, rifle, sniper.
		// The material is that of the outer face. A short limit keeps what may hide behind it thin.
		static constexpr double Wood[] = { 0., 20., 40., 60. };
		static constexpr double Metal[] = { 0., 3., 8., 12. };
		static constexpr double Stone[] = { 0., 10., 30., 40. };
		if (Surface == TEXT("Wood")) return Wood[int32(Power)];
		if (Surface == TEXT("Metal")) return Metal[int32(Power)];
		return Surface == TEXT("Concrete") ? Stone[int32(Power)] : 0.;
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

		/** The nearest body on the line that is not in Passed yet. */
		bool Hit(const FVector& Eye, const FVector& Direction, double Reach, FHitResult& Out,
			TConstArrayView<const AActor*> Passed) const
		{
			const FBody* Nearest = nullptr;
			FieldHitbox::FImpact Impact;
			for (const FBody& Body : All)
			{
				if (Passed.Contains(Body.Actor)) continue;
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

	static int32 HeldSlot(const APawn& Shooter)
	{
		if (Shooter.GetWorld()->GetGameState<ASearchDestroyGameState>())
		{
			const auto* Combat = Shooter.FindComponentByClass<USearchDestroyCombat>();
			return Combat ? Combat->GetWeaponIndex() : INDEX_NONE;
		}
		const auto* Controller = Shooter.GetController();
		const auto* Kit = Controller ? Controller->FindComponentByClass<UPracticeEquipment>() : nullptr;
		return Kit ? Kit->GetEquippedIndex() : INDEX_NONE;
	}

	/** Where the bullet leaves the component, if the way through is short enough and holds nothing else. */
	static bool FindExit(const UWorld& World, UPrimitiveComponent& Component, const FVector& Entry,
		const FVector& Direction, double Depth, const FCollisionQueryParams& Query, FHitResult& Back)
	{
		const FVector Far = Entry + Direction * (Depth + 1.);
		if (!Component.LineTraceComponent(Back, Far, Entry, FCollisionQueryParams(SCENE_QUERY_STAT(FieldShotExit), false)) ||
			Back.bStartPenetrating) return false;
		const FVector Exit = Back.ImpactPoint;
		const double Way = FVector::DotProduct(Exit - Entry, Direction);
		if (Way <= UE_KINDA_SMALL_NUMBER || Way > Depth) return false;
		FCollisionQueryParams Inside = Query;
		Inside.AddIgnoredComponent(&Component);
		return !World.LineTraceTestByChannel(Entry, Exit, ECC_Visibility, Inside);
	}

	static FResult Trace(const APawn& Shooter, const FVector& Eye, FVector Direction, int32 Slot)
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
		const EPower Strength = Power(Slot == INDEX_NONE ? HeldSlot(Shooter) : Slot);
		const FVector End = Eye + Direction * Range;

		FHitResult Scenery;
		bool bScenery = World->LineTraceSingleByChannel(Scenery, Eye, End, ECC_Visibility, Query);
		if (bScenery && !ValidImpact(Scenery)) return Result;
		Result.Contact = Scenery;

		TArray<const AActor*, TInlineAllocator<MaxBodies>> Passed;
		bool bWall = false;
		// The wall that was passed ends here. A body that starts inside it is not reached.
		double Out = 0.;
		float Keep = 1.f;
		auto Add = [&](const FHitResult& Body)
		{
			if (Passed.IsEmpty())
			{
				Result.Hit = Body;
				Result.bCover = bWall;
			}
			else Result.Behind.Add({ Body, bWall, Keep });
			Passed.Add(Body.GetActor());
			if (Strength != EPower::Sniper) Keep = .5f;
		};
		while (Passed.Num() < MaxBodies)
		{
			FHitResult Body;
			if (Bodies.Hit(Eye, Direction, bScenery ? Scenery.Distance : Range, Body, Passed))
			{
				if (Body.Distance < Out) break;
				if (Passed.IsEmpty() && !bWall) Result.Contact = Body;
				Add(Body);
				if (Strength < EPower::Rifle) break;
				continue;
			}
			if (!bScenery) break;
			auto* Component = Scenery.GetComponent();
			if (Component->IsA<UCapsuleComponent>())
			{
				if (Passed.IsEmpty() && (!bWall || !Match)) Add(Scenery);
				break;
			}
			FHitResult Back;
			const double Depth = bWall ? 0. : MaxDepth(*Component, Scenery, Direction, Strength, Shooter);
			if (Depth <= 0. || !FindExit(*World, *Component, Scenery.ImpactPoint, Direction, Depth, Query, Back)) break;
			const FVector Exit = Back.ImpactPoint;
			if (Passed.IsEmpty())
			{
				// For the mark on the far side, as if something hit that face from behind.
				Result.Leaves = Back;
				Result.Leaves.bBlockingHit = true;
				Result.Leaves.TraceStart = Exit + Direction * 100.;
				Result.Leaves.TraceEnd = Exit - Direction;
			}
			bWall = true;
			Out = FVector::DotProduct(Exit - Eye, Direction);
			// Distance stays the way from the eye, for the falloff.
			const FVector From = Exit + Direction * .1;
			bScenery = World->LineTraceSingleByChannel(Scenery, From, End, ECC_Visibility, Query);
			if (bScenery)
			{
				if (Scenery.bStartPenetrating) break;
				Scenery.Distance += float(Out + .1);
				Scenery.TraceStart = Eye;
				if (!ValidImpact(Scenery)) break;
			}
		}
		if (!Result.Contact.bBlockingHit)
		{
			// A clear path to the sky still has an end, for the smoke on its way.
			Result.Contact.TraceStart = Eye;
			Result.Contact.TraceEnd = End;
		}
		return Result;
	}

	FResult Resolve(const APawn& Shooter, const FVector& Direction, int32 Slot)
	{
		return Trace(Shooter, Shooter.GetPawnViewLocation(), Direction, Slot);
	}

	static void Ring(APawn& Shooter, const FVector& Direction, int32 Pellets, int32 Slot, TArray<FResult, TInlineAllocator<8>>& Out)
	{
		Out.Add(Resolve(Shooter, Direction, Slot));
		// One central ray and the other pellets in a ring around it. The server owns the entire pattern.
		FVector Right, Up;
		Direction.FindBestAxisVectors(Right, Up);
		for (int32 I = 1; I < Pellets; ++I)
		{
			const double Angle = (I - 1) * (2. * UE_DOUBLE_PI / (Pellets - 1));
			const FVector Offset = (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * .037;
			Out.Add(Resolve(Shooter, (Direction + Offset).GetSafeNormal(), Slot));
		}
	}

	/** A blocked muzzle leaves the smoke alone. The pellets of a shotgun share one wide tunnel. */
	static void PierceSmoke(const APawn& Shooter, const FVector& Direction, TConstArrayView<FResult> Shots)
	{
		const FVector Eye = Shooter.GetPawnViewLocation();
		FVector End = Eye;
		for (const FResult& Shot : Shots)
		{
			const FHitResult& Last = Shot.Behind.Num() ? Shot.Behind.Last().Hit : Shot.Hit.bBlockingHit ? Shot.Hit : Shot.Contact;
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
				Out.Add(Resolve(Shooter, FieldTuning::Scatter(Direction, Cone, FMath::FRand(), FMath::FRand()), Slot));
			}
		}
		else Ring(Shooter, Direction, Pellets, Slot, Out);
		PierceSmoke(Shooter, Direction, Out);
		// Only a real shot breaks things. Glass never changes where it ends.
		for (const FResult& Result : Out) AFieldBreakables::Shot(Shooter.GetWorld(), Result.Contact);
	}

	int32 FStrike::Damage(int32 Slot, bool bProMod) const
	{
		if (!Hit.bBlockingHit) return 0;
		const int32 Direct = FieldTuning::BulletDamage(Slot, Hit.Distance, FieldTuning::HitZone(Hit), bProMod);
		return int32((ThroughCover() ? FMath::Min(Direct / 2, MaxCoveredDamage) : Direct) * Keep);
	}

	bool Revalidate(const APawn& Shooter, const UPrimitiveComponent& Component, const FVector& Point, float Damage)
	{
		if (Point.ContainsNaN() || !FMath::IsFinite(Damage) || Damage <= 0.f) return false;
		const FVector Eye = Shooter.GetPawnViewLocation();
		const int32 Slot = HeldSlot(Shooter);
		const FResult Result = Trace(Shooter, Eye, (Point - Eye).GetSafeNormal(), Slot);
		const FStrike* Strike = Result.Hit.GetComponent() == &Component ? static_cast<const FStrike*>(&Result) :
			Result.Behind.FindByPredicate([&](const FStrike& Next) { return Next.Hit.GetComponent() == &Component; });
		if (!Strike || !Strike->Hit.ImpactPoint.Equals(Point, .5)) return false;
		if (!Strike->bCover && Strike->Keep == 1.f) return true;

		// A stale direct hit must never carry its original damage through newly inserted cover.
		const auto* Match = Shooter.GetWorld()->GetGameState<ASearchDestroyGameState>();
		if (!Match)
		{
			const auto* Controller = Shooter.GetController();
			const auto* Kit = Controller ? Controller->FindComponentByClass<UPracticeEquipment>() : nullptr;
			if (!Kit || !Kit->IsFieldRange()) return false;
		}
		return Damage == Strike->Damage(Slot, Match && Match->bProMod);
	}
}
