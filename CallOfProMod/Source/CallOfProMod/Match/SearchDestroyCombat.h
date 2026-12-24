#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/EngineBaseTypes.h"
#include "Engine/NetSerialization.h"
#include "InputCoreTypes.h"
#include "Equipment/FieldHandling.h"
#include "Equipment/FieldHitbox.h"
#include "Equipment/FieldStride.h"
#include "Equipment/FieldTuning.h"
#include "SearchDestroyCombat.generated.h"

class ACallOfProModCharacter;
class AController;
class ASearchDestroyGameMode;
class UFieldPoseDriver;
class UFieldView;
class UPrimitiveComponent;
struct FHitResult;

/** Public weapon pose. Timing drives presentation only on clients. */
USTRUCT()
struct FSearchDestroyGunPose
{
	GENERATED_BODY()

	UPROPERTY() int32 Slot = 0;
	UPROPERTY() uint8 Faction = 0; // A row of FieldFaction.
	UPROPERTY() uint8 Class = 0; // Headgear only.
	UPROPERTY() double ReadyAt = 0.;
	UPROPERTY() double ActionStart = 0;
	UPROPERTY() double ActionEnd = 0;
	UPROPERTY() bool bCycling = false;
	UPROPERTY() bool bEmptyReload = false;
	UPROPERTY() double WoundAt = -1.;
	UPROPERTY() float WoundSide = 1.f;
	UPROPERTY() float WoundYaw = 0.f;
	UPROPERTY() bool bAiming = false;
	UPROPERTY() bool bProMod = false;
	UPROPERTY() double MeleeAt = -1.;

	const FieldTuning::FWeaponSpec& Spec() const { return FieldTuning::Spec(Slot, bProMod); }
};

/** Server-owned magazines per life. Only the owner receives ammo data. */
USTRUCT()
struct FSearchDestroyRifle
{
	GENERATED_BODY()

	FSearchDestroyRifle();
	UPROPERTY() int32 Ammo[50];
	UPROPERTY() int32 Reserve[50];

	void Fill(bool bProMod);
	/** Held is the length of this frame while the weapon keeps firing, otherwise zero. The last round of a burst pauses. */
	bool TryShot(FSearchDestroyGunPose& Pose, double Now, double Held = 0., bool bPause = false);
	void StartReload(FSearchDestroyGunPose& Pose, double Now);
	/** Stop loading single rounds after the one in hand. */
	void EndReload(FSearchDestroyGunPose& Pose, double Now);
	void Update(FSearchDestroyGunPose& Pose, double Now);
	void Interrupt(FSearchDestroyGunPose& Pose);
	void Select(FSearchDestroyGunPose& Pose, int32 Slot, double Now);
	bool NeedsCycle(int32 Slot) const { return FieldTuning::IsWeapon(Slot) && bCyclePending[Slot]; }

private:
	double NextShot[FieldTuning::WeaponCount] = {};
	bool bCyclePending[FieldTuning::WeaponCount] = {};
	bool bReloadQueued = false;
	// Transfers of the running reload: one magazine or a number of single rounds.
	int32 Loads = 0;
	int32 Loaded = 0;
};

/** One finger on the trigger, used by the server and by the owner that predicts its own shots. */
struct FSearchDestroyTrigger
{
	/** Returns false while the trigger is still down, so a held button is never a second click. */
	bool Press(double Now);
	void Release();
	/** Forget the pull. The button has to come up before the next one. */
	void Drop();
	/** Keep a held click alive while the weapon is lowered. */
	void Delay(double Now);
	void Fired(const FieldTuning::FWeaponSpec& Spec);
	void Stop();
	/** Held on an automatic weapon, or halfway a burst that no longer needs the finger. */
	bool Continues(const FieldTuning::FWeaponSpec& Spec) const { return Burst > 0 || (bHeld && Spec.bAutomatic); }
	bool Wants(double Now, const FieldTuning::FWeaponSpec& Spec) const { return Now <= ClickUntil || Continues(Spec); }
	/** The next round ends a burst. */
	bool Pauses() const { return Burst == 1; }

private:
	double ClickUntil = -1.;
	// Rounds that still follow from the last pull.
	int32 Burst = 0;
	bool bDown = false;
	bool bHeld = false;
};

/** Shots that the owner already showed before the server confirmed them. */
struct FSearchDestroyPrediction
{
	void Reset(int32 Ammo);
	/** The replicated magazine also confirms shots whose report got lost. */
	void Update(double Now, int32 Ammo);
	void Shot(double Now);
	/** One server report. Returns true if that shot was already shown. */
	bool Report();
	/** Rounds that the owner may still show. */
	int32 Left() const { return Magazine - Unpaid.Num(); }

private:
	TArray<double, TInlineAllocator<8>> Unreported;
	TArray<double, TInlineAllocator<8>> Unpaid;
	int32 Magazine = 0;
};

