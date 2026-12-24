#include "Match/SearchDestroyState.h"

#include "Diagnostics/ProModMatchLog.h"
#include "Effects/MapMood.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Equipment/FieldTuning.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Match/LobbyRules.h"
#include "Match/MatchRules.h"
#include "Match/ReadyUpRules.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/RespawnRules.h"
#include "Net/UnrealNetwork.h"
#include "Replays/ProModDemos.h"

using namespace ProMod;

namespace
{
// A client estimates the server clock and can lag a little. Never show more than the full countdown.
int32 SecondsUntil(const AGameStateBase& State, double At, uint32 LimitMs)
{
	return FMath::Clamp(FMath::CeilToInt32(At - State.GetServerWorldTimeSeconds()), 0, int32(LimitMs / 1000));
}
}

void ASearchDestroyGameState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ASearchDestroyGameState, Status);
	DOREPLIFETIME(ASearchDestroyGameState, SiteA);
	DOREPLIFETIME(ASearchDestroyGameState, SiteB);
	DOREPLIFETIME(ASearchDestroyGameState, FinalNames);
	DOREPLIFETIME(ASearchDestroyGameState, FinalDeaths);
	DOREPLIFETIME(ASearchDestroyGameState, FinalScores);
	DOREPLIFETIME(ASearchDestroyGameState, FinalAssists);
	DOREPLIFETIME(ASearchDestroyGameState, bPractice);
	DOREPLIFETIME(ASearchDestroyGameState, bProMod);
	DOREPLIFETIME(ASearchDestroyGameState, Mode);
	DOREPLIFETIME(ASearchDestroyGameState, Pairing);
	DOREPLIFETIME(ASearchDestroyGameState, Weather);
	DOREPLIFETIME(ASearchDestroyGameState, StartsAt);
	DOREPLIFETIME(ASearchDestroyGameState, bPaused);
	DOREPLIFETIME(ASearchDestroyGameState, TimeoutEnds);
	DOREPLIFETIME(ASearchDestroyGameState, TimeoutTeam);
	DOREPLIFETIME(ASearchDestroyGameState, Timeouts);
	DOREPLIFETIME(ASearchDestroyGameState, bDropped);
	DOREPLIFETIME(ASearchDestroyGameState, CaseLocation);
	DOREPLIFETIME(ASearchDestroyGameState, Kills);
}

void ASearchDestroyGameState::OnRep_Weather()
{
	if (auto* Mood = GetWorld()->GetSubsystem<UMapMood>()) Mood->Choose();
}

double ASearchDestroyGameState::GetServerWorldTimeSeconds() const
{
	const UWorld* World = GetWorld();
	if (World && World->IsPlayingReplay())
	{
		const auto* Demos = World->GetGameInstance() ? World->GetGameInstance()->GetSubsystem<UProModDemos>() : nullptr;
		if (Demos) return Demos->GetServerTime();
	}
	return Super::GetServerWorldTimeSeconds();
}

void ASearchDestroyGameState::AddKill(const ASearchDestroyPlayerState* Killer, const ASearchDestroyPlayerState& Victim, uint8 Cause)
{
	if (!HasAuthority()) return;
	if (Kills.Num() >= KillLines) Kills.RemoveAt(0, Kills.Num() - KillLines + 1);
	FFieldKill& Line = Kills.AddDefaulted_GetRef();
	if (Killer)
	{
		Line.Killer = Killer->GetPlayerName();
		Line.KillerSlot = uint8(Killer->Slot);
	}
	Line.Victim = Victim.GetPlayerName();
	Line.VictimSlot = uint8(Victim.Slot);
	Line.Cause = Cause;
	Line.At = GetServerWorldTimeSeconds();
	ForceNetUpdate();
}

