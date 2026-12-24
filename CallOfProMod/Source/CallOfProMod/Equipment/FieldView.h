#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "Equipment/FieldHands.h"
#include "Equipment/FieldStride.h"
#include "FieldView.generated.h"

class UAnimSequence;
class UCameraComponent;
class UStaticMesh;
class UStaticMeshComponent;

namespace FieldPose
{
	/** Bounds of a part in first person: a ball around the eye. Unreal takes the bounds from the pose the model was
	 *  made in and tests them against the narrow view of raised sights. The arms then fell outside it at some angles
	 *  and disappeared, although the player looks straight at them. */
	FBoxSphereBounds AroundEye(const USceneComponent& Part, const FBoxSphereBounds& Own);
}

/** Cosmetic translations for rigid moving parts on the Field rigs without their own animation. */
UCLASS(Transient)
class UFieldWeaponDriver : public USkeletalMeshComponent
{
	GENERATED_BODY()

public:
	void SetTravel(const FVector& Bolt, const FVector& Magazine, const FVector& Pump);
	virtual void FinalizeBoneTransform() override;
	virtual FBoxSphereBounds CalcBounds(const FTransform& LocalToWorld) const override;

private:
	FVector BoltTravel = FVector::ZeroVector;
	FVector MagazineTravel = FVector::ZeroVector;
	FVector PumpTravel = FVector::ZeroVector;
};

/** In-place poses. The character movement component owns the camera and capsule. */
UCLASS(Transient)
class UFieldPoseDriver : public USkeletalMeshComponent
{
	GENERATED_BODY()

public:
	void Sample(UAnimSequence* Sequence, float Time, float DeltaSeconds, const FTransform& Adjustment, float Fade = .105f);
	void SetGripOffsets(const FQuat& Basis, const FVector& Grip, const FVector& Support);
	void SetReaction(float Stagger, float Side, float Down);
	/** World body only. Pitch in degrees, both low leans from -1 to 1. FieldHitbox bends its shapes the same way. */
	void SetAim(double Pitch, float InCrouchLean, float InProneLean);
	/** World body only, see FieldBody.cpp. Lays the hands or the whole torso of another take over this pose. */
	void SetOverlay(UFieldPoseDriver* Source, float InTorso, float InHands, float InRise);
	/** Degrees between each boot and the view, and the height of a boot during a step. */
	void SetBoots(const double (&Yaw)[2], const double (&Lift)[2]);
	void SetCarriage(float InLean, float InKick, float InRelease);
	/** Lays the hands of a weapon's own clip over this pose, see FieldHands.cpp. Facing turns the rig forward. */
	void SetHands(const FieldHands::FMoment& Moment, const FQuat& Facing, float Weight, bool bView);
	bool BuildHandRig() { return HandRig.Build(*GetSkeletalMeshAsset()); }
	const FieldHands::FRig& GetHandRig() const { return HandRig; }
	void SetGrasp(float Weight) { GraspWeight = Weight; }
	/** Share of the left hand that follows this pose instead of the weapon, for a clip that takes it away. */
	void SetFreeHand(float Weight) { FreeHand = Weight; }
	float GetGrasp() const { return GraspWeight; }
	/** World body only. The knife attack from 0 at rest to 1 at full stretch. */
	void SetStrike(float Amount) { Strike = Amount; }
	float GetStrike() const { return Strike; }
	/** The attack is a slash of the left hand instead of a thrust with the weapon. */
	void SetSlash(bool bNow, float Turn) { bSlash = bNow; SlashTurn = Turn; }
	/** World body only. Hangs an item on the back, so it follows every stance. Place is where it sits on an
	 *  operator who stands straight, seen from the feet. */
	void Wear(USceneComponent& Item, const FTransform& Place);
	virtual void FinalizeBoneTransform() override;
	virtual FBoxSphereBounds CalcBounds(const FTransform& LocalToWorld) const override;

private:
	void FitArms();
	/** How far the attack pushes the weapon out, from the grip. */
	FVector GetThrust() const { return FVector(10., 0., 6.) * (bSlash ? 0.f : Strike); }
	void ApplyStrike();
	void ApplyReaction();
	void ApplyAim(double Weight);
	bool HasPlacement() const;
	void ApplyPlacement();
	void ApplyHands();
	FieldHands::FRig HandRig;
	FieldHands::FMoment HandPose;
	FQuat HandsFacing = FQuat::Identity;
	float GraspWeight = 0.f;
	float FreeHand = 0.f;
	bool bViewHands = false;
	FQuat GripBasis = FQuat::Identity;
	FVector GripOffset = FVector::ZeroVector;
	FVector SupportOffset = FVector::ZeroVector;
	float Strike = 0.f;
	bool bSlash = false;
	float SlashTurn = 0.f; // The chest from wound up at -1 to followed through at 1.
	float HitWeight = 0.f;
	float HitSide = 1.f;
	float FallTime = 0.f;
	double AimPitch = 0.;
	float CrouchLean = 0.f;
	float ProneLean = 0.f;
	UPROPERTY(Transient)
	TObjectPtr<UFieldPoseDriver> Overlay;
	float TorsoWeight = 0.f;
	float HandsWeight = 0.f;
	float HandsRise = 0.f;
	float UprightLean = 0.f;
	float BodyKick = 0.f;
	float Release = 0.f;
	double BootYaw[2] = {};
	double BootLift[2] = {};
	// The last pose before the aim, so a clip change never blends the aim in twice.
	TArray<FTransform> LevelPose;
	TArray<FTransform> PreviousPose;
	FTransform Compensation = FTransform::Identity;
	float Blend = 1.f;
	float FadeSeconds = .105f;
};