UENUM()
enum class ESearchDestroyGunInput : uint8
{
	Press, Release, Reload, Cancel, Primary, Secondary, Pistol, Shrike, Osprey, ScopedAlder, NextWeapon,
	AimDown, AimUp, Melee, Tick
};

/** Where the owner looked at the moment of an input. A request, like the movement rotation. */
USTRUCT()
struct FSearchDestroyView
{
	GENERATED_BODY()

	UPROPERTY() uint16 Pitch = 0;
	UPROPERTY() uint16 Yaw = 0;

	static FSearchDestroyView Pack(const FRotator& View);
	FRotator Unpack() const;
};

/** The public contact of one shot, with the way out of that wall or prop. Carries no victim and nothing further. */
USTRUCT()
struct FSearchDestroyImpact
{
	GENERATED_BODY()

	UPROPERTY() TObjectPtr<UPrimitiveComponent> Surface;
	UPROPERTY() FVector_NetQuantize10 Point = FVector::ZeroVector;
	UPROPERTY() FVector_NetQuantizeNormal Direction = FVector::ZeroVector;
	UPROPERTY() int32 Item = INDEX_NONE;
	/** The far side of Surface, when the bullet came out of it. */
	UPROPERTY() bool bThrough = false;
	UPROPERTY() FVector_NetQuantize10 Exit = FVector::ZeroVector;

	FHitResult ToHit() const;
	FHitResult ToExit() const;
};

struct FFieldHitReport;

/** Installed on the playable character. Inactive outside multiplayer game modes. */
UCLASS()
class USearchDestroyCombat : public UActorComponent
{
	GENERATED_BODY()

public:
	USearchDestroyCombat();
	/** The number keys return to these two weapons where the rules hand out a class. */
	void EquipForLife(uint8 Weapon, uint8 Faction, uint8 Sidearm = FieldWeapon::Harrier);
	bool HandleInput(FKey Key, EInputEvent Event);
	void CancelInput();
	void PlayElimination();
	int32 GetHealth() const;
	int32 GetWeaponIndex() const { return Pose.Slot; }
	int32 GetClassId() const { return Pose.Class; }
	int32 GetAmmo() const { return Rifle.Ammo[Pose.Slot]; }
	int32 GetReserve() const { return Rifle.Reserve[Pose.Slot]; }
	bool IsReloading() const { return Pose.ActionEnd > 0 && !Pose.bCycling; }
	bool IsEliminated() const { return EliminatedAt >= 0.; }
	/** Server time of the last wound of this life, or below zero. Everybody sees the reaction to it. */
	double GetWoundAt() const { return Pose.WoundAt; }
	bool IsStriking() const;
	/** The attack as this player sees it, from 0 at rest to 1 at full stretch. */
	float GetSwing() const;
	/** The body that other players see, or null while there is none. */
	UFieldPoseDriver* GetBody() const;
	const FFieldGait& GetGait() const { return LastGait; }
	/** The first person arms on this machine: of the own soldier, or of the teammate that a dead player watches. */
	UFieldPoseDriver* GetArms() const;
	bool IsWatched() const { return bWatched; }
	uint8 GetFaction() const { return Pose.Faction; }
	/** Runs from 1 to 0 after a hit that the server confirmed. */
	float GetHitFeedback() const { return HitFeedback; }
	/** The confirmed hit was a kill. ProMod never tells the two apart. */
	bool IsHitKill() const { return bHitKill; }
	/** Server only. Tells the owner about the damage of one shot, attack or grenade. */
	void ConfirmHit(const FFieldHitReport& Report);
	float GetAim() const { return Aim; }
	/** Half angle of the current hip spread in degrees, for the reticle. */
	float GetSpread() const;

