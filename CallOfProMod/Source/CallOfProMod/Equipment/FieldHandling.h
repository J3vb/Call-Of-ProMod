#pragma once

#include "CoreMinimal.h"

class APlayerController;

namespace FieldTuning
{
	/**
	 * Hip spread as half angles in degrees, for standing, crouched and prone. A hot weapon spreads
	 * from Rest towards Full. Shots and walking add heat, waiting takes it away.
	 */
	struct FSpread
	{
		float Rest[3];
		float Full[3];
		float Shot;
		float Move;
		float Cool;
		float Aimed;
	};

	/** View kick in degrees per second, slowed down by Brake. Right is positive. */
	struct FKick
	{
		float UpMin, UpMax;
		float RightMin, RightMax;
		float Brake;
	};

	CALLOFPROMOD_API const FSpread& Spread(int32 Slot, bool bProMod);
	CALLOFPROMOD_API const FKick& Kick(int32 Slot, bool bAimed);

	/** A direction inside the cone. Turn and Reach run from 0 to 1 and pick the point in it. */
	CALLOFPROMOD_API FVector Scatter(const FVector& Direction, double ConeDegrees, double Turn, double Reach);

	/** Sprinting lowers the weapon. It can fire again this long after the last step. */
	constexpr float SprintRaise(bool bProMod) { return bProMod ? .3f : .1f; }
}

/** Heat of the weapon in hand, from 0 to 1. */
struct CALLOFPROMOD_API FFieldSpread
{
	void Tick(const FieldTuning::FSpread& Spread, double Motion, double DeltaSeconds);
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

	/** One axis of a ProMod kick. It rises against the brake and then drifts back to zero. */
	static void Swing(double& Angle, double& Rate, double Drag, double DeltaSeconds);

private:
	void Turn(APlayerController& PC, FVector2D Change);
	// X is up and Y is right, in degrees.
	FVector2D Offset = FVector2D::ZeroVector;
	FVector2D Speed = FVector2D::ZeroVector;
	double Brake = 0.;
	double Recovery = 0.;
};
