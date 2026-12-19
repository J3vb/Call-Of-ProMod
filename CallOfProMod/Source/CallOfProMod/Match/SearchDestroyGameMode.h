#pragma once

#include "CoreMinimal.h"
#include "CallOfProModGameMode.h"
#include "Match/FieldScore.h"
#include "Match/MatchRules.h"
#include "Match/RespawnRules.h"
#include "SearchDestroyGameMode.generated.h"

class ASearchDestroyGameState;
class ASearchDestroyPlayerState;

UCLASS()
class ASearchDestroyGameMode : public ACallOfProModGameMode
{
	GENERATED_BODY()

public:
	ASearchDestroyGameMode();
	virtual void InitGame(const FString& MapName, const FString& Options, FString& Error) override;
	virtual void InitGameState() override;
	virtual void PreLogin(const FString& Options, const FString& Address,
		const FUniqueNetIdRepl& UniqueId, FString& Error) override;
	virtual void HandleStartingNewPlayer_Implementation(APlayerController* NewPlayer) override;
	virtual void Logout(AController* Exiting) override;
	virtual bool CanSpectate_Implementation(APlayerController* Viewer, APlayerState* Target) override;
	virtual void Tick(float DeltaSeconds) override;
	// Only the round controller can restart a pawn, including after a client restart request.
	virtual void RestartPlayer(AController* Player) override {}

	void Objective(APlayerController* Player, uint32 Round, bool bPressed, bool bDrop);
	bool SelectClass(ASearchDestroyPlayerState* PS, uint8 Id);
	bool CanFight(const APawn* Pawn, uint32 Round);
	bool HasLivePawn(const APawn* Pawn, uint32 Round);
	bool CanDamage(const APawn* Shooter, const APawn* Victim);
	void RecordWound(AActor* Victim, const APawn* Shooter);
	void ClearWounds(AActor* Victim);
	void Eliminate(APawn* Victim, APawn* Killer);

private:
	ProMod::FMatchRules Rules;
	ProMod::FRespawnRules Respawn;
	ProMod::FFieldWounds Wounds;
	static constexpr int32 Capacity = ProMod::PlayersPerTeam * 2;
	TWeakObjectPtr<APlayerController> Seats[Capacity];
	bool Spawned[Capacity] = {};
	FTransform Starts[Capacity];
	FVector CaseFloor = FVector::ZeroVector;
	double NextRoundAt = 0.;
	bool bSolo = false;
	bool bLayoutReady = false;
	bool bObjectiveMode = true;
	uint64 NowMs() const;
	ProMod::FMatchSnapshot Current() const;
	ASearchDestroyGameState* State() const;
	void Publish();
	double NextSightCheck = 0.;
	void UpdateCaseSight(const ProMod::FMatchSnapshot& View);
	void RefreshSeats();
	void RefreshSpectators();
	void StartIfReady();
	void BuildLayout();
	void SpawnSlot(int32 Index);
	FTransform FreeSpawn(int32 Index) const;
	void UpdateHold(uint64 Now);
	void DropAt(const APawn* Pawn);
	void RemoveLife(uint32 Slot, APawn* Victim, uint32 Killer);
};
