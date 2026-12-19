#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/EngineBaseTypes.h"
#include "InputCoreTypes.h"
#include "Equipment/FieldTuning.h"
#include "SearchDestroyCombat.generated.h"

class ACallOfProModCharacter;
class AController;
class ASearchDestroyGameMode;
class UFieldView;

/** Public weapon pose. Timing drives presentation only on clients. */
USTRUCT()
struct FSearchDestroyGunPose
{
	GENERATED_BODY()

	UPROPERTY() int32 Slot = 0;
	UPROPERTY() bool bHeritage = false;
	UPROPERTY() double ReadyAt = 0.;
	UPROPERTY() double ActionStart = 0;
	UPROPERTY() double ActionEnd = 0;
	UPROPERTY() bool bCycling = false;
	UPROPERTY() double WoundAt = -1.;
	UPROPERTY() float WoundSide = 1.f;

	const FieldTuning::FWeaponSpec& Spec() const { return FieldTuning::Spec(Slot); }
};

/** Server-owned magazines per life. Only the owner receives ammo data. */
USTRUCT()
struct FSearchDestroyRifle
{
	GENERATED_BODY()

	FSearchDestroyRifle();
	UPROPERTY() int32 Ammo[6];
	UPROPERTY() int32 Reserve[6];

	bool TryShot(FSearchDestroyGunPose& Pose, double Now);
	void StartReload(FSearchDestroyGunPose& Pose, double Now);
	void Update(FSearchDestroyGunPose& Pose, double Now);
	void Interrupt(FSearchDestroyGunPose& Pose);
	void Select(FSearchDestroyGunPose& Pose, int32 Slot, double Now);
	bool NeedsCycle(int32 Slot) const { return FieldTuning::IsWeapon(Slot) && bCyclePending[Slot]; }

private:
	double NextShot[FieldTuning::WeaponCount] = {};
	bool bCyclePending[FieldTuning::WeaponCount] = {};
	bool bReloadQueued = false;
};

UENUM()
enum class ESearchDestroyGunInput : uint8
{
	Press, Release, Reload, Cancel, Primary, Secondary, Pistol, Shrike, Osprey, ScopedAlder, NextWeapon, Tick
};

/** Installed on the playable character. Inactive outside multiplayer game modes. */
UCLASS()
class USearchDestroyCombat : public UActorComponent
{
	GENERATED_BODY()

public:
	USearchDestroyCombat();
	void EquipForLife(uint8 Weapon, uint8 Outfit);
	bool HandleInput(FKey Key, EInputEvent Event);
	void CancelInput();
	void PlayElimination();
	int32 GetHealth() const;
	int32 GetWeaponIndex() const { return Pose.Slot; }
	int32 GetAmmo() const { return Rifle.Ammo[Pose.Slot]; }
	int32 GetReserve() const { return Rifle.Reserve[Pose.Slot]; }
	bool IsReloading() const { return Pose.ActionEnd > 0 && !Pose.bCycling; }
	float GetHitFeedback() const { return HitFeedback; }
	float GetAim() const { return Aim; }

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* Tick) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UFUNCTION(Server, Reliable)
	void ServerInput(uint32 Round, ESearchDestroyGunInput Input);

	UFUNCTION(NetMulticast, Unreliable)
	void MulticastShot(const FHitResult& Scenery, uint8 ShotSlot);

	UFUNCTION(Client, Unreliable)
	void ClientHit();

	void Wounded(FVector Point);
	void Eliminated(AActor* Victim, AController* InstigatedBy, AActor* Causer);
	UFUNCTION() void OnRep_EliminatedAt();

	void AdvanceWeapon(ACallOfProModCharacter& Shooter, ESearchDestroyGunInput Input);
	void TraceShot(ACallOfProModCharacter& Shooter, ASearchDestroyGameMode& Mode);
	void UpdateHandlingAudio(ACallOfProModCharacter& Character);
	void UpdateView(ACallOfProModCharacter& Character, float Dt);

	UPROPERTY(Replicated)
	FSearchDestroyRifle Rifle;

	UPROPERTY(Replicated)
	FSearchDestroyGunPose Pose;

	// Unpossession detaches the player state before the fall finishes.
	UPROPERTY(ReplicatedUsing=OnRep_EliminatedAt)
	double EliminatedAt = -1.;

	uint32 TriggerRound = 0;
	bool bTriggerDown = false;
	bool bTriggerHeld = false;
	bool bAimHeld = false;
	float Aim = 0.f;
	float BaseFov = 90.f;
	float HitFeedback = 0.f;
	float Kick = 0.f;
	float Stagger = 0.f;
	int32 LastAudioSlot = INDEX_NONE;
	double LastActionEnd = 0.;
	// Local to this viewer and life, retained when the dying pawn loses its player state.
	bool bViewHeritage = false;
	bool bShowingFall = false;
	double FallDistance = 0.;

	UPROPERTY(Transient)
	TObjectPtr<UFieldView> Body;

	UPROPERTY(Transient)
	TObjectPtr<UFieldView> Arms;

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Feet;

	UPROPERTY(Transient)
	TObjectPtr<class UStaticMeshComponent> Flash;
};
