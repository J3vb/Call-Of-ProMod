#include "Equipment/FieldHitbox.h"

namespace FieldHitbox
{
	using FieldTuning::EZone;

	namespace
	{
		constexpr double KeepSeconds = .3;
		constexpr double TeleportDistance = 150.;
		constexpr double LowLeanDegrees = 30.;

		struct FShape
		{
			EJoint From;
			EJoint To;
			double Radius;
			EZone Zone;
		};

		struct FClip
		{
			const TCHAR* Name;
			double Seconds;
			int32 First;
			int32 Count;
			bool bLoop;
		};

#define FIELD_HITBOX_TABLES
#include "Equipment/FieldHitboxPoses.inl"
#undef FIELD_HITBOX_TABLES

		const FClip* Find(FName Name)
		{
			static const TArray<FName> Names = []
			{
				TArray<FName> Result;
				for (const FClip& Clip : Clips) Result.Add(Clip.Name);
				return Result;
			}();
			const int32 Index = Names.IndexOfByKey(Name);
			return Index == INDEX_NONE ? nullptr : &Clips[Index];
		}

		bool IsAboveWaist(int32 Joint)
		{
			switch (Joint)
			{
			case LeftPelvis: case LeftHip: case LeftKnee: case LeftAnkle: case LeftHeel: case LeftToe:
			case RightPelvis: case RightHip: case RightKnee: case RightAnkle: case RightHeel: case RightToe: return false;
			default: return true;
			}
		}

		/** Turns the hips and the legs to the boots, as UFieldPoseDriver::ApplyPlacement does. */
		void TurnLegs(FPose& Pose, const double (&Boots)[2], const double (&Lift)[2])
		{
			constexpr EJoint Legs[2][4] = { { LeftKnee, LeftAnkle, LeftHeel, LeftToe }, { RightKnee, RightAnkle, RightHeel, RightToe } };
			auto& Joints = Pose.Joints;
			const FRotator Hips(0., .5 * (Boots[0] + Boots[1]), 0.);
			const FVector Shift = Hips.RotateVector(Joints[Waist]) - Joints[Waist];
			for (int32 I = 0; I < JointCount; ++I)
			{
				Joints[I] = IsAboveWaist(I) ? Joints[I] + Shift : Hips.RotateVector(Joints[I]);
			}
			for (int32 I = 0; I < 2; ++I)
			{
				const FRotator Own(0., Boots[I] - Hips.Yaw, 0.);
				const FVector Ankle = Joints[Legs[I][1]];
				const FVector Moved = Own.RotateVector(Ankle) + FVector(0., 0., Lift[I]);
				Joints[Legs[I][0]] += .5 * (Moved - Ankle);
				for (int32 K = 1; K < 4; ++K) Joints[Legs[I][K]] = Moved + Own.RotateVector(Joints[Legs[I][K]] - Ankle);
			}
		}

		/** Distance along the ray to a capsule, or a negative value for a miss. */
		double Enter(const FVector& Start, const FVector& Ray, const FVector& A, const FVector& B, double Radius)
		{
			const FVector Axis = B - A;
			const FVector Offset = Start - A;
			const double Length = Axis.SizeSquared();
			const double AlongRay = FVector::DotProduct(Axis, Ray);
			const double AlongStart = FVector::DotProduct(Axis, Offset);
			const double Nearest = Length > 0. ? FMath::Clamp(AlongStart / Length, 0., 1.) : 0.;
			if (FVector::DistSquared(Offset, Axis * Nearest) <= Radius * Radius) return .01;

			auto Cap = [&](const FVector& Center)
			{
				const FVector To = Start - Center;
				const double Half = FVector::DotProduct(Ray, To);
				const double Root = Half * Half - To.SizeSquared() + Radius * Radius;
				return Root < 0. ? -1. : -Half - FMath::Sqrt(Root);
			};
			const double Across = Length - AlongRay * AlongRay;
			if (Across > 1.e-6 * FMath::Max(1., Length))
			{
				const double Half = Length * FVector::DotProduct(Ray, Offset) - AlongStart * AlongRay;
				const double Gap = Length * Offset.SizeSquared() - AlongStart * AlongStart - Radius * Radius * Length;
				const double Root = Half * Half - Across * Gap;
				if (Root < 0.) return -1.;
				const double Time = (-Half - FMath::Sqrt(Root)) / Across;
				const double End = AlongStart + Time * AlongRay;
				if (End > 0. && End < Length) return Time;
				return Cap(End <= 0. ? A : B);
			}
			const double First = Cap(A), Second = Cap(B);
			return First > 0. && Second > 0. ? FMath::Min(First, Second) : FMath::Max(First, Second);
		}
	}

