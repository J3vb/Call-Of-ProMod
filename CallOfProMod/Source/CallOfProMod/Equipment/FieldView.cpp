#include "Equipment/FieldView.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Camera/CameraComponent.h"
#include "CallOfProMod.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Equipment/FieldArsenal.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/FieldWeapons.h"
#include "GameFramework/Pawn.h"
#include "HAL/PlatformTime.h"
#include "Misc/PackageName.h"
#include "ReferenceSkeleton.h"
#include "UI/PictureOptions.h"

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
	const FName Mantle(TEXT("Mantle"));
	const FName ReloadAlder(TEXT("ReloadAlder"));
	const FName ReloadKestrel(TEXT("ReloadKestrel"));
	// All clips hold a weapon with its sight line and its fore-end where the Kestrel has them.
	constexpr double ClipSight = 12.;
	const FVector ClipSupport(21, 0, 3);
	const FVector ClipMagazine(10.6, 0, -15.7);
	const FVector PistolSupport(2, 0, -1);

	// The knife while the left hand is at rest, forward, right and up from the feet. build_body.py prints these numbers.
	const FTransform KnifePlace(FQuat(.85055, -.06141, -.10197, .51224).GetNormalized(), FVector(51.147, 10.341, 136.879));

	bool HasOwnClip(int32 Slot)
	{
		return Slot == FieldWeapon::Kestrel || Slot == FieldWeapon::Alder || Slot == FieldWeapon::AlderScoped;
	}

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

	/** Loading happens in the frame that needs it. This names a slow one, so that a hitch in a match can be found. */
	struct FLoadTimer
	{
		const TCHAR* What;
		int32 Slot;
		double Start = FPlatformTime::Seconds();

		~FLoadTimer()
		{
			const double Spent = 1000. * (FPlatformTime::Seconds() - Start);
			if (Spent > 10.) UE_LOG(LogCallOfProMod, Log, TEXT("Field view: %s %s took %.0f ms"), What, FieldTuning::Weapon(Slot).Model, Spent);
		}
	};

	void PreparePart(UPrimitiveComponent* Part, bool bView, bool bPlayer, bool bSpectated)
	{
		Part->SetCollisionProfileName(TEXT("NoCollision"));
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetReceivesDecals(false);
		Part->SetOnlyOwnerSee(bView && !bSpectated);
		Part->SetOwnerNoSee(!bView && bPlayer);
		if (bView)
		{
			Part->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			Part->SetVisibleInRayTracing(false);
			Part->SetCastShadow(false);
			// The test against the view knows nothing of the wider lens of the first person. Keep a margin.
			Part->SetBoundsScale(4.f);
		}
		else if (bPlayer)
		{
			Part->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::WorldSpaceRepresentation);
			Part->SetCastHiddenShadow(true);
		}
	}

	void Prepare(USkeletalMeshComponent* Part, USkeletalMesh* Mesh, bool bView, bool bPlayer, bool bSpectated)
	{
		PreparePart(Part, bView, bPlayer, bSpectated);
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
		if (Clip == TEXT("Walk")) return FTransform(ToRig.RotateVector(FVector(0, 0, 4)));
		if (Clip == TEXT("Sprint"))
		{
			// The clip lowers the weapon out of the view. Bring it back, low and across the body.
			const FVector Pivot = ToRig.RotateVector(FVector(40,11,148));
			const FQuat Turn = ToRig * FRotator(15, -10, 0).Quaternion() * Alignment;
			return FTransform(Turn, Pivot - Turn.RotateVector(Pivot) + ToRig.RotateVector(FVector(0, 0, 13)));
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

FBoxSphereBounds FieldPose::AroundEye(const USceneComponent& Part, const FBoxSphereBounds& Own)
{
	// The arms hang on the eye and the weapon hangs on the arms.
	const USceneComponent* Eye = Part.GetAttachParent();
	if (const auto* Arms = Cast<UFieldPoseDriver>(Eye)) Eye = Arms->GetAttachParent();
	if (!Eye) return Own;
	// Longer than any weapon reaches from the eye.
	constexpr double Radius = 150.;
	return Own + FBoxSphereBounds(Eye->GetComponentLocation(), FVector(Radius), Radius);
}

FBoxSphereBounds UFieldWeaponDriver::CalcBounds(const FTransform& LocalToWorld) const
{
	const FBoxSphereBounds Own = Super::CalcBounds(LocalToWorld);
	return FirstPersonPrimitiveType == EFirstPersonPrimitiveType::FirstPerson ? FieldPose::AroundEye(*this, Own) : Own;
}

FBoxSphereBounds UFieldPoseDriver::CalcBounds(const FTransform& LocalToWorld) const
{
	const FBoxSphereBounds Own = Super::CalcBounds(LocalToWorld);
	return FirstPersonPrimitiveType == EFirstPersonPrimitiveType::FirstPerson ? FieldPose::AroundEye(*this, Own) : Own;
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
	const FVector Shift = Barrel.RotateVector(GripOffset + GetThrust());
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

void UFieldPoseDriver::Sample(UAnimSequence* Sequence, float Time, float DeltaSeconds, const FTransform& Adjustment, float Fade)
{
	auto* Instance = GetSingleNodeInstance();
	if (!Instance) return;
	if (Instance->GetCurrentAsset() != Sequence)
	{
		if (Instance->GetCurrentAsset())
		{
			PreviousPose = LevelPose.IsEmpty() ? GetComponentSpaceTransforms() : LevelPose;
			Blend = 0.f;
			FadeSeconds = Fade;
		}
		SetAnimation(Sequence);
	}
	// The presentation clock owns time, including stopped endpoints and reversible ADS.
	SetPosition(Time, false);
	Blend = FMath::Min(1.f, Blend + DeltaSeconds / FadeSeconds);
	Compensation = Adjustment;
}

void UFieldPoseDriver::FinalizeBoneTransform()
{
	// Blend the complete grip chain before Unreal publishes the pose to its followers
	// and to the attached weapon. No additional evaluation or mesh copies are needed.
	if (bNeedToFlipSpaceBaseBuffers && IsInGameThread())
	{
		auto& Pose = GetEditableComponentSpaceTransforms();
		if (!GripOffset.IsZero() || !SupportOffset.IsZero() || Strike > 0.f) FitArms();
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
		const double Weight = 1. - FMath::SmoothStep(0.f, .2f, FMath::Max(FallTime, Release));
		const bool bAim = Weight > 0. && (AimPitch != 0. || CrouchLean + UprightLean != 0.f || ProneLean != 0.f);
		const bool bPlaced = HasPlacement();
		const bool bHands = GraspWeight > 0.f;
		if (bAim || bPlaced || bHands || Strike > 0.f) LevelPose.Append(Pose);
		if (bPlaced) ApplyPlacement();
		if (bHands) ApplyHands();
		if (bAim) ApplyAim(Weight);
		if (Strike > 0.f) ApplyStrike();
		if (HitWeight > 0.f || FallTime > 0.f) ApplyReaction();
	}
	Super::FinalizeBoneTransform();
}

const TCHAR* UFieldView::Headgear(uint8 Faction, int32 Class)
{
	const auto& Heads = FieldFaction::Spec(Faction).Heads;
	return Class >= 0 && Class < int32(UE_ARRAY_COUNT(Heads)) ? Heads[Class] : TEXT("Helmet");
}

void UFieldView::Focus(UCameraComponent& Camera, float WorldFOV, int32 Slot, float Zoom, float Aim)
{
	const float Share = FMath::SmoothStep(0.f, 1.f, Aim);
	Camera.SetFieldOfView(WorldFOV * FMath::Lerp(1.f, Zoom, Share));
	Camera.FirstPersonFieldOfView = FMath::Lerp(FieldTuning::HipLens, FieldTuning::AimLens(Slot, Zoom), Share);
	ProMod::FPictureOptions::Lens(Camera, Aim, FieldTuning::HasScope(Slot));
}

bool UFieldView::Setup(AActor* Owner, USceneComponent* Parent, bool bFirstPerson, uint8 Faction, int32 Slot, int32 Class, bool bWatched)
{
	using namespace FieldPose;
	Clear();
	if (!IsValid(Owner) || !IsValid(Parent) || !FieldTuning::IsWeapon(Slot)) return false;
	const FLoadTimer Timer{ bFirstPerson ? TEXT("arms with") : TEXT("body with"), Slot };

	bViewArms = bFirstPerson;
	bSpectated = bWatched;
	const auto* Pawn = Cast<APawn>(Owner);
	bPlayerOwner = Pawn && Pawn->GetPlayerState();
	const FString Outfit = FString::Printf(TEXT("SKM_%s_"), FieldFaction::Spec(Faction).Outfit);
	auto* Mesh = Asset<USkeletalMesh>(TEXT("Characters"), Outfit + (bViewArms ? TEXT("Arms") : TEXT("Body")));
	if (!Mesh || Mesh->GetRefSkeleton().FindBoneIndex(Grip) == INDEX_NONE)
	{
		return Mismatch(Mesh, TEXT("has no weapon grip bone"));
	}

	// Derive the facing and attachment basis from the imported rest frame. The FBX
	// reader can rotate all assets around Z. The Field reference grip is in centimetres.
	const FTransform Bind(Mesh->GetComposedRefPoseMatrix(Grip));
	Alignment = FQuat::FindBetweenNormals(Bind.GetLocation().GetSafeNormal2D(), FVector(33,12,0).GetSafeNormal());
	GripBasis = Bind.GetRotation().Inverse() * Alignment.Inverse();
	Weapons.SetNum(FieldTuning::WeaponCount);
	Mechanics.SetNum(FieldTuning::WeaponCount);
	ScopeParts.SetNum(FieldTuning::WeaponCount);
	Rigs.SetNum(FieldTuning::WeaponCount);
	if (!LoadWeapon(Slot)) return false;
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
	// Until this clip is imported a climb only lowers the weapon.
	if (bViewArms && FPackageName::DoesPackageExist(TEXT("/Game/ProMod/Animations/Field/AS_FieldFP_Mantle")))
	{
		auto* Clip = Asset<UAnimSequence>(TEXT("Animations"), TEXT("AS_FieldFP_Mantle"));
		if (Clip && Clip->GetSkeleton() == Mesh->GetSkeleton() && Clip->GetPlayLength() > 0.f) Clips.Add(Mantle, Clip);
	}

	Driver = NewObject<UFieldPoseDriver>(Owner, NAME_None, RF_Transient);
	Driver->SetupAttachment(Parent);
	Driver->SetRelativeRotation(Alignment);
	Driver->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Prepare(Driver, Mesh, bViewArms, bPlayerOwner, bSpectated);
	Driver->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	if (!Driver->BuildHandRig())
	{
		Clear();
		return Mismatch(Mesh, TEXT("has no complete hands"));
	}
	HandClips.SetNum(FieldTuning::WeaponCount);
	AddKnife(Owner);

	if (!bViewArms)
	{
		for (const TCHAR* Module : {TEXT("Arms"), Headgear(Faction, Class), TEXT("Vest"), TEXT("Gear")})
		{
			auto* Skin = Asset<USkeletalMesh>(TEXT("Characters"), Outfit + Module);
			if (!Skin || Skin->GetSkeleton() != Mesh->GetSkeleton())
			{
				Clear();
				return Mismatch(Skin, TEXT("does not match the operator skeleton"));
			}
			auto* Part = NewObject<USkeletalMeshComponent>(Owner, NAME_None, RF_Transient);
			Part->SetupAttachment(Driver);
			Prepare(Part, Skin, false, bPlayerOwner, false);
			Part->SetLeaderPoseComponent(Driver);
			Followers.Add(Part);
		}
	}

	Weapon = NewObject<UFieldWeaponDriver>(Owner, NAME_None, RF_Transient);
	Weapon->SetupAttachment(Driver, Grip);
	Weapon->SetRelativeRotation(Bind.GetRotation().Inverse());
	Prepare(Weapon, Weapons[Slot], bViewArms, bPlayerOwner, bSpectated);
	Mount(Slot);
	Requested = Slot;
	// A viewer who joins these eyes finds the weapon already raised.
	ActiveClip = bSpectated ? Idle : Equip;
	if (!bSpectated) TakeInHand();
	HandState.Weight = HasHands(0.f, false) ? 1.f : 0.f;
	Update(0.f, Slot, 0.f, 0.f, 0.f, Idle);
	return true;
}

bool UFieldView::LoadWeapon(int32 Slot)
{
	if (Weapons[Slot] || AddWeapon(Slot)) return true;
	const int32 StandIn = FieldTuning::Weapon(Slot).StandIn;
	if (StandIn == Slot || !LoadWeapon(StandIn)) return false;
	Borrow(Slot, StandIn);
	return true;
}

void UFieldView::Borrow(int32 Slot, int32 From)
{
	Weapons[Slot] = Weapons[From];
	Mechanics[Slot] = Mechanics[From];
	ScopeParts[Slot] = ScopeParts[From];
	Rigs[Slot] = Rigs[From];
}

void UFieldView::AddKnife(AActor* Owner)
{
	using namespace FieldPose;
	// Until this clip is imported an attack only thrusts the weapon.
	if (!FPackageName::DoesPackageExist(TEXT("/Game/ProMod/Animations/Field/AS_FieldFP_Melee"))) return;
	const auto& Operator = *Driver->GetSkeletalMeshAsset();
	auto* Clip = Asset<UAnimSequence>(TEXT("Animations"), TEXT("AS_FieldFP_Melee"));
	auto* Model = Asset<UStaticMesh>(TEXT("Weapons"), TEXT("SM_Nuthatch"));
	if (!Clip || !Model) return;
	if (Clip->GetSkeleton() != Operator.GetSkeleton() || Clip->GetPlayLength() <= 0.f || !Driver->GetHandRig().Fits(*Clip))
	{
		Mismatch(Clip, TEXT("does not fit the hands of the operator"));
		return;
	}
	KnifeClip = Clip;
	// The model has its origin in the handle and its blade forward.
	const FName Palm(TEXT("hand_l"));
	const FTransform Place(Alignment.Inverse() * KnifePlace.GetRotation() * Alignment, Alignment.UnrotateVector(KnifePlace.GetLocation()));
	Knife = NewObject<UStaticMeshComponent>(Owner, NAME_None, RF_Transient);
	Knife->SetMobility(EComponentMobility::Movable);
	Knife->SetupAttachment(Driver, Palm);
	Knife->SetRelativeTransform(Place * FTransform(Operator.GetComposedRefPoseMatrix(Palm)).Inverse());
	Knife->SetStaticMesh(Model);
	PreparePart(Knife, bViewArms, bPlayerOwner, bSpectated);
	Knife->SetVisibility(false);
	Knife->RegisterComponent();
}

bool UFieldView::AddWeapon(int32 Slot)
{
	using namespace FieldPose;
	const auto& Row = FieldTuning::Weapon(Slot);
	if (Row.StandIn != Slot && !FieldArsenal::HasModel(Slot)) return false;
	const FString Name(Row.Model);
	auto* Model = Asset<USkeletalMesh>(TEXT("Weapons"), FString(TEXT("SKM_")) + Name);
	if (!Model) return false;
	for (const TCHAR* Bone : {TEXT("muzzle"), TEXT("sight"), TEXT("support_l")})
	{
		if (Model->GetRefSkeleton().FindBoneIndex(Bone) == INDEX_NONE)
		{
			return Mismatch(Model, TEXT("has no muzzle, sight or support bone"));
		}
	}
	UAnimSequence* Action = nullptr;
	if (HasOwnClip(Slot))
	{
		Action = Asset<UAnimSequence>(TEXT("Animations"), FString::Printf(TEXT("AS_%s_Reload%s"), *Name, *Name));
		if (!Action || Model->GetSkeleton() != Action->GetSkeleton())
		{
			return Mismatch(Action, TEXT("does not match the weapon skeleton"));
		}
	}
	auto* ScopePart = Row.ScopePart ? Asset<UStaticMesh>(TEXT("Weapons"), FString(TEXT("SM_")) + Row.ScopePart) : nullptr;
	if (Row.ScopePart && !ScopePart) return false;
	const auto Place = [&](const TCHAR* Bone)
	{
		return Alignment.RotateVector(FVector(Model->GetComposedRefPoseMatrix(FName(Bone)).GetOrigin()));
	};
	Weapons[Slot] = Model;
	Mechanics[Slot] = Action;
	ScopeParts[Slot] = ScopePart;
	FFieldRig& Rig = Rigs[Slot];
	Rig.Weapon = Slot;
	Rig.Sight = Place(TEXT("sight"));
	Rig.Support = Place(TEXT("support_l"));
	if (ScopePart) Rig.Sight.Z = Row.ScopeAxis;
	return true;
}

void UFieldView::Mount(int32 Slot)
{
	// A model that does not load is in the log. Keep showing the weapon in hand and do not try again every frame.
	if (!LoadWeapon(Slot)) Borrow(Slot, Mounted);
	Mounted = Slot;
	HandState.Clip = NAME_None;
	Weapon->SetTravel(FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector);
	if (Weapon->GetSingleNodeInstance()) Weapon->SetAnimation(nullptr);
	Weapon->SetSkeletalMesh(Weapons[Slot]);
	Weapon->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	ShowGunClip(Mechanics[Slot], 0.f);
	if (IsValid(Scope)) Scope->DestroyComponent();
	Scope = nullptr;
	if (ScopeParts[Slot])
	{
		// The part is authored in the grip space of its weapon.
		Scope = NewObject<UStaticMeshComponent>(Weapon->GetOwner(), NAME_None, RF_Transient);
		Scope->SetMobility(EComponentMobility::Movable);
		Scope->SetupAttachment(Weapon);
		Scope->SetStaticMesh(ScopeParts[Slot]);
		FieldPose::PreparePart(Scope, bViewArms, bPlayerOwner, bSpectated);
		Scope->SetVisibility(Weapon->GetVisibleFlag());
		Scope->SetHiddenInGame(bThroughScope || bHidden);
		Scope->RegisterComponent();
	}
}

void UFieldView::TakeInHand()
{
	if (!HasHands(0.f, false) || !LoadHands(Mounted).Has(FieldHands::Draw)) return;
	HandState.Clip = FieldHands::Draw;
	HandState.Time = 0.f;
	// The clip that draws this weapon replaces the rest of the shared handling.
	if (ActiveClip != FieldPose::Switch && ActiveClip != FieldPose::Equip) return;
	ActiveClip = FieldPose::Idle;
	ClipTime = 0.f;
}

void UFieldView::UpdateHandling(float Aim, float Phase, float Kick, bool bCycling, bool bHands)
{
	using namespace FieldPose;
	// Part displacements in centimetres along the artist's barrel, right and up axes.
	FVector GripDelta = FVector::ZeroVector;
	FVector SupportDelta = FVector::ZeroVector;
	FVector Bolt = FVector::ZeroVector;
	FVector Magazine = FVector::ZeroVector;
	FVector Pump = FVector::ZeroVector;
	const float Recoil = FMath::Clamp(Kick, 0.f, 1.f);
	const FFieldRig& Rig = Rigs[Mounted];
	const auto& Row = FieldTuning::Weapon(Rig.Weapon);
	// The support hand follows the fore-end, at most as far as the arm reaches in every stance.
	const FVector Hold(FMath::Min(Rig.Support.X - ClipSupport.X, 7.), 0., Rig.Support.Z - ClipSupport.Z);
	// A weapon with clips of its own needs none of the offsets below.
	if (bHands)
	{
		if (!bViewArms && Row.Action == FieldTuning::EAction::Pistol) GripDelta.X = 6.;
	}
	else switch (Row.Action)
	{
	case FieldTuning::EAction::Pistol:
	{
		// Seat the support palm against the heel rather than the rifle fore-end.
		// Move the entire pistol into the reload pose, keeping the wrist and slide separate.
		const float Present = Pulse(Phase, 0.f, .2f, .75f, 1.f);
		const float Drop = Pulse(Phase, .24f, .43f, .54f, .72f);
		const FVector Heel(Rig.Support.X - PistolSupport.X, 0., Rig.Support.Z - PistolSupport.Z);
		const FVector Load = FVector(-2., 0., -13.) * Drop;
		// A revolver has a hammer instead of a slide and keeps its cylinder.
		const bool bCylinder = Row.Feed == FieldTuning::EFeed::Fixed;
		Bolt.X = (bCylinder ? -.8 : -3.1) * Recoil;
		if (!bCylinder) Magazine = Load;
		SupportDelta = FVector(-21., -1., -8.) + Heel + Load + FVector(0., -3., -2.) * Present;
		GripDelta = FVector(-3., 1., 5.) * Present;
		if (!bViewArms) GripDelta.X += 6.;
		break;
	}
	case FieldTuning::EAction::Magazine:
	{
		const float Grasp = Pulse(Phase, .06f, .24f, .73f, .95f);
		const FVector Base = FVector(Row.MagazineX, Row.MagazineY, Row.MagazineZ) - ClipMagazine;
		if (HasOwnClip(Rig.Weapon))
		{
			SupportDelta = FMath::Lerp(Hold, Base, Grasp);
			break;
		}
		// Match the existing Kestrel hand keys without assigning its skeleton to another rig.
		const float Drop = Pulse(Phase, .25f, .44f, .52f, .72f);
		const float Drift = Pulse(Phase, .35f, .48f, .51f, .63f);
		const FVector Down(3. * Drop, -2. * Drift, -16. * Drop);
		Magazine = Row.Feed == FieldTuning::EFeed::Above ? FVector(0., -4. * Drift, 14. * Drop) :
			Row.Feed == FieldTuning::EFeed::Left ? FVector(0., -14. * Drop, -2. * Drift) : Down;
		// Follow the base plate. The Kestrel palm keys roll outward during
		// extraction while this magazine translates straight out. They always pull
		// down, so add the difference for a magazine that leaves another way.
		SupportDelta = FMath::Lerp(Hold, Base + Magazine - Down + FVector(-2.4, 1.5, -.3) * Drift, Grasp);
		Bolt.X = -2. * Recoil;
		break;
	}
	case FieldTuning::EAction::Bolt:
		SupportDelta = Hold;
		if (HasOwnClip(Rig.Weapon)) break;
		Bolt.X = -7. * Pulse(Phase, .24f, .38f, .56f, .70f);
		if (!FieldTuning::Cycles(Rig.Weapon)) Bolt.X -= 5. * Recoil;
		break;
	case FieldTuning::EAction::Pump:
		SupportDelta = Hold;
		if (bCycling)
		{
			Pump.X = -7. * Pulse(Phase, .13f, .41f, .50f, .84f);
			SupportDelta += Pump;
			Bolt = Pump;
		}
		else if (Phase > 0.f)
		{
			const float Present = Pulse(Phase, 0.f, .2f, .83f, 1.f);
			const float Feed = Pulse(FMath::Frac(Phase * 5.f), .05f, .55f, .62f, 1.f);
			GripDelta = FVector(1., 3., 3.) * Present;
			SupportDelta = FMath::Lerp(Hold, FVector(-12., -3., -10. + 6. * Feed), Present);
		}
		if (!FieldTuning::Cycles(Rig.Weapon)) Bolt.X -= 5. * Recoil;
		break;
	}
	// The world clip raises the Kestrel sight line to the eye.
	if (!bViewArms) GripDelta.Z += (ClipSight - Rig.Sight.Z) * Aim;
	Driver->SetGripOffsets(GripBasis, GripDelta, SupportDelta * (1. - FreeHand));
	const FQuat ToRig = Alignment.Inverse();
	Weapon->SetTravel(ToRig.RotateVector(Bolt), ToRig.RotateVector(Magazine), ToRig.RotateVector(Pump));
}

void UFieldView::Update(float DeltaSeconds, int32 Slot, float Aim, float Reload, float Kick, FName Motion, bool bCycling)
{
	using namespace FieldPose;
	if (!IsValid(Driver) || !IsValid(Weapon) || !Weapons.IsValidIndex(Slot)) return;
	const float Dt = FMath::Max(0.f, DeltaSeconds);
	if (Motion == Mantle && !Clips.Contains(Mantle)) Motion = TEXT("Sprint");
	if ((KnifeAge >= 0.f || bKnifeOnly) && Motion == TEXT("Sprint")) Motion = TEXT("Walk");
	if (State.bActive) Motion = Idle; // PlaceBody adds the stance and the stride below.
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
	if (Requested != Mounted && (bKeepStance || (bSwitch && ClipTime >= Duration * .5f)))
	{
		const FLoadTimer Timer{ TEXT("switch to"), Requested };
		Mount(Requested);
		TakeInHand();
	}
	const bool bHandling = !bKeepStance && (ActiveClip == Switch || ActiveClip == Equip) && ClipTime < Duration;
	const bool bWorks = !bHandling && Reload > 0.f;
	const bool bHands = HasHands(bWorks ? Reload : 0.f, bCycling);
	// The weapon's own clips lie over any stance. The older reloads replace it.
	const bool bReload = bWorks && !bKeepStance && !bHands;
	const bool bAiming = !bKeepStance && !bHandling && !bReload && Aim > 0.f &&
		(bViewArms || (Motion != LeanLeft && Motion != LeanRight));
	using FieldTuning::EAction;
	const EAction Action = FieldTuning::Weapon(Rigs[Mounted].Weapon).Action;
	const bool bOwnHandling = Action == EAction::Pistol || Action == EAction::Pump;
	FName Next = Clips.Contains(Motion) ? Motion : Idle;
	if (bHandling) Next = ActiveClip;
	else if (bReload)
	{
		// The sidearm and pump have their own handling, independent of the two rifle clips.
		if (bOwnHandling) Next = Idle;
		else Next = Action == EAction::Bolt ? ReloadAlder : ReloadKestrel;
	}
	else if (bAiming) Next = AimDownSights;
	else if (bWorks && Next == TEXT("Sprint")) Next = TEXT("Walk");
	if (Next != ActiveClip)
	{
		ActiveClip = Next;
		ClipTime = 0.f;
		MantleTime = 0.f;
	}
	auto* Clip = Clips[ActiveClip].Get();
	const float Length = Clip->GetPlayLength();
	const bool bLoop = ActiveClip == Idle || ActiveClip == TEXT("Walk") || ActiveClip == TEXT("Sprint");
	if (bLoop) ClipTime = FMath::Fmod(ClipTime, Length);
	if (bAiming || (bReload && Next != Idle)) ClipTime = Length * FMath::Clamp(bAiming ? Aim : Reload, 0.f, 1.f);
	float Free = 0.f;
	if (ActiveClip == Mantle)
	{
		MantleTime += Dt;
		const float Whole = MantleLeft < 0.f ? 0.f : MantleTime + MantleLeft;
		const float Phase = FMath::Max((ClipTime - Dt) / Length, Whole > 0.f ? MantleTime / Whole : 0.f);
		ClipTime = Length * FMath::Clamp(Phase, 0.f, 1.f);
		Free = Pulse(Phase, 0.f, .12f, .84f, 1.f);
	}
	else if (!bViewArms && State.bActive && State.Gait.Mode == FFieldGait::EMode::Mantle &&
		Clips.Contains(FName(State.Gait.bOver ? TEXT("Vault") : TEXT("Mantle"))))
	{
		// Others see the body clip put this hand on the edge and bring it back to the weapon.
		Free = FMath::Min(1.f, FreeHand + Dt / .1f);
	}
	// A climb that stops early gives the hand back as fast as the clips blend.
	FreeHand = Free > 0.f ? Free : FMath::Max(0.f, FreeHand - Dt / .105f);
	Driver->SetFreeHand(FreeHand);
	const float Time = FMath::Min(ClipTime, Length);
	const float AimWeight = bAiming ? FMath::SmoothStep(0.f, 1.f, Aim) : 0.f;
	const float ActionPhase = !bHandling && (bReload || bOwnHandling)
		? FMath::Clamp(Reload, 0.f, 1.f) : 0.f;
	UpdateHandling(AimWeight, ActionPhase, Kick, bCycling, bHands);
	UpdateHands(Dt, AimWeight, bWorks ? FMath::Clamp(Reload, 0.f, 1.f) : 0.f, Kick, bCycling, bHands);
	FTransform Adjustment = FTransform::Identity;
	if (bViewArms)
	{
		Adjustment = ViewAdjustment(ActiveClip, Time / Length, Alignment);
		// Each weapon has its own sight height. Move the arms and weapon together to the authored eye.
		const double Reach = Action == EAction::Pistol ? 7. - 9. * AimWeight : 0.;
		// A sight beside the barrel comes to the middle while aiming.
		const FVector& Sight = Rigs[Mounted].Sight;
		// The edge of a climb and the path of the knife have the same place for every weapon.
		const double Shared = 1. - FMath::Max(FreeHand, KnifeWeight);
		// The hands work on a reload where they can be seen.
		Carry = FMath::FInterpConstantTo(Carry, bWorks && !bCycling ? 0.f : 1.f, Dt, 1.f / .25f);
		const double Rest = FMath::SmoothStep(0.f, 1.f, Carry);
		const double Low = Rest * (1. - AimWeight) * Shared;
		Adjustment.AddToTranslation(Alignment.UnrotateVector(FieldTuning::Closer(Mounted, AimWeight, Rest) * Shared));
		const auto& Row = FieldTuning::Weapon(Rigs[Mounted].Weapon);
		Adjustment.AddToTranslation(Alignment.UnrotateVector(FVector(0., Row.CarryRight, -Row.CarryDown) * Low));
		const double Run = ActiveClip == TEXT("Sprint") ? 1. : ActiveClip == TEXT("Walk") ? .5 : 0.;
		Adjustment.AddToTranslation(Alignment.UnrotateVector(FVector(0., 0., -Run * FieldTuning::RunDown(Rigs[Mounted].Weapon)) * Low));
		Adjustment.AddToTranslation(Alignment.UnrotateVector(FVector(Reach, -Sight.Y * AimWeight, ClipSight - Sight.Z) * Shared));
		// Only the owner sees through the optic. Leave world shadows and the external
		// visibility flag (objective interactions) independent of the HUD's scope mask.
		const bool bMask = FieldTuning::HasScope(Slot) && Aim >= .95f;
		if (bThroughScope != bMask)
		{
			bThroughScope = bMask;
			Driver->SetHiddenInGame(bMask, true);
		}
		// Rotate both arms and stock about the authored eye. World camera recoil is independent.
		// The weapon's own shot already holds its recoil.
		const bool bOwnRecoil = bHands && (LoadHands(Mounted).Has(FieldHands::Fire) || LoadHands(Mounted).Has(FieldHands::Cycle));
		const float Knock = bOwnRecoil ? 0.f : Kick;
		const FQuat Lift = FRotator(2.1f * Knock, 0, -.45f * Knock).Quaternion();
		const FVector Eye(9,0,164);
		Driver->SetRelativeLocationAndRotation(Lift.RotateVector(-Eye) - FVector(2.7 * Knock,0,0), Lift * Alignment);
	}
	if (State.bActive) PlaceBody(Dt, Clip, Time, bHandling || bReload || (bWorks && State.Gait.Mode == FFieldGait::EMode::Climb), Aim, Kick);
	else Driver->Sample(Clip, Time, Dt, Adjustment);
	if (!bHands)
	{
		auto* Moving = Mechanics[Mounted].Get();
		ShowGunClip(Moving, Moving && bReload ? Time / Length * Moving->GetPlayLength() : 0.f);
	}
}

void UFieldView::UpdateTarget(float DeltaSeconds, int32 Slot, float Stagger, float Side, float Down)
{
	if (!PlaceFall(DeltaSeconds, Stagger, Side, Down))
	{
		Driver->SetReaction(Stagger, Side, Down);
		// Stop the breathing clock on death. The fall has its own timeline.
		Update(Down > 0.f ? 0.f : DeltaSeconds, Slot, 0.f, 0.f, 0.f, FieldPose::Idle);
	}
	// The hands let go of the weapon in a fall.
	if (Down <= 0.f) return;
	Driver->SetGrasp(HandState.Weight * (1.f - FMath::SmoothStep(0.f, .15f, Down)));
	if (Knife) Knife->SetVisibility(false);
}

void UFieldView::SetHidden(bool bHide)
{
	if (bHidden == bHide) return;
	bHidden = bHide;
	// Never pass it on to children: a case on the back would stay hidden after it drops.
	for (auto* Part : GetParts()) if (IsValid(Part)) Part->SetHiddenInGame(bHide);
	if (bKnifeOnly) ShowWeapon();
}

TArray<USceneComponent*, TInlineAllocator<8>> UFieldView::GetParts() const
{
	TArray<USceneComponent*, TInlineAllocator<8>> Parts = { Driver.Get(), Weapon.Get(), Scope.Get(), Knife.Get() };
	for (const auto& Part : Followers) Parts.Add(Part.Get());
	return Parts;
}

void UFieldView::Vanish()
{
	SetHidden(true);
	for (auto* Part : GetParts())
	{
		if (auto* Shape = Cast<UPrimitiveComponent>(Part); IsValid(Shape)) Shape->SetCastShadow(false);
	}
}

void UFieldView::Clear()
{
	if (IsValid(Scope)) Scope->DestroyComponent();
	Scope = nullptr;
	ScopeParts.Reset();
	if (IsValid(Knife)) Knife->DestroyComponent();
	Knife = nullptr;
	KnifeClip = nullptr;
	KnifeAge = -1.f;
	KnifeWeight = 0.f;
	bKnifeOnly = false;
	bThroughScope = bHidden = false;
	if (IsValid(Weapon)) Weapon->DestroyComponent();
	Weapon = nullptr;
	for (USkeletalMeshComponent* Part : Followers)
	{
		if (IsValid(Part)) Part->DestroyComponent();
	}
	Followers.Reset();
	if (IsValid(Take)) Take->DestroyComponent();
	Take = nullptr;
	State = FFieldBodyState();
	if (IsValid(Driver)) Driver->DestroyComponent();
	Driver = nullptr;
	Weapons.Reset();
	Mechanics.Reset();
	HandClips.Reset();
	HandState = FFieldHandState();
	HandAction = FFieldAction();
	Rigs.Reset();
	Clips.Reset();
	ClipTime = MantleTime = MantleLeft = FreeHand = 0.f;
	ActiveClip = NAME_None;
	Requested = Mounted = INDEX_NONE;
}
