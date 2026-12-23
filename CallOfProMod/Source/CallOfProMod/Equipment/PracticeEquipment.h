#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Equipment/FieldCombat.h"
#include "PracticeEquipment.generated.h"

class APawn;
class UAnimSequence;
class USkeletalMesh;
class USkeletalMeshComponent;
class UFieldView;
class ACallOfProModCharacter;
class AFieldPracticeTarget;

/** Local practice equipment for the solo Field range on Training, Wawa and Crash. */
UCLASS()
class CALLOFPROMOD_API UPracticeEquipment : public UActorComponent
{
	GENERATED_BODY()

public:
	UPracticeEquipment();

	/** Field practice uses FieldTuning IDs. Other modes retain the template loadout. */
	void Equip(int32 WeaponIndex);
	int32 GetEquippedIndex() const { return EquippedIndex; }
	bool IsFieldRange() const;
	bool IsHeritage() const { return bHeritage && !bCrashRange; }
	void ToggleOutfit();
	UFieldView* GetFieldView() const { return View; }
	const FFieldCombat& GetCombat() const { return Combat; }
	void ConfirmHit(APawn& Shooter, const FFieldHitReport& Report) { Combat.ConfirmHit(Shooter, Report); }
	void CancelInput() { Combat.CancelInput(); }
	bool HandleFieldInput(FKey Key, EInputEvent Event);
	virtual void TickComponent(float DeltaSeconds, ELevelTick TickType, FActorComponentTickFunction* Tick) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void OnPawnChanged(APawn* OldPawn, APawn* NewPawn);
	void ClearVisuals();
	void StartRange(APlayerController* PC, ACallOfProModCharacter* Character);
	void ClearRange();
	void DressOperator(APlayerController* PC, ACallOfProModCharacter* Character);
	void ClearOperator();
	FName MovementPose(const ACallOfProModCharacter& Character, float Dt);

	FFieldCombat Combat;
	bool bHeritage = false;
	bool bCrashRange = false;
	bool bInAir = false;
	float LandTime = 0.f;
	TWeakObjectPtr<USkeletalMeshComponent> HiddenBody;

	UPROPERTY(Transient)
	TObjectPtr<UFieldView> View;
	UPROPERTY(Transient)
	TObjectPtr<UFieldView> BodyView;
	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Feet;
	UPROPERTY(Transient)
	TArray<TObjectPtr<AFieldPracticeTarget>> Targets;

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
