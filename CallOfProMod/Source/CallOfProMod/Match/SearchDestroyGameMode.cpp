#include "Match/SearchDestroyGameMode.h"

#include "CallOfProModCharacter.h"
#include "CallOfProModPlayerController.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameSession.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyState.h"
#include "Match/SearchDestroyCombat.h"
#include "UObject/ConstructorHelpers.h"

using namespace ProMod;

ASearchDestroyGameMode::ASearchDestroyGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	static ConstructorHelpers::FClassFinder<ACallOfProModCharacter> PawnBP(
		TEXT("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter"));
	static ConstructorHelpers::FClassFinder<ACallOfProModPlayerController> PlayerBP(
		TEXT("/Game/FirstPerson/Blueprints/BP_FirstPersonPlayerController"));
	DefaultPawnClass = PawnBP.Class;
	PlayerControllerClass = PlayerBP.Class;
	GameStateClass = ASearchDestroyGameState::StaticClass();
	PlayerStateClass = ASearchDestroyPlayerState::StaticClass();
	SpectatorClass = nullptr;
}

void ASearchDestroyGameMode::InitGame(const FString& MapName, const FString& Options, FString& Error)
{
	Super::InitGame(MapName, Options, Error);
	const FString Mode = UGameplayStatics::ParseOption(Options, TEXT("ProModMode"));
	const bool bDuel = Mode == TEXT("DM") && MapName.EndsWith(TEXT("Lvl_Wawa"));
	GameSession->MaxPlayers = bDuel ? 2 : Capacity;
	for (uint32 Id = 1; Id <= Capacity; ++Id)
	{
		Rules.AddPlayer(Id, Id <= PlayersPerTeam ? ETeam::Blue : ETeam::Orange);
	}
}

void ASearchDestroyGameMode::InitGameState()
{
	Super::InitGameState();
	auto* GS = State();
	const FString Mode = UGameplayStatics::ParseOption(OptionsString, TEXT("ProModMode"));
	if (Mode == TEXT("TDM")) GS->Mode = EFieldMode::TeamDeathmatch;
	if (Mode == TEXT("DM")) GS->Mode = GameSession->MaxPlayers == 2 ? EFieldMode::Duel : EFieldMode::FreeForAll;
	bObjectiveMode = GS->Mode == EFieldMode::SearchDestroy;
	GS->bPractice = bObjectiveMode && UGameplayStatics::ParseOption(OptionsString, TEXT("Practice")) == TEXT("1");
	GS->bProMod = UGameplayStatics::ParseOption(OptionsString, TEXT("ProModRules")) == TEXT("1");
	bSolo = GS->bPractice && GetNetMode() == NM_Standalone;
	Publish();
}

ASearchDestroyGameState* ASearchDestroyGameMode::State() const
{
	return CastChecked<ASearchDestroyGameState>(GameState);
}

uint64 ASearchDestroyGameMode::NowMs() const
{
	return uint64(GetWorld()->GetTimeSeconds() * 1000.);
}

FMatchSnapshot ASearchDestroyGameMode::Current() const
{
	return bObjectiveMode ? Rules.Snapshot() : Respawn.Snapshot();
}

