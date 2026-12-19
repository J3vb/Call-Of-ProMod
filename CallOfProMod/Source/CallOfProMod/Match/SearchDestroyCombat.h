#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/EngineBaseTypes.h"
#include "InputCoreTypes.h"
#include "Match/SearchDestroyDamage.h"
#include "SearchDestroyCombat.generated.h"

class ACallOfProModCharacter;
class ASearchDestroyGameMode;
class UFieldView;

/** Per-pawn server health until the shared Field health component is installed. */
USTRUCT()
struct FSearchDestroyLife
{
	GENERATED_BODY()

	UPROPERTY() int32 Health = 100;
	void Apply(int32 Amount, double Now);
	void Recover(double Now);

private:
	double RecoverAt = 0.;
	bool bCritical = false;
};

/** Public weapon pose. Timing drives presentation only on clients. */
USTRUCT()
struct FSearchDestroyGunPose
{
	GENERATED_BODY()

	UPROPERTY() int32 Slot = 0;
	UPROPERTY() bool bHeritage = false;
	UPROPERTY() double ActionStart = 0;
	UPROPERTY() double ActionEnd = 0;
	UPROPERTY() bool bCycling = false;
};

/** Two server-owned magazines per life. Only the owner receives ammo data. */
USTRUCT()
struct FSearchDestroyRifle
{
	GENERATED_BODY()

	UPROPERTY() int32 Ammo[2] = {SearchDestroyDamage::Kestrel.Capacity, SearchDestroyDamage::Alder.Capacity};
	UPROPERTY() int32 Reserve[2] = {120, 30};

	bool TryShot(FSearchDestroyGunPose& Pose, double Now);
	void StartReload(FSearchDestroyGunPose& Pose, double Now);
	void Update(FSearchDestroyGunPose& Pose, double Now);
	void Interrupt(FSearchDestroyGunPose& Pose);
	void Select(FSearchDestroyGunPose& Pose, int32 Slot, double Now);
	bool NeedsCycle() const { return bBoltPending; }

private:
	double NextShot = 0;
	double ReadyAt = 0;
	bool bBoltPending = false;
	bool bReloadQueued = false;
};

UENUM()
enum class ESearchDestroyGunInput : uint8 { Press, Release, Reload, Cancel, Primary, Secondary, Tick };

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
	int32 GetHealth() const { return Life.Health; }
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
	void MulticastShot();

	UFUNCTION(Client, Unreliable)
	void ClientHit();

	void AdvanceWeapon(ACallOfProModCharacter& Shooter, ESearchDestroyGunInput Input);
	void TraceShot(ACallOfProModCharacter& Shooter, ASearchDestroyGameMode& Mode);
	void UpdateView(ACallOfProModCharacter& Character, float Dt);

	UPROPERTY(Replicated)
	FSearchDestroyRifle Rifle;

	UPROPERTY(Replicated)
	FSearchDestroyGunPose Pose;

	UPROPERTY(Replicated)
	FSearchDestroyLife Life;

	uint32 TriggerRound = 0;
	bool bTriggerHeld = false;
	bool bAimHeld = false;
	float Aim = 0.f;
	float BaseFov = 90.f;
	float HitFeedback = 0.f;
	float Kick = 0.f;

	UPROPERTY(Transient)
	TObjectPtr<UFieldView> Body;

	UPROPERTY(Transient)
	TObjectPtr<UFieldView> Arms;

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Feet;

	UPROPERTY(Transient)
	TObjectPtr<class UStaticMeshComponent> Flash;
};