void ASearchDestroyGameState::Publish(const FMatchSnapshot& View, FVector CaseFloor)
{
	// Derive the new deadline only on phase changes. Replication stays idle between events.
	if (Status.Phase != uint8(View.Phase) || Status.Round != View.Round)
	{
		Status.Deadline = GetServerWorldTimeSeconds() +
			(IsSideChoice(View) ? FMatchRules::SideMs * .001 : View.Phase == EMatchPhase::RoundOver ? IntermissionSeconds :
				View.RemainingMs * .001);
	}
	Status.Round = uint8(View.Round);
	Status.Phase = uint8(View.Phase);
	Status.Site = uint8(View.ActiveSite);
	Status.Winner = uint8(View.Winner);
	Status.WinnerId = uint8(View.WinnerId);
	if (View.Phase != EMatchPhase::MatchOver && !FinalNames.IsEmpty())
	{
		FinalNames.Reset();
		FinalDeaths.Reset();
		FinalScores.Reset();
		FinalAssists.Reset();
		Status.Kills.Reset();
	}
	if (Mode == EFieldMode::FreeForAll && View.Phase != EMatchPhase::MatchOver)
	{
		Status.Kills.Reset();
		for (auto Score : View.Kills) Status.Kills.Add(uint8(Score));
	}
	if (View.Phase == EMatchPhase::MatchOver && FinalNames.IsEmpty())
	{
		FinalNames.SetNum(2 * PlayersPerTeam);
		FinalDeaths.Init(INDEX_NONE, FinalNames.Num());
		FinalScores.Init(0, FinalNames.Num());
		FinalAssists.Init(0, FinalNames.Num());
		Status.Kills.Init(0, FinalNames.Num());
		for (const APlayerState* Other : PlayerArray)
		{
			const auto* Player = Cast<ASearchDestroyPlayerState>(Other);
			if (!Player || !Player->Slot) continue;
			const int32 Index = Player->Slot - 1;
			FinalNames[Index] = Player->GetPlayerName();
			FinalDeaths[Index] = Player->Deaths;
			FinalScores[Index] = FMath::RoundToInt(Player->GetScore());
			FinalAssists[Index] = Player->Assists;
			Status.Kills[Index] = uint8(Player->Kills);
		}
	}
	Status.Result = uint8(View.Result);
	Status.Attackers = uint8(View.Attackers);
	Status.BlueScore = uint8(View.BlueScore);
	Status.OrangeScore = uint8(View.OrangeScore);
	Status.Alive = 0;
	for (const auto& Player : View.Players)
	{
		if (Player.bAlive) Status.Alive |= 1u << (Player.Id - 1);
	}
	bDropped = Mode == EFieldMode::SearchDestroy && View.CarrierId == 0 &&
		(View.Phase == EMatchPhase::Live || View.Phase == EMatchPhase::Strategy);
	if (bDropped || View.Phase == EMatchPhase::Planted || View.Result == ERoundResult::Defused)
	{
		CaseLocation = CaseFloor;
	}
	else CaseLocation = FVector::ZeroVector;
	ForceNetUpdate();
}

bool ASearchDestroyGameState::IsBetweenRounds() const
{
	return EMatchPhase(Status.Phase) == EMatchPhase::RoundOver && GetServerWorldTimeSeconds() >= Status.Deadline;
}

int32 ASearchDestroyGameState::SecondsToStart() const
{
	const auto Limit = bPaused ? FReadyUpRules::CountdownMs : FLobbyRules::ResultMs;
	return StartsAt > 0. ? SecondsUntil(*this, StartsAt, Limit) : INDEX_NONE;
}

int32 ASearchDestroyGameState::TimeoutSeconds() const
{
	return TimeoutEnds > 0. ? SecondsUntil(*this, TimeoutEnds, FReadyUpRules::TimeoutMs) : 0;
}

int32 ASearchDestroyGameState::SideSeconds() const
{
	return SecondsUntil(*this, Status.Deadline, FMatchRules::SideMs);
}

