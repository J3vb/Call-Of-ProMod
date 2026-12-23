#pragma once

#include "CoreMinimal.h"
#include "Engine/EngineBaseTypes.h"
#include "Equipment/FieldTuning.h"
#include "InputCoreTypes.h"

class APawn;
class APlayerController;
class UCameraComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;
struct FFieldHitReport;
struct FHitResult;

/** Local practice session. No client-side ammo or hit decisions in network play. */
struct FFieldCombat
{
	FFieldCombat()
	{
		for (int32 I = 0; I < FieldTuning::WeaponCount; ++I)
			Magazines[I] = { FieldTuning::Spec(I).Capacity, FieldTuning::Reserve(I) };
	}

	void Tick(APlayerController* PC, float DeltaSeconds, int32 Slot, bool bEnabled);
	void Input(FKey Key, EInputEvent Event);
	void CancelInput();
	void SetWeapon(USkeletalMeshComponent* Gun);
	void Reset(APlayerController* PC);
	/** Marker and sound for the damage of one shot or grenade. */
	void ConfirmHit(APawn& Shooter, const FFieldHitReport& Report);

	// Unit interval values drive the presentation. Reload also plays the Alder bolt.
	float Aim = 0.f;
	float Reload = 0.f;
	float Kick = 0.f;
	float HitFeedback = 0.f;
	bool bHitKill = false;
	bool bCycling = false;
	bool bEmptyReload = false;
	int32 Ammo = 0;
	int32 Reserve = 0;
	int32 ShotCount = 0;
	int32 HitCount = 0;

	/** Single rounds in the running reload, or one for a magazine. */
	int32 GetLoads() const { return FMath::Max(1, Loads); }

private:
	struct FMagazine
	{
		int32 Loaded;
		int32 Spare;
		bool bNeedsCycle = false;
	};

	FMagazine Magazines[FieldTuning::WeaponCount];
	int32 Current = INDEX_NONE;
	float RaiseTime = 0.f;
	float Cooldown = 0.f;
	float RecoilPitch = 0.f;
	float PulseTime = 0.f;
	int32 Burst = 0;
	float ReloadAge = 0.f;
	// Transfers of the running reload: one magazine or a number of single rounds.
	int32 Loads = 0;
	int32 Loaded = 0;
	bool bTriggerDown = false;
	bool bPressed = false;
	bool bAimDown = false;
	bool bReloadRequested = false;
	bool bRaiseSound = false;
	bool bSwitchSound = false;

	float BaseFOV = 90.f;
	TWeakObjectPtr<UCameraComponent> Camera;
	TWeakObjectPtr<USkeletalMeshComponent> ViewWeapon;
	TWeakObjectPtr<UStaticMeshComponent> Flash;
	TWeakObjectPtr<UStaticMeshComponent> Impact;

	void Fire(APlayerController& PC);
	void ChangeRecoil(APlayerController& PC, float Offset);
	void ClearView(APlayerController* PC);
	void ShowEffects(APlayerController& PC, const FHitResult& Hit);
};
