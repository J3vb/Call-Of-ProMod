#include "Match/SearchDestroyGameMode.h"

#include "Bots/BotMap.h"
#include "Bots/ProModBot.h"
#include "CallOfProModCharacter.h"
#include "CallOfProModPlayerController.h"
#include "Diagnostics/ProModMatchLog.h"
#include "Effects/Breaking/FieldBreakables.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "Equipment/FieldTuning.h"
#include "GameFramework/GameSession.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyState.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/Weather.h"
#include "Replays/ProModDemoController.h"
#include "Servers/ProModLanServers.h"
#include "UObject/ConstructorHelpers.h"

using namespace ProMod;

namespace
{
// ProMod's 512 units in centimetres, with a linear falloff from 200 to 20.
constexpr double BlastRadius = 512. * 2.54;

bool IsRoundRunning(EMatchPhase Phase)
{
	return Phase == EMatchPhase::Strategy || IsFighting(Phase);
}
}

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
	ReplaySpectatorPlayerControllerClass = AProModDemoController::StaticClass();
}

void ASearchDestroyGameMode::InitGame(const FString& MapName, const FString& Options, FString& Error)
{
	Super::InitGame(MapName, Options, Error);
	const FString Mode = UGameplayStatics::ParseOption(Options, TEXT("ProModMode"));
	const bool bDuel = Mode == TEXT("DM") && MapName.EndsWith(TEXT("Lvl_Wawa"));
	GameSession->MaxPlayers = bDuel ? 2 : Capacity;
}

APlayerController* ASearchDestroyGameMode::SpawnPlayerController(ENetRole InRemoteRole, const FString& Options)
{
	return SpawnPlayerControllerCommon(InRemoteRole, FVector::ZeroVector, FRotator::ZeroRotator, PlayerControllerClass);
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
	const int32 Pairing = UGameplayStatics::GetIntOption(OptionsString, TEXT("ProModTeams"), 0);
	GS->Pairing = uint8(FieldFaction::IsInstalled(Pairing) ? Pairing : 0);
	// Other light changes what you see, so ProMod keeps the day.
	GS->Weather = uint8(GS->bProMod ? FieldWeather::Day :
		FieldWeather::Clean(UGameplayStatics::GetIntOption(OptionsString, TEXT("ProModWeather"), FieldWeather::Day)));
	bSolo = GS->bPractice && GetNetMode() == NM_Standalone;
	bCompetitive = bObjectiveMode && GS->bProMod && !GS->bPractice;
	BotLevel = GS->bPractice ? 0 : FMath::Clamp(UGameplayStatics::GetIntOption(OptionsString, TEXT("ProModBots"), 0), 0, AProModBot::Levels);
	bKnifeRound = bCompetitive && UGameplayStatics::ParseOption(OptionsString, TEXT("ProModKnife")) == TEXT("1");
	OpenRules();
	Lobby.Configure(GS->Mode != EFieldMode::FreeForAll, GameSession->MaxPlayers / 2);
	Publish();
}

ASearchDestroyGameState* ASearchDestroyGameMode::State() const
{
	return CastChecked<ASearchDestroyGameState>(GameState);
}

FLobbyRules::Seats ASearchDestroyGameMode::SeatMask(bool bReadyOnly) const
{
	FLobbyRules::Seats Mask = 0;
	for (int32 I = 0; I < Capacity; ++I)
	{
		const auto* PS = Seats[I].IsValid() ? Seats[I]->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
		if (PS && (!bReadyOnly || PS->bReadyForSpawn)) Mask |= 1u << I;
	}
	return Mask;
}

uint64 ASearchDestroyGameMode::NowMs() const
{
	return uint64(GetWorld()->GetTimeSeconds() * 1000.);
}

FMatchSnapshot ASearchDestroyGameMode::Current() const
{
	return WarmUp.IsWarmUp() ? WarmUp.Snapshot() : bObjectiveMode ? Rules.Snapshot() : Respawn.Snapshot();
}

void ASearchDestroyGameMode::AdvanceTo(uint64 Now)
{
	if (WarmUp.IsWarmUp()) WarmUp.AdvanceTo(Now);
	else if (bObjectiveMode) Rules.AdvanceTo(Now);
	else Respawn.AdvanceTo(Now);
}

void ASearchDestroyGameMode::Connect(uint32 Slot, bool bConnected)
{
	// An objective round fixes its players at the start.
	if (WarmUp.IsWarmUp()) WarmUp.SetConnected(Slot, bConnected, NowMs());
	else if (!bObjectiveMode) Respawn.SetConnected(Slot, bConnected, NowMs());
}