FMatchSnapshot ASearchDestroyGameState::Snapshot() const
{
	FMatchSnapshot View;
	View.Round = Status.Round;
	View.Phase = EMatchPhase(Status.Phase);
	View.ActiveSite = ESite(Status.Site);
	View.Winner = ETeam(Status.Winner);
	View.WinnerId = Status.WinnerId;
	for (int32 I = 0; I < Status.Kills.Num() && I < int32(View.Kills.size()); ++I)
	{
		View.Kills[I] = Status.Kills[I];
	}
	View.Result = ERoundResult(Status.Result);
	View.Attackers = ETeam(Status.Attackers);
	View.BlueScore = Status.BlueScore;
	View.OrangeScore = Status.OrangeScore;
	if (View.Phase == EMatchPhase::Live || View.Phase == EMatchPhase::Planted || View.Phase == EMatchPhase::Strategy ||
		View.Phase == EMatchPhase::Knife)
	{
		const auto Limit = Mode != EFieldMode::SearchDestroy ? FRespawnRules::DurationMs :
			View.Phase == EMatchPhase::Strategy ? CompetitiveFormat.StrategyMs :
			View.Phase == EMatchPhase::Planted ? FMatchRules::PlantedMs : FMatchRules::RoundMs;
		View.RemainingMs = uint32(FMath::Clamp((Status.Deadline - GetServerWorldTimeSeconds()) * 1000., 0., double(Limit)));
	}
	for (uint32 I = 0; I < View.Players.size(); ++I)
	{
		View.Players[I] = {I + 1, I < PlayersPerTeam ? ETeam::Blue : ETeam::Orange, (Status.Alive & (1u << I)) != 0};
	}
	return View;
}

bool ASearchDestroyGameState::CanSeeCarrier(const APawn* Observer, const APawn* Carrier, uint8 Site) const
{
	if (!IsValid(Observer) || !IsValid(Carrier) || Carrier->IsHidden()) return false;
	if (Observer == Carrier) return true;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(SearchDestroyCaseSight), true, Observer);
	Query.AddIgnoredActor(Carrier);
	const FVector Eye = Observer->GetPawnViewLocation();
	if (GetWorld()->LineTraceTestByChannel(Eye, Carrier->GetActorLocation(), ECC_Visibility, Query) ||
		GetWorld()->LineTraceTestByChannel(Eye, Carrier->GetPawnViewLocation(), ECC_Visibility, Query)) return false;
	if (!Site) return true;
	const FVector Floor = Site == uint8(ESite::A) ? SiteA : SiteB;
	return !GetWorld()->LineTraceTestByChannel(Eye, Floor + FVector(0,0,15), ECC_Visibility, Query);
}

bool ASearchDestroyGameState::CanSeeWorker(const APawn* Observer, const APawn* Worker) const
{
	if (!IsValid(Observer) || !IsValid(Worker) || Worker->IsHidden()) return false;
	if (Observer == Worker) return true;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(SearchDestroyWorkSight), true, Observer);
	Query.AddIgnoredActor(Worker);
	const FVector Eye = Observer->GetPawnViewLocation();
	const FVector Center = Worker->GetActorLocation();
	const FVector Side = FVector::CrossProduct((Center - Eye).GetSafeNormal2D(), FVector::UpVector) * 30.;
	const double Half = Worker->GetSimpleCollisionHalfHeight();
	for (const double Up : { .75 * Half, 0., -.75 * Half })
	{
		for (const double Along : { 0., 1., -1. })
		{
			if (!GetWorld()->LineTraceTestByChannel(Eye, Center + Side * Along + FVector(0, 0, Up), ECC_Visibility, Query)) return true;
		}
	}
	return false;
}

bool ASearchDestroyGameState::CanReach(const APawn* Pawn, FVector Floor, float Radius) const
{
	if (!IsValid(Pawn)) return false;
	const FVector Delta = Pawn->GetActorLocation() - Floor;
	if (Delta.SizeSquared2D() > FMath::Square(Radius) || FMath::Abs(Delta.Z) > 160.) return false;
	return !GetWorld()->LineTraceTestByChannel(Pawn->GetPawnViewLocation(), Floor + FVector(0,0,35),
		ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(SearchDestroyReach), true, Pawn));
}

