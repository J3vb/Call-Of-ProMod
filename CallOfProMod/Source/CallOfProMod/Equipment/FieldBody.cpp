#include "Equipment/FieldView.h"

#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/PackageName.h"
#include "ReferenceSkeleton.h"

// The world body of a moving operator. The legs and the torso follow the movement. The hands and
// the weapon come from the standing take that UFieldView::Update has already chosen, so a reload,
// a weapon switch and aiming work in every stance and in every direction.

void UFieldPoseDriver::SetOverlay(UFieldPoseDriver* Source, float InTorso, float InHands, float InRise)
{
	Overlay = Source;
	TorsoWeight = InTorso;
	HandsWeight = InHands;
	HandsRise = InRise;
	if (Source) Source->SetGripOffsets(GripBasis, GripOffset + GetThrust(), SupportOffset);
}

void UFieldPoseDriver::SetBoots(const double (&Yaw)[2], const double (&Lift)[2])
{
	for (int32 I = 0; I < 2; ++I)
	{
		BootYaw[I] = Yaw[I];
		BootLift[I] = Lift[I];
	}
}

void UFieldPoseDriver::Wear(USceneComponent& Item, const FTransform& Place)
{
	const FName Chest(TEXT("spine_03"));
	const FTransform Bind(GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(Chest));
	const FTransform Hang = Place * GetRelativeTransform().Inverse() * Bind.Inverse();
	if (Item.GetAttachParent() != this) Item.AttachToComponent(this, FAttachmentTransformRules::KeepWorldTransform, Chest);
	if (!Item.GetRelativeTransform().Equals(Hang)) Item.SetRelativeTransform(Hang);
}

void UFieldPoseDriver::SetCarriage(float InLean, float InKick, float InRelease)
{
	UprightLean = InLean;
	BodyKick = InKick;
	Release = InRelease;
}

bool UFieldPoseDriver::HasPlacement() const
{
	return TorsoWeight > 0.f || HandsWeight > 0.f || BodyKick > 0.f ||
		BootYaw[0] != 0. || BootYaw[1] != 0. || BootLift[0] != 0. || BootLift[1] != 0.;
}