void ASearchDestroyGameMode::BuildLayout()
{
	const FString Map = UGameplayStatics::GetCurrentLevelName(this, true);
	const bool bCrash = Map == TEXT("Lvl_Crash");
	SpawnPoints.Reset();
	if (bCrash)
	{
		// Sheltered points across the map, at least 15 m apart. Z is the pawn centre, 105 above its floor.
		struct FPoint { double X, Y, Z, Yaw; };
		static constexpr FPoint Sheltered[] = {
			{-3600,-1040,113,-150}, {1600,-3360,113,135}, {2320,240,113,-105}, {80,2960,113,-95}, {80,-3040,105,100},
			{-2640,2880,113,-165}, {3200,-3440,113,105}, {-4000,2160,105,-15}, {-4000,560,113,55}, {960,-1360,105,130},
			{3120,-1840,113,110}, {2080,2880,105,-105}, {-2000,-2320,105,75}, {-800,1200,113,-75}
		};
		for (const FPoint& Point : Sheltered)
		{
			SpawnPoints.Emplace(FRotator(0, Point.Yaw, 0), FVector(Point.X, Point.Y, Point.Z));
		}
	}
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
		State()->SiteB = FVector(-4690,-1040,0); // Eastern courtyard, clear of the palms and litter.
		SpawnPoints.Append(Starts, Capacity); // Only the warm-up leaves the fixed starts.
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
	State()->SiteA = bCrash ? FVector(-1156,-911,0) : FVector(220,-1120,0);
	State()->SiteB = bCrash ? FVector(1044,1889,0) : FVector(220,1120,0);
	if (Map == TEXT("Lvl_Wawa"))
	{
		// One and two face each other through cover and open the duel. All four corners serve later lives.
		for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
		{
			for (int32 I = 0; I < 4; ++I)
			{
				if (It->PlayerStartTag != FName(*FString::Printf(TEXT("Yard%d"), I + 1))) continue;
				if (I < 2) Starts[I * PlayersPerTeam] = It->GetActorTransform();
				SpawnPoints.Add(It->GetActorTransform());
			}
		}
		bLayoutReady = true;
		return;
	}
	if (bCrash)
	{
		for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
		{
			for (int32 I = 0; I < Capacity; ++I)
			{
				if (It->PlayerStartTag == FName(*FString::Printf(TEXT("Quarter%d"), I + 1))) Starts[I] = It->GetActorTransform();
			}
		}
	}
	SpawnPoints.Append(Starts, Capacity);
	// Two tested approaches by the wreck and garden on Crash, or the side lanes on Training.
	SpawnPoints.Emplace(FRotator::ZeroRotator, State()->SiteA + FVector(-120,0,105));
	SpawnPoints.Emplace(FRotator(0,90,0), State()->SiteB + FVector(0,-135,105));
	bLayoutReady = true;
}

void ASearchDestroyGameMode::HandleStartingNewPlayer_Implementation(APlayerController* NewPlayer)
{
	auto* PS = NewPlayer->GetPlayerState<ASearchDestroyPlayerState>();
	if (!PS || PS->Slot || PS->IsOnlyASpectator()) return;
	UProModMatchLog::Note(this, TEXT("join"), UProModMatchLog::Describe(PS) +
		(NewPlayer->IsLocalPlayerController() ? TEXT(" is the host") : TEXT(" joined")));
	if (State()->HasTeams() && !State()->bPractice)
	{
		// Without a choice there is no seat, so an idle arrival never holds up a match.
		PS->bPickTeam = true;
		PS->ForceNetUpdate();
		return;
	}
	const int32 Index = ClaimSeat(0);
	if (Index >= 0) TakeSeat(*NewPlayer, *PS, Index);
}

bool ASearchDestroyGameMode::IsBot(int32 Index) const
{
	return Seats[Index].IsValid() && Seats[Index]->IsA<AProModBot>();
}

void ASearchDestroyGameMode::UpdateBots()
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (!BotLevel) return;
	if (BotMap) BotMap->Tick();
	if (Now < NextBotCheck || Current().Phase == EMatchPhase::MatchOver) return;
	NextBotCheck = Now + .2;
	if (IsSideChoice(Current())) PickBotSide();
	if (!bLayoutReady) BuildLayout();
	if (!BotMap)
	{
		TArray<FVector> Floors;
		for (const FTransform& Start : Starts) Floors.Add(Start.GetLocation() - FVector(0, 0, 105));
		for (const FTransform& Point : SpawnPoints) Floors.Add(Point.GetLocation() - FVector(0, 0, 105));
		if (bObjectiveMode) Floors.Append({ State()->SiteA, State()->SiteB });
		BotMap = MakeShared<FBotMap>(*GetWorld(), Floors);
	}
	bool bPlayers = false;
	for (int32 I = 0; I < Capacity; ++I) bPlayers |= Seats[I].IsValid() && !IsBot(I);
	const int32 Index = bPlayers ? Lobby.FreeSeat(SeatMask(false)) : INDEX_NONE;
	if (Index >= 0) AddBot(Index);
}

void ASearchDestroyGameMode::PickBotSide()
{
	// A moment to see who won. A team with a player leaves the choice to that player.
	const double Left = NextRoundAt - GetWorld()->GetTimeSeconds();
	if (Left <= 0. || Left > FMatchRules::SideMs * .001 - 3.) return;
	const int32 First = Current().Winner == ETeam::Blue ? 0 : PlayersPerTeam;
	const ASearchDestroyPlayerState* Bot = nullptr;
	for (int32 I = First; I < First + PlayersPerTeam; ++I)
	{
		if (!Seats[I].IsValid()) continue;
		if (!IsBot(I)) return;
		Bot = Seats[I]->GetPlayerState<ASearchDestroyPlayerState>();
	}
	if (Bot) PickSide(*Bot, FMath::RandBool());
}

void ASearchDestroyGameMode::AddBot(int32 Index)
{
	FActorSpawnParameters Parameters;
	Parameters.ObjectFlags |= RF_Transient;
	Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	auto* Bot = GetWorld()->SpawnActor<AProModBot>(Parameters);
	auto* PS = Bot ? Bot->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
	if (!PS)
	{
		if (Bot) Bot->Destroy();
		return;
	}
	static const TCHAR* Names[] = {
		TEXT("BOT-OTTER"), TEXT("BOT-LYNX"), TEXT("BOT-BADGER"), TEXT("BOT-FERRET"), TEXT("BOT-MARTEN"), TEXT("BOT-BISON"),
		TEXT("BOT-VIPER"), TEXT("BOT-IBEX"), TEXT("BOT-WOLF"), TEXT("BOT-MOOSE"), TEXT("BOT-STOAT"), TEXT("BOT-COBRA")
	};
	static_assert(UE_ARRAY_COUNT(Names) > Capacity);
	const auto IsUsed = [this](const TCHAR* Name)
	{
		for (const APlayerState* Other : State()->PlayerArray)
		{
			if (IsValid(Other) && Other->GetPlayerName() == Name) return true;
		}
		return false;
	};
	for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Names)) && IsUsed(Names[NextBotName]); ++I)
	{
		NextBotName = (NextBotName + 1) % int32(UE_ARRAY_COUNT(Names));
	}
	ChangeName(Bot, Names[NextBotName], true);
	Bot->Setup(BotMap, BotLevel);
	TakeSeat(*Bot, *PS, Index);
	PS->LoadoutDeadline = 0.;
	Bot->ChooseArms(*this);
}

