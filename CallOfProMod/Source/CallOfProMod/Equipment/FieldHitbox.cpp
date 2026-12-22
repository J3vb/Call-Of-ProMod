#include "Equipment/FieldHitbox.h"

namespace FieldHitbox
{
	using FieldTuning::EZone;

	namespace
	{
		constexpr double KeepSeconds = .3;
		constexpr double TeleportDistance = 150.;
		constexpr double LowLeanDegrees = 30.;

		// Evaluated from the clips in tools/art/motion.py. Walk and sprint are averages over the
		// stride. Crouch, prone and both leans are the held end of the clip.
		constexpr double Table[StanceCount][JointCount][3] = {
			// Stand
			{ {17,4,159}, {12,3,144}, {8,1,126}, {2,-2,89},
				{20,-14,133}, {28,-15,103}, {52,5,114}, {6,20,133}, {11,30,105}, {34,18,119},
				{24,-15,51}, {18,-14,9}, {3,16,47}, {-15,16,9}, {2,-2,94}, {7,0,124} },
			// Walk
			{ {15,3,154}, {10,3,139}, {6,1,121}, {0,0,84},
				{18,-14,128}, {26,-14,98}, {50,6,110}, {4,21,129}, {9,30,101}, {32,19,115},
				{19,-12,50}, {-1,-11,21}, {19,12,50}, {-1,11,21}, {0,0,89}, {5,1,119} },
			// Sprint
			{ {24,5,150}, {18,5,134}, {12,3,118}, {0,0,82},
				{25,-12,123}, {26,-18,92}, {52,3,98}, {12,23,125}, {15,31,96}, {38,18,107},
				{24,-13,53}, {1,-11,26}, {24,13,53}, {1,11,26}, {0,0,87}, {11,2,116} },
			// Crouch
			{ {22,8,98}, {15,3,84}, {5,1,69}, {-11,-2,36},
				{17,-16,75}, {41,-8,57}, {61,9,78}, {14,20,77}, {28,28,52}, {40,17,76},
				{29,-15,50}, {18,-18,9}, {23,27,27}, {-15,20,9}, {-11,-2,41}, {4,0,68} },
			// Prone
			{ {17,5,55}, {12,1,41}, {-2,0,32}, {-37,0,17},
				{9,-19,32}, {37,-16,18}, {57,6,35}, {14,17,31}, {29,34,12}, {36,14,33},
				{-75,-29,11}, {-116,-23,16}, {-75,29,11}, {-116,23,16}, {-32,0,18}, {-4,0,31} },
			// LeanLeft
			{ {24,-23,154}, {16,-23,140}, {10,-17,124}, {2,-6,89},
				{18,-37,124}, {45,-32,110}, {63,-19,135}, {17,-5,142}, {25,3,114}, {42,-10,134},
				{23,-17,51}, {18,-14,9}, {2,14,47}, {-15,16,9}, {2,-6,94}, {9,-16,122} },
			// LeanRight
			{ {16,33,151}, {9,23,139}, {6,15,124}, {2,2,89},
				{16,4,139}, {33,11,114}, {54,31,130}, {7,37,127}, {21,49,103}, {33,38,128},
				{23,-12,51}, {18,-14,9}, {4,19,47}, {-15,16,9}, {2,2,94}, {5,14,122} }
		};

		struct FShape
		{
			EJoint From;
			EJoint To;
			double Radius;
			EZone Zone;
			bool bStride = false;
			double Start = 0.; // Skips this share of the line between the joints.
		};

		constexpr FShape Shapes[] = {
			{ Head, Head, 12.5, EZone::Head },
			{ Neck, Head, 7., EZone::Neck },
			{ Pelvis, Chest, 18., EZone::Stomach },
			{ Pelvis, Chest, 18., EZone::Torso, false, .9 },
			{ LeftShoulder, LeftElbow, 6.5, EZone::Limb },
			{ LeftElbow, LeftHand, 5.5, EZone::Limb },
			{ RightShoulder, RightElbow, 6.5, EZone::Limb },
			{ RightElbow, RightHand, 5.5, EZone::Limb },
			{ Pelvis, LeftKnee, 9.5, EZone::Limb, true },
			{ LeftKnee, LeftAnkle, 7.5, EZone::Limb, true },
			{ Pelvis, RightKnee, 9.5, EZone::Limb, true },
			{ RightKnee, RightAnkle, 7.5, EZone::Limb, true }
		};

