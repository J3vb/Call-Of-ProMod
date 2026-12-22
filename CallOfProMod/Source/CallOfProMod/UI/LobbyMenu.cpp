#include "UI/ProModHUD.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"

namespace
{
int32 TeamSize(const ASearchDestroyGameState& State, bool bBlue)
{
	int32 Count = 0;
	for (const APlayerState* Player : State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Player);
		if (IsValid(Other) && Other->Slot && Other->IsBlue() == bBlue) ++Count;
	}
	return Count;
}

// The seated local player in a match where both teams are open to a change.
ASearchDestroyPlayerState* TeamPlayer(const AHUD& Hud)
{
	const auto* State = Hud.GetWorld()->GetGameState<ASearchDestroyGameState>();
	auto* Player = Hud.GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
	return State && State->HasTeams() && !State->bPractice && Player && Player->Slot ? Player : nullptr;
}

bool OffersTimeout(const AHUD& Hud)
{
	const auto* State = Hud.GetWorld()->GetGameState<ASearchDestroyGameState>();
	return State && State->bProMod && State->Mode == EFieldMode::SearchDestroy && State->Snapshot().Round && TeamPlayer(Hud);
}

const TCHAR* TeamLabel(bool bBlue)
{
	return bBlue ? TEXT("BLUE") : TEXT("ORANGE");
}

// Only the listen host has this list. A dedicated or remote server never shares its authority.
TArray<ASearchDestroyPlayerState*> RemovablePlayers(const AHUD& Hud)
{
	TArray<ASearchDestroyPlayerState*> Players;
	const auto* State = Hud.GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!State || Hud.GetNetMode() != NM_ListenServer) return Players;
	for (APlayerState* Player : State->PlayerArray)
	{
		auto* Other = Cast<ASearchDestroyPlayerState>(Player);
		if (IsValid(Other) && Other != Hud.GetOwningPlayerController()->PlayerState.Get()) Players.Add(Other);
	}
	return Players;
}
}

void AProModHUD::JoinTeam()
{
	// Placeholder for the team screen: let the server pick the smaller side.
	auto* Player = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
	if (Player && Player->bPickTeam) Player->RequestTeam(0);
}

int32 AProModHUD::LobbyItems() const
{
	return (TeamPlayer(*this) ? 1 : 0) + (OffersTimeout(*this) ? 1 : 0) + RemovablePlayers(*this).Num();
}

FString AProModHUD::LobbyLabel(int32 Item) const
{
	if (const auto* Player = TeamPlayer(*this))
	{
		if (Item == 0)
		{
			const TCHAR* Team = TeamLabel(!Player->IsBlue());
			const bool bFull = TeamSize(*GetWorld()->GetGameState<ASearchDestroyGameState>(), !Player->IsBlue()) >= ProMod::PlayersPerTeam;
			return bFull ? FString::Printf(TEXT("%s TEAM IS FULL"), Team) : FString::Printf(TEXT("SWITCH TO %s TEAM"), Team);
		}
		--Item;
		if (OffersTimeout(*this) && Item-- == 0)
		{
			const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
			if (State->TimeoutTeam) return FString::Printf(TEXT("%s TIMEOUT CALLED"), TeamLabel(State->TimeoutTeam == 1));
			return State->Timeouts & (Player->IsBlue() ? 1 : 2) ? TEXT("CALL TIMEOUT") : TEXT("NO TIMEOUT LEFT THIS HALF");
		}
	}
	const auto Players = RemovablePlayers(*this);
	if (!Players.IsValidIndex(Item)) return FString();
	const std::string Name = ProMod::HudName(TCHAR_TO_UTF8(*Players[Item]->GetPlayerName()), Players[Item]->Slot);
	const FString Action = Players[Item] == Removal.Get() ? TEXT("PRESS AGAIN TO REMOVE  ") : TEXT("REMOVE  ");
	return Action + UTF8_TO_TCHAR(Name.c_str());
}

void AProModHUD::ActivateLobby(int32 Item)
{
	if (auto* Player = TeamPlayer(*this))
	{
		if (Item == 0)
		{
			Removal.Reset();
			Player->RequestTeam(Player->IsBlue() ? 2 : 1);
			return;
		}
		--Item;
		if (OffersTimeout(*this) && Item-- == 0)
		{
			Removal.Reset();
			Player->RequestTimeout();
			return;
		}
	}
	const auto Players = RemovablePlayers(*this);
	if (!Players.IsValidIndex(Item)) return;
	// Rows move when somebody joins or leaves. Confirm the same player, never the same row.
	if (Players[Item] != Removal.Get())
	{
		Removal = Players[Item];
		return;
	}
	Removal.Reset();
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>()) Mode->RemovePlayer(Players[Item]);
}

std::string AProModHUD::WaitingText(const ASearchDestroyGameState& State) const
{
	const int32 Seconds = State.SecondsToStart();
	if (Seconds != INDEX_NONE) return "STARTS IN " + std::to_string(Seconds);
	int32 Ready[2] = {};
	for (const APlayerState* Player : State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Player);
		if (IsValid(Other) && Other->Slot && Other->bReadyForSpawn) ++Ready[Other->IsBlue() ? 0 : 1];
	}
	const std::string Count = std::to_string(Ready[0] + Ready[1]);
	if (State.Mode == EFieldMode::FreeForAll) return Count + " READY   /   MIN 2";
	if (State.Mode == EFieldMode::Duel || State.bPractice) return Count + " / 2 READY";
	if (Ready[0] && Ready[1]) return Count + " READY";
	return Ready[0] ? "WAITING FOR ORANGE" : Ready[1] ? "WAITING FOR BLUE" : "WAITING FOR PLAYERS";
}

std::string AProModHUD::PauseText(const ASearchDestroyGameState& State) const
{
	std::string Text = State.Snapshot().Round ? "HALF TIME" : "READY UP";
	if (State.TimeoutEnds > 0.)
	{
		const int32 Seconds = State.TimeoutSeconds();
		Text = std::string(State.TimeoutTeam == 1 ? "BLUE" : "ORANGE") + " TIMEOUT  " +
			std::to_string(Seconds / 60) + ":" + ProMod::TwoDigits(uint32(Seconds % 60));
	}
	const int32 Seconds = State.SecondsToStart();
	if (Seconds != INDEX_NONE) return Text + "    /    STARTS IN " + std::to_string(Seconds);

	int32 Ready = 0, Present = 0;
	for (const APlayerState* Player : State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Player);
		if (!IsValid(Other) || !Other->Slot) continue;
		++Present;
		Ready += Other->bReadyUp ? 1 : 0;
	}
	const auto* Local = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
	const auto& Keys = GetDesktopControls();
	const FString Use = bGamepad ? FString(TEXT("X")) : FString(Keys.KeyLabel(Keys.KeyForAction(EKeys::F)));
	const std::string Action = Local && Local->bReadyUp ? "WAITING" : "PRESS  " + std::string(TCHAR_TO_UTF8(*Use));
	return Text + "    /    " + Action + "    /    " + std::to_string(Ready) + " OF " + std::to_string(Present);
}
