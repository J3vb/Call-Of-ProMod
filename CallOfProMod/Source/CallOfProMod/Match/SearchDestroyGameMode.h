#pragma once

#include "CoreMinimal.h"
#include "CallOfProModGameMode.h"
#include "Match/FieldScore.h"
#include "Match/LobbyRules.h"
#include "Match/MatchRules.h"
#include "Match/ReadyUpRules.h"
#include "Match/RespawnRules.h"
#include "SearchDestroyGameMode.generated.h"

class ASearchDestroyGameState;
class ASearchDestroyPlayerState;
class FBotMap;

UCLASS()
class ASearchDestroyGameMode : public ACallOfProModGameMode
{
	GENERATED_BODY()

public:
	ASearchDestroyGameMode();
	virtual void InitGame(const FString& MapName, const FString& Options, FString& Error) override;
	virtual void InitGameState() override;
	/** The demo controller only belongs in demos. A join request can't ask for it. */
	virtual APlayerController* SpawnPlayerController(ENetRole InRemoteRole, const FString& Options) override;
	virtual void HandleStartingNewPlayer_Implementation(APlayerController* NewPlayer) override;
	virtual void Logout(AController* Exiting) override;
	virtual bool CanSpectate_Implementation(APlayerController* Viewer, APlayerState* Target) override;
	virtual void Tick(float DeltaSeconds) override;
	// Only the round controller can restart a pawn, including after a client restart request.
	virtual void RestartPlayer(AController* Player) override {}

	void Objective(AController* Player, uint32 Round, bool bPressed, bool bDrop);
	bool SelectClass(ASearchDestroyPlayerState* PS, uint8 Id);
	void SelectSpecial(ASearchDestroyPlayerState* PS, bool bSmoke);
	void SelectArms(ASearchDestroyPlayerState& PS, uint8 Id, uint8 Weapon, uint8 Sidearm);
	// 0 is the smaller team, 1 Blue, 2 Orange. A later change costs the current life, never a score.
	bool ChooseTeam(ASearchDestroyPlayerState* PS, uint8 Team);
	// Competitive only. The pause begins before the next round.
	bool CallTimeout(ASearchDestroyPlayerState* PS);
	// Local host only. Remote players have no route to this call.
	bool RemovePlayer(ASearchDestroyPlayerState* PS);
	bool CanFight(const APawn* Pawn, uint32 Round);
	bool HasLivePawn(const APawn* Pawn, uint32 Round);
	bool CanDamage(const APawn* Shooter, const APawn* Victim);
	bool IsRunning(uint32 Round);
	// ProMod blasts also hurt the thrower and their team, and count after the thrower died.
	bool CanBlast(uint32 Thrower, uint32 Round, const APawn* Victim);
	void RecordWound(AActor* Victim, const APawn* Shooter);
	void ClearWounds(AActor* Victim);
	void Eliminate(APawn* Victim, APawn* Killer, bool bGrenade = false);
	// A fall or a ProMod blast. Zero or the victim's own slot means nobody scores.
	void Perish(APawn* Victim, uint32 Killer);
	const TArray<FTransform>& GetSpawnPoints() const { return SpawnPoints; }
	// Where the attackers or the defenders of this map start. Both ends stay the same after halftime.
	FVector GetBase(bool bAttack) const { return Starts[bAttack ? 0 : ProMod::PlayersPerTeam].GetLocation(); }
	// Zero without bots, otherwise easy, normal or hard.
	int32 GetBotLevel() const { return BotLevel; }

private:
	ProMod::FLobbyRules Lobby;
	ProMod::FReadyUpRules Pause;
	ProMod::ETeam PauseCaller = ProMod::ETeam::Unassigned;
	ProMod::FMatchRules Rules;
	ProMod::FRespawnRules Respawn;
	// Runs from joining a team match until everybody is ready. Replaces the match rules in that time.
	ProMod::FRespawnRules WarmUp;
	ProMod::FFieldWounds Wounds;
	static constexpr int32 Capacity = ProMod::PlayersPerTeam * 2;
	TWeakObjectPtr<AController> Seats[Capacity];
	bool Spawned[Capacity] = {};
	// Bots that still have to appear in a new round, one bit per seat.
	uint32 Opening = 0;
	FTransform Starts[Capacity];
	// Respawn candidates. Opening lives use Starts, except in free-for-all.
	TArray<FTransform> SpawnPoints;
	FVector CaseFloor = FVector::ZeroVector;
	double NextRoundAt = 0.;
	double NextMatchAt = 0.;
	bool bSolo = false;
	bool bLayoutReady = false;
	bool bObjectiveMode = true;
	bool bCompetitive = false; // Search and Destroy with the ProMod rules.
	bool bKnifeRound = false; // The host wants one before each competitive match.
	bool bExploded = false;
	uint64 NowMs() const;
	ProMod::FMatchSnapshot Current() const;
	ASearchDestroyGameState* State() const;
	ProMod::FLobbyRules::Seats SeatMask(bool bReadyOnly) const;
	void Publish();
	double NextSightCheck = 0.;
	void UpdateCaseSight(const ProMod::FMatchSnapshot& View);
	void RefreshSeats();
	void RefreshSpectators();
	void AssignClasses();
	void StartIfReady();
	bool HoldForReadyUp(uint64 Now);
	void OpenRules();
	void PickSide(const ASearchDestroyPlayerState& PS, bool bAttack);
	void ResetMatch();
	void Connect(uint32 Slot, bool bConnected);
	void AdvanceTo(uint64 Now);
	void NextMatch();
	int32 BotLevel = 0;
	int32 NextBotName = 0;
	double NextBotCheck = 0.;
	TSharedPtr<FBotMap> BotMap;
	bool IsBot(int32 Index) const;
	// Bots fill the empty seats once a player sits down, and give theirs to a player who joins.
	void UpdateBots();
	void PickBotSide();
	void AddBot(int32 Index);
	void RemoveBot(int32 Index);
	// A free seat for a player, or INDEX_NONE. Zero picks the team with fewer players, 1 Blue and 2 Orange.
	int32 FindSeat(uint8 Team) const;
	// The same, with the bot out of the way.
	int32 ClaimSeat(uint8 Team);
	void TakeSeat(AController& PC, ASearchDestroyPlayerState& PS, int32 Index);
	void Vacate(ASearchDestroyPlayerState& PS, APawn* Pawn);
	void BuildLayout();
	void SpawnSlot(int32 Index, bool bOpening = false);
	FTransform SafeSpawn(int32 Index) const;
	void Equip(ASearchDestroyPlayerState& PS, const APawn& Pawn);
	void EquipEarly(ASearchDestroyPlayerState& PS);
	void UpdateHold(uint64 Now);
	FVector CaseStart() const;
	void Explode();
	void Fall(APawn& Victim);
	void DropAt(const APawn* Pawn);
	void RemoveLife(uint32 Slot, APawn* Victim, uint32 Killer, bool bBody = false, bool bGrenade = false);
	void NoteKill(uint32 Slot, const APawn* Victim, uint32 Killer, bool bGrenade) const;
	void ShowKill(uint32 Slot, uint32 Killer, bool bBody, bool bGrenade);
};