void UFieldPoseDriver::ApplyPlacement()
{
	auto& Pose = GetEditableComponentSpaceTransforms();
	const auto& Rig = GetSkeletalMeshAsset()->GetRefSkeleton();
	const auto& Bones = FillComponentSpaceTransformsRequiredBones;
	auto Bone = [&](const TCHAR* Name)
	{
		const int32 Index = Rig.FindBoneIndex(Name);
		return Pose.IsValidIndex(Index) && Bones.Contains(FBoneIndexType(Index)) ? Index : INDEX_NONE;
	};
	const int32 Hip = Bone(TEXT("pelvis"));
	const int32 Waist = Bone(TEXT("spine_01"));
	const int32 Neck = Bone(TEXT("neck_01"));
	const int32 Grip = Bone(TEXT("weapon_r"));
	const int32 Clavicles[] = { Bone(TEXT("clavicle_l")), Bone(TEXT("clavicle_r")) };
	const int32 Shoulders[] = { Bone(TEXT("upperarm_l")), Bone(TEXT("upperarm_r")) };
	const int32 Elbows[] = { Bone(TEXT("lowerarm_l")), Bone(TEXT("lowerarm_r")) };
	const int32 Hands[] = { Bone(TEXT("hand_l")), Bone(TEXT("hand_r")) };
	const int32 Thighs[] = { Bone(TEXT("thigh_l")), Bone(TEXT("thigh_r")) };
	const int32 Knees[] = { Bone(TEXT("calf_l")), Bone(TEXT("calf_r")) };
	const int32 Feet[] = { Bone(TEXT("foot_l")), Bone(TEXT("foot_r")) };
	for (const int32 Index : { Hip, Waist, Neck, Grip, Clavicles[0], Clavicles[1], Shoulders[0], Shoulders[1],
		Elbows[0], Elbows[1], Hands[0], Hands[1], Thighs[0], Thighs[1], Knees[0], Knees[1], Feet[0], Feet[1] })
	{
		if (Index == INDEX_NONE) return;
	}

	const FQuat ToRig = GetRelativeRotation().Quaternion().Inverse();
	auto Turned = [&](const FRotator& Turn) { return ToRig * Turn.Quaternion() * ToRig.Inverse(); };
	auto IsBelow = [&](int32 Index, int32 Root) { return Index == Root || Rig.BoneIsChildOf(Index, Root); };
	auto Move = [&](int32 Root, const FQuat& Rotation, const FVector Pivot, const FVector Shift = FVector::ZeroVector)
	{
		const FTransform Delta(Rotation, Pivot + Shift - Rotation.RotateVector(Pivot));
		for (const int32 Index : Bones)
		{
			if (IsBelow(Index, Root)) Pose[Index] *= Delta;
		}
	};
	// Two rigid segments that keep their length and the side to which the joint already bends.
	auto Limb = [&](int32 Root, int32 Joint, int32 Tip, const FVector& Goal)
	{
		const FVector Base = Pose[Root].GetLocation();
		const FVector Upper = Pose[Joint].GetLocation() - Base;
		const FVector Lower = Pose[Tip].GetLocation() - Pose[Joint].GetLocation();
		const FVector Axis = (Goal - Base).GetSafeNormal();
		const double A = Upper.Length(), B = Lower.Length();
		FVector Pole = FVector::VectorPlaneProject(Upper, (Upper + Lower).GetSafeNormal());
		Pole = FVector::VectorPlaneProject(Pole, Axis).GetSafeNormal();
		if (Pole.IsZero() || Axis.IsZero() || FMath::Min(A, B) < 1.) return;
		const double Reach = FMath::Clamp((Goal - Base).Length(), FMath::Abs(A - B) + .01, A + B - .01);
		const double Along = (A * A - B * B + Reach * Reach) / (2. * Reach);
		const FVector Hinge = Axis * Along + Pole * FMath::Sqrt(FMath::Max(0., A * A - Along * Along));
		Move(Root, FQuat::FindBetweenVectors(Upper, Hinge), Base);
		const FVector Mid = Pose[Joint].GetLocation();
		Move(Joint, FQuat::FindBetweenVectors(Pose[Tip].GetLocation() - Mid, Base + Axis * Reach - Mid), Mid);
	};

	if (BootYaw[0] != 0. || BootYaw[1] != 0. || BootLift[0] != 0. || BootLift[1] != 0.)
	{
		// The hips share the angle between both boots. The chest stays on target.
		const double Middle = .5 * (BootYaw[0] + BootYaw[1]);
		const FTransform Ankles[] = { Pose[Feet[0]], Pose[Feet[1]] };
		const FQuat Hips = Turned(FRotator(0., Middle, 0.));
		Move(Hip, Hips, FVector::ZeroVector);
		Move(Waist, Hips.Inverse(), Pose[Waist].GetLocation());
		for (int32 I = 0; I < 2; ++I)
		{
			if (BootLift[I] == 0. && FMath::IsNearlyEqual(BootYaw[I], Middle, .1)) continue;
			const FQuat Own = Turned(FRotator(0., BootYaw[I], 0.));
			Limb(Thighs[I], Knees[I], Feet[I], Own.RotateVector(Ankles[I].GetLocation()) + FVector(0., 0., BootLift[I]));
			const FVector At = Pose[Feet[I]].GetLocation();
			Move(Feet[I], Own * Ankles[I].GetRotation() * Pose[Feet[I]].GetRotation().Inverse(), At);
		}
	}

	const auto* Source = Overlay.Get();
	const bool bOverlay = Source && Source->GetComponentSpaceTransforms().Num() == Pose.Num();
	if (bOverlay && TorsoWeight > 0.f)
	{
		// Upright: carry the complete upper body of the standing take on the moving hips.
		const auto& Take = Source->GetComponentSpaceTransforms();
		const FVector Shift = Pose[Waist].GetLocation() - Take[Waist].GetLocation();
		for (const int32 Index : Bones)
		{
			if (!IsBelow(Index, Waist)) continue;
			FTransform Goal = Take[Index];
			Goal.AddToTranslation(Shift);
			const FTransform Current = Pose[Index];
			Pose[Index].Blend(Current, Goal, TorsoWeight);
		}
	}
	if (bOverlay && HandsWeight > 0.f)
	{
		// Low or leaning: keep the torso and hold the weapon in front of these shoulders.
		const auto& Take = Source->GetComponentSpaceTransforms();
		const FVector Shift = .5 * (Pose[Shoulders[0]].GetLocation() + Pose[Shoulders[1]].GetLocation()
			- Take[Shoulders[0]].GetLocation() - Take[Shoulders[1]].GetLocation()) + FVector(0., 0., HandsRise);
		auto Mix = [&](int32 Index)
		{
			FTransform Goal = Take[Index];
			Goal.AddToTranslation(Shift);
			FTransform Result;
			Result.Blend(Pose[Index], Goal, HandsWeight);
			return Result;
		};
		const FTransform Held = Mix(Grip);
		for (int32 I = 0; I < 2; ++I)
		{
			TArray<TPair<int32, FTransform>, TInlineAllocator<32>> Fingers;
			for (const int32 Index : Bones)
			{
				if (Index != Grip && IsBelow(Index, Hands[I])) Fingers.Emplace(Index, Mix(Index));
			}
			const FVector Wrist = Mix(Hands[I]).GetLocation();
			Limb(Shoulders[I], Elbows[I], Hands[I], Wrist);
			const FVector Short = Pose[Hands[I]].GetLocation() - Wrist;
			for (auto& Finger : Fingers)
			{
				Finger.Value.AddToTranslation(Short);
				Pose[Finger.Key] = Finger.Value;
			}
		}
		Pose[Grip] = Held;
	}

	if (BodyKick > 0.f)
	{
		// The stock drives into the shoulder and the muzzle climbs a little.
		const FVector Pivot = .5 * (Pose[Shoulders[0]].GetLocation() + Pose[Shoulders[1]].GetLocation());
		const FQuat Climb = Turned(FRotator(1.9 * BodyKick, 0., 0.));
		const FVector Push = ToRig.RotateVector(FVector(-1.7 * BodyKick, 0., 0.));
		for (const int32 Clavicle : Clavicles) Move(Clavicle, Climb, Pivot, Push);
		Move(Neck, Turned(FRotator(1.1 * BodyKick, 0., 0.)), Pose[Neck].GetLocation(), .4 * Push);
	}
}

