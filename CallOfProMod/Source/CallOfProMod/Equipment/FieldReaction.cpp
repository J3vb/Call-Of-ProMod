#include "Equipment/FieldView.h"

#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"

void UFieldPoseDriver::SetReaction(float Stagger, float Side, float Down)
{
	HitWeight = Stagger;
	HitSide = Side;
	FallTime = Down;
}

void UFieldPoseDriver::SetAim(double Pitch, float InCrouchLean, float InProneLean)
{
	AimPitch = Pitch;
	CrouchLean = InCrouchLean;
	ProneLean = InProneLean;
}

void UFieldPoseDriver::ApplyAim(double Weight)
{
	auto& Pose = GetEditableComponentSpaceTransforms();
	const auto& Rig = GetSkeletalMeshAsset()->GetRefSkeleton();
	const auto& Bones = FillComponentSpaceTransformsRequiredBones;
	auto Bone = [&](FName Name)
	{
		const int32 Index = Rig.FindBoneIndex(Name);
		return Pose.IsValidIndex(Index) && Bones.Contains(FBoneIndexType(Index)) ? Index : INDEX_NONE;
	};
	const int32 Waist = Bone(TEXT("spine_01"));
	const int32 Ribs = Bone(TEXT("spine_03"));
	const int32 Neck = Bone(TEXT("neck_01"));
	const int32 Left = Bone(TEXT("clavicle_l"));
	const int32 Right = Bone(TEXT("clavicle_r"));
	const int32 LeftArm = Bone(TEXT("upperarm_l"));
	const int32 RightArm = Bone(TEXT("upperarm_r"));
	for (const int32 Index : { Waist, Ribs, Neck, Left, Right, LeftArm, RightArm })
	{
		if (Index == INDEX_NONE) return;
	}

	// Turn whole branches in the frame of the feet. FieldHitbox::Bend repeats these exact steps.
	const FQuat ToRig = GetRelativeRotation().Quaternion().Inverse();
	auto Move = [&](int32 Root, const FRotator& Turn, const FVector Pivot)
	{
		const FQuat Rotation = ToRig * Turn.Quaternion() * ToRig.Inverse();
		const FTransform Delta(Rotation, Pivot - Rotation.RotateVector(Pivot));
		for (const int32 Index : Bones)
		{
			if (Index == Root || Rig.BoneIsChildOf(Index, Root)) Pose[Index] *= Delta;
		}
	};
	auto MoveArms = [&](const FRotator& Turn)
	{
		const FVector Pivot = (Pose[LeftArm].GetLocation() + Pose[RightArm].GetLocation()) * .5;
		Move(Left, Turn, Pivot);
		Move(Right, Turn, Pivot);
	};
	const float Roll = CrouchLean + UprightLean;
	if (Roll != 0.f || ProneLean != 0.f)
	{
		Move(Waist, FRotator(0., 30. * ProneLean * Weight, 30. * Roll * Weight), Pose[Waist].GetLocation());
		const FRotator Level(0., -30. * ProneLean * Weight, -22.5 * Roll * Weight);
		MoveArms(Level);
		Move(Neck, Level, Pose[Neck].GetLocation());
	}
	if (AimPitch != 0.)
	{
		const FRotator Half(.5 * AimPitch * Weight, 0., 0.);
		Move(Ribs, Half, Pose[Ribs].GetLocation());
		MoveArms(Half);
		Move(Neck, Half, Pose[Neck].GetLocation());
	}
}