void ASearchDestroyGameMode::RemoveBot(int32 Index)
{
	if (!IsBot(Index)) return;
	auto* Bot = Seats[Index].Get();
	auto* PS = Bot->GetPlayerState<ASearchDestroyPlayerState>();
	UProModMatchLog::Note(this, TEXT("leave"), UProModMatchLog::Describe(PS) + TEXT(" gives its seat to a player"));
	Vacate(*PS, Bot->GetPawn());
	// Between rounds the previous pawn is still standing without a life to lose.
	if (APawn* Pawn = Bot->GetPawn()) Pawn->Destroy();
	Bot->Destroy();
	// A new opponent means a new duel, as after a departure.
	if (State()->Mode == EFieldMode::Duel && Current().Phase == EMatchPhase::Live) ResetMatch();
}

int32 ASearchDestroyGameMode::FindSeat(uint8 Team) const
{
	const auto Taken = SeatMask(false);
	auto Players = Taken;
	for (int32 I = 0; I < Capacity; ++I)
	{
		if (IsBot(I)) Players = FLobbyRules::Seats(Players & ~(1u << I));
	}
	const int32 Free = Team ? Lobby.FreeSeat(Players, Team == 1) : Lobby.FreeSeat(Players);
	if (Free < 0 || Players == Taken) return Free;
	const bool bBlue = Free < PlayersPerTeam;
	if (const int32 Empty = Lobby.FreeSeat(Taken, bBlue); Empty >= 0) return Empty;
	// Rather a bot that is out of the round than one in the middle of a fight.
	const int32 First = bBlue ? 0 : PlayersPerTeam;
	for (int32 I = First; I < First + PlayersPerTeam; ++I)
	{
		if (IsBot(I) && !Seats[I]->GetPawn()) return I;
	}
	return Free;
}

int32 ASearchDestroyGameMode::ClaimSeat(uint8 Team)
{
	const int32 Index = FindSeat(Team);
	if (Index >= 0) RemoveBot(Index);
	return Index;
}

void ASearchDestroyGameMode::TakeSeat(AController& PC, ASearchDestroyPlayerState& PS, int32 Index)
{
	// An arrival on the final scoreboard keeps this seat for the next match.
	Seats[Index] = &PC;
	PS.Slot = Index + 1;
	PS.bPickTeam = false;
	PS.RefusedTeam = 0;
	Wounds.Leave(PS.Slot);
	PS.ResetStandings();
	PS.NextOutfit = PS.IsBlue() ? 0 : 1;
	UProModMatchLog::Note(this, TEXT("team"), UProModMatchLog::Describe(&PS) + TEXT(" takes a seat"));
	// A standard match waits for a class or loadout as long as ProMod does. The solo drill submits its preset by itself.
	if (!State()->bProMod) PS.LoadoutDeadline = GetWorld()->GetTimeSeconds() + (State()->bPractice ? 3. : FLobbyRules::PickMs * .001);
	Publish();
}

bool ASearchDestroyGameMode::ChooseTeam(ASearchDestroyPlayerState* PS, uint8 Team)
{
	auto* PC = PS ? Cast<APlayerController>(PS->GetOwner()) : nullptr;
	if (!PC || Team > 2 || !State()->HasTeams() || bSolo) return false;
	const bool bJoining = PS->bPickTeam;
	const double Now = GetWorld()->GetTimeSeconds();
	if (!bJoining)
	{
		if (!Team || !PS->Slot || PS->Slot > Capacity || Seats[PS->Slot - 1].Get() != PC || PS->IsBlue() == (Team == 1) ||
			Now < PS->NextTeamChange) return false;
	}
	const int32 Index = ClaimSeat(Team);
	PS->RefusedTeam = Index < 0 ? Team : 0;
	PS->ForceNetUpdate();
	if (Index < 0)
	{
		UProModMatchLog::Note(this, TEXT("team"), UProModMatchLog::Describe(PS) +
			(Team == 1 ? TEXT(" cannot join Blue, it is full") : Team == 2 ? TEXT(" cannot join Orange, it is full") :
				TEXT(" finds no free seat")));
		return false;
	}
	if (bJoining)
	{
		TakeSeat(*PC, *PS, Index);
		return true;
	}
	PS->NextTeamChange = Now + 2.;
	const FString Before = UProModMatchLog::Describe(PS);
	Vacate(*PS, PC->GetPawn());
	// Between rounds the previous pawn is still standing without a life to lose.
	if (APawn* Pawn = PC->GetPawn()) Pawn->Destroy();
	Seats[Index] = PC;
	PS->Slot = Index + 1;
	UProModMatchLog::Note(this, TEXT("team"), Before + TEXT(" changes to ") + UProModMatchLog::Describe(PS));
	Wounds.Leave(PS->Slot);
	if (State()->bProMod && PS->ClassCount(PS->SelectedClass) > ASearchDestroyPlayerState::TeamLimit(PS->SelectedClass))
	{
		PS->SelectedClass = 255;
		PS->bReadyForSpawn = false;
	}
	if (PS->bReadyForSpawn) Connect(PS->Slot, true);
	Publish();
	RefreshSpectators();
	return true;
}

bool ASearchDestroyGameMode::SelectClass(ASearchDestroyPlayerState* PS, uint8 Id)
{
	if (!PS || PS->Slot > Capacity || !PS->CanSelectClass(Id) || Seats[PS->Slot - 1].Get() != PS->GetOwner() ||
		Current().Phase == EMatchPhase::MatchOver) return false;
	PS->SelectedClass = Id;
	UProModMatchLog::Note(this, TEXT("class"), UProModMatchLog::Describe(PS) + TEXT(" picks ") + UProModMatchLog::ClassLabel(Id));
	PS->NextWeapon = PS->ClassArm(Id);
	PS->NextOutfit = PS->IsBlue() ? 0 : 1;
	PS->LoadoutDeadline = 0.;
	EquipEarly(*PS);
	return true;
}