void ASearchDestroyGameMode::BuildLayout()
{
	const FString Map = UGameplayStatics::GetCurrentLevelName(this, true);
	const bool bCrash = Map == TEXT("Lvl_Crash");
	if (bCrash && bObjectiveMode)
	{
		// Five per side around the west wreck and the east palms. The first
		// five transforms belong to the attacking role even after halftime.
		static const FVector Positions[] = {
			{3980,-2240,105}, {4150,-2090,105}, {4140,-2390,105}, {3840,-2060,105}, {3800,-2400,105},
			{-5520,-770,105}, {-5720,-705,105}, {-5280,-650,105}, {-5320,-840,105}, {-5440,-1360,105}
		};
		static_assert(UE_ARRAY_COUNT(Positions) == Capacity);
		for (int32 I = 0; I < Capacity; ++I)
		{
			Starts[I] = FTransform(FRotator(0, I < PlayersPerTeam ? 180 : 0, 0), Positions[I]);
		}
		State()->SiteA = FVector(185,2500,8);     // Ground floor inside the north house.
		State()->SiteB = FVector(-4775,-1110,0); // Eastern courtyard, clear of the palms.
		bLayoutReady = true;
		return;
	}

	// Training has a single player start. Keep both lines behind the central cover.
	for (int32 I = 0; I < Capacity; ++I)
	{
		const bool bLeft = I < PlayersPerTeam;
		Starts[I] = FTransform(FRotator(0, bLeft ? 0 : 180, 0),
			FVector(bLeft ? -1320 : 1320, (I % PlayersPerTeam - 2) * 145, 105));
	}
	// For free-for-all these two points are extra spawn candidates by the wreck and garden.
	State()->SiteA = bCrash ? FVector(-1156,-911,0) : FVector(220,-1120,0);
	State()->SiteB = bCrash ? FVector(1044,1889,0) : FVector(220,1120,0);
	if (bCrash || Map == TEXT("Lvl_Wawa"))
	{
		for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
		{
			for (int32 I = 0; I < (bCrash ? Capacity : 2); ++I)
			{
				const FString Tag = FString::Printf(TEXT("%s%d"), bCrash ? TEXT("Quarter") : TEXT("Yard"), I + 1);
				if (It->PlayerStartTag == FName(*Tag)) Starts[bCrash ? I : I * PlayersPerTeam] = It->GetActorTransform();
			}
		}
	}
	bLayoutReady = true;
}

void ASearchDestroyGameMode::PreLogin(const FString& Options, const FString& Address,
	const FUniqueNetIdRepl& UniqueId, FString& Error)
{
	Super::PreLogin(Options, Address, UniqueId, Error);
	if (Error.IsEmpty() && Current().Phase == EMatchPhase::MatchOver) Error = TEXT("Match has ended");
}

void ASearchDestroyGameMode::HandleStartingNewPlayer_Implementation(APlayerController* NewPlayer)
{
	auto* PS = NewPlayer->GetPlayerState<ASearchDestroyPlayerState>();
	if (!PS || PS->Slot || PS->IsOnlyASpectator() || Current().Phase == EMatchPhase::MatchOver) return;
	// Alternate between stable team columns, independently of client IDs or join options.
	for (int32 I = 0; I < GameSession->MaxPlayers; ++I)
	{
		const int32 Index = I / 2 + (I % 2) * PlayersPerTeam;
		if (Seats[Index].IsValid()) continue;
		Seats[Index] = NewPlayer;
		PS->Slot = Index + 1;
		Wounds.Leave(PS->Slot);
		PS->ResetStandings();
		PS->NextOutfit = PS->IsBlue() ? 0 : 1;
		// Give the joining HUD time to submit its validated first-life preset.
		if (!State()->bProMod) PS->LoadoutDeadline = GetWorld()->GetTimeSeconds() + 3.;
		Publish();
		return;
	}
}

bool ASearchDestroyGameMode::SelectClass(ASearchDestroyPlayerState* PS, uint8 Id)
{
	if (!PS || PS->Slot > Capacity || !PS->CanSelectClass(Id) || Seats[PS->Slot - 1].Get() != PS->GetOwner() ||
		Current().Phase == EMatchPhase::MatchOver) return false;
	PS->SelectedClass = Id;
	PS->NextWeapon = uint8(FieldTuning::ClassWeapon(Id));
	PS->NextOutfit = PS->IsBlue() ? 0 : 1;
	return true;
}

void ASearchDestroyGameMode::RefreshSeats()
{
	// A pending preset or class is not a ready seat. Only the server starts
	// respawn timers, including for arrivals after the first two FFA players.
	bool bChanged = false;
	for (const auto& Seat : Seats)
	{
		auto* PS = Seat.IsValid() ? Seat->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
		if (!PS || PS->bReadyForSpawn || GetWorld()->GetTimeSeconds() < PS->LoadoutDeadline ||
			(State()->bProMod && PS->SelectedClass == 255)) continue;
		PS->bReadyForSpawn = true;
		if (!bObjectiveMode) Respawn.SetConnected(PS->Slot, true, NowMs());
		bChanged = true;
	}
	if (bChanged)
	{
		Publish();
		RefreshSpectators();
	}
}