bool ASearchDestroyGameState::FindCaseWork(const APawn& Pawn, FVector& Floor) const
{
	const auto* Worker = Pawn.GetPlayerState<ASearchDestroyPlayerState>();
	if (Mode != EFieldMode::SearchDestroy || !Worker || !Worker->Slot) return false;
	// The server knows who holds. A client only knows what its own player can see.
	const auto* PC = GetWorld()->GetFirstPlayerController();
	const auto* Viewer = HasAuthority() ? Worker : PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
	if (!Viewer || (HasAuthority() && !Worker->bHolding)) return false;
	const auto Phase = EMatchPhase(Status.Phase);
	if (Phase == EMatchPhase::Planted)
	{
		Floor = CaseLocation;
	}
	else if (Phase == EMatchPhase::Live)
	{
		const FVector At = Pawn.GetActorLocation();
		Floor = FVector::DistSquared(At, SiteA) < FVector::DistSquared(At, SiteB) ? SiteA : SiteB;
	}
	else return false;
	return HasAuthority() || Viewer->VisibleWorker == Worker->Slot;
}

ASearchDestroyPlayerState::ASearchDestroyPlayerState()
{
	// A lost packet is only sent again at the next update. The engine's once a second is later than the score popup lasts.
	SetNetUpdateFrequency(10.f);
}