void ASearchDestroyGameMode::SelectSpecial(ASearchDestroyPlayerState* PS, bool bSmoke)
{
	if (!PS) return;
	PS->bNextSmoke = bSmoke;
	// Same rule as a class: at once during strategy time, otherwise with the next life.
	const APawn* Pawn = PS->GetPawn();
	auto* Kit = Pawn && Current().Phase == EMatchPhase::Strategy ? Pawn->FindComponentByClass<UFieldGrenadeComponent>() : nullptr;
	if (Kit) Kit->Issue(bSmoke);
}

void ASearchDestroyGameMode::SelectArms(ASearchDestroyPlayerState& PS, uint8 Id, uint8 Weapon, uint8 Sidearm)
{
	if (!FieldTuning::IsClassWeapon(Id, Weapon) || !FieldTuning::IsClassSidearm(Sidearm)) return;
	PS.ClassArms[Id] = Weapon;
	PS.NextSidearm = Sidearm;
	if (PS.SelectedClass != Id) return;
	PS.NextWeapon = Weapon;
	EquipEarly(PS);
}

void ASearchDestroyGameMode::EquipEarly(ASearchDestroyPlayerState& PS)
{
	// Nobody has used a weapon before the round goes live. Later choices wait for the next life.
	const APawn* Pawn = PS.GetPawn();
	if (Pawn && Current().Phase == EMatchPhase::Strategy) Equip(PS, *Pawn);
}

bool ASearchDestroyGameMode::CallTimeout(ASearchDestroyPlayerState* PS)
{
	// Round zero is the warm-up or the knife round.
	const auto View = Current();
	if (!bCompetitive || !PS || !PS->Slot || !View.Round || View.Phase == EMatchPhase::MatchOver ||
		!Pause.CallTimeout(PS->IsBlue() ? ETeam::Blue : ETeam::Orange)) return false;
	Publish();
	return true;
}

void ASearchDestroyGameMode::AssignClasses()
{
	for (const auto& Seat : Seats)
	{
		auto* PS = Seat.IsValid() ? Seat->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
		if (!PS || PS->SelectedClass != 255) continue;
		// Assault can fill a whole team.
		if (SelectClass(PS, 0))
		{
			UProModMatchLog::Note(this, TEXT("class"), UProModMatchLog::Describe(PS) + TEXT(" made no choice in time"));
		}
		PS->ForceNetUpdate();
	}
}

bool ASearchDestroyGameMode::RemovePlayer(ASearchDestroyPlayerState* PS)
{
	auto* PC = PS ? Cast<APlayerController>(PS->GetOwner()) : nullptr;
	if (!PC || PC->IsLocalPlayerController()) return false;
	UProModMatchLog::Note(this, TEXT("leave"), UProModMatchLog::Describe(PS) + TEXT(" is removed by the host"));
	// The session destroys the pawn first. Drop a carried case where the player stood.
	Eliminate(PC->GetPawn(), nullptr);
	return GameSession->KickPlayer(PC, FText::GetEmpty());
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
		Connect(PS->Slot, true);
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
	if (PS)
	{
		UProModMatchLog::Note(this, TEXT("leave"), FString::Printf(TEXT("%s left, last ping %d ms"),
			*UProModMatchLog::Describe(PS), FMath::RoundToInt32(PS->GetPingInMilliseconds())));
	}
	if (PS && PS->Slot && Seats[PS->Slot - 1].Get(true) == Exiting)
	{
		Vacate(*PS, Exiting->GetPawn());
		// A new opponent means a new duel. Neither player's previous score carries over.
		if (State()->Mode == EFieldMode::Duel && Current().Phase == EMatchPhase::Live) ResetMatch();
		else Publish();
	}
	Super::Logout(Exiting);
}

void ASearchDestroyGameMode::Vacate(ASearchDestroyPlayerState& PS, APawn* Pawn)
{
	RemoveLife(PS.Slot, Pawn, 0);
	Wounds.Leave(PS.Slot);
	Pause.Leave(PS.Slot - 1);
	Connect(PS.Slot, false);
	Spawned[PS.Slot - 1] = false;
	Seats[PS.Slot - 1].Reset();
	PS.Slot = 0;
}

bool ASearchDestroyGameMode::CanSpectate_Implementation(APlayerController* Viewer, APlayerState* Target)
{
	if (!Viewer || Viewer->GetPawn() || !State()->HasTeams()) return false;
	const auto* From = Viewer->GetPlayerState<ASearchDestroyPlayerState>();
	const auto* To = Cast<ASearchDestroyPlayerState>(Target);
	return From && To && From != To && From->Slot && To->Slot && From->bReadyForSpawn && From->IsBlue() == To->IsBlue() &&
		Seats[From->Slot - 1] == Viewer && Seats[To->Slot - 1].Get() == To->GetOwner() &&
		Current().Players[To->Slot - 1].bAlive && To->GetPawn();
}

