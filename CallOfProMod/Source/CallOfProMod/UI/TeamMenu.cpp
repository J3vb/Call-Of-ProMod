#include "UI/TeamMenu.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyState.h"
#include "TimerManager.h"
#include "UI/ProModHUD.h"

using ProMod::EFrontPage;

void AProModHUD::OpenTeams()
{
	CancelSettingInput();
	bEditing = false;
	Draft.Reset();
	Notice.Reset();
	Page = EFrontPage::Team;
	Selection = TeamMenu.Current == 2 ? ProMod::FTeamMenu::Orange : ProMod::FTeamMenu::Blue;
	RefreshLoadoutRules();
}

bool AProModHUD::RefreshTeam(const ASearchDestroyGameState& Rules, const ASearchDestroyPlayerState* Player)
{
	ProMod::FTeamMenu State;
	if (Player && Rules.HasTeams())
	{
		State.Pairing = Rules.Pairing;
		State.bPick = Player->bPickTeam;
		State.Refused = Player->RefusedTeam;
		State.Current = Player->Slot ? (Player->IsBlue() ? 1 : 2) : 0;
		// Arrival order differs between clients. Slots keep every list the same.
		TArray<const ASearchDestroyPlayerState*, TInlineAllocator<2 * ProMod::PlayersPerTeam>> Seats;
		for (const APlayerState* Other : Rules.PlayerArray)
		{
			const auto* Seat = Cast<ASearchDestroyPlayerState>(Other);
			// A bot gives its seat to a player, so it never makes a team full.
			if (IsValid(Seat) && Seat->Slot && !Seat->IsABot()) Seats.Add(Seat);
		}
		Seats.Sort([](const ASearchDestroyPlayerState& A, const ASearchDestroyPlayerState& B) { return A.Slot < B.Slot; });
		for (const auto* Seat : Seats) State.Names[Seat->IsBlue() ? 0 : 1].Add(Seat->GetPlayerName());
	}
	else if (Page == EFrontPage::Team) SetMenuOpen(false);
	UpdateTeamMenu(State);
	return State.bPick;
}

void AProModHUD::UpdateTeamMenu(const ProMod::FTeamMenu& State)
{
	const bool bSeated = TeamMenu.bPick && !State.bPick;
	const bool bMoved = State.Current && State.Current != TeamMenu.Current;
	// The same refusal twice replicates nothing. The seat list then shows the full team.
	const bool bRefused = (State.Refused && State.Refused != TeamMenu.Refused) || State.IsFull(PendingTeam);
	TeamMenu = State;
	if (State.bPick && Page != EFrontPage::Team)
	{
		if (Page == EFrontPage::Play) SetMenuOpen(true);
		if (Page == EFrontPage::ConfirmVideo) FinishVideo(false);
		OpenTeams();
		return;
	}
	if (Page != EFrontPage::Team) return;
	if (bSeated || (PendingTeam != INDEX_NONE && bMoved))
	{
		PendingTeam = INDEX_NONE;
		SetMenuOpen(false);
	}
	else if (PendingTeam != INDEX_NONE && (bRefused || FPlatformTime::Seconds() >= TeamDeadline))
	{
		PendingTeam = INDEX_NONE;
		SetNotice(bRefused ? TEXT("That team is full. Choose again.") : TEXT("No confirmation yet. Try again."));
	}
}

void AProModHUD::ChooseTeam()
{
	if (Selection == BackItem())
	{
		Back();
		return;
	}
	if (PendingTeam != INDEX_NONE) return;
	const uint8 Team = ProMod::FTeamMenu::Request(Selection);
	if (Team && Team == TeamMenu.Current)
	{
		SetMenuOpen(false);
		return;
	}
	if (!TeamMenu.CanRequest(Selection))
	{
		SetNotice(TeamMenu.IsFull(Selection) ? TEXT("That team is full.") : TEXT("Choose a team."));
		return;
	}
	Notice.Reset();
	PendingTeam = Selection;
	TeamDeadline = FPlatformTime::Seconds() + 5;
	if (auto* Player = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>()) Player->RequestTeam(Team);
}
