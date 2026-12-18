#include "ClassicMotion.h"

bool FClassicMotionSettings::CanSprint(const FVector& Input, const FVector& Forward, bool bSprint, bool bCrouched, bool bProne) const
{
	return bEnableSprint && bSprint && !bProne && !bCrouched &&
		FVector::DotProduct(Input.GetSafeNormal2D(), Forward.GetSafeNormal2D()) >= FMath::Clamp(SprintForwardThreshold, 0.01f, 1.f);
}

float FClassicMotionSettings::GroundSpeed(const FVector& Input, const FVector& Forward, bool bSprint, bool bCrouched, bool bProne) const
{
	if (bProne || bCrouched)
	{
		return FMath::Max(0.f, bProne ? ProneSpeed : CrouchSpeed);
	}
	return FMath::Max(0.f, CanSprint(Input, Forward, bSprint, bCrouched, bProne) ? SprintSpeed : WalkSpeed);
}

FVector FClassicMotionSettings::GroundStep(const FVector& Velocity, const FVector& Input, float MaxSpeed, float DeltaTime) const
{
	const FVector Wish = FVector(Input.X, Input.Y, 0).GetClampedToMaxSize(1.0) * FMath::Max(0.f, MaxSpeed);
	const FVector Change = Wish - FVector(Velocity.X, Velocity.Y, 0);
	const double Distance = Change.Size();
	if (DeltaTime <= 0.f || Distance < UE_SMALL_NUMBER)
	{
		return Velocity;
	}

	// Along the line to the target, cancel opposing momentum first. Spend only the
	// remaining part of this tick accelerating, even when a reversal crosses zero.
	const FVector Axis = Change / Distance;
	const double ToCancel = FMath::Clamp(-FVector::DotProduct(Velocity, Axis), 0.0, Distance);
	const double BrakeRate = FMath::Max(0.f, ToCancel < Distance - UE_KINDA_SMALL_NUMBER ? CounterAcceleration : GroundBraking);
	const double Braked = FMath::Min(ToCancel, BrakeRate * DeltaTime);
	if (Braked < ToCancel)
	{
		return Velocity + Axis * Braked;
	}
	const double Remaining = DeltaTime - (BrakeRate > 0.0 ? Braked / BrakeRate : 0.0);
	const double Step = Braked + FMath::Max(0.f, GroundAcceleration) * Remaining;
	return Velocity + Axis * FMath::Min(Step, Distance);
}

FVector FClassicMotionSettings::AirStep(const FVector& Velocity, const FVector& Input, float DeltaTime) const
{
	if (DeltaTime <= 0.f)
	{
		return Velocity;
	}

	// A jump carries the speed earned on the ground. Steering across the current
	// trajectory opens room to accelerate. Holding forward at speed adds nothing.
	const FVector Direction = Input.GetSafeNormal2D();
	const double Strength = FMath::Min(Input.Size2D(), 1.0);
	const double Room = FMath::Max(0.f, AirProjectionLimit) * Strength - FVector::DotProduct(Velocity, Direction);
	const double Gain = FMath::Clamp(Room, 0.0, FMath::Max(0.f, AirAcceleration) * Strength * DeltaTime);
	return (Velocity + Direction * Gain).GetClampedToMaxSize2D(FMath::Max(0.f, AirSpeedCap));
}

FVector FClassicMotionSettings::Land(const FVector& Velocity) const
{
	const float Retention = FMath::Clamp(LandingRetention, 0.f, 1.f);
	return FVector(Velocity.X * Retention, Velocity.Y * Retention, Velocity.Z);
}