void ASearchDestroyPlayerState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	// An account id never belongs in a demo file.
	ResetReplicatedLifetimeProperty(StaticClass(), APlayerState::StaticClass(), FName(TEXT("UniqueId")), COND_SkipReplay, OutLifetimeProps);
	DOREPLIFETIME(ASearchDestroyPlayerState, Slot);
	DOREPLIFETIME_CONDITION(ASearchDestroyPlayerState, bPickTeam, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(ASearchDestroyPlayerState, RefusedTeam, COND_OwnerOnly);
	DOREPLIFETIME(ASearchDestroyPlayerState, SelectedClass);
	DOREPLIFETIME(ASearchDestroyPlayerState, bReadyForSpawn);
	DOREPLIFETIME(ASearchDestroyPlayerState, bReadyUp);
	DOREPLIFETIME_CONDITION(ASearchDestroyPlayerState, bClassRejected, COND_OwnerOnly);
	DOREPLIFETIME(ASearchDestroyPlayerState, Kills);
	DOREPLIFETIME(ASearchDestroyPlayerState, Assists);
	DOREPLIFETIME(ASearchDestroyPlayerState, Deaths);
	DOREPLIFETIME_CONDITION(ASearchDestroyPlayerState, Popup, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(ASearchDestroyPlayerState, VisibleCarrier, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(ASearchDestroyPlayerState, PlacementSite, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(ASearchDestroyPlayerState, VisibleWorker, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(ASearchDestroyPlayerState, bCarrier, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(ASearchDestroyPlayerState, bHolding, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(ASearchDestroyPlayerState, HoldStart, COND_OwnerOnly);
}

void FFieldScorePopup::Add(int32 Points, double Now)
{
	if (Points <= 0) return;
	Total = Now < ExpiresAt ? Total + Points : Points;
	ExpiresAt = Now + 1.05;
}

int32 FFieldScorePopup::Read(double Now, float& OutAlpha) const
{
	// Full intensity for 750 ms, then fade over the last 300 ms.
	OutAlpha = float(FMath::Clamp((ExpiresAt - Now) / .30, 0., 1.));
	return OutAlpha > 0.f ? Total : 0;
}

int32 ASearchDestroyPlayerState::ScorePopup(float& OutAlpha) const
{
	OutAlpha = 0.f;
	const auto* PC = GetPlayerController();
	const auto* GS = GetWorld()->GetGameState<ASearchDestroyGameState>();
	return PC && PC->IsLocalPlayerController() && GS ? Popup.Read(GS->GetServerWorldTimeSeconds(), OutAlpha) : 0;
}

void ASearchDestroyPlayerState::Award(EFieldAward Event)
{
	const auto* GS = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!HasAuthority() || !Slot || !GS) return;
	const auto Points = FieldPoints(GS->Mode, GS->bProMod, Event);
	if (!Points.Score) return;
	if (Event == EFieldAward::Kill) ++Kills;
	if (Event == EFieldAward::Assist) ++Assists;
	SetScore(GetScore() + Points.Score);
	Popup.Add(Points.Popup, GS->GetServerWorldTimeSeconds());
	ForceNetUpdate();
}

void ASearchDestroyPlayerState::ResetStandings()
{
	if (!HasAuthority()) return;
	Kills = Deaths = Assists = 0;
	SetScore(0.f);
	Popup = {};
	ForceNetUpdate();
}

void ASearchDestroyPlayerState::PublishPrivate(const FMatchSnapshot& View)
{
	bCarrier = Slot && View.CarrierId == Slot;
	bHolding = Slot && View.HolderId == Slot;
	HoldStart = bHolding ? View.HoldStartMs * .001 : 0.;
	ForceNetUpdate();
}

float ASearchDestroyPlayerState::HoldProgress() const
{
	const auto* GS = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!GS || !bHolding) return 0.f;
	const auto Duration = bCarrier ? FMatchRules::PlantMs : FMatchRules::DefuseMs;
	return float(FMath::Clamp((GS->GetServerWorldTimeSeconds() - HoldStart) * 1000. / Duration, 0., 1.));
}

int32 ASearchDestroyPlayerState::ClassCount(uint8 Id) const
{
	const auto* GS = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!GS || !Slot) return 0;
	int32 Count = 0;
	for (const APlayerState* Other : GS->PlayerArray)
	{
		const auto* Player = Cast<ASearchDestroyPlayerState>(Other);
		if (!Player || !Player->Slot || Player->SelectedClass != Id) continue;
		if (GS->HasTeams() ? Player->IsBlue() == IsBlue() : Player == this) ++Count;
	}
	return Count;
}

bool ASearchDestroyPlayerState::ClassAvailable(uint8 Id)
{
	return FieldTuning::IsWeapon(FieldTuning::ClassWeapon(Id));
}

bool ASearchDestroyPlayerState::CanSelectClass(uint8 Id) const
{
	const auto* GS = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!GS || !Slot || SelectedClass == Id) return false;
	if (!ClassAvailable(Id)) return false;
	// Standard play lets everybody carry any weapon, so its classes have no team limit.
	return !GS->bProMod || !GS->HasTeams() || ClassCount(Id) < TeamLimit(Id);
}

uint8 ASearchDestroyPlayerState::ClassArm(uint8 Id) const
{
	if (Id >= FieldTuning::ClassCount) return 0;
	return FieldTuning::IsClassWeapon(Id, ClassArms[Id]) ? ClassArms[Id] : uint8(FieldTuning::ClassWeapon(Id));
}

void ASearchDestroyPlayerState::RequestClass_Implementation(uint8 Id)
{
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>())
	{
		bClassRejected = !Mode->SelectClass(this, Id);
		if (bClassRejected)
		{
			UProModMatchLog::Note(this, TEXT("class"), UProModMatchLog::Describe(this) + TEXT(" cannot pick ") +
				UProModMatchLog::ClassLabel(Id));
		}
		ForceNetUpdate();
	}
}

void ASearchDestroyPlayerState::RequestArms_Implementation(uint8 Id, uint8 Weapon, uint8 Sidearm)
{
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>()) Mode->SelectArms(*this, Id, Weapon, Sidearm);
}

void ASearchDestroyPlayerState::RequestLoadout_Implementation(uint8 Weapon, uint8 Outfit)
{
	const auto* GS = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!GS || GS->bProMod || !Slot || !FieldTuning::IsWeapon(Weapon) || Outfit > 1) return;
	NextWeapon = Weapon;
	NextOutfit = Outfit;
	SelectedClass = 255;
	bClassRejected = false;
	LoadoutDeadline = 0.;
	ForceNetUpdate();
}

void ASearchDestroyPlayerState::RequestTeam_Implementation(uint8 Team)
{
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>()) Mode->ChooseTeam(this, Team);
}

void ASearchDestroyPlayerState::RequestTimeout_Implementation()
{
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>()) Mode->CallTimeout(this);
}

void ASearchDestroyPlayerState::RequestSpecial_Implementation(bool bSmoke)
{
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>()) Mode->SelectSpecial(this, bSmoke);
}
