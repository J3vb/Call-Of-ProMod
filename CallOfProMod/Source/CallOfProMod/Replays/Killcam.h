#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldHands.h"
#include "Equipment/FieldStride.h"
#include "Subsystems/WorldSubsystem.h"
#include "Killcam.generated.h"

class APlayerController;
class ASearchDestroyGameState;
class UFieldView;
struct FMinimalViewInfo;

namespace ProMod
{
/** One player as this screen could have shown them. Nothing in it comes from a new message of the server. */
struct FKillcamMoment
{
	double Time = 0.;
	uint32 Life = 0; // The body on this PC. A respawn brings another one.
	FTransform Feet = FTransform::Identity; // The root of the world body.
	FVector Eye = FVector::ZeroVector;
	FRotator View = FRotator::ZeroRotator;
	float Fov = 90.f;

	int32 Weapon = 0;
	uint8 Faction = 0;
	uint8 Class = 0;
	float Aim = 0.f;
	float Reload = 0.f;
	float Kick = 0.f;
	float ViewKick = 0.f;
	bool bCycling = false;
	FFieldAction Action;

	FName Motion;
	FFieldGait Gait;
	float AimPitch = 0.f;
	float CrouchLean = 0.f;
	float ProneLean = 0.f;
	double Knife = -1.; // Seconds since the start of an attack, or below zero.
	float Swing = 0.f;
	float Room = 1.f;
};

/** The last seconds of one life. */
struct CALLOFPROMOD_API FKillcamTrack
{
	static constexpr double Seconds = 7.;
	static constexpr double Step = 1. / 30.;
	/** More than UKillcam::Lag ever is. */
	static constexpr double LongestLag = 7.5;

	/** Another life drops everything before it. A stall of this PC does not, and the picture glides over it. */
	void Add(const FKillcamMoment& Moment);
	/** A shot keeps its own time: it can come after the last pose of the victim, or between two poses. */
	void Fire(double Time) { Shots.Add(Time); }
	/** The last shot up to that time, or below zero. */
	double LastShot(double Until) const;
	bool IsDue(double Now) const { return Moments.IsEmpty() || Now < Moments.Last().Time || Now - Moments.Last().Time >= Step * .9; }
	/** The pose at that time, held at both ends. False while empty. */
	bool Read(double Time, FKillcamMoment& Out) const;
	bool IsEmpty() const { return Moments.IsEmpty(); }
	double First() const { return Moments[0].Time; }
	double Last() const { return Moments.Last().Time; }
	int32 Num() const { return Moments.Num(); }

private:
	TArray<FKillcamMoment> Moments;
	TArray<double> Shots;
};
}

/**
 * Shows a dead player the last seconds through the eyes of the killer. Standard rules only.
 * The picture has two figures, the killer's arms and the victim, and the smoke of that moment. It stops at the death. Everything that came
 * into the map during the match stays hidden, so it tells nothing about what happens now. The sound and the
 * view that the server knows stay those of the live spectator.
 */
UCLASS()
class UKillcam final : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override;
	virtual void Deinitialize() override;

	/** The killcam that is on the screen of this world, or null. */
	static UKillcam* Showing(const UObject* Context);
	/** How many seconds the picture lags behind the match, or zero without a killcam. */
	static double Lag(const UObject* Context);
	/** The record of this player, or null where nothing is recorded. */
	static ProMod::FKillcamTrack* Track(const UObject* Context, uint32 Slot);
	/** Where to record the pose of this player now, or null. */
	static ProMod::FKillcamTrack* Recorder(const UObject* Context, uint32 Slot);

	void Skip() { Stop(); }
	/** Replaces the live view and remembers it. */
	void ApplyCamera(FMinimalViewInfo& View);
	FVector GetLiveLocation() const { return LiveLocation; }
	FRotator GetLiveRotation() const { return LiveRotation; }

	const FString& GetKiller() const { return KillerName; }
	uint32 GetKillerSlot() const { return KillerSlot; }
	uint8 GetCause() const { return Cause; }
	int32 GetWeapon() const { return Shown.Weapon; }
	float GetAim() const { return Shown.Aim; }

protected:
	virtual bool DoesSupportWorldType(EWorldType::Type Type) const override;

private:
	void FindDeath(const ASearchDestroyGameState& State, APlayerController& PC, bool bAlive);
	bool Begin(const ASearchDestroyGameState& State, APlayerController& PC);
	void Advance(APlayerController& PC, float DeltaSeconds);
	void Shoot();
	void HideLive(APlayerController& PC);
	void ShowLive();
	void Stop();

	ProMod::FKillcamTrack Tracks[10];
	// Copies, because both players can start a new life in the meantime.
	ProMod::FKillcamTrack KillerTrack;
	ProMod::FKillcamTrack VictimTrack;
	ProMod::FKillcamMoment Shown;

	UPROPERTY(Transient)
	TObjectPtr<UFieldView> Arms;

	UPROPERTY(Transient)
	TObjectPtr<UFieldView> Victim;

	UPROPERTY(Transient)
	TObjectPtr<AActor> Stage;

	TWeakObjectPtr<class UFieldFlash> Flash; // On the weapon of the arms.

	TWeakObjectPtr<APlayerController> Viewer;
	TArray<TWeakObjectPtr<AActor>> Hidden; // Actors of this PC alone, to show again afterwards.
	FString KillerName;
	uint32 KillerSlot = 0;
	uint32 VictimSlot = 0;
	uint8 Cause = 0;
	double HandledAt = -1.; // Server time of the last own death that was looked at.
	double DiedAt = -1.; // Local time of a death that still waits for its killcam.
	double Playhead = 0.;
	double ShownShot = 0.; // The time of the last shot that the picture showed.
	double End = 0.;
	double EyeLift = 0.;
	float LensScale = 1.f;
	bool bLens = false;
	bool bPlaying = false;
	bool bFell = false;
	FVector LiveLocation = FVector::ZeroVector;
	FRotator LiveRotation = FRotator::ZeroRotator;
};
