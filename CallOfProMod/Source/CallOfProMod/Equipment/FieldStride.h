#pragma once

#include "CoreMinimal.h"
#include "Templates/Function.h"

class ACallOfProModCharacter;

/** Which way a world operator moves, read from the movement component. Presentation only. */
struct CALLOFPROMOD_API FFieldGait
{
	enum class EMode : uint8 { Stand, Crouch, Prone, Air, Climb, Mantle, Kneel };

	EMode Mode = EMode::Stand;
	FVector Velocity = FVector::ZeroVector; // World space.
	double Height = 0.; // World height of the feet.
	double Edge = 0.; // World height of the obstacle under the hand.
	int32 Lean = 0;
	bool bSprint = false;
	bool bOver = false; // Across a thin wall instead of onto a ledge.

	static FFieldGait Of(const ACallOfProModCharacter& Character);
};

/** Choice of the world clips in tools/art/body_motion.py. Lengths and names match that file. */
namespace FieldStride
{
	struct FLoop
	{
		FName Clip;
		double Length = 0.; // Centimetres covered by one cycle of two steps.
		double Turn = 0.; // Degrees left between the clip and the actual direction.
	};

	inline constexpr double StandStill = 15.;
	inline constexpr double Rung = 320. / 11.;

	/** Forward and right speed in the frame of the feet. Returns no clip at a standstill. */
	CALLOFPROMOD_API FLoop Pick(FFieldGait::EMode Mode, bool bSprint, double Forward, double Right);

	/** Share of a climbing cycle. Hands and feet meet the rungs at the same heights going up and down. */
	CALLOFPROMOD_API double ClimbPhase(double Height);

	/** Share of a climb over an obstacle, from the height left to its edge and then the distance across it. */
	CALLOFPROMOD_API double MantlePhase(double Left, double Across, bool bOver);

	/** WoundYaw is the side that was hit in degrees: 0 in front, 90 on the right. */
	CALLOFPROMOD_API FName Fall(FFieldGait::EMode Mode, double WoundYaw, double Forward);

	/** Every clip that is loaded on top of the original set. */
	CALLOFPROMOD_API TArray<FName> Clips();
}

/** Progress of one world body through its strides. UFieldView shows it and FieldHitbox follows the same steps. */
struct CALLOFPROMOD_API FFieldBodyState
{
	/**
	 * Chooses the clip for the current gait and returns the time in it. Length gives the seconds of a clip, or zero when
	 * it is missing. A busy body does not play the lean clips.
	 */
	double Advance(double Yaw, bool bBusy, double Aim, bool bFired, double DeltaSeconds, TFunctionRef<double(FName)> Length);

	/** Degrees from the body to both boots. */
	void Offsets(double Yaw, double (&Out)[2]) const;

	/** Keeps the boots in place while the view turns, then takes a step to catch up. */
	void Plant(double Yaw, double Turn, bool bStill, double DeltaSeconds);

	FFieldGait Gait;
	bool bActive = false;
	bool bHold = false; // The torso or the hands follow the handling take.
	FName Clip;
	FName FallClip;
	double Time = 0.;
	double Phase = 0.;
	double LandTime = 0.;
	double Across = 0.;
	float Handling = 0.f;
	float Torso = 1.f;
	float Lean = 0.f;
	float Armed = 0.f;
	float Fade = .105f;
	double Boots[2] = {}; // World yaw of the left and right boot.
	double Lift[2] = {};
	double StepFrom[2] = {};
	double Step = 1.;
	double Rest = 0.;
	double Turn = 0.;
};
