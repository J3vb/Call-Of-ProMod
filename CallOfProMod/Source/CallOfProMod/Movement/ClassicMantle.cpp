#include "Movement/ClassicMovementComponent.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"

namespace ClassicMantle
{
	constexpr uint8 Mode = 2;
	// Everything a standing player clearly looks over. The reference game has 57 inches.
	constexpr double MaxHeight = 155.;
	// Without floor behind the player, such as on top of a wall. Keeps the shop roofs of Crash out of reach.
	constexpr double MaxHeightOnLedge = 145.;
	// Too far apart for both to lie on one wall.
	constexpr double Footing[] = { 30., 65. };
	// 20 inches in the reference game.
	constexpr double Reach = 51.;
	constexpr double MinFacing = .5;
	// A lower edge is an ordinary jump.
	constexpr double JumpMargin = 10.;
	// Lamp posts and trunks are too narrow to stand on or swing over. A drum is wide enough.
	constexpr double MinWidth = 40.;
	constexpr double BodyWidth = 30.;
	constexpr double Unevenness = 20.;
	constexpr double MaxThickness = 50.;
	constexpr double StandDepth = 40.;
	constexpr double FloorGap = 2.15;
	constexpr double RunSpeed = 340.;
	constexpr double RiseSpeed = 240.;
	constexpr double ExitSpeed = 240.;
	constexpr double MaxDrift = 300.;
}

bool UClassicMovementComponent::IsMantling() const
{
	return bUseClassicMovement && MovementMode == MOVE_Custom && CustomMovementMode == ClassicMantle::Mode;
}

double UClassicMovementComponent::GetMantleEdge() const
{
	return CharacterOwner && CharacterOwner->GetLocalRole() == ROLE_SimulatedProxy ? double(ProxyMantleEdge) : Mantle.Edge;
}

bool UClassicMovementComponent::IsMantlingOver() const
{
	return CharacterOwner && CharacterOwner->GetLocalRole() == ROLE_SimulatedProxy ? bProxyMantleOver : Mantle.bOver;
}

float UClassicMovementComponent::GetMantleSeconds() const
{
	if (!IsMantling() || !UpdatedComponent) return 0.f;
	double Seconds = 0.;
	FVector At = UpdatedComponent->GetComponentLocation();
	for (uint8 Leg = Mantle.Leg; Leg < FClassicMantle::Legs; ++Leg)
	{
		Seconds += FVector::Dist(At, Mantle.Path[Leg]) / (Leg == 1 ? ClassicMantle::RiseSpeed : ClassicMantle::RunSpeed);
		At = Mantle.Path[Leg];
	}
	return float(Seconds);
}

