#include "Equipment/FieldView.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Engine/SkeletalMesh.h"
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

	template<class T>
	T* Asset(const TCHAR* Folder, const FString& Name)
	{
		const FString Path = FString::Printf(TEXT("/Game/ProMod/%s/Field/%s.%s"), Folder, *Name, *Name);
		return LoadObject<T>(nullptr, *Path);
	}

	void Prepare(USkeletalMeshComponent* Part, USkeletalMesh* Mesh, bool bView, bool bPlayer)
	{
		Part->SetCollisionProfileName(TEXT("NoCollision"));
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetReceivesDecals(false);
		Part->SetSkeletalMesh(Mesh);
		Part->SetOnlyOwnerSee(bView);
		Part->SetOwnerNoSee(!bView && bPlayer);
		if (bView)
		{
			Part->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			Part->SetVisibleInRayTracing(false);
			Part->SetCastShadow(false);
			Part->SetForcedLOD(1); // The API is one-based. Keep the highest detail at the camera.
		}
		else if (bPlayer)
		{
			Part->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::WorldSpaceRepresentation);
			Part->SetCastHiddenShadow(true);
		}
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

void UFieldPoseDriver::Sample(UAnimSequence* Sequence, float Time, float DeltaSeconds, const FTransform& Adjustment)
{
	auto* Instance = GetSingleNodeInstance();
	if (!Instance) return;
	if (Instance->GetCurrentAsset() != Sequence)
	{
		if (Instance->GetCurrentAsset())
		{
			PreviousPose = GetComponentSpaceTransforms();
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
		if (HitWeight > 0.f || FallTime > 0.f) ApplyReaction();
	}
	Super::FinalizeBoneTransform();
}

bool UFieldView::Setup(AActor* Owner, USceneComponent* Parent, bool bFirstPerson, bool bHeritage, int32 Slot)
{
	using namespace FieldPose;
	Clear();
	if (!IsValid(Owner) || !IsValid(Parent) || Slot < 0 || Slot > 1) return false;

	bViewArms = bFirstPerson;
	const auto* Pawn = Cast<APawn>(Owner);
	const bool bPlayer = Pawn && Pawn->IsPlayerControlled();
	const FString Outfit = bHeritage ? TEXT("SKM_FieldHeritage_") : TEXT("SKM_FieldModern_");
	auto* Mesh = Asset<USkeletalMesh>(TEXT("Characters"), Outfit + (bViewArms ? TEXT("Arms") : TEXT("Body")));
	if (!Mesh || Mesh->GetRefSkeleton().FindBoneIndex(Grip) == INDEX_NONE) return false;

	for (const TCHAR* Name : {TEXT("Kestrel"), TEXT("Alder")})
	{
		auto* Model = Asset<USkeletalMesh>(TEXT("Weapons"), FString(TEXT("SKM_")) + Name);
		auto* Action = Asset<UAnimSequence>(TEXT("Animations"), FString::Printf(TEXT("AS_%s_Reload%s"), Name, Name));
		if (!Model || !Action || Model->GetSkeleton() != Action->GetSkeleton()) return false;
		Weapons.Add(Model);
		Mechanics.Add(Action);
	}
	const FString Prefix = bViewArms ? TEXT("AS_FieldFP_") : TEXT("AS_Field_");
	for (const FName Name : {Idle, FName("Walk"), FName("Sprint"), FName("Jump"), FName("Land"),
		 Crouch, Prone, LeanLeft, LeanRight, Equip, Switch, ReloadAlder, ReloadKestrel, AimDownSights})
	{
		auto* Clip = Asset<UAnimSequence>(TEXT("Animations"), Prefix + Name.ToString());
		if (!Clip || Clip->GetSkeleton() != Mesh->GetSkeleton() || Clip->GetPlayLength() <= 0.f) return false;
		Clips.Add(Name, Clip);
	}

	// Derive the facing and attachment basis from the imported rest frame. The FBX
	// reader can rotate all assets around Z. The Field reference grip is in centimetres.
	const FTransform Bind(Mesh->GetComposedRefPoseMatrix(Grip));
	Alignment = FQuat::FindBetweenNormals(Bind.GetLocation().GetSafeNormal2D(), FVector(33,12,0).GetSafeNormal());
	Driver = NewObject<UFieldPoseDriver>(Owner, NAME_None, RF_Transient);
	Driver->SetupAttachment(Parent);
	Driver->SetRelativeRotation(Alignment);
	Driver->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Prepare(Driver, Mesh, bViewArms, bPlayer);
	Driver->SetAnimationMode(EAnimationMode::AnimationSingleNode);

	if (!bViewArms)
	{
		for (const TCHAR* Module : {TEXT("Arms"), TEXT("Helmet"), TEXT("Vest"), TEXT("Gear")})
		{
			auto* Skin = Asset<USkeletalMesh>(TEXT("Characters"), Outfit + Module);
			if (!Skin || Skin->GetSkeleton() != Mesh->GetSkeleton())
			{
				Clear();
				return false;
			}
			auto* Part = NewObject<USkeletalMeshComponent>(Owner, NAME_None, RF_Transient);
			Part->SetupAttachment(Driver);
			Prepare(Part, Skin, false, bPlayer);
			Part->SetLeaderPoseComponent(Driver);
			Followers.Add(Part);
		}
	}

	Weapon = NewObject<USkeletalMeshComponent>(Owner, NAME_None, RF_Transient);
	Weapon->SetupAttachment(Driver, Grip);
	Weapon->SetRelativeRotation(Bind.GetRotation().Inverse());
	Prepare(Weapon, Weapons[Slot], bViewArms, bPlayer);
	Mount(Slot);
	Requested = Slot;
	ActiveClip = Equip;
	Update(0.f, Slot, 0.f, 0.f, 0.f, Idle);
	return true;
}

void UFieldView::Mount(int32 Slot)
{
	Mounted = Slot;
	Weapon->SetSkeletalMesh(Weapons[Slot]);
	Weapon->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	Weapon->SetAnimation(Mechanics[Slot]);
	Weapon->SetPosition(0.f, false);
}

void UFieldView::Update(float DeltaSeconds, int32 Slot, float Aim, float Reload, float Kick, FName Motion)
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
	else if (bReload) Next = Mounted == 0 ? ReloadKestrel : ReloadAlder;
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
	if (bAiming || bReload) ClipTime = Length * FMath::Clamp(bAiming ? Aim : Reload, 0.f, 1.f);
	const float Time = FMath::Min(ClipTime, Length);
	FTransform Adjustment = FTransform::Identity;
	if (bViewArms)
	{
		Adjustment = ViewAdjustment(ActiveClip, Time / Length, Alignment);
		// Rotate both arms and stock about the authored eye. World camera recoil is independent.
		const FQuat Lift = FRotator(2.1f * Kick, 0, -.45f * Kick).Quaternion();
		const FVector Eye(9,0,164);
		Driver->SetRelativeLocationAndRotation(Lift.RotateVector(-Eye) - FVector(2.7 * Kick,0,0), Lift * Alignment);
	}
	Driver->Sample(Clip, Time, Dt, Adjustment);
	Weapon->SetPosition(bReload ? Time / Length * Mechanics[Mounted]->GetPlayLength() : 0.f, false);
}

void UFieldView::UpdateTarget(float DeltaSeconds, int32 Slot, float Stagger, float Side, float Down)
{
	Driver->SetReaction(Stagger, Side, Down);
	// Stop the breathing clock on death. The fall has its own timeline.
	Update(Down > 0.f ? 0.f : DeltaSeconds, Slot, 0.f, 0.f, 0.f, FieldPose::Idle);
}

void UFieldView::Clear()
{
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