void UFieldPoseDriver::ApplyStrike()
{
	// Throw the chest and the weapon into the attack while the eyes stay on the target.
	auto& Pose = GetEditableComponentSpaceTransforms();
	const auto& Rig = GetSkeletalMeshAsset()->GetRefSkeleton();
	const auto& Bones = FillComponentSpaceTransformsRequiredBones;
	const FQuat ToRig = GetRelativeRotation().Quaternion().Inverse();
	auto Move = [&](FName Name, const FRotator& Turn)
	{
		const int32 Joint = Rig.FindBoneIndex(Name);
		if (!Pose.IsValidIndex(Joint)) return;
		const FQuat Rotation = ToRig * Turn.Quaternion() * ToRig.Inverse();
		const FVector Pivot = Pose[Joint].GetLocation();
		const FTransform Delta(Rotation, Pivot - Rotation.RotateVector(Pivot));
		for (const int32 Index : Bones)
		{
			if (Index == Joint || Rig.BoneIsChildOf(Index, Joint)) Pose[Index] *= Delta;
		}
	};
	if (bSlash)
	{
		// The hand crosses the view of its owner. The chest turns along, so that others see a wide slash too.
		const double Yaw = 28. * SlashTurn * FMath::Min(1.f, 4.f * Strike);
		Move(TEXT("spine_01"), FRotator(-12. * Strike, Yaw, 0.));
		Move(TEXT("neck_01"), FRotator(9. * Strike, -.9 * Yaw, 0.));
		return;
	}
	Move(TEXT("spine_01"), FRotator(-14. * Strike, -38. * Strike, 0.));
	Move(TEXT("neck_01"), FRotator(9. * Strike, 44. * Strike, 0.));
}

