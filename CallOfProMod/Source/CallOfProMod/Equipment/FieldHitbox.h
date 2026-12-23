#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldTuning.h"

/**
 * Body shapes for hits between players. They follow the authored Field poses instead of the
 * movement capsule. Plain data with no components, so a recent pose can be kept and traced again.
 */
namespace FieldHitbox
{
	enum class EStance : uint8 { Stand, Walk, WalkBack, Sprint, Crouch, CrouchWalk, Prone, LeanLeft, LeanRight, Climb, Haul, Ledge, Vault, Kneel };
	inline constexpr int32 StanceCount = 14;

	enum EJoint : int32
	{
		Head, Neck, Chest, Pelvis,
		LeftShoulder, LeftElbow, LeftHand, RightShoulder, RightElbow, RightHand,
		LeftKnee, LeftAnkle, RightKnee, RightAnkle,
		Waist, Ribs, // Pivots of a low lean and of the aim.
		JointCount
	};

	/** Joints in centimetres from the feet, with X forward, Y right and Z up. */
	struct CALLOFPROMOD_API FPose
	{
		FVector Feet = FVector::ZeroVector;
		double Yaw = 0.;
		double Stride = 0.;
		FVector Joints[JointCount];

		FVector At(EJoint Joint) const;
	};

	struct FImpact
	{
		double Distance = 0.;
		FieldTuning::EZone Zone = FieldTuning::EZone::Limb;
	};

	/** The stance on the way over an obstacle, from the height left to its edge and then the distance across it. */
	CALLOFPROMOD_API EStance Obstacle(double Left, double Across, bool bOver);

	/** The resting shape of one stance at the origin. */
	CALLOFPROMOD_API FPose Rest(EStance Stance);
	CALLOFPROMOD_API FPose Mix(const FPose& From, const FPose& To, double Alpha);

	/** Bends the upper body as UFieldPoseDriver does. Pitch in degrees, both leans from -1 to 1. */
	CALLOFPROMOD_API void Bend(FPose& Pose, double Pitch, double CrouchLean, double ProneLean);
	CALLOFPROMOD_API double ClampPitch(double Pitch, bool bProne);

	/** First contact within range. A line through an arm into the chest counts as the chest. */
	CALLOFPROMOD_API bool Trace(const FPose& Pose, const FVector& Start, const FVector& Direction, double Range, FImpact& Out);

	/** Changes stance over the length or the fade of the visible clip. */
	struct CALLOFPROMOD_API FMotion
	{
		void Advance(EStance Next, double DeltaSeconds);
		FPose Get() const;

	private:
		FPose From = Rest(EStance::Stand);
		EStance Stance = EStance::Stand;
		double Length = .1;
		double Age = 1.;
	};

	/** The last moments of one life. Never blends across a teleport. */
	struct CALLOFPROMOD_API FHistory
	{
		void Add(double Time, const FPose& Pose);
		void Reset() { Samples.Reset(); }
		FPose At(double Time, double Now, const FPose& Live) const;

	private:
		struct FSample
		{
			double Time;
			FPose Pose;
		};
		TArray<FSample> Samples;
	};
}