void ASearchDestroyGameMode::Logout(AController* Exiting)
{
	auto* PS = Exiting->GetPlayerState<ASearchDestroyPlayerState>();
	if (PS && PS->Slot && Seats[PS->Slot - 1].Get(true) == Exiting)
	{
		RemoveLife(PS->Slot, Exiting->GetPawn(), 0);
		Wounds.Leave(PS->Slot);
		if (!bObjectiveMode) Respawn.SetConnected(PS->Slot, false, NowMs());
		Spawned[PS->Slot - 1] = false;
		Seats[PS->Slot - 1].Reset();
		PS->Slot = 0;
		if (State()->Mode == EFieldMode::Duel && Current().Phase == EMatchPhase::Live)
		{
			// A new opponent means a new duel. Neither player's previous score carries over.
			Respawn = FRespawnRules{};
			for (auto& Seat : Seats)
			{
				if (!Seat.IsValid()) continue;
				if (auto* Other = Seat->GetPlayerState<ASearchDestroyPlayerState>())
				{
					Other->ResetStandings();
					Spawned[Other->Slot - 1] = false;
				}
				if (APawn* Pawn = Seat->GetPawn()) Pawn->Destroy();
			}
		}
		Publish();
	}
	Super::Logout(Exiting);
}

bool ASearchDestroyGameMode::CanSpectate_Implementation(APlayerController* Viewer, APlayerState* Target)
{
	if (!Viewer || Viewer->GetPawn() || (State()->Mode != EFieldMode::SearchDestroy &&
		State()->Mode != EFieldMode::TeamDeathmatch)) return false;
	const auto* From = Viewer->GetPlayerState<ASearchDestroyPlayerState>();
	const auto* To = Cast<ASearchDestroyPlayerState>(Target);
	return From && To && From != To && From->Slot && To->Slot && From->bReadyForSpawn && From->IsBlue() == To->IsBlue() &&
		Seats[From->Slot - 1] == Viewer && Seats[To->Slot - 1].Get() == To->GetOwner() &&
		Current().Players[To->Slot - 1].bAlive && To->GetPawn();
}

void ASearchDestroyGameMode::RefreshSpectators()
{
	if (State()->Mode != EFieldMode::SearchDestroy && State()->Mode != EFieldMode::TeamDeathmatch) return;
	for (auto& Seat : Seats)
	{
		auto* Viewer = Seat.Get();
		if (!Viewer || Viewer->GetPawn()) continue;
		auto* Watching = Cast<APawn>(Viewer->GetViewTarget());
		if (Watching && CanSpectate(Viewer, Watching->GetPlayerState())) continue;
		for (APlayerState* Target : State()->PlayerArray)
		{
			if (CanSpectate(Viewer, Target))
			{
				Viewer->SetViewTarget(Target->GetPawn());
				break;
			}
		}
	}
}

void ASearchDestroyGameMode::StartIfReady()
{
	int32 Count = 0;
	uint16 Active = 0;
	for (int32 I = 0; I < Capacity; ++I)
	{
		if (!Seats[I].IsValid()) continue;
		const auto* PS = Seats[I]->GetPlayerState<ASearchDestroyPlayerState>();
		if (!PS || !PS->bReadyForSpawn) continue;
		++Count;
		Active |= 1u << I;
	}
	const bool bPartial = State()->bPractice || State()->Mode == EFieldMode::FreeForAll;
	if (Count < (bSolo ? 1 : bPartial ? 2 : GameSession->MaxPlayers)) return;

	if (!bLayoutReady) BuildLayout();
	const uint64 Now = NowMs();
	if (bObjectiveMode)
	{
		if (bSolo) Active = 1 | (1 << PlayersPerTeam);
		if (!Rules.StartRound(Current().Round + 1, Now, Active)) return;
		if (bSolo)
		{
			auto* PC = GetWorld()->GetFirstPlayerController();
			auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>();
			Seats[PS->Slot - 1].Reset();
			PS->Slot = Current().CarrierId;
			Seats[PS->Slot - 1] = PC;
		}
	}
	else
	{
		if (!Respawn.Start(State()->Mode == EFieldMode::Duel, Now, State()->Mode == EFieldMode::FreeForAll)) return;
		for (int32 I = 0; I < Capacity; ++I)
		{
			if (!(Active & (1u << I))) Respawn.SetConnected(I + 1, false, Now);
		}
	}
	for (auto& Seat : Seats)
	{
		if (Seat.IsValid() && Seat->GetPawn()) Seat->GetPawn()->Destroy();
	}
	NextRoundAt = 0.;
	Publish();
	for (int32 I = 0; I < Capacity; ++I) SpawnSlot(I);
}

