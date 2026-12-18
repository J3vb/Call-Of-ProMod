#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "PracticeEquipment.generated.h"

class APawn;
class UAnimSequence;
class USkeletalMesh;
class USkeletalMeshComponent;

/** Owner-only practice visuals. The selection survives a change of pawn. */
UCLASS()
class CALLOFPROMOD_API UPracticeEquipment : public UActorComponent
{
	GENERATED_BODY()

public:
	UPracticeEquipment();

	/** 0 rifle, 1 launcher, 2 pistol, 3 unarmed. */
	void Equip(int32 WeaponIndex);
	int32 GetEquippedIndex() const { return EquippedIndex; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void OnPawnChanged(APawn* OldPawn, APawn* NewPawn);
	void ClearVisuals();

	UPROPERTY()
	TArray<TObjectPtr<USkeletalMesh>> WeaponMeshes;

	UPROPERTY()
	TObjectPtr<UAnimSequence> RiflePose;

	UPROPERTY()
	TObjectPtr<UAnimSequence> PistolPose;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Arms;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Weapon;

	TWeakObjectPtr<USkeletalMeshComponent> HiddenMesh;
	int32 EquippedIndex = 3;
};
