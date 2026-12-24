#include "Movement/ClassicMovementComponent.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Kismet/GameplayStatics.h"

namespace TerraceLadder
{
	// Centre line of the standing capsule outside SM_TerraceKitchen. Leave
	// clearance for the projecting cornice before stepping through the rail.
	constexpr uint8 Mode = 1;
	constexpr double X = -3220.;
	constexpr double Y = -691.;
	constexpr double Roof = 350.;
	constexpr double LandingY = -878.;
	constexpr double Speed = 235.;
	constexpr double FloorGap = 2.15;
	// In the air the hands reach either rail, from between the wall and an arm's length in front of the rungs.
	constexpr double RailReach = 64.;
	constexpr double WallSide = 50.;
	constexpr double StreetSide = 40.;
	constexpr double LowestGrab = 20.;
}

bool UClassicMovementComponent::IsClimbing() const
{
	return bUseClassicMovement && MovementMode == MOVE_Custom && CustomMovementMode == TerraceLadder::Mode;
}

void UClassicMovementComponent::TryMountLadder()
{
	using namespace TerraceLadder;
	const FVector Pos = UpdatedComponent->GetComponentLocation();
	const bool bInAir = IsFalling();
	if (FMath::Abs(Pos.X - X) > (bInAir ? RailReach : 40.) || Pos.Y < LandingY - 5. || Pos.Y > Y + StreetSide)
	{
		return;
	}

	const double Feet = Pos.Z - CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const double Threshold = GetMaxAcceleration() * .35;
	const FVector Facing = MoveFacing().GetSafeNormal2D();
	const double Forward = FVector::DotProduct(Acceleration, Facing);
	// A jump from the pallets comes in from the side, so it may face the wall at a wider angle.
	const bool bFromAir = bInAir && Pos.Y >= Y - WallSide && Feet > LowestGrab && Feet <= Roof
		&& Forward > Threshold && Acceleration.Y < -Threshold && Facing.Y < -.4;
	const bool bFromStreet = !bInAir && Pos.Y >= Y - 55. && FMath::Abs(Feet) < 6. && Forward > Threshold && Acceleration.Y < -Threshold;
	const bool bFromRoof = !bInAir && Pos.Y < Y - 62. && FMath::Abs(Feet - Roof) < 6. && Forward < -Threshold && Acceleration.Y > Threshold;
	if ((bFromAir || ((bFromStreet || bFromRoof) && Facing.Y < -.72))
		&& UGameplayStatics::GetCurrentLevelName(this, true) == TEXT("Lvl_Crash"))
	{
		// Old or partial map packages must not gain an invisible ladder.
		FHitResult Wall;
		GetWorld()->LineTraceSingleByObjectType(Wall, FVector(X, Y, 185.), FVector(X, Y - 110., 185.),
			FCollisionObjectQueryParams(ECC_WorldStatic));
		const auto* Surface = Cast<UStaticMeshComponent>(Wall.GetComponent());
		if (!Surface || GetFNameSafe(Surface->GetStaticMesh()) != TEXT("SM_TerraceKitchen")) return;

		// Local prediction and server replay enter from the same world-space
		// input. The standard CMC movement mode carries the grip across corrections.
		Velocity = FVector::ZeroVector;
		if (bInAir) Stamina.bJumped = false;
		SetMovementMode(MOVE_Custom, Mode);
	}
}

void UClassicMovementComponent::PhysCustom(float DeltaTime, int32 Iterations)
{
	using namespace TerraceLadder;
	if (IsMantling())
	{
		PhysMantle(DeltaTime, Iterations);
		return;
	}
	if (!bUseClassicMovement || CustomMovementMode != Mode)
	{
		Super::PhysCustom(DeltaTime, Iterations);
		return;
	}
	if (!HasValidData() || DeltaTime < MIN_TICK_TIME) return;
	// Proxies have no input. Follow the replicated motion, including a stop
	// halfway up, without deciding whether the player attached or let go.
	if (CharacterOwner->GetLocalRole() == ROLE_SimulatedProxy)
	{
		FHitResult Hit;
		SafeMoveUpdatedComponent(Velocity * DeltaTime, UpdatedComponent->GetComponentQuat(), true, Hit);
		return;
	}

	const FVector Start = UpdatedComponent->GetComponentLocation();
	const double BaseZ = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + FloorGap;
	const double TopZ = BaseZ + Roof;
	const double Full = FMath::Max(GetMaxAcceleration(), 1.f);
	const FVector Facing = MoveFacing().GetSafeNormal2D();
	const double Axis = FMath::Clamp(FVector::DotProduct(Acceleration, Facing) / Full, -1., 1.);
	const double Side = FVector::DotProduct(Acceleration, FVector(-Facing.Y, Facing.X, 0.));
	Velocity = FVector::ZeroVector;
	if (FMath::Abs(Start.X - X) > RailReach + 4. || Start.Y < LandingY - 8. || Start.Y > Y + 44.
		|| Start.Z < BaseZ - 8. || Start.Z > TopZ + 8. || HasCustomGravity()
		|| (FMath::Abs(Axis) < .35 && FMath::Abs(Side) > Full * .5))
	{
		// A side step lets go. Do not retain the climb impulse in free fall.
		SetMovementMode(MOVE_Falling);
		StartNewPhysics(DeltaTime, Iterations + 1);
		return;
	}
	if (FMath::Abs(Axis) < .1)
	{
		// A grab from the air can start beside the centre line. Swing in front of the rungs even without input.
		const FVector Offset(X - Start.X, Y - Start.Y, 0.);
		if (Start.Z < TopZ - .1 && Offset.SizeSquared2D() > .01)
		{
			FHitResult Hit;
			SafeMoveUpdatedComponent(Offset.GetClampedToMaxSize(Speed * DeltaTime), UpdatedComponent->GetComponentQuat(), true, Hit);
			Velocity = (UpdatedComponent->GetComponentLocation() - Start) / DeltaTime;
		}
		return;
	}

	// No hidden progress clock. Each swept leg spends only its share of the
	// distance budget so a frame may span both the last rung and the roof lip.
	double Remaining = Speed * DeltaTime * FMath::Abs(Axis);
	const FVector Lip(X, Y, TopZ);
	const FVector End = Axis > 0 ? FVector(X, LandingY, TopZ) : FVector(X, Y, BaseZ);
	for (int32 Leg = 0; Leg < 3 && Remaining > UE_SMALL_NUMBER; ++Leg)
	{
		const FVector At = UpdatedComponent->GetComponentLocation();
		const bool bAtHeight = At.Z >= TopZ - .1;
		const bool bAligned = FVector::DistSquared2D(At, Lip) <= .01;
		FVector Goal = End;
		if (!bAtHeight && !bAligned) Goal = FVector(X, Y, At.Z);
		else if (Axis > 0 ? !bAtHeight : !bAligned) Goal = Lip;
		const FVector Offset = Goal - At;
		const double Distance = Offset.Size();
		FHitResult Hit;
		SafeMoveUpdatedComponent(Offset.GetClampedToMaxSize(Remaining), UpdatedComponent->GetComponentQuat(), true, Hit);
		if (Hit.bBlockingHit || Distance > Remaining) break;
		Remaining -= Distance;
		if (Goal == End)
		{
			// Walking does a fresh floor query and reattaches to the level.
			SetMovementMode(MOVE_Walking);
			if (!CurrentFloor.IsWalkableFloor()) SetMovementMode(MOVE_Falling);
			return;
		}
	}
	Velocity = (UpdatedComponent->GetComponentLocation() - Start) / DeltaTime;
}