void UFieldView::Move(const FFieldGait& Gait)
{
	if (bViewArms || !IsValid(Driver)) return;
	State.Gait = Gait;
	if (State.bActive) return;
	State.bActive = true;
	State.Clip = NAME_None;
	const double Yaw = Driver->GetAttachParent()->GetComponentRotation().Yaw;
	State.Boots[0] = State.Boots[1] = Yaw;

	for (const FName Name : FieldStride::Clips())
	{
		if (Clips.Contains(Name)) continue;
		// Older content keeps the original set. LoadObject reports a missing asset as an error.
		const FString Asset = TEXT("AS_Field_") + Name.ToString();
		const FString Package = TEXT("/Game/ProMod/Animations/Field/") + Asset;
		if (!FPackageName::DoesPackageExist(Package)) continue;
		auto* Clip = LoadObject<UAnimSequence>(nullptr, *(Package + TEXT(".") + Asset));
		if (Clip && Clip->GetSkeleton() == Driver->GetSkeletalMeshAsset()->GetSkeleton() && Clip->GetPlayLength() > 0.f)
		{
			Clips.Add(Name, Clip);
		}
	}

	Take = NewObject<UFieldPoseDriver>(Driver->GetOwner(), NAME_None, RF_Transient);
	Take->ComponentTags.Add(TEXT("Take"));
	Take->SetupAttachment(Driver->GetAttachParent());
	Take->SetRelativeRotation(Alignment);
	Take->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Take->SetCollisionProfileName(TEXT("NoCollision"));
	Take->SetGenerateOverlapEvents(false);
	Take->SetCanEverAffectNavigation(false);
	Take->SetCastShadow(false);
	Take->SetVisibility(false);
	Take->SetSkeletalMesh(Driver->GetSkeletalMeshAsset());
	Take->RegisterComponent();
	Take->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	Driver->AddTickPrerequisiteComponent(Take);
}