FTransform ASearchDestroyGameMode::FreeSpawn(int32 Index) const
{
	// Crash's ten tagged starts form two tight team groups. Also consider the
	// two tested objective approaches to spread individual players out.
	FCollisionQueryParams Query(SCENE_QUERY_STAT(FreeSpawn), false);
	for (const auto& Seat : Seats)
	{
		if (Seat.IsValid() && Seat->GetPawn()) Query.AddIgnoredActor(Seat->GetPawn());
	}
	FTransform Best = Starts[Index];
	double BestScore = -1.;
	const auto Consider = [&](const FTransform& Candidate)
	{
		const FVector Center = Candidate.GetLocation();
		if (GetWorld()->OverlapBlockingTestByChannel(Center, FQuat::Identity, ECC_Pawn,
			FCollisionShape::MakeCapsule(48.f, 98.f))) return;
		double Clearance = 10000.;
		int32 Exposed = 0;
		for (const auto& Seat : Seats)
		{
			const APawn* Other = Seat.IsValid() ? Seat->GetPawn().Get() : nullptr;
			if (!Other) continue;
			Clearance = FMath::Min(Clearance, FVector::Dist2D(Center, Other->GetActorLocation()));
			if (!GetWorld()->LineTraceTestByChannel(Other->GetPawnViewLocation(), Center + FVector(0,0,60),
				ECC_Visibility, Query)) ++Exposed;
		}
		const double Score = Clearance / (1. + Exposed);
		if (Score > BestScore)
		{
			BestScore = Score;
			Best = Candidate;
		}
	};
	for (int32 I = 0; I < Capacity; ++I) Consider(Starts[(Index + I) % Capacity]);
	Consider(FTransform(FRotator::ZeroRotator, State()->SiteA + FVector(-120,0,105)));
	Consider(FTransform(FRotator(0,90,0), State()->SiteB + FVector(0,-135,105)));
	return Best;
}

void ASearchDestroyGameMode::SpawnSlot(int32 Index)
{
	auto* PC = Seats[Index].Get();
	if (!PC || PC->GetPawn() || !Current().Players[Index].bAlive) return;
	auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>();
	if (!PS || !PS->bReadyForSpawn) return;
	const bool bSwap = bObjectiveMode && Current().Attackers == ETeam::Orange;
	const int32 Start = bSwap ? (Index + PlayersPerTeam) % Capacity : Index;
	RestartPlayerAtTransform(PC, State()->Mode == EFieldMode::FreeForAll ? FreeSpawn(Index) : Starts[Start]);
	if (PC->GetPawn())
	{
		Wounds.Clear(PS->Slot);
		PS->Popup = {};
		Spawned[Index] = true;
		auto* Combat = PC->GetPawn()->FindComponentByClass<USearchDestroyCombat>();
		Combat->EquipForLife(PS->NextWeapon, PS->NextOutfit);
	}
}

void ASearchDestroyGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Current().Phase != EMatchPhase::MatchOver) RefreshSeats();
	const auto Before = Current();
	if (Before.Phase == EMatchPhase::Waiting || Before.Phase == EMatchPhase::RoundOver)
	{
		if (GetWorld()->GetTimeSeconds() >= NextRoundAt) StartIfReady();
		return;
	}
	if (Before.Phase == EMatchPhase::MatchOver) return;
	const uint64 Now = NowMs();
	if (bObjectiveMode)
	{
		Rules.AdvanceTo(Now);
		if (Rules.Snapshot().HolderId) UpdateHold(Now);
	}
	else
	{
		Respawn.AdvanceTo(Now);
	}
	const auto After = Current();
	if (After.CarrierId && GetWorld()->GetTimeSeconds() >= NextSightCheck) UpdateCaseSight(After);
	bool bChanged = Before.Phase != After.Phase || Before.HolderId != After.HolderId;
	if (After.Phase == EMatchPhase::Live || After.Phase == EMatchPhase::Planted)
	{
		for (int32 I = 0; I < Capacity; ++I)
		{
			if (!After.Players[I].bAlive || !Seats[I].IsValid()) continue;
			if (!Seats[I]->GetPawn())
			{
				if (bObjectiveMode || Spawned[I]) RemoveLife(I + 1, nullptr, 0);
				else
				{
					SpawnSlot(I);
					bChanged = true;
				}
			}
			bChanged |= !Before.Players[I].bAlive;
		}
	}
	if (bChanged)
	{
		Publish();
		RefreshSpectators();
	}
}

void ASearchDestroyGameMode::UpdateCaseSight(const FMatchSnapshot& View)
{
	if (!bObjectiveMode) return;
	NextSightCheck = GetWorld()->GetTimeSeconds() + .1;
	auto* CarrierController = View.CarrierId ? Seats[View.CarrierId - 1].Get() : nullptr;
	const APawn* Carrier = CarrierController ? CarrierController->GetPawn().Get() : nullptr;
	for (const auto& Seat : Seats)
	{
		auto* PS = Seat.IsValid() ? Seat->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
		if (!PS) continue;
		const bool bVisible = Carrier && State()->CanSeeCarrier(Seat->GetPawn(), Carrier, uint8(View.HoldSite));
		const uint8 Id = bVisible ? View.CarrierId : 0;
		const uint8 Site = bVisible ? uint8(View.HoldSite) : 0;
		if (Id == PS->VisibleCarrier && Site == PS->PlacementSite) continue;
		PS->VisibleCarrier = Id;
		PS->PlacementSite = Site;
		PS->ForceNetUpdate();
	}
}

void ASearchDestroyGameMode::Publish()
{
	const auto View = Current();
	State()->Publish(View, CaseFloor);
	for (auto& Seat : Seats)
	{
		if (auto* PC = Seat.Get())
		{
			if (auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>()) PS->PublishPrivate(View);
		}
	}
	UpdateCaseSight(View);
	if (View.Phase == EMatchPhase::RoundOver && !NextRoundAt)
	{
		NextRoundAt = GetWorld()->GetTimeSeconds() + ASearchDestroyGameState::IntermissionSeconds;
	}
}

bool ASearchDestroyGameMode::CanFight(const APawn* Pawn, uint32 Round)
{
	return HasLivePawn(Pawn, Round) && Current().HolderId != Pawn->GetPlayerState<ASearchDestroyPlayerState>()->Slot;
}

bool ASearchDestroyGameMode::HasLivePawn(const APawn* Pawn, uint32 Round)
{
	if (!IsValid(Pawn)) return false;
	const auto* PS = Pawn->GetPlayerState<ASearchDestroyPlayerState>();
	if (!PS || !PS->Slot || !Pawn->GetController() || Seats[PS->Slot - 1] != Pawn->GetController() ||
		Pawn->GetController()->GetPawn() != Pawn) return false;
	const auto Before = Current();
	if (bObjectiveMode) Rules.AdvanceTo(NowMs());
	else Respawn.AdvanceTo(NowMs());
	const auto View = Current();
	if (Before.Phase != View.Phase) Publish();
	return Round == View.Round && View.Players[PS->Slot - 1].bAlive &&
		(View.Phase == EMatchPhase::Live || View.Phase == EMatchPhase::Planted);
}

