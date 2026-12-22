#include "ClassicPose.h"

#include "Engine/SkinnedAsset.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Movement/ClassicMovementComponent.h"
#include "ReferenceSkeleton.h"

void UClassicPoseMesh::FinalizeBoneTransform()
{
	// The ABP and physics have finished. Edit only fresh poses, before the read/write
	// buffers flip, leaving root motion, collision and network smoothing untouched.
	if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && GetSkinnedAsset() && !IsSimulatingPhysics())
	{
		const auto* Character = Cast<ACharacter>(GetOwner());
		if (Character && Character->HasActorBegunPlay() && Character->GetNetMode() != NM_DedicatedServer)
		{
			const auto* Movement = Cast<UClassicMovementComponent>(Character->GetCharacterMovement());
			if (Movement && Movement->bUseClassicMovement)
			{
				ApplyClassicPose(*Movement, GetWorld()->GetDeltaSeconds());
			}
		}
	}
	Super::FinalizeBoneTransform();
}

void UClassicPoseMesh::BeginPlay()
{
	Super::BeginPlay();
	// Play starts with the tick enabled, even when the mesh was hidden earlier.
	SetComponentTickEnabled(GetVisibleFlag());
}

void UClassicPoseMesh::OnVisibilityChanged()
{
	Super::OnVisibilityChanged();
	// The Field operator replaces this mesh in matches and practice. The Blueprint
	// always refreshes bones, so a hidden mannequin would still animate every frame.
	// Movement keeps updating the component transform, including network smoothing.
	SetComponentTickEnabled(GetVisibleFlag());
}

