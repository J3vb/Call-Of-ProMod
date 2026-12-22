#include "Equipment/FieldView.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "CallOfProMod.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Equipment/FieldTuning.h"
#include "GameFramework/Pawn.h"
#include "ReferenceSkeleton.h"

namespace FieldPose
{
	const FName Grip(TEXT("weapon_r"));
	const FName Idle(TEXT("Idle"));
	const FName Equip(TEXT("Equip"));
	const FName Switch(TEXT("Switch"));
	const FName AimDownSights(TEXT("ADS"));
	const FName Crouch(TEXT("Crouch"));
	const FName Prone(TEXT("Prone"));
	const FName LeanLeft(TEXT("LeanL"));
	const FName LeanRight(TEXT("LeanR"));
	const FName ReloadAlder(TEXT("ReloadAlder"));
	const FName ReloadKestrel(TEXT("ReloadKestrel"));
	constexpr int32 Harrier = 2;
	constexpr int32 Shrike = 3;
	constexpr int32 Osprey = 4;
	constexpr int32 ScopedAlder = 5;

	float Pulse(float Phase, float Start, float Peak, float Release, float End)
	{
		return FMath::SmoothStep(Start, Peak, Phase) - FMath::SmoothStep(Release, End, Phase);
	}

	template<class T>
	T* Asset(const TCHAR* Folder, const FString& Name)
	{
		const FString Path = FString::Printf(TEXT("/Game/ProMod/%s/Field/%s.%s"), Folder, *Name, *Name);
		T* Found = LoadObject<T>(nullptr, *Path);
		if (!Found) UE_LOG(LogCallOfProMod, Error, TEXT("Field view: missing asset %s"), *Path);
		return Found;
	}

	// A loaded asset that does not fit the operator rig fails just as visibly as a missing one.
	bool Mismatch(const UObject* Found, const TCHAR* Reason)
	{
		if (Found) UE_LOG(LogCallOfProMod, Error, TEXT("Field view: %s %s"), *Found->GetPathName(), Reason);
		return false;
	}

	void PreparePart(UPrimitiveComponent* Part, bool bView, bool bPlayer)
	{
		Part->SetCollisionProfileName(TEXT("NoCollision"));
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetReceivesDecals(false);
		Part->SetOnlyOwnerSee(bView);
		Part->SetOwnerNoSee(!bView && bPlayer);
		if (bView)
		{
			Part->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			Part->SetVisibleInRayTracing(false);
			Part->SetCastShadow(false);
		}
		else if (bPlayer)
		{
			Part->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::WorldSpaceRepresentation);
			Part->SetCastHiddenShadow(true);
		}
	}

	void Prepare(USkeletalMeshComponent* Part, USkeletalMesh* Mesh, bool bView, bool bPlayer)
	{
		PreparePart(Part, bView, bPlayer);
		Part->SetSkeletalMesh(Mesh);
		if (bView) Part->SetForcedLOD(1); // One-based. Keep the highest detail at the camera.
		Part->RegisterComponent();
	}

	// FP clips in motion.py include body travel relative to a standing eye. Remove that
	// travel before blending. The camera already follows the actual collision-limited lean.
	FTransform ViewAdjustment(FName Clip, float Phase, const FQuat& Alignment)
	{
		const double Weight = FMath::SmoothStep(0.0, 1.0, double(Phase));
		const FQuat ToRig = Alignment.Inverse();
		if (Clip == Crouch || Clip == Prone)
		{
			return FTransform(ToRig.RotateVector(FVector(0,0,(Clip == Crouch ? 60. : 113.) * Weight)));
		}
		if (Clip == ReloadAlder)
		{
			// At the camera's 0.6 first-person scale the rear of the stock crosses
			// the near plane. Keep it outside the right edge during the bolt stroke.
			const float Lift = FMath::SmoothStep(0.f, .22f, Phase) - FMath::SmoothStep(.73f, 1.f, Phase);
			return FTransform(ToRig.RotateVector(FVector(0, 3.0 * Lift, 0)));
		}
		if (Clip == LeanLeft || Clip == LeanRight)
		{
			const double Side = Clip == LeanLeft ? Weight : -Weight;
			const FVector Pivot = ToRig.RotateVector(FVector(40,11,148));
			const FVector Offset = ToRig.RotateVector(FVector(0,-32. * Side,0));
			// Blender's Y reflection reverses X rotations. Undo the imported roll
			// around the pitched barrel, leaving the camera's roll intact.
			const FVector Barrel = ToRig.RotateVector(FRotator(-2.5, 0, 0).Vector());
			const FQuat Roll(Barrel, FMath::DegreesToRadians(-7. * Side));
			return FTransform(Roll, Pivot - Roll.RotateVector(Pivot + Offset));
		}
		return FTransform::Identity;
	}
}

