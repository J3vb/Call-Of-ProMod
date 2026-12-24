#include "UI/ProModHUD.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"

namespace
{
// A seated player in a match where both teams are open to a change.
bool CanChangeTeam(const AHUD& Hud)
{
	const auto* State = Hud.GetWorld()->GetGameState<ASearchDestroyGameState>();
	const auto* Player = Hud.GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
	return State && State->HasTeams() && !State->bPractice && Player && Player->Slot;
}

bool OffersTimeout(const AHUD& Hud)
{
	const auto* State = Hud.GetWorld()->GetGameState<ASearchDestroyGameState>();
	return State && State->bProMod && State->Mode == EFieldMode::SearchDestroy && State->Snapshot().Round && CanChangeTeam(Hud);
}

const TCHAR* TeamLabel(bool bBlue)
{
	return bBlue ? TEXT("Blue") : TEXT("Orange");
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
		// A bot makes room by itself. The host turns them off in the menu.
		if (IsValid(Other) && !Other->IsABot() && Other != Hud.GetOwningPlayerController()->PlayerState.Get()) Players.Add(Other);
	}
	return Players;
}
}

int32 AProModHUD::LobbyItems() const
{
	return (CanChangeTeam(*this) ? 1 : 0) + (OffersTimeout(*this) ? 1 : 0) + RemovablePlayers(*this).Num();
}

FString AProModHUD::LobbyLabel(int32 Item) const
{
	if (CanChangeTeam(*this) && Item-- == 0) return TEXT("Change team");
	if (OffersTimeout(*this) && Item-- == 0)
	{
		const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
		const auto* Player = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
		if (State->TimeoutTeam) return FString::Printf(TEXT("%s team called a timeout"), TeamLabel(State->TimeoutTeam == 1));
		return State->Timeouts & (Player->IsBlue() ? 1 : 2) ? TEXT("Call a timeout") : TEXT("No timeout left this half");
	}
	const auto Players = RemovablePlayers(*this);
	if (!Players.IsValidIndex(Item)) return FString();
	const std::string Name = ProMod::HudName(TCHAR_TO_UTF8(*Players[Item]->GetPlayerName()), Players[Item]->Slot);
	const FString Action = Players[Item] == Removal.Get() ? TEXT("Press again to remove ") : TEXT("Remove ");
	return Action + UTF8_TO_TCHAR(Name.c_str());
}

void AProModHUD::ActivateLobby(int32 Item)
{
	if (CanChangeTeam(*this) && Item-- == 0)
	{
		Removal.Reset();
		OpenTeams();
		return;
	}
	if (OffersTimeout(*this) && Item-- == 0)
	{
		Removal.Reset();
		GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>()->RequestTimeout();
		return;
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

std::string AProModHUD::SideText(const ASearchDestroyGameState& State) const
{
	const bool bBlue = State.Snapshot().Winner == ProMod::ETeam::Blue;
	const auto* Local = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
	const std::string Left = "    /    " + std::to_string(State.SideSeconds());
	if (!Local || !Local->Slot || Local->IsBlue() != bBlue) return std::string(bBlue ? "BLUE" : "ORANGE") + " PICKS A SIDE" + Left;
	const auto& Keys = GetDesktopControls();
	const auto Label = [&](FKey Key, const TCHAR* Button)
	{
		return std::string(TCHAR_TO_UTF8(*(bGamepad ? FString(Button) : FString(Keys.KeyLabel(Keys.KeyForAction(Key))))));
	};
	return "PICK A SIDE    /    " + Label(EKeys::F, TEXT("X")) + "  ATTACK    /    " + Label(EKeys::G, TEXT("Y")) + "  DEFEND" + Left;
}

std::string AProModHUD::PauseText(const ASearchDestroyGameState& State) const
{
	const bool bWarmUp = State.Snapshot().Phase == ProMod::EMatchPhase::WarmUp;
	std::string Text = bWarmUp ? "WARM-UP" : "HALF TIME";
	if (State.TimeoutEnds > 0.)
	{
		const int32 Seconds = State.TimeoutSeconds();
		Text = std::string(State.TimeoutTeam == 1 ? "BLUE" : "ORANGE") + " TIMEOUT  " +
			std::to_string(Seconds / 60) + ":" + ProMod::TwoDigits(uint32(Seconds % 60));
	}
	const int32 Seconds = State.SecondsToStart();
	if (Seconds != INDEX_NONE) return Text + "    /    STARTS IN " + std::to_string(Seconds);

	int32 Ready = 0, Present = 0, Blue = 0;
	for (const APlayerState* Player : State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Player);
		if (!IsValid(Other) || !Other->Slot) continue;
		++Present;
		Blue += Other->IsBlue() ? 1 : 0;
		Ready += Other->bReadyUp ? 1 : 0;
	}
	if (bWarmUp && (!Blue || Blue == Present))
	{
		return Text + "    /    WAITING FOR " + (!Present ? "PLAYERS" : Blue ? "ORANGE" : "BLUE");
	}
	const auto* Local = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
	const auto& Keys = GetDesktopControls();
	const FString Use = bGamepad ? FString(TEXT("X")) : FString(Keys.KeyLabel(Keys.KeyForAction(EKeys::F)));
	const std::string Action = Local && Local->bReadyUp ? "WAITING" : "PRESS  " + std::string(TCHAR_TO_UTF8(*Use));
	return Text + "    /    " + Action + "    /    " + std::to_string(Ready) + " OF " + std::to_string(Present);
}