void UClassicPoseMesh::ApplyClassicPose(const UClassicMovementComponent& Movement, float DeltaTime)
{
	const float Blend = 1.f - FMath::Exp(-18.f * DeltaTime);
	const bool bProne = Movement.IsProne();
	Crouch = FMath::Lerp(Crouch, Movement.IsCrouching() && !bProne ? 1.f : 0.f, Blend);
	Prone = FMath::Lerp(Prone, bProne ? 1.f : 0.f, Blend);
	Lean = FMath::Lerp(Lean, float(Movement.GetLeanDirection()), Blend);
	const float Low = Crouch + Prone;
	if (Low < 0.001f && FMath::Abs(Lean) < 0.001f)
	{
		return;
	}

	auto& Pose = GetEditableComponentSpaceTransforms();
	const FReferenceSkeleton& Skeleton = GetSkinnedAsset()->GetRefSkeleton();
	const auto& Bones = FillComponentSpaceTransformsRequiredBones;
	auto Bone = [&](FName Name)
	{
		const int32 Index = Skeleton.FindBoneIndex(Name);
		return Pose.IsValidIndex(Index) && Bones.Contains(FBoneIndexType(Index)) ? Index : INDEX_NONE;
	};
	const int32 Pelvis = Bone(TEXT("pelvis"));
	const int32 Spine = Bone(TEXT("spine_01"));
	if (Pelvis == INDEX_NONE || Spine == INDEX_NONE)
	{
		return;
	}

	// Rigidly move each branch so sockets and twist bones follow without stretching.
	auto Turn = [&](int32 Joint, const FQuat& Rotation, FVector Shift = FVector::ZeroVector)
	{
		if (Joint == INDEX_NONE)
		{
			return;
		}
		const FVector Pivot = Pose[Joint].GetLocation();
		for (const int32 Index : Bones)
		{
			if (Index == Joint || Skeleton.BoneIsChildOf(Index, Joint))
			{
				FTransform& Transform = Pose[Index];
				Transform.SetLocation(Pivot + Shift + Rotation.RotateVector(Transform.GetLocation() - Pivot));
				Transform.SetRotation((Rotation * Transform.GetRotation()).GetNormalized());
			}
		}
	};

	const FVector Up = FVector::UpVector;
	const FVector Forward = GetComponentQuat().UnrotateVector(GetOwner()->GetActorForwardVector()).GetSafeNormal2D();
	const FVector Right = FVector::CrossProduct(Up, Forward);
	auto Pitch = [&](double Degrees) { return FQuat(Right, FMath::DegreesToRadians(Degrees)); };
	const FVector Hip = Pose[Pelvis].GetLocation();
	const FVector Offset = (Up * 39 - Forward * 18 - Hip) * Crouch + (Up * 17 - Forward * 37 - Hip) * Prone;
	const FQuat HipTurn = Pitch(90 * Prone);
	Turn(Pelvis, HipTurn, Offset);
	const FQuat Roll(Forward, FMath::DegreesToRadians(-26.f * Lean));
	const FQuat Yaw(Up, FMath::DegreesToRadians(17.f * Prone * Lean));
	Turn(Spine, Yaw * Roll * Pitch(32 * Crouch - 18 * Prone));
	Turn(Bone(TEXT("neck_01")), Pitch(-23 * Crouch - 49 * Prone));
	if (Low < 0.001f)
	{
		return;
	}

	// Solve the bend from the live segment lengths. The pole steers knees away
	// from each other and lets elbows brace against the ground when prone.
	auto Bend = [&](int32 Root, int32 Joint, int32 Tip, FVector Goal, FVector Pole, float Weight)
	{
		const FVector Start = Pose[Root].GetLocation();
		const FVector Upper = Pose[Joint].GetLocation() - Start;
		const double A = Upper.Size();
		const double B = FVector::Distance(Pose[Joint].GetLocation(), Pose[Tip].GetLocation());
		if (FMath::Min(A, B) < 1.0)
		{
			return;
		}
		const FVector Axis = (Goal - Start).GetSafeNormal();
		const double Reach = FMath::Clamp((Goal - Start).Size(), FMath::Abs(A - B) + 0.1, A + B - 0.1);
		const double Along = (A * A - B * B + Reach * Reach) / (2 * Reach);
		const FVector Out = FVector::VectorPlaneProject(Pole, Axis).GetSafeNormal();
		const FVector BendAt = Axis * Along + Out * FMath::Sqrt(FMath::Max(0.0, A * A - Along * Along));
		Turn(Root, FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenVectors(Upper, BendAt), Weight));
		const FVector From = Pose[Joint].GetLocation();
		const FQuat Lower = FQuat::FindBetweenVectors(Pose[Tip].GetLocation() - From, Start + Axis * Reach - From);
		Turn(Joint, FQuat::Slerp(FQuat::Identity, Lower, Weight));
	};

	for (const bool bLeft : {true, false})
	{
		const FVector Side = bLeft ? -Right : Right;
		const int32 Thigh = Bone(bLeft ? TEXT("thigh_l") : TEXT("thigh_r"));
		const int32 Knee = Bone(bLeft ? TEXT("calf_l") : TEXT("calf_r"));
		const int32 Foot = Bone(bLeft ? TEXT("foot_l") : TEXT("foot_r"));
		if (Thigh != INDEX_NONE && Knee != INDEX_NONE && Foot != INDEX_NONE)
		{
			// Undo the pelvis offset for planted feet. Shorten the stride in a crouch.
			FVector Step = Hip + HipTurn.UnrotateVector(Pose[Foot].GetLocation() - Hip - Offset);
			Step -= Forward * FVector::DotProduct(Step, Forward) * (0.55 * Crouch);
			const FVector Goal = FMath::Lerp(Step, Up * 12 - Forward * 116 + Side * 23, Prone);
			const FQuat Sole = Pitch(145 * Prone) * HipTurn.Inverse() * Pose[Foot].GetRotation();
			Bend(Thigh, Knee, Foot, Goal, Forward * (1 - Prone) + Side * (0.35 + Prone) - Up * (0.4 * Prone), FMath::Min(1.f, 3 * Low));
			Turn(Foot, Sole * Pose[Foot].GetRotation().Inverse());
		}

		const int32 Arm = Bone(bLeft ? TEXT("upperarm_l") : TEXT("upperarm_r"));
		const int32 Elbow = Bone(bLeft ? TEXT("lowerarm_l") : TEXT("lowerarm_r"));
		const int32 Hand = Bone(bLeft ? TEXT("hand_l") : TEXT("hand_r"));
		if (Arm != INDEX_NONE && Elbow != INDEX_NONE && Hand != INDEX_NONE)
		{
			const FVector Goal = Pose[Arm].GetLocation() + Forward * 33 - Up * 21;
			Bend(Arm, Elbow, Hand, Goal, Side * 0.9 - Up - Forward * 0.6, Low);
		}
	}
}