bool UClassicMovementComponent::TryMantle()
{
	using namespace ClassicMantle;
	const FVector Facing = MoveFacing().GetSafeNormal2D();
	if (Facing.IsZero() || FVector::DotProduct(Acceleration.GetSafeNormal2D(), Facing) < MinFacing) return false;

	const auto* Capsule = CharacterOwner->GetCapsuleComponent();
	const double Radius = Capsule->GetScaledCapsuleRadius();
	const double Half = Capsule->GetScaledCapsuleHalfHeight();
	const FVector Start = UpdatedComponent->GetComponentLocation();
	const double Feet = Start.Z - Half;
	const ECollisionChannel Channel = UpdatedComponent->GetCollisionObjectType();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(ClassicMantle), false, CharacterOwner);
	FCollisionResponseParams Response;
	InitCollisionParams(Params, Response);
	auto Sweep = [&](FHitResult& Hit, const FVector& From, const FVector& To, const FCollisionShape& Shape)
	{
		Hit = FHitResult(1.f);
		return GetWorld()->SweepSingleByChannel(Hit, From, To, FQuat::Identity, Channel, Shape, Params, Response);
	};
	// Level geometry only. Nobody climbs on a player, a grenade or a target.
	auto IsLevel = [](const FHitResult& Hit)
	{
		return !Hit.bStartPenetrating && Hit.GetComponent() &&
			Hit.GetComponent()->GetCollisionObjectType() == ECC_WorldStatic;
	};

	// Measure from the ground below, so a jump does not raise the limit.
	FHitResult Hit;
	const double Foot = Radius * .9;
	if (!Sweep(Hit, Start, Start - FVector(0., 0., Half - Foot + MaxHeight), FCollisionShape::MakeSphere(Foot)) ||
		!IsLevel(Hit)) return false;
	const double Ground = Hit.ImpactPoint.Z;
	bool bFooting = true;
	for (const double Depth : Footing)
	{
		const FVector Behind = Start - Facing * Depth;
		bFooting &= GetWorld()->LineTraceSingleByChannel(Hit, FVector(Behind.X, Behind.Y, Ground + MaxStepHeight),
			FVector(Behind.X, Behind.Y, Ground - MaxStepHeight), Channel, Params, Response);
	}

	// Find the obstacle between a step and the highest edge.
	constexpr double Probe = 6.;
	const double Low = FMath::Max(Ground + MaxStepHeight, Feet + 5.);
	const double High = Ground + (bFooting ? MaxHeight : MaxHeightOnLedge);
	if (High - Low < 2. * Probe) return false;
	const FVector Body(Start.X, Start.Y, .5 * (Low + High));
	if (!Sweep(Hit, Body, Body + Facing * (Radius - Probe + Reach), FCollisionShape::MakeCapsule(Probe, .5 * (High - Low))) ||
		!IsLevel(Hit)) return false;
	const FVector Into = -Hit.ImpactNormal.GetSafeNormal2D();
	if (FMath::Abs(Hit.ImpactNormal.Z) > .3 || FVector::DotProduct(Into, Facing) < MinFacing) return false;
	const FVector Face(Hit.ImpactPoint.X, Hit.ImpactPoint.Y, 0.);

	auto FindTop = [&](double Depth, double Aside, double& Z)
	{
		const FVector At = Face + Into * Depth + FVector(-Into.Y, Into.X, 0.) * Aside;
		FHitResult Top;
		const bool bHit = GetWorld()->LineTraceSingleByChannel(Top, At + FVector(0., 0., High + 5.),
			At + FVector(0., 0., Low), Channel, Params, Response);
		Z = Top.ImpactPoint.Z;
		return bHit && IsLevel(Top) && Top.ImpactNormal.Z >= GetWalkableFloorZ();
	};
	double Edge = 0.;
	if (!FindTop(Probe, 0., Edge)) return false;
	const double Jump = UsesMatchMotion() ? MatchMotion::JumpHeight :
		FMath::Square(Motion.JumpSpeed) / FMath::Max(1., -2. * GetGravityZ());
	if (Edge > High || Edge < Ground + Jump - JumpMargin || Edge < Feet) return false;
	double Highest = Edge;
	auto IsSolid = [&](double Depth, double Aside)
	{
		double Z = 0.;
		if (!FindTop(Depth, Aside, Z) || FMath::Abs(Z - Edge) > Unevenness) return false;
		Highest = FMath::Max(Highest, Z);
		return true;
	};
	double Width = 0.;
	for (const double Side : { -1., 1. })
	{
		for (double Aside = 10.; Aside <= MinWidth && IsSolid(Probe, Side * Aside); Aside += 10.) Width += 10.;
	}
	if (Width < MinWidth) return false;
	// Pass over whatever else is in the way of the body, such as the next step of a broken wall.
	auto Lift = [&](double Depth, double Aside)
	{
		double Z = 0.;
		if (FindTop(Depth, Aside, Z)) Highest = FMath::Max(Highest, Z);
	};
	Lift(Probe, -BodyWidth);
	Lift(Probe, BodyWidth);
	double Thickness = 10.;
	while (Thickness <= MaxThickness && IsSolid(Thickness, 0.)) Thickness += 10.;
	const bool bThin = Thickness <= MaxThickness;

	// The whole body has to fit along the way: up to the wall, up and across.
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(Radius, Half);
	FVector Wall = Start;
	const double Gap = FVector::DotProduct(Face - Start, Into) - Radius - 1.;
	if (Gap > 0.)
	{
		Sweep(Hit, Start, Start + Into * Gap, Shape);
		if (Hit.bStartPenetrating) return false;
		Wall += Into * FMath::Max(0., Gap * Hit.Time - (Hit.bBlockingHit ? 1. : 0.));
	}
	const double ToFace = FVector::DotProduct(Face - Wall, Into);
	FVector Lip, End;
	auto Fits = [&](double Depth)
	{
		Lip = FVector(Wall.X, Wall.Y, FMath::Max(Start.Z, Highest + Half + FloorGap));
		End = Lip + Into * (ToFace + Depth);
		return !Sweep(Hit, Wall, Lip, Shape) && !Sweep(Hit, Lip, End, Shape);
	};
	const bool bOver = bThin && Fits(Thickness + Radius + 4.);
	// No room behind a thin wall means standing on it instead.
	if (!bOver && !Fits(bThin ? .5 * Thickness : StandDepth))
	{
		// A car roof behind its door, or a crate on a crate. Climb both at once if the top is within reach.
		for (const double Depth : { 10., 30., 50., 70. })
		{
			for (const double Aside : { -BodyWidth, 0., BodyWidth }) Lift(Depth, Aside);
		}
		if (!Fits(StandDepth)) return false;
	}

	Mantle.Path[0] = Wall;
	Mantle.Path[1] = Lip;
	Mantle.Path[2] = End;
	Mantle.Leg = 0;
	Mantle.bOver = bOver;
	Mantle.Edge = Highest;
	if (CharacterOwner->GetLocalRole() != ROLE_SimulatedProxy)
	{
		ProxyMantleEdge = float(Highest);
		bProxyMantleOver = bOver;
	}
	Velocity = FVector::ZeroVector;
	SetMovementMode(MOVE_Custom, Mode);
	return true;
}