void UFieldView::PlaceBody(float Dt, UAnimSequence* Hands, float HandsTime, bool bBusy, float Aim, float Kick)
{
	using EMode = FFieldGait::EMode;
	const FName Idle(TEXT("Idle"));
	const FFieldGait& Gait = State.Gait;
	const double Yaw = Driver->GetAttachParent()->GetComponentRotation().Yaw;
	const FVector Local = FRotator(0., Yaw, 0.).UnrotateVector(Gait.Velocity);
	FieldStride::FLoop Loop = FieldStride::Pick(Gait.Mode, Gait.bSprint, Local.X, Local.Y);
	const bool bMantle = Gait.Mode == EMode::Mantle;
	const bool bKneel = Gait.Mode == EMode::Kneel;
	const bool bUpright = Gait.Mode != EMode::Crouch && Gait.Mode != EMode::Prone && !bKneel;

	const double Left = Gait.Edge - Gait.Height;
	State.Across = bMantle && Left <= 0. ? State.Across + Gait.Velocity.Size2D() * Dt : 0.;
	State.LandTime = Gait.Mode == EMode::Air ? .3 : FMath::Max(0., State.LandTime - Dt);
	bool bLeanClip = false;
	FName Next = Loop.Clip;
	double Start = 0.;
	if (Gait.Mode == EMode::Climb) Next = TEXT("Climb");
	else if (bMantle) Next = Gait.bOver ? TEXT("Vault") : TEXT("Mantle");
	else if (bKneel) Next = TEXT("Kneel");
	else if (Gait.Mode == EMode::Air) Next = TEXT("Jump");
	else if (Next.IsNone())
	{
		if (Gait.Mode == EMode::Prone) Next = TEXT("Prone");
		else if (Gait.Mode == EMode::Crouch) Next = TEXT("Crouch");
		else if (Gait.Lean && !bBusy)
		{
			Next = Gait.Lean < 0 ? TEXT("LeanL") : TEXT("LeanR");
			bLeanClip = true;
		}
		else Next = State.LandTime > 0. ? FName(TEXT("Land")) : Idle;
	}
	if (!Clips.Contains(Next))
	{
		// Content without the new clips.
		Next = Gait.Mode == EMode::Prone ? TEXT("Prone") : Gait.Mode == EMode::Crouch || bKneel ? TEXT("Crouch") :
			Gait.Mode == EMode::Climb ? TEXT("Idle") : bMantle ? TEXT("Jump") : Gait.bSprint ? TEXT("Sprint") : TEXT("Walk");
		Loop.Turn = 0.;
	}

	auto IsLow = [](FName Clip) { return Clip.ToString().StartsWith(TEXT("Crouch")); };
	auto IsLying = [](FName Clip) { const FString Name = Clip.ToString(); return Name == TEXT("Prone") || Name.StartsWith(TEXT("Crawl")); };
	const FName Last = State.Clip;
	if (Next != Last)
	{
		const FName Kneel(TEXT("Kneel"));
		const bool bWasLow = IsLow(Last) || IsLying(Last) || Last == Kneel;
		// The stance clips begin upright. Skip that part when the body is already down.
		if (bWasLow && (Next == TEXT("Crouch") || Next == TEXT("Prone"))) Start = 10.;
		State.Clip = Next;
		State.Time = Start;
		if (Last.IsNone()) State.Fade = .105f;
		else if (Next == Kneel || Last == Kneel) State.Fade = .3f;
		else if (IsLying(Next) != IsLying(Last)) State.Fade = Next == TEXT("Prone") && !bWasLow ? .105f : .34f;
		else if (IsLow(Next) != IsLow(Last)) State.Fade = Next == TEXT("Crouch") ? .105f : .2f;
		else State.Fade = .13f;
	}
	auto* Clip = Clips[State.Clip].Get();
	const double Length = Clip->GetPlayLength();
	double Time;
	if (Gait.Mode == EMode::Climb && State.Clip != Idle) Time = FieldStride::ClimbPhase(Gait.Height) * Length;
	else if (bMantle && State.Clip != TEXT("Jump")) Time = FieldStride::MantlePhase(Left, State.Across, Gait.bOver) * Length;
	else if (Loop.Length > 0.)
	{
		// The boots cover the same ground as the capsule at any speed.
		State.Phase = FMath::Frac(State.Phase + Gait.Velocity.Size2D() * Dt / Loop.Length);
		Time = State.Phase * Length;
		if (State.Clip == TEXT("Crouch") || State.Clip == TEXT("Prone")) Time = Length;
	}
	else
	{
		State.Phase = 0.;
		State.Time += Dt;
		Time = State.Clip == Idle || State.Clip == TEXT("Kneel") ? FMath::Fmod(State.Time, Length) : FMath::Min(State.Time, Length);
	}

	const bool bMoving = Loop.Length > 0.;
	const bool bPlants = !bMoving && (Gait.Mode == EMode::Stand || Gait.Mode == EMode::Crouch);
	State.Plant(Yaw, Loop.Turn, bPlants, Dt);
	double Offsets[2];
	for (int32 I = 0; I < 2; ++I)
	{
		Offsets[I] = Gait.Mode == EMode::Prone || Gait.Mode == EMode::Climb || bMantle || bKneel
			? 0. : FRotator::NormalizeAxis(State.Boots[I] - Yaw);
	}
	Driver->SetBoots(Offsets, State.Lift);

	// On a ladder the weapon hangs on the back until it is used.
	State.Armed = Kick > 0.f ? .7f : FMath::Max(0.f, State.Armed - Dt);
	const bool bHold = !bMantle && !bKneel && (bBusy || (bUpright && Aim > 0.f && !bLeanClip) || (Gait.Mode == EMode::Climb && State.Armed > 0.f));
	State.Handling = FMath::FInterpConstantTo(State.Handling, bHold ? 1.f : 0.f, Dt, 1.f / .13f);
	const float Weight = FMath::SmoothStep(0.f, 1.f, State.Handling);
	Take->SetComponentTickEnabled(Weight > 0.f || bHold);
	if (Weight > 0.f || bHold) Take->Sample(Hands, HandsTime, Dt, FTransform::Identity);
	State.Torso = FMath::FInterpConstantTo(State.Torso, bUpright ? 1.f : 0.f, Dt, 1.f / .13f);
	Driver->SetOverlay(Take, Weight * State.Torso, Weight * (1.f - State.Torso), Gait.Mode == EMode::Prone ? 7.f : 0.f);
	// A free hand on a rung, an edge or the case does not follow the fore-end of the weapon.
	if (State.Clip == TEXT("Climb") || State.Clip == TEXT("Kneel") || (bMantle && State.Clip != TEXT("Jump"))) Driver->SetGripOffsets(GripBasis, FVector::ZeroVector, FVector::ZeroVector);

	const float Lean = Gait.Mode == EMode::Stand && !bLeanClip ? .8f * Gait.Lean : 0.f;
	State.Lean = FMath::FInterpConstantTo(State.Lean, Lean, Dt, 5.f);
	Driver->SetCarriage(State.Lean, FMath::Clamp(Kick, 0.f, 1.f), 0.f);
	Driver->Sample(Clip, Time, Dt, FTransform::Identity, State.Fade);
}

