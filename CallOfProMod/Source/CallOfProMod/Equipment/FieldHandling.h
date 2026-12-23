#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldWeapons.h"

class APlayerController;
class UClassicMovementComponent;

namespace FieldTuning
{
	/** A direction inside the cone. Turn and Reach run from 0 to 1 and pick the point in it. */
	CALLOFPROMOD_API FVector Scatter(const FVector& Direction, double ConeDegrees, double Turn, double Reach);

	/** Sprinting lowers the weapon. It can fire again this long after the last step. */
	constexpr float SprintRaise(bool bProMod) { return bProMod ? .3f : .1f; }
}

/** Heat of the weapon in hand, from 0 to 1. */
struct CALLOFPROMOD_API FFieldSpread
{
	void Tick(const FieldTuning::FSpread& Spread, double Motion, double DeltaSeconds);
	/** Standing, crouched or prone. */
	static int32 Stance(const UClassicMovementComponent& Move);
	/** Share of the walking speed. In the air it is one. */
	static double Motion(const UClassicMovementComponent& Move);
	void Shot(const FieldTuning::FSpread& Spread);
	float Cone(const FieldTuning::FSpread& Spread, int32 Stance, float Aim) const;
	void Reset() { Heat = 0.; }

private:
	double Heat = 0.;
};

/** Turns the view of the local player on each shot and gives back only what it added. */
struct CALLOFPROMOD_API FFieldRecoil
{
	void Fire(APlayerController& PC, int32 Slot, float Aim, bool bProMod);
	void Tick(APlayerController& PC, double DeltaSeconds);
	/** Gives the rest of the kick back at once. */
	void Clear(APlayerController& PC);

	/** One axis of a kick. It rises against the brake and then drifts back to zero. */
	static void Swing(double& Angle, double& Rate, double Drag, double DeltaSeconds);

private:
	void Turn(APlayerController& PC, FVector2D Change);
	// X is up and Y is right, in degrees.
	FVector2D Offset = FVector2D::ZeroVector;
	FVector2D Speed = FVector2D::ZeroVector;
	double Brake = 0.;
};