/** A weapon model in the artist's axes: forward, right and up from the grip. */
struct FFieldRig
{
	int32 Weapon = 0; // The table row of the model. It differs from the slot while a stand-in is shown.
	FVector Sight = FVector::ZeroVector;
	FVector Support = FVector::ZeroVector;
};

/** One presentation of a Field operator. The caller owns input, combat state and lifetime. */
UCLASS(Transient)
class CALLOFPROMOD_API UFieldView : public UObject
{
	GENERATED_BODY()

public:
	/** Parent is at the final view for FP, or the operator's feet for a world actor.
		bWatched is for the first person of a teammate, whose viewer does not own the operator. */
	bool Setup(AActor* Owner, USceneComponent* Parent, bool bFirstPerson, uint8 Faction, int32 Slot, int32 Class = INDEX_NONE,
		bool bWatched = false);
	/** Module name of the headgear for a class. Unknown classes wear the default helmet. */
	static const TCHAR* Headgear(uint8 Faction, int32 Class);
	/** Sets the lens for the world and the one for the hands and weapon, with the blur the player chose. WorldFOV is the angle without aim. */
	static void Focus(UCameraComponent& Camera, float WorldFOV, int32 Slot, float Zoom, float Aim);
	void Update(float DeltaSeconds, int32 Slot, float Aim, float Reload, float Kick, FName Motion, bool bCycling = false);
	/** The running reload and the state of the magazine. Call it before Update. */
	void SetAction(const FFieldAction& Now) { HandAction = Now; }
	/** For the motion Mantle in first person. Seconds until the climb ends, so that the clip fits every height.
		Below zero they are unknown and the clip keeps its own pace. */
	void SetMantle(float SecondsLeft) { MantleLeft = SecondsLeft; }
	/** Seconds since the start of a knife attack, or below zero for none. Room is the share of the chest turn that the
		stance leaves. Call it before Update. */
	void SetKnife(double Age, float Room = 1.f);
	/** False while a weapon without clips of its own can only show a plain thrust. */
	bool ShowsKnife();
	/** The knife round: the knife stays in the left hand between attacks and the weapon is out of sight. Without the
		clip of the attack the weapon stays. Call it before SetKnife. */
	void SetKnifeOnly(bool bNow);
	/** World body only. From the first call on, the legs follow this movement and Update ignores its Motion. */
	void Move(const FFieldGait& Gait);
	/** Clip for the next fall. Without one the body sits down backwards. */
	void SetFall(FName Clip);
	void UpdateTarget(float DeltaSeconds, int32 Slot, float Stagger, float Side, float Down);
	void Clear();
	/** Takes this presentation out of the picture on this machine. Its shadow and whatever it wears stay. */
	void SetHidden(bool bHide);
	/** For good, with its shadow. A falling body has taken its place. */
	void Vanish();

