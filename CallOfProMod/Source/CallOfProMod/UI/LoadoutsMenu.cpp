#include "UI/LoadoutsMenu.h"
#include "UI/ProModHUD.h"

#include "Engine/World.h"
#include "Equipment/PracticeEquipment.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "TimerManager.h"

// Practice builds don't contain the optional match runtime.
#if __has_include("Match/SearchDestroyState.h")
#include "Match/SearchDestroyState.h"
#endif

using ProMod::EFrontPage;

bool AProModHUD::UsesMatchLoadouts() const
{
#if __has_include("Match/SearchDestroyState.h")
	if (GetWorld()->GetGameState<ASearchDestroyGameState>()) return true;
#endif
	return bClassRules;
}

void AProModHUD::EquipStartingLoadout()
{
	if (UsesMatchLoadouts()) return;
	auto* Gear = GetOwningPlayerController()->FindComponentByClass<UPracticeEquipment>();
	if (!Gear) return;
	if (!Gear->IsFieldRange())
	{
		// Template previews use 1 for the launcher, never map Alder to that slot.
		Gear->Equip(Preferences.StartingWeapon());
		return;
	}
	const auto Choice = GetActiveLoadout();
	if (!Choice.IsValid()) return;
	if (Gear->IsHeritage() != (Choice.Outfit == 1)) Gear->ToggleOutfit();
	Gear->Equip(Choice.Weapon);
}

void AProModHUD::OnLoadoutPawnChanged(APawn* Previous, APawn* Current)
{
	if (bEnteredPlay && Current && Previous != Current && bFieldRange) EquipStartingLoadout();
}

void AProModHUD::ActivateLoadout(int32 Direction)
{
	using L = ProMod::FLoadoutLayout;
	auto& Slots = Preferences.Loadouts;
	if (bClassRules) return;
	if (Selection == L::Back)
	{
		Back();
		return;
	}
	if (Selection == L::Name)
	{
		Draft.Reset();
		EditError.Reset();
		bEditing = true;
		return;
	}
	const auto Previous = GetActiveLoadout();
	if (Selection >= 0 && Selection < L::Weapon) Slots.Active = Selection;
	else if (Selection == L::Weapon)
	{
		auto& Weapon = Slots.Presets[Slots.Active].Choice.Weapon;
		Weapon = uint8(FieldArsenal::Next(Weapon, Direction));
	}
	else if (Selection == L::Outfit) Slots.Presets[Slots.Active].Choice.Outfit ^= 1;
	else return;

	Preferences.SaveLoadouts();
	const auto Next = GetActiveLoadout();
	if (Previous.Weapon != Next.Weapon || Previous.Outfit != Next.Outfit) RequestLoadout();
}

void AProModHUD::RequestLoadout()
{
#if __has_include("Match/SearchDestroyState.h")
	const auto* Rules = GetWorld()->GetGameState<ASearchDestroyGameState>();
	auto* Player = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
	const auto Choice = GetActiveLoadout();
	// A replicated player state can exist before its server-assigned slot is ready.
	if (Rules && !Rules->bProMod && Player && Player->Slot != 0 && Choice.IsValid())
	{
		Player->RequestLoadout(Choice.Weapon, Choice.Outfit);
		LoadoutOwner = Player;
	}
#endif
}

void AProModHUD::RefreshLoadoutRules()
{
#if __has_include("Match/SearchDestroyState.h")
	// The player state and game state can arrive in either order, even after HUD BeginPlay.
	auto* PC = GetOwningPlayerController();
	if (!PC) return;
	auto* Rules = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!Rules && GetWorld()->GetGameState())
	{
		GetWorldTimerManager().ClearTimer(LoadoutTimer);
		return;
	}
	if (!GetWorldTimerManager().IsTimerActive(LoadoutTimer))
	{
		GetWorldTimerManager().SetTimer(LoadoutTimer, this, &AProModHUD::RefreshLoadoutRules, .15f, true);
	}
	if (!Rules) return;
	auto* Player = PC->GetPlayerState<ASearchDestroyPlayerState>();
	// Classes and loadouts belong to a seat, so the team comes first.
	if (RefreshTeam(*Rules, Player)) return;
	if (!Rules->bProMod)
	{
		if (bClassRules)
		{
			bClassRules = false;
			PendingClass = INDEX_NONE;
			if (Page == EFrontPage::Classes) SetMenuOpen(false);
		}
		if (Player && LoadoutOwner.Get() != Player) RequestLoadout();
		return;
	}

	LoadoutOwner.Reset();
	if (Player && Player->Slot != 0 && SpecialOwner.Get() != Player) RequestSpecial();
	ProMod::FClassMenu State;
	State.bTeam = Rules->Mode != EFieldMode::FreeForAll && Rules->Mode != EFieldMode::Duel;
	if (Player && Player->Slot != 0)
	{
		State.Confirmed = State.HasWeapon(Player->SelectedClass) ? Player->SelectedClass : INDEX_NONE;
		State.bRejected = Player->bClassRejected;
		for (uint8 I = 0; I < State.Count; ++I)
		{
			State.Available[I] = Player->CanSelectClass(I);
			if (State.bTeam) State.Taken[I] = Player->ClassCount(I);
			if (!State.bTeam || !State.Limits[I]) continue;
			for (const APlayerState* Other : Rules->PlayerArray)
			{
				const auto* Mate = Cast<ASearchDestroyPlayerState>(Other);
				if (!Mate || !Mate->Slot || Mate->SelectedClass != I || Mate->IsBlue() != Player->IsBlue()) continue;
				if (!State.Holders[I].IsEmpty()) State.Holders[I] += TEXT(", ");
				State.Holders[I] += UTF8_TO_TCHAR(ProMod::HudName(TCHAR_TO_UTF8(*Mate->GetPlayerName()), Mate->Slot).c_str());
			}
		}
	}
	UpdateClassMenu(State);
	if (Player && Player->Slot != 0 && ArmsOwner.Get() != Player)
	{
		// The server needs every class once, also for a class that it hands out itself.
		for (int32 I = 0; I < ProMod::FClassMenu::Count; ++I) RequestArms(I);
		ArmsOwner = Player;
	}