void UFieldWeaponDriver::SetTravel(const FVector& Bolt, const FVector& Magazine, const FVector& Pump)
{
	BoltTravel = Bolt;
	MagazineTravel = Magazine;
	PumpTravel = Pump;
}

void UFieldWeaponDriver::FinalizeBoneTransform()
{
	// All moving parts are direct children of the fixed root. Each evaluation starts
	// from the bind pose. Leave the two imported animation tracks entirely untouched.
	if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() &&
		(!BoltTravel.IsZero() || !MagazineTravel.IsZero() || !PumpTravel.IsZero()))
	{
		auto& Pose = GetEditableComponentSpaceTransforms();
		auto Slide = [&](FName Bone, const FVector& Travel)
		{
			if (Travel.IsZero()) return;
			const int32 Index = GetBoneIndex(Bone);
			if (Pose.IsValidIndex(Index)) Pose[Index].AddToTranslation(Travel);
		};
		Slide(TEXT("bolt"), BoltTravel);
		Slide(TEXT("magazine"), MagazineTravel);
		Slide(TEXT("pump"), PumpTravel);
	}
	Super::FinalizeBoneTransform();
}

void UFieldPoseDriver::SetGripOffsets(const FQuat& Basis, const FVector& Grip, const FVector& Support)
{
	GripBasis = Basis;
	GripOffset = Grip;
	SupportOffset = Support;
}

void UFieldPoseDriver::FitArms()
{
	// Retain the authored palm orientations and finger curls. Solve each elbow from
	// the animated segment lengths, with the original bend plane as the pole.
	auto& Pose = GetEditableComponentSpaceTransforms();
	const auto& Rig = GetSkeletalMeshAsset()->GetRefSkeleton();
	const int32 Grip = Rig.FindBoneIndex(FieldPose::Grip);
	if (!Pose.IsValidIndex(Grip)) return;
	const FQuat Barrel = Pose[Grip].GetRotation() * GripBasis;
	const FVector Shift = Barrel.RotateVector(GripOffset);
	Pose[Grip].AddToTranslation(Shift);
	for (const bool bLeft : {true, false})
	{
		const FVector Travel = bLeft ? Shift + Barrel.RotateVector(SupportOffset) : Shift;
		if (Travel.IsNearlyZero()) continue;
		const int32 Arm = Rig.FindBoneIndex(bLeft ? TEXT("upperarm_l") : TEXT("upperarm_r"));
		const int32 Elbow = Rig.FindBoneIndex(bLeft ? TEXT("lowerarm_l") : TEXT("lowerarm_r"));
		const int32 Hand = Rig.FindBoneIndex(bLeft ? TEXT("hand_l") : TEXT("hand_r"));
		if (!Pose.IsValidIndex(Arm) || !Pose.IsValidIndex(Elbow) || !Pose.IsValidIndex(Hand)) continue;
		const FVector Base = Pose[Arm].GetLocation();
		const FVector Upper = Pose[Elbow].GetLocation() - Base;
		const FVector Fore = Pose[Hand].GetLocation() - Pose[Elbow].GetLocation();
		const FVector Target = Upper + Fore + Travel;
		const FVector Axis = Target.GetSafeNormal();
		const FVector Pole = FVector::VectorPlaneProject(Upper, Axis).GetSafeNormal();
		const double A = Upper.Length(), B = Fore.Length();
		if (Pole.IsZero() || Axis.IsZero() || FMath::Min(A, B) < 1.) continue;
		const double Reach = FMath::Clamp(Target.Length(), FMath::Abs(A - B) + .01, A + B - .01);
		const double Along = (A*A - B*B + Reach*Reach) / (2.*Reach);
		const FVector Bend = Along * Axis + FMath::Sqrt(FMath::Max(0., A*A - Along*Along)) * Pole;
		Pose[Arm].SetRotation(FQuat::FindBetweenVectors(Upper, Bend) * Pose[Arm].GetRotation());
		Pose[Elbow].SetLocation(Base + Bend);
		Pose[Elbow].SetRotation(FQuat::FindBetweenVectors(Fore, Axis*Reach - Bend) * Pose[Elbow].GetRotation());
		const FVector Wrist = Base + Axis*Reach - Pose[Hand].GetLocation();
		for (const int32 Index : FillComponentSpaceTransformsRequiredBones)
		{
			// The prop is attached to weapon_r, itself a child of the right wrist.
			if (Index != Grip && (Index == Hand || Rig.BoneIsChildOf(Index, Hand))) Pose[Index].AddToTranslation(Wrist);
		}
	}
}