void ASearchDestroyGameMode::RefreshSpectators()
{
	if (!State()->HasTeams()) return;
	for (auto& Seat : Seats)
	{
		auto* Viewer = Cast<APlayerController>(Seat.Get());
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

bool ASearchDestroyGameMode::HoldForReadyUp(uint64 Now)
{
	if (Pause.IsOpen())
	{
		for (int32 I = 0; I < Capacity; ++I)
		{
			// Bots are ready as soon as they can play.
			if (IsBot(I) && !(Pause.Ready() & (1u << I)) && (SeatMask(true) & (1u << I)) && Pause.Toggle(I)) Publish();
		}
		const auto Before = Pause.StartsAt();
		if (Pause.Advance(SeatMask(false), Lobby.HasOpponents(SeatMask(true)), Now)) return false;
		if (Before != Pause.StartsAt()) Publish();
		return true;
	}
	PauseCaller = ETeam::Unassigned;
	if (Rules.IsHalfTime())
	{
		Pause.NewHalf();
		Pause.Open(Now, false);
	}
	else
	{
		PauseCaller = Pause.TakeTimeout();
		if (PauseCaller == ETeam::Unassigned) return !Lobby.HasOpponents(SeatMask(true));
		Pause.Open(Now, true);
	}
	Publish();
	return true;
}

void ASearchDestroyGameMode::StartIfReady()
{
	const uint64 Now = NowMs();
	auto Active = SeatMask(true);
	if (bSolo)
	{
		if (!Active) return;
	}
	else if (bCompetitive || Pause.IsOpen())
	{
		if (HoldForReadyUp(Now)) return;
	}
	else if (!Lobby.HasOpponents(Active)) return;

	if (!bLayoutReady) BuildLayout();
	if (bKnifeRound && WarmUp.IsWarmUp())
	{
		if (!Rules.StartKnife(Now, Active)) return;
		// Both are round zero, so what still flies or smokes would stay.
		for (TActorIterator<AFieldGrenade> It(GetWorld()); It; ++It) It->Destroy();
	}
	else if (bObjectiveMode)
	{
		if (bSolo) Active = 1 | (1 << PlayersPerTeam);
		if (!Rules.StartRound(Rules.Snapshot().Round + 1, Now, Active)) return;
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
	if (WarmUp.IsWarmUp())
	{
		// Nothing from the warm-up reaches the match.
		WarmUp = FRespawnRules{};
		Wounds = {};
		State()->Kills.Reset();
	}
	for (auto& Seat : Seats)
	{
		if (Seat.IsValid() && Seat->GetPawn()) Seat->GetPawn()->Destroy();
	}
	AFieldBreakables::Restore(GetWorld());
	NextRoundAt = 0.;
	bExploded = false;
	if (bCompetitive) CaseFloor = CaseStart();
	Publish();
	Opening = 0;
	for (int32 I = 0; I < Capacity; ++I)
	{
		// Ten bodies in one frame are a visible hitch, so the bots follow in the next ones.
		if (IsBot(I)) Opening |= 1u << I;
		else SpawnSlot(I, true);
	}
}

void ASearchDestroyGameMode::OpenRules()
{
	Rules = FMatchRules{};
	for (uint32 Id = 1; Id <= Capacity; ++Id)
	{
		Rules.AddPlayer(Id, Id <= PlayersPerTeam ? ETeam::Blue : ETeam::Orange);
	}
	Pause = FReadyUpRules{};
	PauseCaller = ETeam::Unassigned;
	bExploded = false;
	if (bCompetitive) Rules.Configure(CompetitiveFormat);
	WarmUp = FRespawnRules{};
	if (!State()->HasTeams() || State()->bPractice) return;
	WarmUp.StartWarmUp(NowMs());
	Pause.Open(NowMs(), false);
}

void ASearchDestroyGameMode::PickSide(const ASearchDestroyPlayerState& PS, bool bAttack)
{
	if (!Rules.PickSide(PS.IsBlue() ? ETeam::Blue : ETeam::Orange, bAttack)) return;
	NextRoundAt = GetWorld()->GetTimeSeconds();
	UProModMatchLog::Note(this, TEXT("round"), UProModMatchLog::Describe(&PS) +
		(bAttack ? TEXT(" picks attack") : TEXT(" picks defense")));
}

void ASearchDestroyGameMode::ResetMatch()
{
	AFieldBreakables::Restore(GetWorld());
	OpenRules();
	Respawn = FRespawnRules{};
	Wounds = {};
	Lobby.Open();
	CaseFloor = FVector::ZeroVector;
	NextRoundAt = NextMatchAt = 0.;
	Opening = 0;
	for (int32 I = 0; I < Capacity; ++I)
	{
		Spawned[I] = false;
		auto* PC = Seats[I].Get();
		auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
		if (!PS) continue;
		PS->ResetStandings();
		if (APawn* Pawn = PC->GetPawn()) Pawn->Destroy();
		if (PS->bReadyForSpawn) Connect(PS->Slot, true);
	}
	Publish();
}

void ASearchDestroyGameMode::NextMatch()
{
	// A single map for this mode restarts in place, without a reload or reconnects.
	auto* Servers = GetGameInstance()->GetSubsystem<UProModLanServers>();
	if (!Servers || !Servers->OpenNextMap()) ResetMatch();
}

FTransform ASearchDestroyGameMode::SafeSpawn(int32 Index) const
{
	// Prefer distance from living opponents, and strongly prefer points they cannot see.
	const bool bIndividual = State()->Mode == EFieldMode::FreeForAll;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(SafeSpawn), false);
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
		for (int32 I = 0; I < Capacity; ++I)
		{
			const APawn* Other = Seats[I].IsValid() ? Seats[I]->GetPawn().Get() : nullptr;
			if (!Other || (!bIndividual && (I < PlayersPerTeam) == (Index < PlayersPerTeam))) continue;
			Clearance = FMath::Min(Clearance, FVector::Dist2D(Center, Other->GetActorLocation()));
			if (!GetWorld()->LineTraceTestByChannel(Other->GetPawnViewLocation(), Center + FVector(0,0,60),
				ECC_Visibility, Query)) ++Exposed;
		}
		const double Score = Clearance / (1. + 4. * Exposed);
		if (Score > BestScore)
		{
			BestScore = Score;
			Best = Candidate;
		}
	};
	Consider(Starts[Index]);
	for (const FTransform& Point : SpawnPoints) Consider(Point);
	return Best;
}

void ASearchDestroyGameMode::SpawnSlot(int32 Index, bool bOpening)
{
	auto* PC = Seats[Index].Get();
	if (!PC || PC->GetPawn() || !Current().Players[Index].bAlive) return;
	auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>();
	if (!PS || !PS->bReadyForSpawn) return;
	const bool bSwap = bObjectiveMode && Current().Attackers == ETeam::Orange;
	const int32 Start = bSwap ? (Index + PlayersPerTeam) % Capacity : Index;
	const bool bFixed = !WarmUp.IsWarmUp() && (bObjectiveMode || (bOpening && State()->Mode != EFieldMode::FreeForAll));
	RestartPlayerAtTransform(PC, bFixed ? Starts[Start] : SafeSpawn(Index));
	if (PC->GetPawn())
	{
		Wounds.Clear(PS->Slot);
		PS->Popup = {};
		Spawned[Index] = true;
		Equip(*PS, *PC->GetPawn());
	}
}

void ASearchDestroyGameMode::Equip(ASearchDestroyPlayerState& PS, const APawn& Pawn)
{
	PS.LifeClass = PS.SelectedClass;
	// Each team is one faction with one look, the same for every viewer.
	const uint8 Outfit = State()->HasTeams() ? uint8(!PS.IsBlue()) : PS.NextOutfit;
	const bool bKnife = Current().Phase == EMatchPhase::Knife;
	Pawn.FindComponentByClass<USearchDestroyCombat>()->EquipForLife(bKnife ? PS.NextSidearm : PS.NextWeapon,
		FieldFaction::Side(State()->Pairing, Outfit == 0), PS.NextSidearm);
	if (auto* Kit = Pawn.FindComponentByClass<UFieldGrenadeComponent>()) Kit->Issue(PS.bNextSmoke, !bKnife);
}

void ASearchDestroyGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateBots();
	if (Current().Phase == EMatchPhase::MatchOver)
	{
		if (NextMatchAt && GetWorld()->GetTimeSeconds() >= NextMatchAt) NextMatch();
		return;
	}
	const uint64 Now = NowMs();
	if (State()->bProMod && Lobby.MustPick(SeatMask(false), SeatMask(true), Now)) AssignClasses();
	RefreshSeats();
	const auto Before = Current();
	// A timeout gives an empty side its full five minutes to return.
	const bool bTimeout = Pause.IsTimeout() && Now < *Pause.EndsAt();
	if (!bSolo && !bTimeout && Before.Phase != EMatchPhase::Waiting && Before.Phase != EMatchPhase::WarmUp &&
		Before.Phase != EMatchPhase::MatchOver && Lobby.IsAbandoned(SeatMask(true), Now))
	{
		UProModMatchLog::Note(this, TEXT("round"), TEXT("one side stayed empty, the match resets"));
		ResetMatch();
		return;
	}
	if (Before.Phase == EMatchPhase::Waiting || Before.Phase == EMatchPhase::RoundOver)
	{
		if (GetWorld()->GetTimeSeconds() >= NextRoundAt) StartIfReady();
		return;
	}
	if (Before.Phase == EMatchPhase::MatchOver) return;
	if (Before.Phase == EMatchPhase::WarmUp)
	{
		if (!bLayoutReady) BuildLayout();
		StartIfReady();
		if (!WarmUp.IsWarmUp()) return;
	}
	AdvanceTo(Now);
	if (Rules.Snapshot().HolderId) UpdateHold(Now);
	const auto After = Current();
	if (GetWorld()->GetTimeSeconds() >= NextSightCheck) UpdateCaseSight(After);
	bool bChanged = Before.Phase != After.Phase || Before.HolderId != After.HolderId;
	if (IsRoundRunning(After.Phase))
	{
		int32 BotsLeft = 2;
		for (int32 I = 0; I < Capacity; ++I)
		{
			const uint32 Bit = 1u << I;
			if (!After.Players[I].bAlive || !Seats[I].IsValid())
			{
				Opening &= ~Bit;
				continue;
			}
			if (!Seats[I]->GetPawn())
			{
				const bool bOpens = (Opening & Bit) != 0;
				if (!bOpens && ((bObjectiveMode && After.Phase != EMatchPhase::WarmUp) || Spawned[I])) RemoveLife(I + 1, nullptr, 0);
				else if (!IsBot(I) || BotsLeft-- > 0)
				{
					Opening &= ~Bit;
					SpawnSlot(I, bOpens);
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
	const uint32 Holder = View.HolderId;
	auto* HolderController = Holder ? Seats[Holder - 1].Get() : nullptr;
	const APawn* Worker = HolderController ? HolderController->GetPawn().Get() : nullptr;
	for (const auto& Seat : Seats)
	{
		auto* PS = Seat.IsValid() ? Seat->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
		if (!PS) continue;
		const bool bVisible = Carrier && State()->CanSeeCarrier(Seat->GetPawn(), Carrier, uint8(View.HoldSite));
		const uint8 Id = bVisible ? View.CarrierId : 0;
		const uint8 Site = bVisible ? uint8(View.HoldSite) : 0;
		// Whoever sees any part of the worker sees the pose that shots hit.
		const uint8 Working = Worker && State()->CanSeeWorker(Seat->GetPawn(), Worker) ? uint8(Holder) : 0;
		if (Id == PS->VisibleCarrier && Site == PS->PlacementSite && Working == PS->VisibleWorker) continue;
		PS->VisibleCarrier = Id;
		PS->PlacementSite = Site;
		PS->VisibleWorker = Working;
		PS->ForceNetUpdate();
	}
}

void ASearchDestroyGameMode::Publish()
{
	if (bCompetitive && !bExploded && Current().Result == ERoundResult::Detonation)
	{
		bExploded = true;
		Explode();
	}
	const auto View = Current();
	if (View.Phase == EMatchPhase::MatchOver && !NextMatchAt)
	{
		NextMatchAt = GetWorld()->GetTimeSeconds() + FLobbyRules::ResultMs * .001;
	}
	const auto StartMs = Pause.StartsAt();
	auto* GS = State();
	GS->StartsAt = View.Phase == EMatchPhase::MatchOver ? NextMatchAt : StartMs ? *StartMs * .001 : 0.;
	GS->bPaused = Pause.IsOpen();
	GS->TimeoutEnds = Pause.IsTimeout() ? *Pause.EndsAt() * .001 : 0.;
	GS->TimeoutTeam = uint8(Pause.IsOpen() ? PauseCaller : Pause.Called());
	GS->Timeouts = uint8(!bCompetitive ? 0 : (Pause.HasTimeout(ETeam::Blue) ? 1 : 0) | (Pause.HasTimeout(ETeam::Orange) ? 2 : 0));
	GS->Publish(View, CaseFloor);
	for (auto& Seat : Seats)
	{
		if (auto* PC = Seat.Get())
		{
			if (auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>())
			{
				PS->bReadyUp = PS->Slot && (Pause.Ready() & (1u << (PS->Slot - 1)));
				PS->PublishPrivate(View);
			}
		}
	}
	UpdateCaseSight(View);
	if (View.Phase == EMatchPhase::RoundOver && !NextRoundAt)
	{
		NextRoundAt = GetWorld()->GetTimeSeconds() +
			(IsSideChoice(View) ? FMatchRules::SideMs * .001 : ASearchDestroyGameState::IntermissionSeconds);
	}
	UProModMatchLog::Watch(*GS, View);
}

bool ASearchDestroyGameMode::CanFight(const APawn* Pawn, uint32 Round)
{
	return HasLivePawn(Pawn, Round) && Current().HolderId != Pawn->GetPlayerState<ASearchDestroyPlayerState>()->Slot;
}

bool ASearchDestroyGameMode::IsRunning(uint32 Round)
{
	const auto Before = Current();
	AdvanceTo(NowMs());
	const auto View = Current();
	if (Before.Phase != View.Phase) Publish();
	return Round == View.Round && IsFighting(View.Phase);
}

bool ASearchDestroyGameMode::HasLivePawn(const APawn* Pawn, uint32 Round)
{
	if (!IsValid(Pawn)) return false;
	const auto* PS = Pawn->GetPlayerState<ASearchDestroyPlayerState>();
	if (!PS || !PS->Slot || !Pawn->GetController() || Seats[PS->Slot - 1] != Pawn->GetController() ||
		Pawn->GetController()->GetPawn() != Pawn) return false;
	return IsRunning(Round) && Current().Players[PS->Slot - 1].bAlive;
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
		(State()->Mode == EFieldMode::FreeForAll || State()->bProMod || From->IsBlue() != To->IsBlue()) &&
		HasLivePawn(Shooter, View.Round);
}

bool ASearchDestroyGameMode::CanBlast(uint32 Thrower, uint32 Round, const APawn* Victim)
{
	if (!Thrower || Thrower > Capacity || !Seats[Thrower - 1].IsValid() || !State()->bProMod) return false;
	return HasLivePawn(Victim, Round);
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

void ASearchDestroyGameMode::Eliminate(APawn* Victim, APawn* Killer, bool bGrenade)
{
	if (!IsValid(Victim) || (Killer && !CanDamage(Killer, Victim))) return;
	const auto* PS = Victim->GetPlayerState<ASearchDestroyPlayerState>();
	if (!PS || !PS->Slot || Seats[PS->Slot - 1].Get(true) != Victim->GetController()) return;
	RemoveLife(PS->Slot, Victim, Killer ? Killer->GetPlayerState<ASearchDestroyPlayerState>()->Slot : 0, false, bGrenade);
}

void ASearchDestroyGameMode::Perish(APawn* Victim, uint32 Killer)
{
	const auto* PS = IsValid(Victim) ? Victim->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
	if (!PS || !PS->Slot || Seats[PS->Slot - 1].Get(true) != Victim->GetController()) return;
	const bool bScores = Killer && Killer <= Capacity && Killer != PS->Slot && Seats[Killer - 1].IsValid();
	RemoveLife(PS->Slot, Victim, bScores ? Killer : 0, true, bScores);
}

void ASearchDestroyGameMode::RemoveLife(uint32 Slot, APawn* Victim, uint32 Killer, bool bBody, bool bGrenade)
{
	const auto Before = Current();
	const bool bWarmUp = WarmUp.IsWarmUp();
	const bool bCounts = !bWarmUp && Before.Phase != EMatchPhase::Knife;
	// ProMod allows friendly fire. It costs a life and never earns a score.
	const bool bTeamKill = Killer && State()->HasTeams() && (Killer <= PlayersPerTeam) == (Slot <= PlayersPerTeam);
	const bool bAccepted = bObjectiveMode && !bWarmUp ? Rules.Eliminate(Before.Round, Slot, NowMs()) :
		(bWarmUp ? WarmUp : Respawn).Eliminate(Slot, bTeamKill ? 0 : Killer, NowMs(), bBody);
	if (bAccepted)
	{
		if (!bWarmUp) NoteKill(Slot, Victim, Killer, bGrenade);
		ShowKill(Slot, Killer, bBody, bGrenade);
		Spawned[Slot - 1] = false;
		if (Before.CarrierId == Slot) DropAt(Victim);
		// Eliminate is the only commit point for a kill, including lethal headshots.
		const uint16 Helpers = Wounds.TakeAssists(Slot, Killer);
		if (Killer && !bTeamKill && bCounts)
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
		if (auto* PC = Seats[Slot - 1].Get(); PC && bCounts)
		{
			if (auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>()) ++PS->Deaths;
		}
		if (IsValid(Victim) && (Killer || bBody)) Fall(*Victim);
		else if (IsValid(Victim)) Victim->Destroy();
		RefreshSpectators();
	}
	Publish();
}

void ASearchDestroyGameMode::NoteKill(uint32 Slot, const APawn* Victim, uint32 Killer, bool bGrenade) const
{
	if (GetNetMode() == NM_Standalone) return;
	const auto Find = [this](uint32 Id)
	{
		const auto* PC = Id ? Seats[Id - 1].Get(true) : nullptr;
		return PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
	};
	const auto* To = Find(Slot);
	const auto* From = Find(Killer);
	if (!To) return;
	if (!From)
	{
		UProModMatchLog::Note(this, TEXT("kill"), UProModMatchLog::Describe(To) + TEXT(" lost a life"));
		return;
	}
	const APawn* Shooter = From->GetPawn();
	const auto* Combat = Shooter ? Shooter->FindComponentByClass<USearchDestroyCombat>() : nullptr;
	const FString Means = bGrenade ? FString(TEXT("with a grenade")) : Combat && Combat->IsStriking() ? FString(TEXT("with the knife")) :
		TEXT("holding ") + FString(UTF8_TO_TCHAR(FieldTuning::Label(Combat ? Combat->GetWeaponIndex() : INDEX_NONE)));
	UProModMatchLog::Note(this, TEXT("kill"), FString::Printf(TEXT("%s killed %s%s, %s, %.0f m, ping %d and %d ms"),
		*UProModMatchLog::Describe(From), *UProModMatchLog::Describe(To),
		State()->HasTeams() && From->IsBlue() == To->IsBlue() ? TEXT(" of the same team") : TEXT(""),
		*Means,
		Shooter && Victim ? FVector::Dist(Shooter->GetActorLocation(), Victim->GetActorLocation()) * .01 : 0.,
		FMath::RoundToInt32(From->GetPingInMilliseconds()), FMath::RoundToInt32(To->GetPingInMilliseconds())));
}

void ASearchDestroyGameMode::ShowKill(uint32 Slot, uint32 Killer, bool bBody, bool bGrenade)
{
	// A player who leaves or changes teams loses a life without a line.
	if (!Killer && !bBody && !bGrenade) return;
	const auto* To = Seats[Slot - 1].IsValid() ? Seats[Slot - 1]->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
	const auto* From = Killer && Seats[Killer - 1].IsValid() ?
		Seats[Killer - 1]->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
	if (!To) return;
	uint8 Cause = FFieldKill::Fall;
	if (bGrenade) Cause = FFieldKill::Grenade;
	else if (From)
	{
		const auto* Combat = From->GetPawn() ? From->GetPawn()->FindComponentByClass<USearchDestroyCombat>() : nullptr;
		if (Combat && Combat->IsStriking()) Cause = FFieldKill::Knife;
		else if (Combat && FieldTuning::IsWeapon(Combat->GetWeaponIndex())) Cause = uint8(Combat->GetWeaponIndex());
	}
	State()->AddKill(From, *To, Cause);
}

void ASearchDestroyGameMode::Fall(APawn& Victim)
{
	// Remove the life immediately. Keep only the non-blocking Field
	// reaction long enough to finish before a potential respawn.
	Victim.FindComponentByClass<USearchDestroyCombat>()->PlayElimination();
	Victim.SetCanBeDamaged(false);
	Victim.SetActorEnableCollision(false);
	CastChecked<ACharacter>(&Victim)->GetCharacterMovement()->DisableMovement();
	Victim.GetController()->UnPossess();
	Victim.SetLifeSpan(1.5f);
}

void ASearchDestroyGameMode::Explode()
{
	// The round is settled, so only a lethal dose matters. Everybody else starts the next round unhurt.
	const auto View = Current();
	const FVector Origin = CaseFloor + FVector(0,0,35);
	for (int32 I = 0; I < Capacity; ++I)
	{
		APawn* Pawn = Seats[I].IsValid() ? Seats[I]->GetPawn().Get() : nullptr;
		if (!Pawn || !View.Players[I].bAlive) continue;
		const double Distance = FVector::Dist(Origin, Pawn->GetActorLocation());
		const double Damage = Distance < BlastRadius ? 200. - 180. * Distance / BlastRadius : 0.;
		if (Damage < Pawn->FindComponentByClass<USearchDestroyCombat>()->GetHealth() ||
			!FieldGrenadeTuning::HasBlastPath(*GetWorld(), Origin, Pawn->GetActorLocation()) ||
			!Rules.Blast(View.Round, I + 1)) continue;
		Spawned[I] = false;
		if (auto* PS = Seats[I]->GetPlayerState<ASearchDestroyPlayerState>())
		{
			++PS->Deaths;
			UProModMatchLog::Note(this, TEXT("kill"), UProModMatchLog::Describe(PS) + TEXT(" died in the explosion"));
		}
		Fall(*Pawn);
	}
	AFieldBreakables::Blast(GetWorld(), Origin, FieldBreaking::CaseGlass, FieldBreaking::CaseProps);
	RefreshSpectators();
}

FVector ASearchDestroyGameMode::CaseStart() const
{
	// One step in front of the first attacker. The attacking start stays fixed after halftime.
	const FVector At = Starts[0].TransformPosition(FVector(130,0,0));
	FCollisionQueryParams Query(SCENE_QUERY_STAT(SearchDestroyCaseStart), false);
	for (const auto& Seat : Seats)
	{
		if (Seat.IsValid() && Seat->GetPawn()) Query.AddIgnoredActor(Seat->GetPawn());
	}
	FHitResult Hit;
	return GetWorld()->LineTraceSingleByChannel(Hit, At, At - FVector(0,0,400), ECC_Pawn, Query) ?
		FVector(Hit.ImpactPoint) : Starts[0].GetLocation() - FVector(0,0,105);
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

void ASearchDestroyGameMode::Objective(AController* PC, uint32 Round, bool bPressed, bool bDrop)
{
	const auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>();
	APawn* Pawn = PC->GetPawn();
	if (!PS || !PS->Slot || Seats[PS->Slot - 1] != PC) return;
	if (Pause.IsOpen())
	{
		// A player without a class cannot spawn, so the first choice comes before the mark.
		if (bPressed && !bDrop && PS->bReadyForSpawn && Pause.Toggle(PS->Slot - 1))
		{
			Publish();
			UProModMatchLog::Note(this, TEXT("ready"), UProModMatchLog::Describe(PS) +
				(PS->bReadyUp ? TEXT(" is ready") : TEXT(" is no longer ready")));
		}
		return;
	}
	if (IsSideChoice(Current()))
	{
		// Use attacks and Drop defends. A player who is out can pick too.
		if (bPressed && !Round) PickSide(*PS, !bDrop);
		return;
	}
	if (!bObjectiveMode || !Pawn) return;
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
