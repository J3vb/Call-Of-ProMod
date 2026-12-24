#include "Equipment/FieldGrenadeFlight.h"

#include "Audio/Footsteps.h"
#include "Engine/World.h"

FVector FieldGrenadePhysics::Rebound(const FVector& Velocity, const FVector& Normal, const FSurface& Ground, double Grip)
{
	const double Into = -(Velocity | Normal);
	if (Into <= 0.) return Velocity;
	const FVector Along = Velocity + Normal * Into;
	if (Into < SettleSpeed) return Along;
	const double Speed = Along.Size();
	// Friction acts only as long as the hit lasts and never reverses the grenade.
	const double Lost = FMath::Min(Speed * Grip, Ground.Scrape * (1. + Ground.Bounce) * Into);
	return Along.GetSafeNormal() * (Speed - Lost) + Normal * (Into * Ground.Bounce);
}

void FieldGrenadePhysics::FTumble::Reset(const FQuat& Start, const FVector& Direction)
{
	Turn = Start;
	Depth = 0.;
	Spin = (FVector::UpVector ^ Direction).GetSafeNormal() * 11.;
}

void FieldGrenadePhysics::FTumble::Step(const FVector& Travel, const FVector& GroundNormal, const FShape& Shape, double DeltaSeconds)
{
	if (DeltaSeconds <= 0.) return;
	if (GroundNormal.IsZero())
	{
		const double Angle = Spin.Size() * DeltaSeconds;
		if (Angle > 0.) Turn = FQuat(Spin.GetSafeNormal(), Angle) * Turn;
	}
	else
	{
		// On the ground it falls on its side, turns across the way it goes and rolls about its long axis.
		constexpr double FastestRoll = 45.;
		const FVector Way = FVector::VectorPlaneProject(Travel, GroundNormal);
		const double Speed = Way.Size() / DeltaSeconds;
		const FVector Across = (GroundNormal ^ Way).GetSafeNormal();
		const FVector Long = Turn.GetAxisZ();
		FVector Goal = FVector::VectorPlaneProject(Long, GroundNormal).GetSafeNormal();
		if (Goal.IsZero()) Goal = FVector::VectorPlaneProject(Turn.GetAxisX(), GroundNormal).GetSafeNormal();
		if (Speed > 25. && !Across.IsZero()) Goal = (Goal | Across) < 0. ? -Across : Across;
		const FQuat Lay = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(Long, Goal), 1. - FMath::Exp(-14. * DeltaSeconds));
		Turn = Lay * Turn;
		const double Roll = FMath::Min(Speed / Shape.Radius, FastestRoll);
		Turn = FQuat(Turn.GetAxisZ(), Roll * DeltaSeconds * (Across | Turn.GetAxisZ())) * Turn;
		// It leaves the ground with part of this turn.
		Spin = Across * FMath::Min(Roll, 18.);
	}
	Turn.Normalize();
	const FVector Up = GroundNormal.IsZero() ? FVector::UpVector : GroundNormal;
	const double Upright = FMath::Min(1., FMath::Abs(Turn.GetAxisZ() | Up));
	Depth = Shape.Radius * FMath::Sqrt(1. - Upright * Upright) + Shape.HalfLength * Upright;
}

void UFieldGrenadeFlight::UseSurfaces(bool bBall)
{
	bSurfaces = true;
	bRound = bBall;
}

EFieldBounce UFieldGrenadeFlight::FindSurface(const FHitResult& Hit) const
{
	// The sphere hits simple collision, which knows no material. Look at the triangle under the contact.
	FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldGrenadeSurface), true, GetOwner());
	Query.bReturnFaceIndex = true;
	FHitResult Face;
	const bool bFace = GetWorld()->LineTraceSingleByChannel(Face, Hit.ImpactPoint + Hit.ImpactNormal * 4.,
		Hit.ImpactPoint - Hit.ImpactNormal * 6., ECC_Visibility, Query) && Face.GetComponent() == Hit.GetComponent();
	const FString Name = ProMod::FieldAudio::StepSurface(bFace ? Face : Hit);
	return Name == TEXT("Concrete") ? EFieldBounce::Hard : Name == TEXT("Metal") ? EFieldBounce::Metal :
		Name == TEXT("Wood") ? EFieldBounce::Wood : EFieldBounce::Loose;
}

FVector UFieldGrenadeFlight::ComputeBounceResult(const FHitResult& Hit, float TimeSlice, const FVector& MoveDelta)
{
	Surface = FindSurface(Hit);
	if (!bSurfaces) return Super::ComputeBounceResult(Hit, TimeSlice, MoveDelta);
	using namespace FieldGrenadePhysics;
	const FSurface Ground = SurfaceOf(Surface);
	// The engine slows a sliding body with this friction and stops it below this speed.
	Friction = float(Ground.Roll * (bRound ? 1. : CanRoll));
	BounceVelocityStopSimulatingThreshold = Holds(Hit.Normal, Friction) ? float(RestSpeed) : 0.f;
	return Rebound(Velocity, Hit.Normal, Ground, bRound ? BallGrip : CanGrip);
}