bool UFieldView::PlaceFall(float Dt, float Stagger, float Side, float Down)
{
	if (Down <= 0.f) return false;
	// Someone who falls during a knife attack lets go of it.
	Driver->SetStrike(FMath::Max(0.f, Driver->GetStrike() - Dt / .2f));
	const auto* Fall = Clips.Find(State.FallClip);
	if (!Fall) return false;
	const double Zero[2] = {};
	Driver->SetReaction(Stagger, Side, 0.f);
	Driver->SetBoots(Zero, Zero);
	Driver->SetOverlay(nullptr, 0.f, 0.f, 0.f);
	Driver->SetGripOffsets(GripBasis, FVector::ZeroVector, FVector::ZeroVector);
	Driver->SetCarriage(State.Lean, 0.f, Down);
	const float Length = (*Fall)->GetPlayLength();
	// A crouched body has less far to go.
	const float Skip = State.Gait.Mode == FFieldGait::EMode::Crouch || State.Gait.Mode == FFieldGait::EMode::Kneel ? .2f : 0.f;
	Driver->Sample(*Fall, FMath::Min(Length, Down + Skip * Length), Dt, FTransform::Identity, .16f);
	Weapon->SetTravel(FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector);
	return true;
}

void UFieldView::SetFall(FName Clip)
{
	State.FallClip = Clip;
}