		double Seconds(EStance Stance)
		{
			switch (Stance)
			{
			case EStance::Crouch: return .27;
			case EStance::Prone: return .5;
			case EStance::LeanLeft:
			case EStance::LeanRight: return .2;
			default: return .105;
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

	FPose Rest(EStance Stance)
	{
		FPose Pose;
		for (int32 I = 0; I < JointCount; ++I)
		{
			const auto& Point = Table[int32(Stance)][I];
			Pose.Joints[I] = FVector(Point[0], Point[1], Point[2]);
		}
		Pose.Stride = Stance == EStance::Walk || Stance == EStance::Sprint ? 3. : 0.;
		return Pose;
	}

	FPose Mix(const FPose& From, const FPose& To, double Alpha)
	{
		FPose Pose;
		Pose.Feet = FMath::Lerp(From.Feet, To.Feet, Alpha);
		Pose.Yaw = From.Yaw + FRotator::NormalizeAxis(To.Yaw - From.Yaw) * Alpha;
		Pose.Stride = FMath::Lerp(From.Stride, To.Stride, Alpha);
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
			Turn(Rotation, (Joints[LeftShoulder] + Joints[RightShoulder]) * .5,
				{ LeftShoulder, LeftElbow, LeftHand, RightShoulder, RightElbow, RightHand });
		};
		auto TurnUpper = [&](const FRotator& Rotation, EJoint Pivot)
		{
			Turn(Rotation, Joints[Pivot], { Ribs, Chest, Neck, Head,
				LeftShoulder, LeftElbow, LeftHand, RightShoulder, RightElbow, RightHand });
		};
		if (CrouchLean != 0. || ProneLean != 0.)
		{
			TurnUpper(FRotator(0., LowLeanDegrees * ProneLean, LowLeanDegrees * CrouchLean), Waist);
			const FRotator Level(0., -LowLeanDegrees * ProneLean, -.75 * LowLeanDegrees * CrouchLean);
			TurnArms(Level);
			Turn(Level, Joints[Neck], { Head });
		}
		if (Pitch != 0.)
		{
			const FRotator Half(.5 * Pitch, 0., 0.);
			TurnUpper(Half, Ribs);
			TurnArms(Half);
			Turn(Half, Joints[Neck], { Head });
		}
	}

	bool Trace(const FPose& Pose, const FVector& Start, const FVector& Direction, double Range, FImpact& Out)
	{
		const FRotator Facing(0., Pose.Yaw, 0.);
		const FVector Eye = Facing.UnrotateVector(Start - Pose.Feet);
		const FVector Ray = Facing.UnrotateVector(Direction);
		bool bHit = false;
		for (const FShape& Shape : Shapes)
		{
			const FVector& End = Pose.Joints[Shape.To];
			const double Distance = Enter(Eye, Ray, FMath::Lerp(Pose.Joints[Shape.From], End, Shape.Start), End,
				Shape.Radius + (Shape.bStride ? Pose.Stride : 0.));
			if (Distance <= 0. || Distance > Range) continue;
			Out.Distance = bHit ? FMath::Min(Out.Distance, Distance) : Distance;
			Out.Zone = bHit ? FMath::Min(Out.Zone, Shape.Zone) : Shape.Zone;
			bHit = true;
		}
		return bHit;
	}

	void FMotion::Advance(EStance Next, double DeltaSeconds)
	{
		if (Next != Stance)
		{
			From = Get();
			Stance = Next;
			Age = 0.;
		}
		Age += FMath::Max(0., DeltaSeconds);
	}

	FPose FMotion::Get() const
	{
		const double Alpha = Age / Seconds(Stance);
		return Alpha >= 1. ? Rest(Stance) : Mix(From, Rest(Stance), FMath::SmoothStep(0., 1., Alpha));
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