void UClassicMovementComponent::PhysMantle(float DeltaTime, int32 Iterations)
{
	using namespace ClassicMantle;
	if (!HasValidData() || DeltaTime < MIN_TICK_TIME) return;
	if (CharacterOwner->GetLocalRole() == ROLE_SimulatedProxy)
	{
		// Proxies follow the replicated motion.
		FHitResult Hit;
		SafeMoveUpdatedComponent(Velocity * DeltaTime, UpdatedComponent->GetComponentQuat(), true, Hit);
		return;
	}

	const FVector Start = UpdatedComponent->GetComponentLocation();
	Velocity = FVector::ZeroVector;
	// The server started a climb that this client did not predict. Wait for its position.
	if (Mantle.Leg >= FClassicMantle::Legs)
	{
		if (CharacterOwner->HasAuthority()) SetMovementMode(MOVE_Falling);
		return;
	}
	double Time = DeltaTime;
	while (Mantle.Leg < FClassicMantle::Legs)
	{
		const FVector Offset = Mantle.Path[Mantle.Leg] - UpdatedComponent->GetComponentLocation();
		const double Distance = Offset.Size();
		const double Speed = Mantle.Leg == 1 ? RiseSpeed : RunSpeed;
		FHitResult Hit(1.f);
		if (Distance <= MaxDrift && Distance > UE_KINDA_SMALL_NUMBER)
		{
			SafeMoveUpdatedComponent(Offset.GetClampedToMaxSize(Speed * Time), UpdatedComponent->GetComponentQuat(), true, Hit);
		}
		if (Distance > MaxDrift || Hit.bBlockingHit)
		{
			// Another player is in the way, or something moved this one.
			Mantle.Leg = FClassicMantle::Legs;
			SetMovementMode(MOVE_Falling);
			return;
		}
		if (Distance > Speed * Time)
		{
			Velocity = (UpdatedComponent->GetComponentLocation() - Start) / DeltaTime;
			return;
		}
		Time -= Distance / Speed;
		++Mantle.Leg;
	}

	Velocity = (Mantle.Path[2] - Mantle.Path[1]).GetSafeNormal2D() * ExitSpeed;
	SetMovementMode(Mantle.bOver ? MOVE_Falling : MOVE_Walking);
	if (!Mantle.bOver && !CurrentFloor.IsWalkableFloor()) SetMovementMode(MOVE_Falling);
}
