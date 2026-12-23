#pragma once

#include "Components/StaticMeshComponent.h"
#include "CoreMinimal.h"
#include "FieldFlash.generated.h"

class UPointLightComponent;
class USkeletalMeshComponent;

/** The flame at the muzzle of one weapon, with a short light for whatever is right next to it. */
UCLASS()
class UFieldFlash final : public UStaticMeshComponent
{
	GENERATED_BODY()

public:
	static constexpr float Seconds = .05f;
	/** The light stops here, so a wall further away never lights up. */
	static constexpr float LightReach = 220.f;
	static constexpr const TCHAR* MaterialPackage = TEXT("/Game/ProMod/Weapons/Field/Flash/M_FieldFlash");

	UFieldFlash();
	/** Null without a renderer, without the material or without a muzzle on the model. */
	static UFieldFlash* Build(USkeletalMeshComponent* Gun, bool bFirstPerson, bool bOnlyOwner);
	/** Sights are just above the flame, so raised sights make it smaller. */
	void Fire(int32 Slot, float Aim);
	void Stop();
	bool IsBurning() const { return Strength > 0.f; }

	virtual void TickComponent(float DeltaSeconds, ELevelTick TickType, FActorComponentTickFunction* Tick) override;
	virtual void OnComponentDestroyed(bool bDestroyingHierarchy) override;

private:
	void Show(float Amount);
	void PlaceLight();

	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(Transient)
	TObjectPtr<class UMaterialInstanceDynamic> Look;
	float Strength = 0.f;
	float Dim = 1.f;
	float Age = 0.f;
	bool bFresh = false;
};