void UFieldPoseDriver::Sample(UAnimSequence* Sequence, float Time, float DeltaSeconds, const FTransform& Adjustment)
{
	auto* Instance = GetSingleNodeInstance();
	if (!Instance) return;
	if (Instance->GetCurrentAsset() != Sequence)
	{
		if (Instance->GetCurrentAsset())
		{
			PreviousPose = LevelPose.IsEmpty() ? GetComponentSpaceTransforms() : LevelPose;
			Blend = 0.f;
		}
		SetAnimation(Sequence);
	}
	// The presentation clock owns time, including stopped endpoints and reversible ADS.
	SetPosition(Time, false);
	Blend = FMath::Min(1.f, Blend + DeltaSeconds / .105f);
	Compensation = Adjustment;
}

void UFieldPoseDriver::FinalizeBoneTransform()
{
	// Blend the complete grip chain before Unreal publishes the pose to its followers
	// and to the attached weapon. No additional evaluation or mesh copies are needed.
	if (bNeedToFlipSpaceBaseBuffers && IsInGameThread())
	{
		auto& Pose = GetEditableComponentSpaceTransforms();
		if (!GripOffset.IsZero() || !SupportOffset.IsZero()) FitArms();
		const bool bAdjust = !Compensation.Equals(FTransform::Identity);
		const bool bBlend = Blend < 1.f && PreviousPose.Num() == Pose.Num();
		if (bAdjust || bBlend)
		{
			const float Alpha = FMath::SmoothStep(0.f, 1.f, Blend);
			for (const int32 Index : FillComponentSpaceTransformsRequiredBones)
			{
				FTransform& Transform = Pose[Index];
				if (bAdjust) Transform *= Compensation;
				if (bBlend)
				{
					const FTransform Current = Transform;
					Transform.Blend(PreviousPose[Index], Current, Alpha);
				}
			}
		}
		LevelPose.Reset();
		// A falling body lets go of its aim.
		const double Weight = 1. - FMath::SmoothStep(0.f, .2f, FallTime);
		if (Weight > 0. && (AimPitch != 0. || CrouchLean != 0.f || ProneLean != 0.f))
		{
			LevelPose.Append(Pose);
			ApplyAim(Weight);
		}
		if (HitWeight > 0.f || FallTime > 0.f) ApplyReaction();
	}
	Super::FinalizeBoneTransform();
}