void UFieldPoseDriver::ApplyReaction()
{
	// Work on the freshly evaluated world rig before the followers and weapon socket read it.
	auto& Pose = GetEditableComponentSpaceTransforms();
	const auto& Rig = GetSkeletalMeshAsset()->GetRefSkeleton();
	const auto& Bones = FillComponentSpaceTransformsRequiredBones;
	auto Bone = [&](FName Name)
	{
		const int32 Index = Rig.FindBoneIndex(Name);
		return Pose.IsValidIndex(Index) && Bones.Contains(FBoneIndexType(Index)) ? Index : INDEX_NONE;
	};
	const int32 Hip = Bone(TEXT("pelvis"));
	const int32 Spine = Bone(TEXT("spine_01"));
	const int32 Neck = Bone(TEXT("neck_01"));
	if (Hip == INDEX_NONE || Spine == INDEX_NONE || Neck == INDEX_NONE) return;

	// Pose coordinates are in the imported bind frame. Choreography is relative to the feet.
	const FQuat ToRig = GetRelativeRotation().Quaternion().Inverse();
	auto Local = [&](double X, double Y, double Z) { return ToRig.RotateVector(FVector(X,Y,Z)); };
	auto Rotation = [&](double Pitch, double Yaw, double Roll)
	{
		return ToRig * FRotator(Pitch, Yaw, Roll).Quaternion() * ToRig.Inverse();
	};
	auto Move = [&](int32 Joint, FQuat Turn, FVector Shift = FVector::ZeroVector)
	{
		const FVector Pivot = Pose[Joint].GetLocation();
		const FTransform Delta(Turn, Pivot + Shift - Turn.RotateVector(Pivot));
		for (int32 Index : Bones)
		{
			if (Index == Joint || Rig.BoneIsChildOf(Index, Joint)) Pose[Index] *= Delta;
		}
	};

	auto Ease = [this](float Start, float End) { return FMath::SmoothStep(Start, End, FallTime); };
	const double Impact = HitWeight * (1. - Ease(0.f, .18f));
	Move(Spine, Rotation(15. * Impact, 12. * HitSide * Impact, 9. * HitSide * Impact));
	Move(Neck, Rotation(-24. * Impact, -10. * HitSide * Impact, 0.));
	if (FallTime <= 0.f) return;

	// Lose balance, buckle at the knees and land seat first. Shoulders and head lag the hips.
	const double Drop = Ease(.07f, .50f);
	const double Slide = Ease(.14f, .66f);
	const double Back = Ease(.22f, .68f);
	const double Rebound = Ease(.68f, .74f) - Ease(.74f, .88f);
	const double Flinch = Ease(0.f, .11f) - Ease(.11f, .35f);
	const FQuat HipTurn = Rotation(81. * Slide, 0., 0.) * Rotation(0., -11. * Slide, 0.);
	const FVector Origin = Pose[Hip].GetLocation();
	const FVector Seat = Local(-48. * Slide, 0., 19. + 2. * Rebound);
	const FVector Shift = (Seat - Origin) * Drop;
	Move(Hip, HipTurn, Shift);
	const FQuat ChestTurn = Rotation(104. * Back + 17. * Flinch - 5. * Rebound, 0., 7. * Flinch)
		* Rotation(0., -19. * Back, 0.);
	Move(Spine, ChestTurn * HipTurn.Inverse());
	Move(Neck, Rotation(-26. * Flinch - 11. * (Back - Ease(.51f, .71f)) - 6. * Rebound, 0., 22. * Back));

	// Place a two-link chain from the actual evaluated segment lengths. The pole steers
	// each knee or elbow out of the torso as the weight shifts. Never scale the bones.
	auto Bend = [&](int32 Root, int32 Joint, int32 End, FVector Goal, FVector Pole, double Weight)
	{
		const FVector Base = Pose[Root].GetLocation();
		const FVector Upper = Pose[Joint].GetLocation() - Base;
		const double A = Upper.Length();
		const double B = (Pose[End].GetLocation() - Pose[Joint].GetLocation()).Length();
		if (FMath::Min(A, B) < 1.) return;
		const FVector Axis = (Goal - Base).GetSafeNormal();
		const double Reach = FMath::Clamp((Goal - Base).Length(), FMath::Abs(A - B) + .1, A + B - .1);
		const double Along = (Reach * Reach + A * A - B * B) / (2. * Reach);
		const FVector Out = FVector::VectorPlaneProject(Pole, Axis).GetSafeNormal();
		const FVector Hinge = Axis * Along + Out * FMath::Sqrt(FMath::Max(0., A * A - Along * Along));
		Move(Root, FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenVectors(Upper, Hinge), Weight));
		const FVector Mid = Pose[Joint].GetLocation();
		const FQuat Lower = FQuat::FindBetweenVectors(Pose[End].GetLocation() - Mid, Base + Axis * Reach - Mid);
		Move(Joint, FQuat::Slerp(FQuat::Identity, Lower, Weight));
	};

	for (const bool bLeft : {true, false})
	{
		const double Side = bLeft ? -1. : 1.;
		const int32 Thigh = Bone(bLeft ? TEXT("thigh_l") : TEXT("thigh_r"));
		const int32 Knee = Bone(bLeft ? TEXT("calf_l") : TEXT("calf_r"));
		const int32 Foot = Bone(bLeft ? TEXT("foot_l") : TEXT("foot_r"));
		if (Thigh != INDEX_NONE && Knee != INDEX_NONE && Foot != INDEX_NONE)
		{
			const double Slip = bLeft ? Ease(.30f, .70f) : Ease(.42f, .81f);
			const FVector Planted = Origin + HipTurn.UnrotateVector(Pose[Foot].GetLocation() - Origin - Shift);
			const FVector Goal = FMath::Lerp(Planted, Local(bLeft ? 31. : 17., Side * 23., 10.), Slip);
			const FQuat Boot = Rotation(73. * Slip, 0., Side * 16. * Slip) * HipTurn.Inverse() * Pose[Foot].GetRotation();
			Bend(Thigh, Knee, Foot, Goal, Local(1. - Drop, Side * (.3 + Slip), Drop), Ease(.06f, .16f));
			Move(Foot, Boot * Pose[Foot].GetRotation().Inverse());
		}

		const int32 Arm = Bone(bLeft ? TEXT("upperarm_l") : TEXT("upperarm_r"));
		const int32 Elbow = Bone(bLeft ? TEXT("lowerarm_l") : TEXT("lowerarm_r"));
		const int32 Hand = Bone(bLeft ? TEXT("hand_l") : TEXT("hand_r"));
		if (Arm != INDEX_NONE && Elbow != INDEX_NONE && Hand != INDEX_NONE)
		{
			const double LetGo = bLeft ? Ease(.14f, .71f) : Ease(.21f, .68f);
			const FVector Wrist = Local(bLeft ? -70. : -45., Side * (bLeft ? 60. : 42.), 8. + 4. * Rebound);
			Bend(Arm, Elbow, Hand, Wrist, Local(-.3, Side, -.6), LetGo);
		}
	}

	// Let go of the sling-side grip. The rifle drops alongside the right arm, on its side.
	const int32 Grip = Bone(TEXT("weapon_r"));
	if (Grip != INDEX_NONE && FallTime > .18f)
	{
		const FQuat Bind = FTransform(GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(TEXT("weapon_r"))).GetRotation();
		const FTransform Rest(Rotation(0., 4., 90.) * Bind, Local(-76., 55., 4. + 3. * Rebound));
		const FTransform Held = Pose[Grip];
		Pose[Grip].Blend(Held, Rest, Ease(.18f, .63f));
	}
}