bool ASearchDestroyGameMode::CanDamage(const APawn* Shooter, const APawn* Victim)
{
	if (!IsValid(Shooter) || !IsValid(Victim) || Shooter == Victim) return false;
	const auto* From = Shooter->GetPlayerState<ASearchDestroyPlayerState>();
	const auto* To = Victim->GetPlayerState<ASearchDestroyPlayerState>();
	const auto View = Current();
	return From && To && From->Slot && To->Slot && Victim->GetController() &&
		Seats[To->Slot - 1] == Victim->GetController() && Victim->GetController()->GetPawn() == Victim &&
		View.Players[To->Slot - 1].bAlive &&
		(State()->Mode == EFieldMode::FreeForAll || From->IsBlue() != To->IsBlue()) && HasLivePawn(Shooter, View.Round);
}

void ASearchDestroyGameMode::RecordWound(AActor* Victim, const APawn* Shooter)
{
	const auto* Target = Cast<APawn>(Victim);
	if ((!bObjectiveMode && State()->Mode != EFieldMode::TeamDeathmatch) || !CanDamage(Shooter, Target)) return;
	Wounds.Record(Target->GetPlayerState<ASearchDestroyPlayerState>()->Slot,
		Shooter->GetPlayerState<ASearchDestroyPlayerState>()->Slot);
}

void ASearchDestroyGameMode::ClearWounds(AActor* Victim)
{
	const auto* Pawn = Cast<APawn>(Victim);
	const auto* PS = Pawn ? Pawn->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
	if (PS && PS->Slot && Seats[PS->Slot - 1].IsValid() && Seats[PS->Slot - 1]->GetPawn() == Pawn)
	{
		Wounds.Clear(PS->Slot);
	}
}

void ASearchDestroyGameMode::Eliminate(APawn* Victim, APawn* Killer)
{
	if (!IsValid(Victim) || (Killer && !CanDamage(Killer, Victim))) return;
	const auto* PS = Victim->GetPlayerState<ASearchDestroyPlayerState>();
	if (!PS || !PS->Slot || Seats[PS->Slot - 1].Get(true) != Victim->GetController()) return;
	RemoveLife(PS->Slot, Victim, Killer ? Killer->GetPlayerState<ASearchDestroyPlayerState>()->Slot : 0);
}

void ASearchDestroyGameMode::RemoveLife(uint32 Slot, APawn* Victim, uint32 Killer)
{
	const auto Before = Current();
	const bool bAccepted = bObjectiveMode ? Rules.Eliminate(Before.Round, Slot, NowMs()) :
		Respawn.Eliminate(Slot, Killer, NowMs());
	if (bAccepted)
	{
		Spawned[Slot - 1] = false;
		if (Before.CarrierId == Slot) DropAt(Victim);
		// Eliminate is the only commit point for a kill, including lethal headshots.
		const uint16 Helpers = Wounds.TakeAssists(Slot, Killer);
		if (Killer)
		{
			Seats[Killer - 1]->GetPlayerState<ASearchDestroyPlayerState>()->Award(EFieldAward::Kill);
			for (int32 I = 0; I < Capacity; ++I)
			{
				if (!(Helpers & (1u << I)) || !Seats[I].IsValid()) continue;
				if (auto* Helper = Seats[I]->GetPlayerState<ASearchDestroyPlayerState>())
				{
					Helper->Award(EFieldAward::Assist);
				}
			}
		}
		if (auto* PC = Seats[Slot - 1].Get())
		{
			if (auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>()) ++PS->Deaths;
		}
		if (IsValid(Victim) && Killer)
		{
			// Remove the life immediately. Keep only the non-blocking Field
			// reaction long enough to finish before a potential respawn.
			Victim->FindComponentByClass<USearchDestroyCombat>()->PlayElimination();
			Victim->SetCanBeDamaged(false);
			Victim->SetActorEnableCollision(false);
			CastChecked<ACharacter>(Victim)->GetCharacterMovement()->DisableMovement();
			Victim->GetController()->UnPossess();
			Victim->SetLifeSpan(1.5f);
		}
		else if (IsValid(Victim)) Victim->Destroy();
		RefreshSpectators();
	}
	Publish();
}