const TCHAR* UFieldView::Headgear(bool bHeritage, int32 Class)
{
	// Assault, Spec Ops, Demolitions, Sniper.
	constexpr const TCHAR* Modern[] = { TEXT("Helmet"), TEXT("HelmetSpecOps"), TEXT("HelmetDemolitions"), TEXT("HelmetSniper") };
	constexpr const TCHAR* Heritage[] = { TEXT("HelmetAssault"), TEXT("Helmet"), TEXT("HelmetBeret"), TEXT("HelmetBeret") };
	static_assert(UE_ARRAY_COUNT(Modern) == UE_ARRAY_COUNT(Heritage));
	if (Class < 0 || Class >= int32(UE_ARRAY_COUNT(Modern))) return TEXT("Helmet");
	return bHeritage ? Heritage[Class] : Modern[Class];
}

bool UFieldView::Setup(AActor* Owner, USceneComponent* Parent, bool bFirstPerson, bool bHeritage, int32 Slot, int32 Class)
{
	using namespace FieldPose;
	Clear();
	if (!IsValid(Owner) || !IsValid(Parent) || !FieldTuning::IsWeapon(Slot)) return false;

	bViewArms = bFirstPerson;
	const auto* Pawn = Cast<APawn>(Owner);
	bPlayerOwner = Pawn && Pawn->IsPlayerControlled();
	const FString Outfit = bHeritage ? TEXT("SKM_FieldHeritage_") : TEXT("SKM_FieldModern_");
	auto* Mesh = Asset<USkeletalMesh>(TEXT("Characters"), Outfit + (bViewArms ? TEXT("Arms") : TEXT("Body")));
	if (!Mesh || Mesh->GetRefSkeleton().FindBoneIndex(Grip) == INDEX_NONE)
	{
		return Mismatch(Mesh, TEXT("has no weapon grip bone"));
	}

	constexpr const TCHAR* Models[] = {
		TEXT("Kestrel"), TEXT("Alder"), TEXT("Harrier"), TEXT("Shrike"), TEXT("Osprey"), TEXT("Alder")
	};
	static_assert(UE_ARRAY_COUNT(Models) == FieldTuning::WeaponCount);
	for (int32 Index = 0; Index < FieldTuning::WeaponCount; ++Index)
	{
		const TCHAR* Name = Models[Index];
		auto* Model = Asset<USkeletalMesh>(TEXT("Weapons"), FString(TEXT("SKM_")) + Name);
		if (!Model || Model->GetRefSkeleton().FindBoneIndex(TEXT("muzzle")) == INDEX_NONE ||
			Model->GetRefSkeleton().FindBoneIndex(TEXT("sight")) == INDEX_NONE)
		{
			return Mismatch(Model, TEXT("has no muzzle or sight bone"));
		}
		UAnimSequence* Action = nullptr;
		if (Index < Harrier || Index == ScopedAlder)
		{
			Action = Asset<UAnimSequence>(TEXT("Animations"), FString::Printf(TEXT("AS_%s_Reload%s"), Name, Name));
			if (!Action || Model->GetSkeleton() != Action->GetSkeleton())
			{
				return Mismatch(Action, TEXT("does not match the weapon skeleton"));
			}
		}
		Weapons.Add(Model);
		Mechanics.Add(Action);
	}
	ScopeMesh = Asset<UStaticMesh>(TEXT("Weapons"), TEXT("SM_AlderScope"));
	if (!ScopeMesh) return false;
	const FString Prefix = bViewArms ? TEXT("AS_FieldFP_") : TEXT("AS_Field_");
	for (const FName Name : {Idle, FName("Walk"), FName("Sprint"), FName("Jump"), FName("Land"),
		 Crouch, Prone, LeanLeft, LeanRight, Equip, Switch, ReloadAlder, ReloadKestrel, AimDownSights})
	{
		auto* Clip = Asset<UAnimSequence>(TEXT("Animations"), Prefix + Name.ToString());
		if (!Clip || Clip->GetSkeleton() != Mesh->GetSkeleton() || Clip->GetPlayLength() <= 0.f)
		{
			return Mismatch(Clip, TEXT("is empty or does not match the operator skeleton"));
		}
		Clips.Add(Name, Clip);
	}

	// Derive the facing and attachment basis from the imported rest frame. The FBX
	// reader can rotate all assets around Z. The Field reference grip is in centimetres.
	const FTransform Bind(Mesh->GetComposedRefPoseMatrix(Grip));
	Alignment = FQuat::FindBetweenNormals(Bind.GetLocation().GetSafeNormal2D(), FVector(33,12,0).GetSafeNormal());
	GripBasis = Bind.GetRotation().Inverse() * Alignment.Inverse();
	Driver = NewObject<UFieldPoseDriver>(Owner, NAME_None, RF_Transient);
	Driver->SetupAttachment(Parent);
	Driver->SetRelativeRotation(Alignment);
	Driver->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Prepare(Driver, Mesh, bViewArms, bPlayerOwner);
	Driver->SetAnimationMode(EAnimationMode::AnimationSingleNode);

	if (!bViewArms)
	{
		for (const TCHAR* Module : {TEXT("Arms"), Headgear(bHeritage, Class), TEXT("Vest"), TEXT("Gear")})
		{
			auto* Skin = Asset<USkeletalMesh>(TEXT("Characters"), Outfit + Module);
			if (!Skin || Skin->GetSkeleton() != Mesh->GetSkeleton())
			{
				Clear();
				return Mismatch(Skin, TEXT("does not match the operator skeleton"));
			}
			auto* Part = NewObject<USkeletalMeshComponent>(Owner, NAME_None, RF_Transient);
			Part->SetupAttachment(Driver);
			Prepare(Part, Skin, false, bPlayerOwner);
			Part->SetLeaderPoseComponent(Driver);
			Followers.Add(Part);
		}
	}

	Weapon = NewObject<UFieldWeaponDriver>(Owner, NAME_None, RF_Transient);
	Weapon->SetupAttachment(Driver, Grip);
	Weapon->SetRelativeRotation(Bind.GetRotation().Inverse());
	Prepare(Weapon, Weapons[Slot], bViewArms, bPlayerOwner);
	Mount(Slot);
	Requested = Slot;
	ActiveClip = Equip;
	Update(0.f, Slot, 0.f, 0.f, 0.f, Idle);
	return true;
}

