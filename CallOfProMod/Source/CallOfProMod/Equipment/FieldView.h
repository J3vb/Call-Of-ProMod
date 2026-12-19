#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "FieldView.generated.h"

class UAnimSequence;

/** In-place poses. The character movement component owns the camera and capsule. */
UCLASS(Transient)
class UFieldPoseDriver : public USkeletalMeshComponent
{
	GENERATED_BODY()

public:
	void Sample(UAnimSequence* Sequence, float Time, float DeltaSeconds, const FTransform& Adjustment);
	void SetReaction(float Stagger, float Side, float Down);
	virtual void FinalizeBoneTransform() override;

private:
	void ApplyReaction();
	float HitWeight = 0.f;
	float HitSide = 1.f;
	float FallTime = 0.f;
	TArray<FTransform> PreviousPose;
	FTransform Compensation = FTransform::Identity;
	float Blend = 1.f;
};

/** One presentation of a Field operator. The caller owns input, combat state and lifetime. */
UCLASS(Transient)
class CALLOFPROMOD_API UFieldView : public UObject
{
	GENERATED_BODY()

public:
	/** Parent is at the final view for FP, or the operator's feet for a world actor. */
	bool Setup(AActor* Owner, USceneComponent* Parent, bool bFirstPerson, bool bHeritage, int32 Slot);
	void Update(float DeltaSeconds, int32 Slot, float Aim, float Reload, float Kick, FName Motion);
	void UpdateTarget(float DeltaSeconds, int32 Slot, float Stagger, float Side, float Down);
	void Clear();

	USkeletalMeshComponent* GetWeapon() const { return Weapon; }
	USkeletalMeshComponent* GetDriver() const { return Driver; }

private:
	void Mount(int32 Slot);

	UPROPERTY(Transient)
	TObjectPtr<UFieldPoseDriver> Driver;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Weapon;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> Followers;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMesh>> Weapons;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimSequence>> Mechanics;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<UAnimSequence>> Clips;

	FQuat Alignment = FQuat::Identity;
	FName ActiveClip;
	float ClipTime = 0.f;
	int32 Requested = INDEX_NONE;
	int32 Mounted = INDEX_NONE;
	bool bViewArms = false;
};