void ASearchDestroyGameMode::DropAt(const APawn* Pawn)
{
	// Use the pawn's floor channel. Training includes walkable geometry outside
	// the WorldStatic object type. A nearby player must never catch the trace.
	FCollisionQueryParams Query(SCENE_QUERY_STAT(SearchDestroyDrop), false, Pawn);
	for (const auto& Seat : Seats)
	{
		if (Seat.IsValid() && Seat->GetPawn()) Query.AddIgnoredActor(Seat->GetPawn());
	}
	FHitResult Hit;
	if (Pawn && GetWorld()->LineTraceSingleByChannel(Hit, Pawn->GetActorLocation(),
		Pawn->GetActorLocation() - FVector(0,0,5000), ECC_Pawn, Query))
	{
		CaseFloor = Hit.ImpactPoint;
	}
	else
	{
		// Slots swap sides at half time. The physical attacking end stays fixed.
		CaseFloor = Starts[0].GetLocation() - FVector(0,0,105);
	}
}

void ASearchDestroyGameMode::Objective(APlayerController* PC, uint32 Round, bool bPressed, bool bDrop)
{
	const auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>();
	APawn* Pawn = PC->GetPawn();
	if (!bObjectiveMode || !Pawn || !PS || !PS->Slot || Seats[PS->Slot - 1] != PC) return;
	const uint32 Id = PS->Slot;
	const uint64 Now = NowMs();
	const auto View = Rules.Snapshot();
	if (Round != View.Round || !View.Players[Id - 1].bAlive) return;
	const auto* GS = State();
	if (!bPressed) Rules.Cancel(Round, Id, Now);
	else if (bDrop)
	{
		if (Rules.Drop(Round, Id, Now)) DropAt(Pawn);
	}
	else if (View.Phase == EMatchPhase::Live && !View.CarrierId)
	{
		if (GS->CanReach(Pawn, CaseFloor, 180)) Rules.Pickup(Round, Id, Now);
	}
	else if (!View.HolderId)
	{
		if (View.Phase == EMatchPhase::Planted)
		{
			if (GS->CanReach(Pawn, CaseFloor, 180)) Rules.Hold(Round, Id, View.ActiveSite, Now);
		}
		else if (GS->CanReach(Pawn, GS->SiteA, 220)) Rules.Hold(Round, Id, ESite::A, Now);
		else if (GS->CanReach(Pawn, GS->SiteB, 220)) Rules.Hold(Round, Id, ESite::B, Now);
	}
	Publish();
}

void ASearchDestroyGameMode::UpdateHold(uint64 Now)
{
	const auto View = Rules.Snapshot();
	auto* PC = Seats[View.HolderId - 1].Get();
	const bool bPlant = View.Phase == EMatchPhase::Live;
	const auto* GS = State();
	const FVector Floor = bPlant ? (View.HoldSite == ESite::A ? GS->SiteA : GS->SiteB) : CaseFloor;
	if (!PC || !GS->CanReach(PC->GetPawn(), Floor, bPlant ? 220 : 180))
	{
		Rules.Cancel(View.Round, View.HolderId, Now);
		return;
	}
	if (!Rules.Hold(View.Round, View.HolderId, View.HoldSite, Now)) return;
	const auto After = Rules.Snapshot();
	auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>();
	if (bPlant && After.Phase == EMatchPhase::Planted)
	{
		PS->Award(EFieldAward::Plant);
		CaseFloor = Floor;
		if (bSolo)
		{
			// Hand the same local operator to the opposing test slot. Require a fresh press.
			Seats[PS->Slot - 1].Reset();
			PS->Slot = PS->IsBlue() ? PlayersPerTeam + 1 : 1;
			Seats[PS->Slot - 1] = PC;
		}
	}
	else if (!bPlant && After.Result == ERoundResult::Defused)
	{
		PS->Award(EFieldAward::Defuse);
	}
}
