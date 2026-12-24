#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldWeapons.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "Match/FieldScore.h"
#include "Match/MatchSnapshot.h"
#include "SearchDestroyState.generated.h"

class AObjectiveCase;
struct FMinimalViewInfo;

UENUM()
enum class EFieldMode : uint8 { SearchDestroy, TeamDeathmatch, Duel, FreeForAll };

// Fixed stable slots allow one public alive mask. No player positions or interaction owners.
USTRUCT()
struct FSearchDestroyRound
{
	GENERATED_BODY()

	UPROPERTY() uint8 Round = 0;
	UPROPERTY() uint8 Phase = 0;
	UPROPERTY() uint8 Site = 0;
	UPROPERTY() uint8 Winner = 0;
	UPROPERTY() uint8 WinnerId = 0;
	UPROPERTY() TArray<uint8> Kills;
	UPROPERTY() uint8 Result = 0;
	UPROPERTY() uint8 Attackers = 0;
	UPROPERTY() uint8 BlueScore = 0;
	UPROPERTY() uint8 OrangeScore = 0;
	UPROPERTY() uint16 Alive = 0;
	UPROPERTY() double Deadline = 0.;
};

// One line of the public kill list. Names stay readable after a player leaves.
USTRUCT()
struct FFieldKill
{
	GENERATED_BODY()

	// Any other cause is a slot of the weapon table.
	static constexpr uint8 Knife = 253;
	static constexpr uint8 Grenade = 254;
	static constexpr uint8 Fall = 255;

	UPROPERTY() FString Killer; // Empty when nobody else caused it.
	UPROPERTY() FString Victim;
	UPROPERTY() uint8 KillerSlot = 0;
	UPROPERTY() uint8 VictimSlot = 0;
	UPROPERTY() uint8 Cause = Fall;
	UPROPERTY() double At = 0.;

	/** One until the last half second, then down to zero. */
	float Alpha(double Now) const { return float(FMath::Clamp((At + Seconds - Now) / .5, 0., 1.)); }
	static constexpr double Seconds = 6.;
};

UCLASS()
class ASearchDestroyGameState : public AGameStateBase
{
	GENERATED_BODY()

public:
	void UpdateCasePresentation(APlayerController& Viewer);
	void ApplyCaseCamera(FMinimalViewInfo& View) const;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	/** In a demo, the clock of the recorded match. The engine's average is wrong after a pause or a jump. */
	virtual double GetServerWorldTimeSeconds() const override;
	ProMod::FMatchSnapshot Snapshot() const;
	static constexpr double IntermissionSeconds = 5.;
	bool HasTeams() const { return Mode == EFieldMode::SearchDestroy || Mode == EFieldMode::TeamDeathmatch; }
	bool IsBetweenRounds() const;
	// Nobody moves or shoots before a competitive round goes live.
	bool IsFrozen() const { return ProMod::EMatchPhase(Status.Phase) == ProMod::EMatchPhase::Strategy; }
	int32 GetRound() const { return Status.Round; }
	int32 TimeoutSeconds() const;
	// Only the knife works. Play before round one of a competitive match, without a score.
	bool IsKnifeRound() const { return ProMod::EMatchPhase(Status.Phase) == ProMod::EMatchPhase::Knife; }
	// Whole seconds left to pick a side after the knife round.
	int32 SideSeconds() const;
	// Whole seconds until the scheduled start or next match, or INDEX_NONE without a schedule.
	int32 SecondsToStart() const;
	bool IsCaseViewActive() const { return bCaseView; }
	bool CanSeeCarrier(const APawn* Observer, const APawn* Carrier, uint8 Site) const;
	/** Any part of the body in view, so that nobody shoots at a standing player who really kneels. */
	bool CanSeeWorker(const APawn* Observer, const APawn* Worker) const;
	bool CanReach(const APawn* Pawn, FVector Floor, float Radius) const;
	/** The case that a player works on, as far as the local viewer may know. */
	bool FindCaseWork(const APawn& Pawn, FVector& Floor) const;
	void Publish(const ProMod::FMatchSnapshot& View, FVector CaseFloor);
	void AddKill(const class ASearchDestroyPlayerState* Killer, const ASearchDestroyPlayerState& Victim, uint8 Cause);

	UPROPERTY(Replicated) bool bPractice = false;
	UPROPERTY(Replicated) bool bProMod = false;
	UPROPERTY(Replicated) EFieldMode Mode = EFieldMode::SearchDestroy;
	// The factions of both sides, a row of FieldFaction::Pairings. Fixed for the whole match.
	UPROPERTY(Replicated) uint8 Pairing = 0;
	// Time of day and weather, a row of FieldWeather. Always the day in ProMod.
	UPROPERTY(ReplicatedUsing=OnRep_Weather) uint8 Weather = 0;
	UPROPERTY(Replicated) FVector SiteA = FVector::ZeroVector;
	UPROPERTY(Replicated) FVector SiteB = FVector::ZeroVector;
	// Freeze individual standings when players can still leave the final board.
	UPROPERTY(Replicated) TArray<FString> FinalNames;
	UPROPERTY(Replicated) TArray<int32> FinalDeaths;
	UPROPERTY(Replicated) TArray<int32> FinalScores;
	UPROPERTY(Replicated) TArray<int32> FinalAssists;
	UPROPERTY(Replicated) double StartsAt = 0.;
	// Play waits for every player to ready up. True during a warm-up, half time and a timeout.
	UPROPERTY(Replicated) bool bPaused = false;
	UPROPERTY(Replicated) double TimeoutEnds = 0.;
	UPROPERTY(Replicated) uint8 TimeoutTeam = 0; // The caller of the current or next timeout, 1 Blue or 2 Orange.
	UPROPERTY(Replicated) uint8 Timeouts = 0; // Teams with a timeout left in this half, one bit each.
	UPROPERTY(Replicated) bool bDropped = false;
	UPROPERTY(Replicated) FVector CaseLocation = FVector::ZeroVector;
	static constexpr int32 KillLines = 4;
	UPROPERTY(Replicated) TArray<FFieldKill> Kills; // Oldest first, at most KillLines.

private:
	UFUNCTION() void OnRep_Weather();
	UPROPERTY(Replicated) FSearchDestroyRound Status;
	UPROPERTY(Transient) TObjectPtr<AObjectiveCase> CaseVisual;
	bool bCaseView = false;
};

