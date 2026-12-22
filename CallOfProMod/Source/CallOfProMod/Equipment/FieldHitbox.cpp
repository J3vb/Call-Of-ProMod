#include "Equipment/FieldHitbox.h"

namespace FieldHitbox
{
	using FieldTuning::EZone;

	namespace
	{
		constexpr double KeepSeconds = .3;
		constexpr double TeleportDistance = 150.;
		constexpr double LowLeanDegrees = 30.;

		// Evaluated from the clips in tools/art/motion.py and body_motion.py. Walking, sprinting and
		// climbing are averages over the cycle. Crouch, prone and both leans are the held end of the
		// clip. Strafing stays close to Walk and crawling to Prone. Haul is the start of both climbs
		// over an obstacle, Ledge and Vault are the moment around the edge.
		constexpr double Table[StanceCount][JointCount][3] = {
			// Stand
			{ {17,4,159}, {12,3,144}, {8,1,126}, {2,-2,89},
				{20,-14,133}, {28,-15,103}, {52,5,114}, {6,20,133}, {11,30,105}, {34,18,119},
				{24,-15,51}, {18,-14,9}, {3,16,47}, {-15,16,9}, {2,-2,94}, {7,0,124} },
			// Walk
			{ {15,3,154}, {10,3,139}, {6,1,121}, {0,0,84},
				{18,-14,128}, {26,-14,98}, {50,6,110}, {4,21,129}, {9,30,101}, {32,19,115},
				{19,-12,50}, {-1,-11,21}, {19,12,50}, {-1,11,21}, {0,0,89}, {5,1,119} },
			// WalkBack
			{ {7,1,155}, {1,1,140}, {0,0,122}, {-2,0,84},
				{12,-15,130}, {21,-15,100}, {44,4,115}, {-2,19,131}, {4,29,103}, {26,17,119},
				{22,-12,52}, {5,-11,18}, {22,12,52}, {5,11,18}, {-1,0,89}, {0,0,120} },
			// Sprint
			{ {26,2,150}, {20,2,135}, {13,1,119}, {0,0,83},
				{22,-17,125}, {18,-30,97}, {31,-1,107}, {17,20,125}, {3,34,102}, {25,16,93},
				{24,-13,53}, {1,-11,26}, {24,13,53}, {1,11,26}, {1,0,88}, {12,1,117} },
			// Crouch
			{ {22,8,98}, {15,3,84}, {5,1,69}, {-11,-2,36},
				{17,-16,75}, {41,-8,57}, {61,9,78}, {14,20,77}, {28,28,52}, {40,17,76},
				{29,-15,50}, {18,-18,9}, {23,27,27}, {-15,20,9}, {-11,-2,41}, {4,0,68} },
			// CrouchWalk
			{ {28,10,100}, {20,6,86}, {8,4,74}, {-15,1,44},
				{21,-13,77}, {46,-8,59}, {67,11,78}, {16,24,79}, {32,32,55}, {46,19,77},
				{18,-21,39}, {0,-13,15}, {18,23,38}, {0,13,15}, {-13,1,48}, {6,3,72} },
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
				{23,-12,51}, {18,-14,9}, {4,19,47}, {-15,16,9}, {2,2,94}, {5,14,122} },
			// Climb
			{ {12,0,159}, {12,0,143}, {9,0,126}, {3,0,88},
				{15,-19,136}, {30,-41,125}, {42,-19,147}, {15,18,136}, {33,39,127}, {42,19,147},
				{29,-38,75}, {36,-15,41}, {29,38,75}, {36,15,41}, {3,0,93}, {8,0,124} },
			// Haul
			{ {1,1,158}, {-1,1,142}, {-3,1,124}, {-8,1,87},
				{5,-17,131}, {16,-42,132}, {39,-21,121}, {-3,20,133}, {-10,37,110}, {11,18,103},
				{8,-12,47}, {-8,-11,9}, {18,17,55}, {5,14,15}, {-8,1,92}, {-3,1,122} },
			// Ledge
			{ {58,5,114}, {50,5,100}, {35,5,90}, {7,4,65},
				{45,-14,92}, {35,-26,66}, {44,-8,49}, {45,24,93}, {33,45,74}, {30,18,63},
				{21,-18,27}, {-19,-13,17}, {44,21,62}, {29,15,23}, {10,4,69}, {34,5,89} },
			// Vault
			{ {40,-27,87}, {30,-23,75}, {18,-12,68}, {1,14,48},
				{13,-33,65}, {17,-37,34}, {34,-21,11}, {37,-4,72}, {34,26,65}, {20,8,46},
				{25,20,67}, {6,32,32}, {37,37,73}, {27,53,36}, {1,10,51}, {16,-11,67} },
			// Kneel
			{ {36,5,96}, {25,5,85}, {10,4,74}, {-14,2,48},
				{20,-14,78}, {19,-25,48}, {34,-12,21}, {21,24,77}, {26,21,47}, {34,12,20},
				{26,-17,50}, {17,-15,9}, {-4,23,7}, {-43,15,21}, {-12,2,52}, {10,4,74} }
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

		// Follows the clips and the fades of UFieldView::PlaceBody.
		double Seconds(EStance From, EStance To)
		{
			const bool bWasLow = From == EStance::Crouch || From == EStance::CrouchWalk;
			if (To == EStance::Kneel || From == EStance::Kneel) return .3;
			if (To == EStance::Prone) return bWasLow ? .34 : .5;
			if (From == EStance::Prone) return .34;
			if (To != EStance::Haul && (From == EStance::Ledge || From == EStance::Vault)) return .22;
			switch (To)
			{
			case EStance::Ledge:
			case EStance::Vault: return From == EStance::Haul ? .3 : .15;
			case EStance::Crouch: return bWasLow ? .13 : .27;
			case EStance::CrouchWalk: return bWasLow ? .13 : .2;
			case EStance::LeanLeft:
			case EStance::LeanRight: return .2;
			default: return bWasLow ? .2 : .13;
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

	EStance Obstacle(double Left, double Across, bool bOver)
	{
		// The fades start early, so the middle of each one meets the visible body.
		constexpr double Low = 85.;
		constexpr double Rising = 12.;
		if (Left > Low) return EStance::Haul;
		return Across > Rising ? EStance::Walk : bOver ? EStance::Vault : EStance::Ledge;
	}

	FPose Rest(EStance Stance)
	{
		FPose Pose;
		for (int32 I = 0; I < JointCount; ++I)
		{
			const auto& Point = Table[int32(Stance)][I];
			Pose.Joints[I] = FVector(Point[0], Point[1], Point[2]);
		}
		Pose.Stride = Stance == EStance::Walk || Stance == EStance::WalkBack || Stance == EStance::Sprint ||
			Stance == EStance::CrouchWalk || (Stance >= EStance::Climb && Stance != EStance::Kneel) ? 3. : 0.;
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
			Length = Seconds(Stance, Next);
			Stance = Next;
			Age = 0.;
		}
		Age += FMath::Max(0., DeltaSeconds);
	}

	FPose FMotion::Get() const
	{
		const double Alpha = Age / Length;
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