void UFieldView::Mount(int32 Slot)
{
	Mounted = Slot;
	Weapon->SetTravel(FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector);
	if (Weapon->GetSingleNodeInstance()) Weapon->SetAnimation(nullptr);
	Weapon->SetSkeletalMesh(Weapons[Slot]);
	Weapon->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	Weapon->SetAnimation(Mechanics[Slot]);
	if (IsValid(Scope)) Scope->DestroyComponent();
	Scope = nullptr;
	if (Slot == FieldPose::ScopedAlder)
	{
		// The separate scope is authored in the same grip space as the Alder.
		Scope = NewObject<UStaticMeshComponent>(Weapon->GetOwner(), NAME_None, RF_Transient);
		Scope->SetMobility(EComponentMobility::Movable);
		Scope->SetupAttachment(Weapon);
		Scope->SetStaticMesh(ScopeMesh);
		FieldPose::PreparePart(Scope, bViewArms, bPlayerOwner);
		Scope->SetVisibility(Weapon->GetVisibleFlag());
		Scope->SetHiddenInGame(bThroughScope);
		Scope->RegisterComponent();
	}
}

void UFieldView::UpdateHandling(float Aim, float Phase, float Kick, bool bCycling)
{
	using namespace FieldPose;
	// Part displacements in centimetres along the artist's barrel, right and up axes.
	FVector GripDelta = FVector::ZeroVector;
	FVector SupportDelta = FVector::ZeroVector;
	FVector Bolt = FVector::ZeroVector;
	FVector Magazine = FVector::ZeroVector;
	FVector Pump = FVector::ZeroVector;
	const float Recoil = FMath::Clamp(Kick, 0.f, 1.f);
	if (Mounted == Harrier)
	{
		// Seat the support palm against the heel rather than the rifle fore-end.
		// Move the entire pistol into the reload pose, keeping the wrist and slide separate.
		const float Present = Pulse(Phase, 0.f, .2f, .75f, 1.f);
		const float Drop = Pulse(Phase, .24f, .43f, .54f, .72f);
		Bolt.X = -3.1 * Recoil;
		Magazine = FVector(-2., 0., -13.) * Drop;
		SupportDelta = FVector(-21., -1., -8.) + Magazine + FVector(0., -3., -2.) * Present;
		GripDelta = FVector(-3., 1., 5.) * Present;
		if (!bViewArms) GripDelta += FVector(6., 0., 3. * Aim);
	}
	else if (Mounted == Shrike)
	{
		// Match the existing Kestrel hand keys without assigning its skeleton to Shrike.
		const float Drop = Pulse(Phase, .25f, .44f, .52f, .72f);
		const float Drift = Pulse(Phase, .35f, .48f, .51f, .63f);
		Magazine = FVector(3. * Drop, -2. * Drift, -16. * Drop);
		// Follow the curved Shrike base plate. The Kestrel palm keys roll outward
		// during extraction while this magazine translates straight out.
		const float Grasp = Pulse(Phase, .06f, .24f, .73f, .95f);
		SupportDelta = FMath::Lerp(FVector(2.4, 0., -.3), FVector(0., 1.5, -.6), Drift) * Grasp;
		Bolt.X = -2. * Recoil;
	}
	else if (Mounted == Osprey)
	{
		if (bCycling)
		{
			Pump.X = -7. * Pulse(Phase, .13f, .41f, .50f, .84f);
			SupportDelta = Pump;
			Bolt = Pump;
		}
		else if (Phase > 0.f)
		{
			const float Present = Pulse(Phase, 0.f, .2f, .83f, 1.f);
			const float Feed = Pulse(FMath::Frac(Phase * 5.f), .05f, .55f, .62f, 1.f);
			GripDelta = FVector(1., 3., 3.) * Present;
			SupportDelta = FVector(-12., -3., -10. + 6. * Feed) * Present;
		}
	}
	else if (Mounted == ScopedAlder && !bViewArms)
	{
		GripDelta.Z = -3.2 * Aim;
	}
	Driver->SetGripOffsets(GripBasis, GripDelta, SupportDelta);
	const FQuat ToRig = Alignment.Inverse();
	Weapon->SetTravel(ToRig.RotateVector(Bolt), ToRig.RotateVector(Magazine), ToRig.RotateVector(Pump));
}