	USkeletalMeshComponent* GetWeapon() const { return Weapon; }
	UStaticMeshComponent* GetScope() const { return Scope; }
	UFieldPoseDriver* GetDriver() const { return Driver; }
	const TArray<TObjectPtr<USkeletalMeshComponent>>& GetFollowers() const { return Followers; }

private:
	TArray<USceneComponent*, TInlineAllocator<8>> GetParts() const;
	/** Fills the row of a weapon when it is first shown, with its stand-in if it has no model of its own. */
	bool LoadWeapon(int32 Slot);
	bool AddWeapon(int32 Slot);
	void Borrow(int32 Slot, int32 From);
	void Mount(int32 Slot);
	void PlaceBody(float Dt, UAnimSequence* Hands, float HandsTime, bool bBusy, float Aim, float Kick);
	bool PlaceFall(float Dt, float Stagger, float Side, float Down);
	bool HasHands(float Reload, bool bCycling);
	const FFieldClips& LoadHands(int32 Slot);
	void UpdateHands(float Dt, float Aim, float Phase, float Kick, bool bCycling, bool bActive);
	void AddKnife(AActor* Owner);
	void Slash(FieldHands::FMoment& Moment);
	void CarryKnife(FieldHands::FMoment& Moment);
	void ShowWeapon();
	void ShowGunClip(UAnimSequence* Clip, float Time);
	void TakeInHand();
	void UpdateHandling(float Aim, float Phase, float Kick, bool bCycling, bool bHands);

	UPROPERTY(Transient)
	TObjectPtr<UFieldPoseDriver> Driver;

	/** Never drawn. Evaluates the standing take for the hands of a moving body. */
	UPROPERTY(Transient)
	TObjectPtr<UFieldPoseDriver> Take;

	UPROPERTY(Transient)
	TObjectPtr<UFieldWeaponDriver> Weapon;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Scope;

	/** In the left hand, only drawn during an attack and in the knife round. */
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Knife;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> KnifeClip;

	// By table row, together with Weapons, Mechanics and Rigs. Empty until LoadWeapon.
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMesh>> ScopeParts;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> Followers;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMesh>> Weapons;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimSequence>> Mechanics;

	TArray<FFieldRig> Rigs;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<UAnimSequence>> Clips;

	FQuat Alignment = FQuat::Identity;
	FQuat GripBasis = FQuat::Identity;
	FFieldBodyState State;
	/** By table row. Filled when a weapon is first taken in hand. */
	UPROPERTY(Transient)
	TArray<FFieldClips> HandClips;
	FFieldAction HandAction;
	FFieldHandState HandState;
	FName ActiveClip;
	float ClipTime = 0.f;
	float MantleTime = 0.f;
	float MantleLeft = 0.f;
	float FreeHand = 0.f;
	float KnifeAge = -1.f;
	float KnifeWeight = 0.f;
	bool bKnifeOnly = false;
	float Carry = 1.f;
	int32 Requested = INDEX_NONE;
	int32 Mounted = INDEX_NONE;
	bool bViewArms = false;
	bool bPlayerOwner = false;
	bool bThroughScope = false;
	bool bSpectated = false;
	bool bHidden = false;
};