	FVector FPose::At(EJoint Joint) const
	{
		return Feet + FRotator(0., Yaw, 0.).RotateVector(Joints[Joint]);
	}

	FieldFaction::FCrown Crown(uint8 Faction, int32 Class)
	{
		const auto& Spec = FieldFaction::Spec(Faction);
		if (Class >= 0 && Class < int32(UE_ARRAY_COUNT(Spec.Crowns))) return Spec.Crowns[Class];
		for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Spec.Crowns)); ++I)
		{
			if (FCString::Strcmp(Spec.Heads[I], TEXT("Helmet")) == 0) return Spec.Crowns[I];
		}
		return Spec.Crowns[0];
	}

	double ClipSeconds(FName Clip)
	{
		const FClip* Row = Find(Clip);
		return Row ? Row->Seconds : 0.;
	}

	FPose Sample(FName Clip, double Seconds)
	{
		FPose Pose;
		const FClip* Row = Find(Clip);
		if (!Row) return Pose;
		const double Share = Seconds / Row->Seconds;
		const double At = Row->bLoop ? FMath::Frac(Share) * Row->Count : FMath::Clamp(Share, 0., 1.) * (Row->Count - 1);
		const int32 First = FMath::Min(int32(At), Row->Count - 1);
		const int32 After = Row->bLoop ? (First + 1) % Row->Count : FMath::Min(First + 1, Row->Count - 1);
		for (int32 I = 0; I < JointCount; ++I)
		{
			const auto& A = Poses[Row->First + First][I];
			const auto& B = Poses[Row->First + After][I];
			Pose.Joints[I] = .1 * FMath::Lerp(FVector(A[0], A[1], A[2]), FVector(B[0], B[1], B[2]), At - First);
		}
		return Pose;
	}

	FPose Mix(const FPose& From, const FPose& To, double Alpha)
	{
		FPose Pose;
		Pose.Feet = FMath::Lerp(From.Feet, To.Feet, Alpha);
		Pose.Crown = To.Crown;
		Pose.Yaw = From.Yaw + FRotator::NormalizeAxis(To.Yaw - From.Yaw) * Alpha;
		for (int32 I = 0; I < JointCount; ++I) Pose.Joints[I] = FMath::Lerp(From.Joints[I], To.Joints[I], Alpha);
		return Pose;
	}

	double ClampPitch(double Pitch, bool bProne)
	{
		const double Angle = FRotator::NormalizeAxis(Pitch);
		return bProne ? FMath::Clamp(Angle, -12., 35.) : FMath::Clamp(Angle, -45., 45.);
	}

	void Bend(FPose& Pose, double Pitch, double CrouchLean, double ProneLean)
	{
		auto& Joints = Pose.Joints;
		auto Turn = [&](const FRotator& Rotation, const FVector Pivot, std::initializer_list<EJoint> Group)
		{
			for (const EJoint Joint : Group) Joints[Joint] = Pivot + Rotation.RotateVector(Joints[Joint] - Pivot);
		};
		auto TurnArms = [&](const FRotator& Rotation)
		{
			Turn(Rotation, (Joints[LeftShoulder] + Joints[RightShoulder]) * .5, { LeftShoulder, LeftElbow, LeftWrist, LeftHand,
				RightShoulder, RightElbow, RightWrist, RightHand });
		};
		auto TurnHead = [&](const FRotator& Rotation)
		{
			Turn(Rotation, Joints[Neck], { Throat, Jaw, JawBack, Head, HeadBack });
		};
		auto TurnUpper = [&](const FRotator& Rotation, EJoint Pivot)
		{
			Turn(Rotation, Joints[Pivot], { Ribs, LeftChest, RightChest, Neck, Throat, Jaw, JawBack, Head, HeadBack,
				LeftShoulder, LeftElbow, LeftWrist, LeftHand, RightShoulder, RightElbow, RightWrist, RightHand });
			if (Pivot == Waist) Turn(Rotation, Joints[Pivot], { LeftBelly, RightBelly });
		};
		if (CrouchLean != 0. || ProneLean != 0.)
		{
			TurnUpper(FRotator(0., LowLeanDegrees * ProneLean, LowLeanDegrees * CrouchLean), Waist);
			const FRotator Level(0., -LowLeanDegrees * ProneLean, -.75 * LowLeanDegrees * CrouchLean);
			TurnArms(Level);
			TurnHead(Level);
		}
		if (Pitch != 0.)
		{
			const FRotator Half(.5 * Pitch, 0., 0.);
			TurnUpper(Half, Ribs);
			TurnArms(Half);
			TurnHead(Half);
		}
	}

	bool Trace(const FPose& Pose, const FVector& Start, const FVector& Direction, double Range, FImpact& Out)
	{
		const FRotator Facing(0., Pose.Yaw, 0.);
		const FVector Eye = Facing.UnrotateVector(Start - Pose.Feet);
		const FVector Ray = Facing.UnrotateVector(Direction);
		// The headgear lies in the plane of the skull, from the throat up and from the back to the front.
		const FVector Front = (Pose.Joints[Head] - Pose.Joints[HeadBack]).GetSafeNormal();
		const FVector Up = (Pose.Joints[Head] - Pose.Joints[Throat] - 1.5 * Front).GetSafeNormal();
		const FVector Middle = Pose.Joints[Head] - 1.5 * Front + (Pose.Crown.Height - 169.) * Up;
		bool bHit = false;
		for (const FShape& Shape : Shapes)
		{
			const bool bCrown = Shape.From == HeadBack;
			const FVector Begin = bCrown ? Middle + Pose.Crown.Back * Front : Pose.Joints[Shape.From];
			const FVector End = bCrown ? Middle + Pose.Crown.Front * Front : Pose.Joints[Shape.To];
			const double Distance = Enter(Eye, Ray, Begin, End, bCrown ? Pose.Crown.Radius : Shape.Radius);
			if (Distance <= 0. || Distance > Range) continue;
			Out.Distance = bHit ? FMath::Min(Out.Distance, Distance) : Distance;
			Out.Zone = bHit ? FMath::Min(Out.Zone, Shape.Zone) : Shape.Zone;
			bHit = true;
		}
		return bHit;
	}

	void FMotion::Advance(const FFieldGait& Gait, double BodyYaw, double Aim, double DeltaSeconds)
	{
		const double Dt = FMath::Max(0., DeltaSeconds);
		const FName Last = State.Clip;
		State.Gait = Gait;
		if (Last.IsNone()) State.Boots[0] = State.Boots[1] = BodyYaw;
		// The weapon's own clips move only the hands, so a reload does not change the stance.
		const double Time = State.Advance(BodyYaw, false, Aim, false, Dt, [](FName Clip) { return ClipSeconds(Clip); });
		if (State.Clip != Last)
		{
			From = Level;
			Blend = Last.IsNone() ? 1. : 0.;
		}
		Blend = FMath::Min(1., Blend + Dt / State.Fade);
		Level = Sample(State.Clip, Time);
		if (Blend < 1.) Level = Mix(From, Level, FMath::SmoothStep(0., 1., Blend));

		Pose = Level;
		double Boots[2];
		State.Offsets(BodyYaw, Boots);
		TurnLegs(Pose, Boots, State.Lift);
		const double Raised = FMath::SmoothStep(0., 1., double(State.Handling)) * State.Torso;
		if (Raised > 0.)
		{
			// The upper body of the aiming take on the moving hips.
			const FName Sights(TEXT("ADS"));
			const FPose Take = Aim > 0. ? Sample(Sights, Aim * ClipSeconds(Sights)) : Sample(TEXT("Idle"), 0.);
			const FVector Shift = Pose.Joints[Waist] - Take.Joints[Waist];
			for (int32 I = 0; I < JointCount; ++I)
			{
				if (IsAboveWaist(I)) Pose.Joints[I] = FMath::Lerp(Pose.Joints[I], Take.Joints[I] + Shift, Raised);
			}
		}
	}

	void FHistory::Add(double Time, const FPose& Pose)
	{
		int32 Expired = 0;
		while (Expired < Samples.Num() && Samples[Expired].Time < Time - KeepSeconds) ++Expired;
		if (Expired) Samples.RemoveAt(0, Expired);
		Samples.Add({ Time, Pose });
	}

	FPose FHistory::At(double Time, double Now, const FPose& Live) const
	{
		const FPose* Later = &Live;
		double LaterTime = Now;
		for (int32 I = Samples.Num() - 1; I >= 0 && Time < LaterTime; --I)
		{
			const FSample& Earlier = Samples[I];
			if (FVector::DistSquared(Earlier.Pose.Feet, Later->Feet) > FMath::Square(TeleportDistance)) break;
			if (Earlier.Time <= Time)
			{
				return Mix(Earlier.Pose, *Later, (Time - Earlier.Time) / (LaterTime - Earlier.Time));
			}
			Later = &Earlier.Pose;
			LaterTime = Earlier.Time;
		}
		return *Later;
	}
}