#endif
}

void AProModHUD::ChangeArms(int32 Step)
{
	using ProMod::FClassMenu;
	if (Selection == FClassMenu::Special)
	{
		ToggleSpecial();
		return;
	}
	const auto Choices = FClassMenu::Choices(Selection);
	if (PendingClass != INDEX_NONE || Choices.Num() < 2) return;
	auto& Arms = Preferences.Loadouts.Arms;
	const int32 Index = Choices.Find(FClassMenu::Weapon(Arms, Selection));
	const uint8 Next = uint8(Choices[(Index + Step + Choices.Num()) % Choices.Num()]);
	(Selection == FClassMenu::Sidearm ? Arms.Sidearm : Arms.Weapons[Selection]) = Next;
	Preferences.SaveLoadouts();
	RequestArms(Selection == FClassMenu::Sidearm ? FMath::Max(0, ClassMenu.Confirmed) : Selection);
}

void AProModHUD::RequestArms(int32 Id)
{
#if __has_include("Match/SearchDestroyState.h")
	using ProMod::FClassMenu;
	const auto& Arms = Preferences.Loadouts.Arms;
	if (auto* Player = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>())
	{
		Player->RequestArms(uint8(Id), uint8(FClassMenu::Weapon(Arms, Id)), uint8(FClassMenu::Weapon(Arms, FClassMenu::Sidearm)));
	}
#endif
}

void AProModHUD::UpdateClassMenu(const ProMod::FClassMenu& State)
{
	const bool bFirstConfirmation = ClassMenu.Confirmed == INDEX_NONE && State.Confirmed != INDEX_NONE;
	const bool bNewRejection = !ClassMenu.bRejected && State.bRejected;
	bClassRules = true;
	ClassMenu = State;
	if (Page == EFrontPage::Loadout || (State.Confirmed == INDEX_NONE && Page != EFrontPage::Classes))
	{
		if (Page == EFrontPage::Play) SetMenuOpen(true);
		if (Page == EFrontPage::ConfirmVideo) FinishVideo(false);
		CancelSettingInput();
		bEditing = false;
		Draft.Reset();
		Notice.Reset();
		Selection = 0;
		Page = EFrontPage::Classes;
	}
	if (Page != EFrontPage::Classes) return;
	if (bFirstConfirmation || (PendingClass != INDEX_NONE && PendingClass == State.Confirmed))
	{
		PendingClass = INDEX_NONE;
		SetMenuOpen(false);
	}
	else if (PendingClass != INDEX_NONE && (bNewRejection || FPlatformTime::Seconds() >= ClassDeadline))
	{
		PendingClass = INDEX_NONE;
		SetNotice(bNewRejection ? TEXT("Class declined by the server. Choose again.") :
			TEXT("No confirmation yet. Try again."));
	}
}

void AProModHUD::ToggleSpecial()
{
	Preferences.Loadouts.bSmoke = !Preferences.Loadouts.bSmoke;
	Preferences.SaveLoadouts();
	RequestSpecial();
}

void AProModHUD::RequestSpecial()
{
#if __has_include("Match/SearchDestroyState.h")
	auto* Player = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
	if (!Player || Player->Slot == 0) return;
	Player->RequestSpecial(Preferences.Loadouts.bSmoke);
	SpecialOwner = Player;
#endif
}

void AProModHUD::ChooseClass()
{
	if (Selection == ProMod::FClassMenu::Special)
	{
		ToggleSpecial();
		return;
	}
	if (PendingClass != INDEX_NONE) return;
	if (Selection == BackItem())
	{
		Back();
		return;
	}
	if (Selection == ProMod::FClassMenu::Sidearm)
	{
		ChangeArms(1);
		return;
	}
	if (Selection == ClassMenu.Confirmed)
	{
		SetMenuOpen(false);
		return;
	}
	if (!ClassMenu.CanRequest(Selection))
	{
		SetNotice(TEXT("This class is currently unavailable."));
		return;
	}
	Notice.Reset();
	PendingClass = Selection;
	ClassDeadline = FPlatformTime::Seconds() + 5;
#if __has_include("Match/SearchDestroyState.h")
	if (auto* Player = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>())
	{
		Player->RequestClass(uint8(PendingClass));
	}
#endif
}
