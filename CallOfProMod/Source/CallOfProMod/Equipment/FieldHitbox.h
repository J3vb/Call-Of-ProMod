#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/FieldStride.h"
#include "Equipment/FieldTuning.h"

/**
 * Body shapes for hits between players and on the range. They follow the bones of the visible Field poses
 * instead of the movement capsule. Plain data with no components, so a recent pose can be kept and traced again.
 */
namespace FieldHitbox
{
#include "Equipment/FieldHitboxPoses.inl"

	/** Joints in centimetres from the feet, with X forward, Y right and Z up. */
	struct CALLOFPROMOD_API FPose
	{
		FVector Feet = FVector::ZeroVector;
		double Yaw = 0.;
		FieldFaction::FCrown Crown; // Size and place of the helmet.
		FVector Joints[JointCount];

		FVector At(EJoint Joint) const;
	};

	struct FImpact
	{
		double Distance = 0.;
		FieldTuning::EZone Zone = FieldTuning::EZone::Limb;
	};

	/** Shape around the headgear of a faction and class. Unknown classes wear the common helmet. */
	CALLOFPROMOD_API FieldFaction::FCrown Crown(uint8 Faction, int32 Class);

	/** Seconds of a clip in tools/art/hit_shapes.py, or zero for an unknown one. */
	CALLOFPROMOD_API double ClipSeconds(FName Clip);

	/** The body at a moment of a clip, at the origin. */
	CALLOFPROMOD_API FPose Sample(FName Clip, double Seconds);
	CALLOFPROMOD_API FPose Mix(const FPose& From, const FPose& To, double Alpha);

	/** Bends the upper body as UFieldPoseDriver does. Pitch in degrees, both leans from -1 to 1. */
	CALLOFPROMOD_API void Bend(FPose& Pose, double Pitch, double CrouchLean, double ProneLean);
	CALLOFPROMOD_API double ClampPitch(double Pitch, bool bProne);

	/** First contact within range. A line through an arm into the chest counts as the chest. */
	CALLOFPROMOD_API bool Trace(const FPose& Pose, const FVector& Start, const FVector& Direction, double Range, FImpact& Out);

	/** Plays the same clips, fades and strides as UFieldView::PlaceBody. */
	struct CALLOFPROMOD_API FMotion
	{
		void Advance(const FFieldGait& Gait, double BodyYaw, double Aim, double DeltaSeconds);
		const FPose& Get() const { return Pose; }

		/** Bend at the waist while the lean clips do not play. */
		float GetLean() const { return State.Lean; }

	private:
		FFieldBodyState State;
		FPose From;
		FPose Level;
		FPose Pose = Sample(TEXT("Idle"), 0.);
		double Blend = 1.;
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