	/** Server only. The body at that many seconds ago, or false if it cannot be hit. */
	bool GetHitPose(double SecondsAgo, FieldHitbox::FPose& Out) const;
	/** How far in the past this shooter sees everyone else, in seconds. */
	static double ShotDelay(const APawn& Shooter);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* Tick) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UFUNCTION(Server, Reliable)
	void ServerInput(uint32 Round, ESearchDestroyGunInput Input, FSearchDestroyView View);

	UFUNCTION(NetMulticast, Unreliable)
	void MulticastShot(const FSearchDestroyImpact& Impact, uint8 ShotSlot);

	UFUNCTION(Client, Reliable)
	void ClientHit(bool bKill);

	void Wounded(FVector Point);
	void Eliminated(AActor* Victim, AController* InstigatedBy, AActor* Causer);
	UFUNCTION() void Landed(const FHitResult& Hit);
	UFUNCTION() void OnRep_EliminatedAt();

	void AdvanceWeapon(ACallOfProModCharacter& Shooter, ESearchDestroyGunInput Input, const FRotator& View, double Dt = 0.);
	void TraceShot(ACallOfProModCharacter& Shooter, ASearchDestroyGameMode& Mode, const FRotator& View);
	void Strike(ACallOfProModCharacter& Attacker, const FRotator& View);
	void StartSwing(ACallOfProModCharacter& Attacker);
	void SendInput(ESearchDestroyGunInput Input);
	void PredictShot(ACallOfProModCharacter& Shooter, double Dt);
	void PlayShot(ACallOfProModCharacter& Shooter, int32 Slot);
	int32 PickWeapon(ESearchDestroyGunInput Input) const;
	void UpdateHandling(ACallOfProModCharacter& Character, float Dt);
	bool IsRaised(double Now) const { return Now >= SprintedAt + FieldTuning::SprintRaise(Pose.bProMod); }
	/** Alive in a live round with free hands. */
	bool CanAct(const ACallOfProModCharacter& Character) const;
	bool IsWeaponReady(const ACallOfProModCharacter& Shooter) const;
	/** A sprint or a climb over an obstacle lowers the weapon. In ProMod a ladder needs both hands. */
	bool IsWeaponDown(const ACallOfProModCharacter& Shooter) const;
	FieldHitbox::FPose BuildHitPose(const ACallOfProModCharacter& Character) const;
	void UpdateHandlingAudio(ACallOfProModCharacter& Character);
	void UpdateView(ACallOfProModCharacter& Character, float Dt);
	void DropArms(ACallOfProModCharacter& Character);

	UPROPERTY(Replicated)
	FSearchDestroyRifle Rifle;

	UPROPERTY(Replicated)
	FSearchDestroyGunPose Pose;

	// Unpossession detaches the player state before the fall finishes.
	UPROPERTY(ReplicatedUsing=OnRep_EliminatedAt)
	double EliminatedAt = -1.;

	// Server only.
	uint8 IssuedWeapon = FieldWeapon::Kestrel;
	uint8 IssuedSidearm = FieldWeapon::Harrier;
	bool bClassKit = false; // Server only. The number keys hold the two weapons of a class.
	uint32 TriggerRound = 0;
	FSearchDestroyTrigger Trigger;
	bool bAimHeld = false;
	double SprintedAt = -1.;
	double PendingDrop = 0.;
	float RushTime = 0.f;
	FFieldSpread Spread;
	FFieldRecoil Recoil;

	// The server report of a shot that this owner already showed only adds the impact.
	FSearchDestroyPrediction Predicted;
	int32 EchoSlot = INDEX_NONE;
	double NextEcho = 0.;
	double PredictAfter = 0.;
	// Local start of the visible knife attack and the last one the server reported.
	double SwingAt = -1.;
	double LastMelee = -1.;

	// Resolved body shapes. The server also remembers them for delayed shooters.
	FieldHitbox::FMotion HitMotion;
	FieldHitbox::FHistory HitHistory;
	float CrouchLean = 0.f;
	float ProneLean = 0.f;
	float Work = 0.f; // Share of the pose at the case.
	float WorkTurn = 0.f; // Degrees from the view to the case.
	float WorkBack = 0.f; // Distance behind the capsule, so that the hands reach a case under the feet.
	float Aim = 0.f;
	float BaseFov = 90.f;
	float HitFeedback = 0.f;
	bool bHitKill = false;
	float Kick = 0.f;
	float Stagger = 0.f;
	int32 LastAudioSlot = INDEX_NONE;
	double LastActionStart = 0.;
	double LastActionEnd = 0.;
	// Local to this viewer and life, retained when the dying pawn loses its player state.
	bool bShowingFall = false;
	bool bOwnFall = false;
	bool bLimpTried = false;
	bool bLimp = false;
	// The local player is dead and looks through the eyes of this soldier.
	bool bWatched = false;
	FFieldGait LastGait;
	double FallDistance = 0.;
	int32 ShownClass = INDEX_NONE;

	UPROPERTY(Transient)
	TObjectPtr<UFieldView> Body;

	UPROPERTY(Transient)
	TObjectPtr<UFieldView> Arms;

	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> Feet;

	UPROPERTY(Transient)
	TObjectPtr<class UFieldFlash> Flash;
};