void UFieldView::Update(float DeltaSeconds, int32 Slot, float Aim, float Reload, float Kick, FName Motion, bool bCycling)
{
	using namespace FieldPose;
	if (!IsValid(Driver) || !IsValid(Weapon) || !Weapons.IsValidIndex(Slot)) return;
	const float Dt = FMath::Max(0.f, DeltaSeconds);
	// Field's handling sequences are standing full-body takes. Never stand the
	// owner's shadow up through cover to play one. The FP hands still perform it.
	const bool bKeepStance = !bViewArms && (Motion == Crouch || Motion == Prone);
	if (Requested != Slot)
	{
		Requested = Slot;
		if (!bKeepStance)
		{
			ActiveClip = Switch;
			ClipTime = 0.f;
		}
	}

	ClipTime += Dt;
	const bool bSwitch = ActiveClip == Switch;
	const float Duration = Clips[ActiveClip]->GetPlayLength();
	if (Requested != Mounted && (bKeepStance || (bSwitch && ClipTime >= Duration * .5f))) Mount(Requested);
	const bool bHandling = !bKeepStance && (bSwitch || ActiveClip == Equip) && ClipTime < Duration;
	const bool bReload = !bKeepStance && !bHandling && Reload > 0.f;
	const bool bAiming = !bKeepStance && !bHandling && !bReload && Aim > 0.f &&
		(bViewArms || (Motion != LeanLeft && Motion != LeanRight));
	FName Next = Clips.Contains(Motion) ? Motion : Idle;
	if (bHandling) Next = ActiveClip;
	else if (bReload)
	{
		// The sidearm and pump have their own handling, independent of the two rifle clips.
		if (Mounted == Harrier || Mounted == Osprey) Next = Idle;
		else Next = Mounted == 0 || Mounted == Shrike ? ReloadKestrel : ReloadAlder;
	}
	else if (bAiming) Next = AimDownSights;
	if (Next != ActiveClip)
	{
		ActiveClip = Next;
		ClipTime = 0.f;
	}
	auto* Clip = Clips[ActiveClip].Get();
	const float Length = Clip->GetPlayLength();
	const bool bLoop = ActiveClip == Idle || ActiveClip == TEXT("Walk") || ActiveClip == TEXT("Sprint");
	if (bLoop) ClipTime = FMath::Fmod(ClipTime, Length);
	if (bAiming || (bReload && Next != Idle)) ClipTime = Length * FMath::Clamp(bAiming ? Aim : Reload, 0.f, 1.f);
	const float Time = FMath::Min(ClipTime, Length);
	const float AimWeight = bAiming ? FMath::SmoothStep(0.f, 1.f, Aim) : 0.f;
	const float ActionPhase = !bHandling && (bReload || Mounted == Osprey || Mounted == Harrier)
		? FMath::Clamp(Reload, 0.f, 1.f) : 0.f;
	UpdateHandling(AimWeight, ActionPhase, Kick, bCycling);
	FTransform Adjustment = FTransform::Identity;
	if (bViewArms)
	{
		Adjustment = ViewAdjustment(ActiveClip, Time / Length, Alignment);
		// Authored sight heights are 9, 12 and 15.2 cm. Move the arms and weapon together.
		if (Mounted == Harrier)
		{
			Adjustment.AddToTranslation(Alignment.UnrotateVector(FVector(7. - 9. * AimWeight, 0., 3.)));
		}
		else if (Mounted == ScopedAlder)
		{
			Adjustment.AddToTranslation(Alignment.UnrotateVector(FVector(0., 0., -3.2)));
		}
		// Only the owner sees through the optic. Leave world shadows and the external
		// visibility flag (objective interactions) independent of the HUD's scope mask.
		const bool bMask = Slot == ScopedAlder && Aim >= .95f;
		if (bThroughScope != bMask)
		{
			bThroughScope = bMask;
			Driver->SetHiddenInGame(bMask, true);
		}
		// Rotate both arms and stock about the authored eye. World camera recoil is independent.
		const FQuat Lift = FRotator(2.1f * Kick, 0, -.45f * Kick).Quaternion();
		const FVector Eye(9,0,164);
		Driver->SetRelativeLocationAndRotation(Lift.RotateVector(-Eye) - FVector(2.7 * Kick,0,0), Lift * Alignment);
	}
	Driver->Sample(Clip, Time, Dt, Adjustment);
	if (const auto* Action = Mechanics[Mounted].Get())
	{
		Weapon->SetPosition(bReload ? Time / Length * Action->GetPlayLength() : 0.f, false);
	}
}

void UFieldView::UpdateTarget(float DeltaSeconds, int32 Slot, float Stagger, float Side, float Down)
{
	Driver->SetReaction(Stagger, Side, Down);
	// Stop the breathing clock on death. The fall has its own timeline.
	Update(Down > 0.f ? 0.f : DeltaSeconds, Slot, 0.f, 0.f, 0.f, FieldPose::Idle);
}

void UFieldView::Clear()
{
	if (IsValid(Scope)) Scope->DestroyComponent();
	Scope = nullptr;
	ScopeMesh = nullptr;
	bThroughScope = false;
	if (IsValid(Weapon)) Weapon->DestroyComponent();
	Weapon = nullptr;
	for (USkeletalMeshComponent* Part : Followers)
	{
		if (IsValid(Part)) Part->DestroyComponent();
	}
	Followers.Reset();
	if (IsValid(Driver)) Driver->DestroyComponent();
	Driver = nullptr;
	Weapons.Reset();
	Mechanics.Reset();
	Clips.Reset();
	ClipTime = 0.f;
	ActiveClip = NAME_None;
	Requested = Mounted = INDEX_NONE;
}