// Replicate a running total and its original deadline, never a stream of deltas.
USTRUCT()
struct FFieldScorePopup
{
	GENERATED_BODY()

	void Add(int32 Points, double Now);
	int32 Read(double Now, float& OutAlpha) const;

private:
	UPROPERTY() int32 Total = 0;
	UPROPERTY() double ExpiresAt = 0.;
};

UCLASS()
class ASearchDestroyPlayerState : public APlayerState
{
	GENERATED_BODY()

public:
	ASearchDestroyPlayerState();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	bool IsBlue() const { return Slot >= 1 && Slot <= ProMod::PlayersPerTeam; }
	int32 ScorePopup(float& OutAlpha) const;
	float HoldProgress() const;
	void PublishPrivate(const ProMod::FMatchSnapshot& View);
	int32 ClassCount(uint8 Id) const;
	static bool ClassAvailable(uint8 Id);
	static int32 TeamLimit(uint8 Id)
	{
		switch (Id)
		{
		case 0: return ProMod::PlayersPerTeam;
		case 1: return 2;
		case 2: case 3: return 1;
		default: return 0;
		}
	}
	bool CanSelectClass(uint8 Id) const;
	/** Server only. The weapon this player carries in a class. */
	uint8 ClassArm(uint8 Id) const;
	UFUNCTION(Server, Reliable) void RequestClass(uint8 Id);
	/** The weapon for one class and the sidearm for all of them. */
	UFUNCTION(Server, Reliable) void RequestArms(uint8 Id, uint8 Weapon, uint8 Sidearm);
	/** Standard only. A weapon of the own loadout instead of a class. */
	UFUNCTION(Server, Reliable) void RequestLoadout(uint8 Weapon, uint8 Outfit);
	// 0 is automatic, 1 Blue, 2 Orange. Joins a team and also changes it later.
	UFUNCTION(Server, Reliable) void RequestTeam(uint8 Team);
	UFUNCTION(Server, Reliable) void RequestTimeout();
	// One smoke instead of one flash.
	UFUNCTION(Server, Reliable) void RequestSpecial(bool bSmoke);

	// Set in team modes until the first seat. Slot stays zero during that time.
	UPROPERTY(Replicated) bool bPickTeam = false;
	// The team without a free seat for the latest request, or zero.
	UPROPERTY(Replicated) uint8 RefusedTeam = 0;
	UPROPERTY(Replicated) uint8 SelectedClass = 255; // 255 is no choice yet in ProMod and the own loadout in standard play.
	UPROPERTY(Replicated) bool bReadyForSpawn = false;
	UPROPERTY(Replicated) bool bReadyUp = false; // Meaningful during a pause only.
	UPROPERTY(Replicated) bool bClassRejected = false;
	uint8 NextWeapon = 0;
	uint8 NextSidearm = FieldWeapon::Harrier;
	uint8 NextOutfit = 0; // The side whose uniform to wear without teams, 0 Blue or 1 Orange.
	bool bNextSmoke = false;
	uint8 ClassArms[FieldTuning::ClassCount] = { 255, 255, 255, 255 }; // 255 is the default of the class.
	double LoadoutDeadline = 0.;
	double NextTeamChange = 0.;
	uint8 LifeClass = 255; // The class of the current pawn. SelectedClass can already name the next one.

	// Local, never replicated: the last shot this PC was told about, for the radar.
	FVector ShotFrom = FVector::ZeroVector;
	double ShotSeen = -100.;

	UPROPERTY(Replicated) uint32 Slot = 0;
	UPROPERTY(Replicated) int32 Kills = 0;
	UPROPERTY(Replicated) int32 Assists = 0;
	UPROPERTY(Replicated) int32 Deaths = 0;
	// Before arming, only a viewer with a clear server sight line gets a prop.
	UPROPERTY(Replicated) uint8 VisibleCarrier = 0;
	UPROPERTY(Replicated) uint8 PlacementSite = 0;
	UPROPERTY(Replicated) uint8 VisibleWorker = 0;
	UPROPERTY(Replicated) bool bCarrier = false;
	UPROPERTY(Replicated) bool bHolding = false;

private:
	friend class ASearchDestroyGameMode;
	void Award(ProMod::EFieldAward Event);
	void ResetStandings();
	UPROPERTY(Replicated) FFieldScorePopup Popup;
	UPROPERTY(Replicated) double HoldStart = 0.;
};
