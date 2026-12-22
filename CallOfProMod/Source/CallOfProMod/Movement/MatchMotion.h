#pragma once

#include "CoreMinimal.h"

/**
 * Movement in matches with the ProMod rules. Friction and acceleration work on the velocity itself,
 * so a strafe in the air can gain speed. Distances are in centimetres, converted from inches.
 */
namespace MatchMotion
{
	inline constexpr double Gravity = 2032.;
	inline constexpr double WalkSpeed = 482.6;
	inline constexpr double SprintScale = 1.5;
	inline constexpr double StrafeScale = .8;
	inline constexpr double BackScale = .7;
	inline constexpr double SprintStrafeScale = .667;
	inline constexpr double JumpHeight = 99.06;
	inline constexpr double Friction = 5.5;
	inline constexpr double StopSpeed = 254.;
	inline constexpr double AirAcceleration = 1.;
	inline constexpr float SprintSeconds = 4.f;
	inline constexpr float SprintMinimum = 1.f;
	// A jump leaves heavy legs: less speed, more friction and a lower next jump.
	inline constexpr float HeavySeconds = 1.8f;
	inline constexpr double LandingScale = .65;

	enum class EStance : uint8 { Stand, Crouch, Prone };

	/** Carried from one predicted move to the next and restored for a replay. */
	struct FStamina
	{
		float Breath = SprintSeconds;
		float Heavy = 0.f;
		bool bSprinting = false;
		bool bSpent = false; // The sprint request has to stop before the next sprint.
		bool bJumped = false;
	};

	/** Top speed for a direction. Input and Forward are in world space. */
	CALLOFPROMOD_API double Speed(const FVector& Input, const FVector& Forward, EStance Stance, bool bSprint);

	/** Wish is the requested velocity. */
	CALLOFPROMOD_API FVector GroundStep(const FVector& Velocity, const FVector& Wish, EStance Stance, float Heavy, double DeltaTime);
	CALLOFPROMOD_API FVector AirStep(const FVector& Velocity, const FVector& Wish, double DeltaTime);
	CALLOFPROMOD_API double JumpSpeed(float Heavy);
	CALLOFPROMOD_API FVector Land(FStamina& Stamina, const FVector& Velocity);

	/** Allowed covers the direction and the stance. A sprint starts on the ground only. */
	CALLOFPROMOD_API void Advance(FStamina& Stamina, bool bWanted, bool bAllowed, bool bGrounded, float DeltaTime);
}
