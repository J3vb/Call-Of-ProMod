#include "UI/ProModHUD.h"
#include "Audio/GameAudio.h"
#include "Misc/ScopeExit.h"
#include "TimerManager.h"
#include "UI/PracticeLevels.h"
#include "UI/FieldRadar.h"
#include "UI/SettingsLayout.h"
#include "UI/TextEntry.h"
#include "UI/WeaponMarks.h"
#include "UI/MatchHudAdapter.h"
#include "Match/MatchRules.h"
#include "Match/RespawnRules.h"

#include <algorithm>

#include "Engine/GameInstance.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/PracticeEquipment.h"
#include "Framework/Application/SlateApplication.h"
#include "Input/DigitRow.h"
#include "Servers/ProModLanServers.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "GameMapsSettings.h"
#include "HAL/PlatformApplicationMisc.h"
#include "ImageUtils.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Match/SearchDestroyState.h"
#include "Match/Weather.h"
#include "Misc/PackageName.h"
#include "Replays/ProModDemos.h"
#include "Widgets/Input/SVirtualJoystick.h"

#if WITH_EDITOR
#include "Editor.h"
#endif

using ProMod::EFrontPage;

namespace
{
constexpr const TCHAR* PracticeOption = TEXT("ProModPractice");
constexpr const TCHAR* MatchOption = TEXT("game=/Script/CallOfProMod.SearchDestroyGameMode");
}

void AProModHUD::BeginPlay()
{
	Super::BeginPlay();
	APlayerController* PC = GetOwningPlayerController();
	if (!PC || !PC->IsLocalPlayerController() || SVirtualJoystick::ShouldDisplayTouchInterface())
	{
		return;
	}
	Preferences.Load();
	ProMod::FPictureOptions::Restore();
	ProMod::FDlss::Restore();
	// Another build can offer fewer teams.
	if (!FieldFaction::IsInstalled(Preferences.HostTeams)) Preferences.HostTeams = 0;
	ApplyVolume();
	const auto* Gear = PC->FindComponentByClass<UPracticeEquipment>();
	bFieldRange = !IsFieldMatch() && Gear && Gear->IsFieldRange();
	if (bFieldRange) PC->OnPossessedPawnChanged.AddDynamic(this, &AProModHUD::OnLoadoutPawnChanged);
	Controls.ScaleIndex = Preferences.ScaleIndex;
	Controls.Highlight = Preferences.HighlightColor();
	const bool bDemo = GetWorld()->IsPlayingReplay();
	if (!Preferences.Callsign.IsEmpty() && !bDemo) PC->SetName(Preferences.Callsign);
	const FString Level = UGameplayStatics::GetCurrentLevelName(this, true);
	for (int32 I = 0; I < ProMod::PracticeLevelCount; ++I)
	{
		if (Level == FPackageName::GetShortName(ProMod::PracticeLevels[I].Package))
		{
			CurrentLevel = I;
			break;
		}
	}
	if (const auto* Plate = ProMod::RadarFor(CurrentLevel); Plate && FApp::CanEverRender())
	{
		RadarPlate = FImageUtils::ImportFileAsTexture2D(FPaths::ProjectDir() / TEXT("Resources/FrontEnd") / Plate->File);
	}
	if (FApp::CanEverRender())
	{
		WeaponMarks = FImageUtils::ImportFileAsTexture2D(FPaths::ProjectDir() / TEXT("Resources/FrontEnd/WeaponMarks.png"));
	}
	if (bDemo)
	{
		// A viewer has no seat, so no team, class or weapon to ask for.
		bEnteredPlay = true;
		return;
	}
	// A direct launch shows Home. A menu selection already confirmed Play.
	bEnteredPlay = IsFieldMatch() || !CanChooseLevel() || GetWorld()->URL.HasOption(PracticeOption);
	if (!bEnteredPlay)
	{
		SetMenuOpen(true);
	}
	else
	{
		EquipStartingLoadout();
	}
	RefreshLoadoutRules();
}

void AProModHUD::EndPlay(const EEndPlayReason::Type Reason)
{
	GetWorldTimerManager().ClearTimer(LoadoutTimer);
	if (auto* PC = GetOwningPlayerController())
	{
		PC->OnPossessedPawnChanged.RemoveDynamic(this, &AProModHUD::OnLoadoutPawnChanged);
	}
	CancelSettingInput();
	if (Video.IsConfirming()) Video.Revert();
	if (Page != EFrontPage::Play && IsValid(GetOwningPlayerController()))
	{
		APlayerController* PC = GetOwningPlayerController();
		PC->SetIgnoreMoveInput(false);
		PC->SetIgnoreLookInput(false);
		PC->SetShowMouseCursor(false);
		PC->SetInputMode(FInputModeGameOnly());
	}
	Super::EndPlay(Reason);
}

void AProModHUD::OpenClasses()
{
	Page = EFrontPage::Classes;
	Selection = ClassMenu.Confirmed != INDEX_NONE ? ClassMenu.Confirmed :
		ClassMenu.bOwn ? ProMod::FClassMenu::FromKit(Preferences.Loadouts.Kit) : 0;
	if (IsFieldMatch()) RefreshLoadoutRules();
}

void AProModHUD::SetMenuOpen(bool bOpen)
{
	if (!bOpen && Page == EFrontPage::Home && TeamMenu.bPick)
	{
		OpenTeams();
		return;
	}
	// An unconfirmed player can reach the server browser and leave. Resume
	// restores the picker with the existing menu focus until the server replies.
	if (!bOpen && Page == EFrontPage::Home && bClassRules && ClassMenu.Confirmed == INDEX_NONE)
	{
		OpenClasses();
		return;
	}
	APlayerController* PC = GetOwningPlayerController();
	PC->FlushPressedKeys();
	PC->SetIgnoreMoveInput(bOpen);
	PC->SetIgnoreLookInput(bOpen);
	PC->SetShowMouseCursor(bOpen);
	Selection = 0;
	Page = bOpen ? EFrontPage::Home : EFrontPage::Play;
	if (bOpen)
	{
		if (!Background && FApp::CanEverRender())
		{
			const FString Root = FPaths::ProjectDir() / TEXT("Resources/FrontEnd");
			Background = FImageUtils::ImportFileAsTexture2D(Root / TEXT("Lockyard.png"));
			Wordmark = FImageUtils::ImportFileAsTexture2D(Root / TEXT("Wordmark.png"));
		}
		PC->GetMousePosition(PreviousPointer.X, PreviousPointer.Y);
		PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)
			.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
	}
	else
	{
		if (!bEnteredPlay) EquipStartingLoadout();
		bEnteredPlay = true;
		PC->SetInputMode(FInputModeGameOnly());
	}
}

void AProModHUD::PresentMatch(const ProMod::FHudInput& Snapshot, uint32 LocalPlayerId)
{
	bMatch = true;
	Model = ProMod::BuildHudModel(Snapshot, LocalPlayerId);
}

void AProModHUD::RefreshMatch(const ASearchDestroyGameState& State)
{
	using namespace ProMod;
	const auto View = State.Snapshot();
	auto Roster = MakeHudInput(View);
	if (State.IsBetweenRounds()) Roster.Phase = EHudPhase::Waiting;
	// The round clock stands still until the round goes live.
	if (State.IsFrozen()) Roster.RemainingMs = FMatchRules::RoundMs;
	const auto* Local = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
	const uint32 LocalId = Local ? Local->Slot : 0;
	const bool bFree = State.Mode == EFieldMode::FreeForAll;
	const bool bDuel = State.Mode == EFieldMode::Duel;
	constexpr uint32 Slots = 2 * HudSlotsPerSide;
	const ASearchDestroyPlayerState* Owners[Slots] = {};
	for (const APlayerState* Player : State.PlayerArray)
	{
		const auto* MatchPlayer = Cast<ASearchDestroyPlayerState>(Player);
		if (!IsValid(MatchPlayer) || !MatchPlayer->Slot || MatchPlayer->Slot > Slots) continue;
		Owners[MatchPlayer->Slot - 1] = MatchPlayer;
	}

	std::array<FHudSlot, Slots> Players{};
	for (uint32 I = 0; I < Slots; ++I)
	{
		auto& Row = Players[I];
		const auto* Player = Owners[I];
		if (bDuel && I % HudSlotsPerSide) continue;
		const bool bFinal = State.FinalNames.IsValidIndex(I) && State.FinalDeaths.IsValidIndex(I) &&
			State.FinalScores.IsValidIndex(I) && State.FinalAssists.IsValidIndex(I) &&
			State.FinalDeaths[I] != INDEX_NONE;
		if (!Player && !State.bPractice && !bFinal) continue;
		Row = I < HudSlotsPerSide ? Roster.Blue.Slots[I] : Roster.Orange.Slots[I - HudSlotsPerSide];
		if (bFinal)
		{
			Row.Name = TCHAR_TO_UTF8(*State.FinalNames[I]);
			Row.Kills = View.Kills[I];
			Row.Deaths = State.FinalDeaths[I];
			Row.Score = State.FinalScores[I];
			Row.Assists = State.FinalAssists[I];
			continue;
		}
		if (!Player)
		{
			Row.Name = "TEST SLOT " + TwoDigits(I + 1);
			continue;
		}
		Row.Name = TCHAR_TO_UTF8(*Player->GetPlayerName());
		Row.bReady = State.bPaused ? Player->bReadyUp : Player->bReadyForSpawn;
		Row.Kills = bFree ? int32(View.Kills[I]) : Player->Kills;
		Row.Deaths = Player->Deaths;
		Row.Score = FMath::RoundToInt(Player->GetScore());
		Row.Assists = Player->Assists;
		if (Player->GetPingInMilliseconds() > 0) Row.Ping = FMath::RoundToInt(Player->GetPingInMilliseconds());
	}

	// In FFA the existing two columns form a single ranked list. Team
	// assignments are never displayed or used to resolve friendly markers.
	if (bFree)
	{
		std::sort(Players.begin(), Players.end(), [](const auto& A, const auto& B)
		{
			return A.Kills != B.Kills ? A.Kills > B.Kills : A.Id < B.Id;
		});
		Roster.Blue.Score = LocalId && LocalId <= Slots ? View.Kills[LocalId - 1] : 0;
		Roster.Orange.Score = Players.front().Kills.value_or(0);
	}
	for (int32 I = 0; I < HudSlotsPerSide; ++I)
	{
		Roster.Blue.Slots[I] = Players[I];
		Roster.Orange.Slots[I] = Players[I + HudSlotsPerSide];
	}
	PresentMatch(Roster, LocalId);
	if (bDuel) Model.Mode = EHudMode::Duel;
	else if (bFree) Model.Mode = EHudMode::FreeForAll;
	else if (State.Mode == EFieldMode::TeamDeathmatch) Model.Mode = EHudMode::TeamDeathmatch;
	else Model.Target = int32(State.bProMod ? CompetitiveFormat.RoundsPerHalf : FMatchFormat().RoundsPerHalf) + 1;

	Model.bKnife = State.IsKnifeRound() || IsSideChoice(View);
	if (State.IsKnifeRound()) Model.Objective = "NO SCORE";

	const double Now = State.GetServerWorldTimeSeconds();
	for (const FFieldKill& Kill : State.Kills)
	{
		const float Alpha = Kill.Alpha(Now);
		if (Alpha <= 0.f) continue;
		const auto Side = [&](uint8 Slot)
		{
			return bFree || !Slot ? EHudSide::Unassigned : Slot <= HudSlotsPerSide ? EHudSide::Blue : EHudSide::Orange;
		};
		FHudKill& Line = Model.Kills.emplace_back();
		if (!Kill.Killer.IsEmpty()) Line.Killer = HudName(TCHAR_TO_UTF8(*Kill.Killer), Kill.KillerSlot);
		Line.Victim = HudName(TCHAR_TO_UTF8(*Kill.Victim), Kill.VictimSlot);
		Line.KillerSide = Side(Kill.KillerSlot);
		Line.VictimSide = Side(Kill.VictimSlot);
		Line.bLocalKiller = LocalId && Kill.KillerSlot == LocalId;
		Line.bLocalVictim = LocalId && Kill.VictimSlot == LocalId;
		Line.Alpha = Alpha;
		if (WeaponMarks && HasWeaponMark(Kill.Cause)) Line.Drawing = Kill.Cause;
		else Line.Cause = FieldTuning::IsWeapon(Kill.Cause) ? FieldTuning::Label(Kill.Cause) :
			Kill.Cause == FFieldKill::Knife ? "KNIFE" : Kill.Cause == FFieldKill::Grenade ? "GRENADE" : Kill.Killer.IsEmpty() ? "DIED" : "KILLED";
	}

	if (Roster.Phase == EHudPhase::Waiting)
	{
		Model.Announcement = State.bPaused ? PauseText(State) : std::string(Model.Title()) + "    /    " + WaitingText(State);
		if (View.Phase == EMatchPhase::WarmUp) Model.Objective = "WARM-UP";
	}
	else if (State.IsFrozen())
	{
		const bool bAttacking = Local && Local->IsBlue() == (View.Attackers == ETeam::Blue);
		Model.Announcement = std::string(!Local ? "" : bAttacking ? "ATTACK    /    " : "DEFEND    /    ") + "STRAT TIME  " +
			std::to_string((View.RemainingMs + 999) / 1000);
	}
	else if (IsSideChoice(View)) Model.Announcement = SideText(State);
	else if (View.Phase == EMatchPhase::MatchOver || View.Phase == EMatchPhase::RoundOver)
	{
		if (bFree && View.WinnerId && View.WinnerId <= Slots)
		{
			const auto* Winner = Owners[View.WinnerId - 1];
			const FString Name = State.FinalNames.IsValidIndex(View.WinnerId - 1) ?
				State.FinalNames[View.WinnerId - 1] : Winner ? Winner->GetPlayerName() : FString();
			Model.Objective = HudName(TCHAR_TO_UTF8(*Name), View.WinnerId) + " WINS";
		}
		switch (View.Result)
		{
		case ERoundResult::Detonation: Model.Announcement = "DETONATED"; break;
		case ERoundResult::Defused: Model.Announcement = "DEFUSED"; break;
		case ERoundResult::Timeout: Model.Announcement = "TIME EXPIRED"; break;
		case ERoundResult::Elimination: Model.Announcement = "ELIMINATION"; break;
		default: break;
		}
		if (const int32 Seconds = State.SecondsToStart(); View.Phase == EMatchPhase::MatchOver && Seconds != INDEX_NONE)
		{
			if (!Model.Announcement.empty()) Model.Announcement += "    /    ";
			Model.Announcement += "NEXT MATCH IN " + std::to_string(Seconds);
		}
	}
	else if (State.Mode != EFieldMode::SearchDestroy)
	{
		const auto Limit = bDuel ? FRespawnRules::DuelLimit : bFree ? FRespawnRules::FreeForAllLimit : FRespawnRules::TeamLimit;
		Model.Objective = View.RemainingMs ? "FIRST TO " + std::to_string(Limit) : "SUDDEN DEATH";
	}
	NextRosterUpdate = FPlatformTime::Seconds() + .1;
}

void AProModHUD::RefreshPractice()
{
	// Practice has no team service. Use roster order only, never infer match stats.
	ProMod::FHudInput Roster;
	Roster.bPractice = true;
	uint32 LocalId = 0;
	if (const AGameStateBase* State = GetWorld()->GetGameState())
	{
		// Network arrival order can differ between clients. Use replicated IDs
		// so everyone sees the same rows and the same column split.
		TArray<const APlayerState*, TInlineAllocator<2 * ProMod::HudSlotsPerSide>> Players;
		for (const APlayerState* Player : State->PlayerArray)
		{
			if (IsValid(Player) && !Player->IsOnlyASpectator()) Players.Add(Player);
		}
		Players.Sort([](const APlayerState& A, const APlayerState& B) { return A.GetPlayerId() < B.GetPlayerId(); });
		int32 Index = 0;
		for (const APlayerState* Player : Players)
		{
			if (Index >= 2 * ProMod::HudSlotsPerSide) break;
			auto& Side = Index < ProMod::HudSlotsPerSide ? Roster.Blue : Roster.Orange;
			auto& Entry = Side.Slots[Index % ProMod::HudSlotsPerSide];
			Entry.Id = ++Index;
			Entry.bAlive = Player->GetPawn() != nullptr;
			const bool bLocal = Player == GetOwningPlayerController()->PlayerState;
			if (bLocal)
			{
				LocalId = Entry.Id;
			}
			// A standalone Unreal default name can contain the local machine's name.
			Entry.Name = GetNetMode() == NM_Standalone && bLocal && Preferences.Callsign.IsEmpty()
				? "PLAYER" : TCHAR_TO_UTF8(*Player->GetPlayerName());
			Entry.Score = FMath::RoundToInt(Player->GetScore());
			if (GetNetMode() != NM_Standalone && Player->GetPingInMilliseconds() > 0)
			{
				Entry.Ping = FMath::RoundToInt(Player->GetPingInMilliseconds());
			}
		}
	}
	Model = ProMod::BuildHudModel(Roster, LocalId);
	NextRosterUpdate = FPlatformTime::Seconds() + 0.5;
}

UProModLanServers* AProModHUD::Servers() const
{
	return GetGameInstance()->GetSubsystem<UProModLanServers>();
}

UProModDemos* AProModHUD::Demos() const
{
	return GetGameInstance()->GetSubsystem<UProModDemos>();
}

void AProModHUD::ActivateDemo()
{
	if (Selection == BackItem())
	{
		Back();
		return;
	}
	if (Selection == 0)
	{
		Preferences.bRecordDemos = !Preferences.bRecordDemos;
		SavePreferences();
		return;
	}
	auto* List = CanChooseLevel() ? Demos() : nullptr;
	if (!List || (Servers() && Servers()->IsBusy())) return;
	FString Error;
	if (!List->Play(Selection - (BackItem() + 1), Error)) SetNotice(Error);
}

void AProModHUD::Equip(int32 WeaponIndex)
{
	if (IsFieldMatch()) return;
	if (auto* Gear = GetOwningPlayerController()->FindComponentByClass<UPracticeEquipment>())
	{
		Gear->Equip(WeaponIndex);
	}
}

bool AProModHUD::IsFieldMatch() const
{
	return GetWorld()->GetGameState<ASearchDestroyGameState>() != nullptr;
}

int32 AProModHUD::BindingIndex(int32 Row) const
{
	if (Row >= 19) return Row + 2; // The two case actions reuse the range-only rows below.
	return IsFieldMatch() && (Row == 15 || Row == 16) ? Row + 4 : Row;
}

void AProModHUD::SavePreferences()
{
	Controls.ScaleIndex = Preferences.ScaleIndex;
	Controls.Highlight = Preferences.HighlightColor();
	Preferences.Save();
}

int32 AProModHUD::ItemCount() const
{
	switch (Page)
	{
	case EFrontPage::Home: return ProMod::HomeCount(CanChooseLevel(), !bEnteredPlay);
	case EFrontPage::Levels: return ProMod::PracticeLevelCount + 1;
	case EFrontPage::SearchDestroy: return UE_ARRAY_COUNT(ProMod::MatchDestinations) + 1;
	case EFrontPage::Servers:
		if (GetNetMode() != NM_Standalone) return 2 + LobbyItems();
		return 4 + (Servers() ? Servers()->NumServers() : 0);
	case EFrontPage::Demos: return 2 + (Demos() ? Demos()->GetEntries().Num() : 0);
	case EFrontPage::Loadout: return ProMod::FLoadoutLayout::Count;
	case EFrontPage::Classes: return ProMod::FClassMenu::Items + (ClassMenu.bOwn ? 1 : 0) + (IsFieldMatch() || ClassMenu.Confirmed != INDEX_NONE ? 1 : 0);
	case EFrontPage::Team: return ProMod::FTeamMenu::Count;
	case EFrontPage::Profile: return 3;
	case EFrontPage::Settings: return 8;
	// Two context-specific actions are hidden. The reset and back rows replace them.
	case EFrontPage::Controls: return ProMod::FDesktopControls::Count();
	case EFrontPage::Mouse: return 6;
	case EFrontPage::Crosshair: return ProMod::FCrosshair::Count + 2;
	case EFrontPage::Video: return Video.Count() + 2;
	case EFrontPage::ConfirmVideo:
	case EFrontPage::ResetBindings: return 2;
	case EFrontPage::Leave:
	case EFrontPage::Quit: return 2;
	default: return 1; // Back
	}
}

bool AProModHUD::IsBoardVisible() const
{
	return Page == EFrontPage::Play && (bTab || bView);
}

int32 AProModHUD::DigitItem(const FKey& Key) const
{
	const int32 Digit = ProMod::FMenuLayout::Digit(Key);
	// The class page has its own keys. The two long lists have no numbers.
	if (Digit == INDEX_NONE || Page == EFrontPage::Classes || Page == EFrontPage::Controls || Page == EFrontPage::Video) return INDEX_NONE;
	if (Page == EFrontPage::Loadout) return Digit < ProMod::FLoadouts::Count ? Digit : INDEX_NONE;
	// Back has no number either. Found servers, lobby rows and demos follow it.
	const int32 Item = (Page == EFrontPage::Servers || Page == EFrontPage::Demos) && Digit >= BackItem() ? Digit + 1 : Digit;
	const bool bBack = Item == BackItem() && Page != EFrontPage::Quit && Page != EFrontPage::Leave;
	return Item < ItemCount() && !bBack ? Item : INDEX_NONE;
}

int32 AProModHUD::BackItem() const
{
	if (Page == EFrontPage::Classes && ClassMenu.Confirmed == INDEX_NONE && !IsFieldMatch()) return INDEX_NONE;
	// Discovery may complete between hover and click. Always append results
	// below the fixed action rows so Back can never turn into Join.
	if (Page == EFrontPage::Servers) return GetNetMode() == NM_Standalone ? 3 : 1;
	if (Page == EFrontPage::Demos) return 1; // The list arrives later, in the same way.
	if (Page == EFrontPage::Quit || Page == EFrontPage::Leave) return 0;
	if (Page == EFrontPage::Home) return INDEX_NONE;
	return ItemCount() - 1;
}

void AProModHUD::Back()
{
	if (Page == EFrontPage::Classes && ClassMenu.Confirmed == INDEX_NONE)
	{
		if (!IsFieldMatch()) return;
		// Avoid reopening over Home, Settings or Leave while the class is
		// unconfirmed. OpenClasses refreshes the state and restarts polling.
		GetWorldTimerManager().ClearTimer(LoadoutTimer);
	}
	if (Page == EFrontPage::Team)
	{
		// Leave Home, Settings and the server browser usable without a team. Resume asks again.
		PendingTeam = INDEX_NONE;
		if (TeamMenu.bPick) GetWorldTimerManager().ClearTimer(LoadoutTimer);
	}
	CancelSettingInput();
	Notice.Reset();
	if (Page == EFrontPage::ConfirmVideo)
	{
		FinishVideo(false);
	}
	else if (Page == EFrontPage::ResetBindings)
	{
		Page = EFrontPage::Controls;
		Selection = ItemCount() - 2;
	}
	else if (Page == EFrontPage::SearchDestroy && bHostFromBrowser)
	{
		Page = EFrontPage::Servers;
		Selection = 1;
	}
	else if (Page == EFrontPage::Controls || Page == EFrontPage::Mouse || Page == EFrontPage::Video ||
		Page == EFrontPage::Crosshair)
	{
		Selection = Page == EFrontPage::Crosshair ? 1 : Page == EFrontPage::Controls ? 3 : Page == EFrontPage::Mouse ? 4 : 5;
		Page = EFrontPage::Settings;
	}
	else if (Page == EFrontPage::Loadout && bClassRules)
	{
		// The class page opened this list from its own loadout row.
		OpenClasses();
		Selection = ProMod::FClassMenu::Own;
	}
	else if (Page != EFrontPage::Home)
	{
		Page = EFrontPage::Home;
		Selection = HomeSelection;
	}
	else if (bEnteredPlay)
	{
		SetMenuOpen(false);
	}
	else
	{
		HomeSelection = Selection;
		Selection = 0;
		Page = EFrontPage::Quit;
	}
}

bool AProModHUD::CanChooseLevel() const
{
	return GetNetMode() == NM_Standalone && GetGameInstance()->GetNumLocalPlayers() == 1;
}

void AProModHUD::QuitToMenu()
{
	if (Servers() && Servers()->IsBusy())
	{
		SetNotice(TEXT("Wait for the LAN operation to finish."));
		return;
	}
	// The default map without the practice option opens on the title menu.
	UGameplayStatics::OpenLevel(this, FName(*FPackageName::ObjectPathToPackageName(UGameMapsSettings::GetGameDefaultMap())), true);
}

void AProModHUD::OpenLevelMenu(EFrontPage Menu)
{
	bHostFromBrowser = Page == EFrontPage::Servers;
	if (!bHostFromBrowser) HomeSelection = Selection;
	Page = Menu;
	Selection = Menu == EFrontPage::SearchDestroy ? 0 : FMath::Max(0, CurrentLevel);
	if (LevelPreviews.IsEmpty() && FApp::CanEverRender())
	{
		const FString Root = FPaths::ProjectDir() / TEXT("Resources/FrontEnd");
		for (const auto& Level : ProMod::PracticeLevels)
		{
			LevelPreviews.Add(FImageUtils::ImportFileAsTexture2D(Root / Level.Preview));
		}
	}
}

void AProModHUD::ActivateLevel()
{
	if (!CanChooseLevel() || Selection == BackItem())
	{
		Back();
		return;
	}
	const bool bSearch = Page == EFrontPage::SearchDestroy;
	if (!bSearch && !IsFieldMatch() && Selection == CurrentLevel)
	{
		SetMenuOpen(false);
		return;
	}
	if (Servers() && Servers()->IsBusy())
	{
		SetNotice(TEXT("Wait for the LAN operation to finish."));
		return;
	}
	const int32 Level = bSearch ? ProMod::MatchDestinations[Selection].Level : Selection;
	const TCHAR* Package = ProMod::PracticeLevels[Level].Package;
	if (!FPackageName::DoesPackageExist(Package))
	{
		SetNotice(TEXT("This map is missing from this installation."));
		return;
	}
	if (bSearch && ProMod::MatchDestinations[Selection].HostMode)
	{
		HostMatch(Selection);
		return;
	}
	const FString Options = bSearch ? FString(MatchOption) + TEXT("?ProModMode=SD?Practice=1") : FString(PracticeOption);
	UGameplayStatics::OpenLevel(this, FName(Package), true, Options);
}

void AProModHUD::HostMatch(int32 Route)
{
	auto* Browser = Servers();
	if (!Browser)
	{
		SetNotice(TEXT("LAN unavailable."));
		return;
	}
	const auto& Match = ProMod::MatchDestinations[Route];
	const FString Map = Match.Level == 2 ? TEXT("Wawa") : TEXT("Crash");
	Browser->Host(Map, Match.HostMode, Preferences.bProModHost, Preferences.HostTeams, Preferences.bKnifeHost, Preferences.HostBots, Preferences.HostWeather);
	if (!Browser->IsBusy()) SetNotice(Browser->GetStatus());
}

void AProModHUD::ActivateServer()
{
	if (Selection == BackItem())
	{
		Back();
		return;
	}
	auto* Browser = Servers();
	if (!Browser || Browser->IsBusy()) return;
	if (GetNetMode() != NM_Standalone)
	{
		if (Selection == 0) Browser->Leave();
		else ActivateLobby(Selection - (BackItem() + 1));
	}
	else if (Selection == 0)
	{
		Browser->Refresh();
	}
	else if (Selection == 1)
	{
		OpenLevelMenu(EFrontPage::SearchDestroy);
	}
	else if (Selection == 2)
	{
		Draft = Preferences.ServerAddress;
		bEditing = true;
	}
	else
	{
		Browser->Join(Selection - (BackItem() + 1));
	}
}

void AProModHUD::EditInput(FKey Key)
{
	const bool bProfile = Page == EFrontPage::Profile;
	const bool bLoadout = Page == EFrontPage::Loadout;
	const int32 Limit = bLoadout ? ProMod::FLoadouts::MaxNameLength : bProfile ? 16 : ProMod::FTextEntry::AddressLimit;
	const int32 Click = Key == EKeys::LeftMouseButton ? PointerItem() : INDEX_NONE;
	EditError.Reset();
	if (Key == EKeys::Escape || Key == EKeys::RightMouseButton || Key == EKeys::Gamepad_FaceButton_Right
		|| Click == BackItem() || (Key == EKeys::BackSpace && Draft.IsEmpty()))
	{
		bEditing = false;
		return;
	}
	if (Key == EKeys::Enter || Key == EKeys::Gamepad_FaceButton_Bottom || Click == Selection)
	{
		if (bLoadout)
		{
			Draft.TrimStartAndEndInline();
			if (!ProMod::FLoadouts::IsValidName(Draft))
			{
				EditError = TEXT("Enter a name using letters or numbers.");
				return;
			}
			Preferences.Loadouts.Presets[Preferences.Loadouts.Active].Name = Draft;
			Preferences.SaveLoadouts();
		}
		else if (bProfile)
		{
			if (!ProMod::FPlayerPreferences::IsCallsign(Draft))
			{
				EditError = TEXT("Enter a callsign using A-Z, 0-9, - or _.");
				return;
			}
			Preferences.Callsign = Draft;
			SavePreferences();
			GetOwningPlayerController()->SetName(Draft);
			NextRosterUpdate = 0;
		}
		else
		{
			if (!Servers() || !UProModLanServers::IsValidAddress(Draft))
			{
				EditError = TEXT("Enter an IPv4 address and optional port.");
				return;
			}
			Preferences.ServerAddress = Draft;
			SavePreferences();
			Servers()->Connect(Draft);
		}
		bEditing = false;
		return;
	}
	if (Key == EKeys::BackSpace || Key == EKeys::Gamepad_DPad_Left)
	{
		if (!Draft.IsEmpty()) Draft.LeftChopInline(1);
		return;
	}
	if (Key.IsGamepadKey())
	{
		const FString Alphabet = bLoadout ? ProMod::FTextEntry::LoadoutCharacters() :
			bProfile ? ProMod::FTextEntry::CallsignCharacters() : ProMod::FTextEntry::AddressCharacters();
		if (Key == EKeys::Gamepad_DPad_Right && Draft.Len() < Limit) Draft.AppendChar(Alphabet[0]);
		if (Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_DPad_Down)
		{
			if (Draft.IsEmpty()) Draft.AppendChar(Alphabet[0]);
			else
			{
				int32 Index = 0;
				Alphabet.FindChar(Draft[Draft.Len() - 1], Index);
				const int32 Step = Key == EKeys::Gamepad_DPad_Up ? 1 : -1;
				Draft[Draft.Len() - 1] = Alphabet[(Index + Alphabet.Len() + Step) % Alphabet.Len()];
			}
		}
		return;
	}
	// Menus consume key state, so ask Slate for Ctrl instead of the player input.
	if (Key == EKeys::V && FSlateApplication::IsInitialized() && FSlateApplication::Get().GetModifierKeys().IsControlDown())
	{
		PasteDraft(Limit);
		return;
	}
	if (Draft.Len() >= Limit) return;
	static const FKey Digits[] = { EKeys::Zero, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four,
		EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
	static const FKey Keypad[] = { EKeys::NumPadZero, EKeys::NumPadOne, EKeys::NumPadTwo, EKeys::NumPadThree,
		EKeys::NumPadFour, EKeys::NumPadFive, EKeys::NumPadSix, EKeys::NumPadSeven, EKeys::NumPadEight, EKeys::NumPadNine };
	for (int32 I = 0; I < UE_ARRAY_COUNT(Digits); ++I)
	{
		if (Key == Digits[I] || Key == Keypad[I])
		{
			Draft.AppendChar('0' + I);
			return;
		}
	}
	if (bProfile || bLoadout)
	{
		const FString Letter = Key.GetFName().ToString().ToUpper();
		if (Letter.Len() == 1 && Letter[0] >= 'A' && Letter[0] <= 'Z') Draft += Letter;
		else if (Key == EKeys::Hyphen || Key == EKeys::Subtract) Draft.AppendChar('-');
		else if (bLoadout && Key == EKeys::SpaceBar) Draft.AppendChar(' ');
		else if (Key == EKeys::SpaceBar || Key == EKeys::Underscore) Draft.AppendChar('_');
	}
	else if (Key == EKeys::Period || Key == EKeys::Decimal) Draft.AppendChar('.');
	// On AZERTY the period is Shift + semicolon, while the colon has its own key.
	else if (Key == EKeys::Semicolon && ProMod::FDigitRow::IsShifted()) Draft.AppendChar('.');
	else if (Key == EKeys::Colon || Key == EKeys::Semicolon) Draft.AppendChar(':');
}

void AProModHUD::PasteDraft(int32 Limit)
{
	FString Clipboard;
	FPlatformApplicationMisc::ClipboardPaste(Clipboard);
	if (Page == EFrontPage::Servers)
	{
		const FString Address = ProMod::FTextEntry::Address(Clipboard);
		if (Address.IsEmpty()) EditError = TEXT("The clipboard has no address.");
		else Draft = Address;
		return;
	}
	Draft += ProMod::FTextEntry::Name(Clipboard, Page == EFrontPage::Loadout ?
		ProMod::FTextEntry::LoadoutCharacters() : ProMod::FTextEntry::CallsignCharacters());
	Draft.LeftInline(Limit);
}

void AProModHUD::Activate(int32 Direction)
{
	if (Page == EFrontPage::Home)
	{
		if (Selection == 0)
		{
			SetMenuOpen(false);
			return;
		}
		const auto Destination = ProMod::HomeItem(Selection, CanChooseLevel(), !bEnteredPlay).Page;
		if (Destination == EFrontPage::Leave && GetNetMode() == NM_Standalone)
		{
			QuitToMenu();
			return;
		}
		if (Destination == EFrontPage::Levels || Destination == EFrontPage::SearchDestroy)
		{
			OpenLevelMenu(Destination);
			return;
		}
		HomeSelection = Selection;
		Page = Destination;
		Selection = 0;
		if (Page == EFrontPage::Loadout)
		{
			if (bClassRules) OpenClasses();
			else Selection = Preferences.Loadouts.Active;
		}
		if (Page == EFrontPage::Demos && Demos()) Demos()->Refresh();
	}
	else if (Page == EFrontPage::Levels || Page == EFrontPage::SearchDestroy)
	{
		ActivateLevel();
	}
	else if (Page == EFrontPage::Servers)
	{
		ActivateServer();
	}
	else if (Page == EFrontPage::Demos)
	{
		ActivateDemo();
	}
	else if (Page == EFrontPage::Loadout)
	{
		ActivateLoadout(Direction);
	}
	else if (Page == EFrontPage::Classes)
	{
		if (Selection == BackItem()) Back();
		else ChooseClass();
	}
	else if (Page == EFrontPage::Team)
	{
		ChooseTeam();
	}
	else if (Page == EFrontPage::Profile && Selection < 2)
	{
		if (Selection == 0)
		{
			Draft.Reset();
			bEditing = true;
		}
		else
		{
			Preferences.Highlight = (Preferences.Highlight + Direction + 3) % 3;
			SavePreferences();
		}
	}
	else if (ProMod::FSettingsLayout::IsSettings(Page))
	{
		ActivateSetting(Direction);
	}
	else if (Page == EFrontPage::Leave && Selection == 1)
	{
		auto* Browser = Servers();
		if (Browser && !Browser->IsBusy())
		{
			Browser->Leave();
			return;
		}
		Back();
		SetNotice(TEXT("Wait for the LAN operation to finish."));
	}
	else if (Page == EFrontPage::Quit && Selection == 1)
	{
#if WITH_EDITOR
		if (GetWorld()->WorldType == EWorldType::PIE)
		{
			GEditor->RequestEndPlayMap();
			return;
		}
#endif
		UKismetSystemLibrary::QuitGame(this, GetOwningPlayerController(), EQuitPreference::Quit, false);
	}
	else
	{
		Back();
	}
}

bool AProModHUD::HandleInput(const FInputKeyEventArgs& Input)
{
	const FKey Key = Input.Key;
	// A quick second click arrives as a double click. Count it where clicks step through values,
	// but not on a page that the first click only just opened.
	const bool bSteps = Page == EFrontPage::Loadout || Page == EFrontPage::Classes || Page == EFrontPage::Profile ||
		Page == EFrontPage::SearchDestroy;
	const bool bSecondClick = Input.Event == IE_DoubleClick && Key == EKeys::LeftMouseButton &&
		bSteps && Page == ClickPage && !bEditing;
	const bool bPress = Input.Event == IE_Pressed || bSecondClick;
	if (bPress && Key == EKeys::LeftMouseButton) ClickPage = Page;
	if (Key == EKeys::LeftShift || Key == EKeys::RightShift || Key == EKeys::Gamepad_LeftTrigger)
	{
		bReverse = Input.Event != IE_Released;
	}
	// InputKey translates gameplay keys only. Keep physical menu navigation available after a swap.
	const bool bNavigation = Key == EKeys::Up || Key == EKeys::Down || Key == EKeys::Left || Key == EKeys::Right;
	const bool bMenuKey = Key == EKeys::Gamepad_Special_Right || Key == EKeys::Escape ||
		(Page == EFrontPage::Play ? Key == EKeys::M : !bNavigation && Key == Preferences.Desktop.Key(18));
	if (Page == EFrontPage::Play)
	{
		if (bPress) bGamepad = Key.IsGamepadKey();
		if (bPress && bMenuKey && GetGameInstance()->GetNumLocalPlayers() == 1)
		{
			SetMenuOpen(true);
			return true;
		}
		if (Key == EKeys::Tab || Key == EKeys::Gamepad_Special_Left)
		{
			if (bPress || Input.Event == IE_Released)
			{
				(Key == EKeys::Tab ? bTab : bView) = bPress;
				NextRosterUpdate = 0;
			}
			return true;
		}
		if (bPress)
		{
			// The match controller routes slots to server combat and disables practice equipment.
			if (UsesMatchLoadouts()) return false;
			if (Key == EKeys::One || Key == EKeys::Gamepad_DPad_Up) { Equip(bFieldRange ? 0 : Preferences.Primary); return true; }
			if (Key == EKeys::Two || Key == EKeys::Gamepad_DPad_Right) { Equip(bFieldRange ? 1 : 2); return true; }
			if (Key == EKeys::Three || Key == EKeys::Gamepad_DPad_Down) { Equip(bFieldRange ? FieldTuning::Unarmed : 3); return true; }
			if (bFieldRange)
			{
				if (Key == EKeys::Six) { Equip(2); return true; }
				if (Key == EKeys::Seven) { Equip(3); return true; }
				if (Key == EKeys::Eight) { Equip(4); return true; }
				if (Key == EKeys::Nine) { Equip(5); return true; }
				if (Key == EKeys::Gamepad_DPad_Left)
				{
					if (auto* Gear = GetOwningPlayerController()->FindComponentByClass<UPracticeEquipment>())
					{
						const int32 Current = Gear->GetEquippedIndex();
						Equip(FieldTuning::IsWeapon(Current) ? FieldArsenal::Next(Current, 1) : FieldWeapon::Kestrel);
					}
					return true;
				}
			}
		}
		return false;
	}

	// Consume every menu event before Enhanced Input sees it, including movement axes.
	if (Page == EFrontPage::Home && Support.Handle(Input, *GetOwningPlayerController())) return true;
	// Observe one completed input, including nested redirects and early returns.
	// Deliberately ignore hover, text composition, held keys and slider motion.
	const bool bReleaseSlider = bDragging && Input.Event == IE_Released && Key == EKeys::LeftMouseButton;
	const bool bCheck = (bPress && !bDragging) || bReleaseSlider;
	const auto Before = Page;
	const int32 Row = Selection;
	const bool bEdit = bEditing, bCapture = bBinding;
	const bool bClickBack = bPress && Key == EKeys::LeftMouseButton && BackItem() != INDEX_NONE && PointerItem() == BackItem();
	const int32 Preset = Preferences.Loadouts.Active;
	const auto Choice = GetActiveLoadout();
	const auto Arms = Preferences.Loadouts.Arms;
	const auto Settings = [this]
	{
		const auto& Keys = Preferences.Desktop;
		FString Values = FString::Printf(TEXT("%d %d %d %d %d %d %d %d"), Preferences.Highlight, Preferences.ScaleIndex,
			int32(Preferences.bRain), Preferences.Volume, Keys.Sensitivity, Keys.AdsSensitivity,
			Keys.ScopeSensitivity, int32(Keys.bInvertY));
		for (const int32 Part : Preferences.Crosshair.Values) Values += FString::Printf(TEXT(" %d"), Part);
		if (Page == EFrontPage::Video)
		{
			for (int32 Option = 0; Option < Video.Count(); ++Option) Values += TEXT("|") + Video.Value(Option);
		}
		return Values;
	};
	const FString Set = bCheck ? Settings() : FString();
	const bool bSmoke = Preferences.Loadouts.bSmoke;
	auto* Browser = bCheck && Before == EFrontPage::Servers ? Servers() : nullptr;
	const bool bBusy = Browser && Browser->IsBusy();
	const bool bRule = Preferences.bProModHost;
	const bool bRecord = Preferences.bRecordDemos;
	const int32 TeamAsked = PendingTeam, ClassAsked = PendingClass;
	const FString Told = Notice;
	const int32 Teams = Preferences.HostTeams;
	const int32 Bots = Preferences.HostBots;
	const bool bKnife = Preferences.bKnifeHost;
	const int32 Weather = Preferences.HostWeather;
	ON_SCOPE_EXIT
	{
		if (!bCheck || bDragging) return;
		auto* Audio = GetWorld()->GetSubsystem<UGameAudio>();
		if (!Audio) return;
		using ProMod::FieldAudio::EMenu;
		const bool bBack = bClickBack || bMenuKey || Key == EKeys::RightMouseButton || Key == EKeys::BackSpace ||
			Key == EKeys::Gamepad_FaceButton_Right;
		if (Browser && Before == Page && !bBusy && Browser->IsBusy() && (bEdit || Selection > BackItem())) Audio->Menu(EMenu::Connect);
		else if (TeamAsked == INDEX_NONE && PendingTeam != INDEX_NONE) Audio->Menu(EMenu::Team);
		else if (ClassAsked == INDEX_NONE && PendingClass != INDEX_NONE) Audio->Menu(EMenu::Class);
		else if (bEdit && !EditError.IsEmpty()) Audio->Menu(EMenu::Error);
		else if (Before == Page && (Page == EFrontPage::Team || Page == EFrontPage::Classes) &&
			!Notice.IsEmpty() && Notice != Told) Audio->Menu(EMenu::Error);
		else if ((bEdit && !bEditing) || (bCapture && !bBinding)) Audio->Menu(bBack ? EMenu::Cancel : EMenu::Confirm);
		else if (Before != Page) Audio->Menu(bBack ? EMenu::Cancel : EMenu::Select);
		else if (bReleaseSlider || Set != Settings()) Audio->Menu(EMenu::Confirm);
		else if (bSmoke != Preferences.Loadouts.bSmoke || bRule != Preferences.bProModHost || bRecord != Preferences.bRecordDemos ||
			Teams != Preferences.HostTeams || Bots != Preferences.HostBots || bKnife != Preferences.bKnifeHost ||
			Weather != Preferences.HostWeather ||
			bEditing != bEdit || bBinding != bCapture || Preset != Preferences.Loadouts.Active ||
			Choice.Weapon != GetActiveLoadout().Weapon || Choice.Outfit != GetActiveLoadout().Outfit ||
			!(Arms == Preferences.Loadouts.Arms)) Audio->Menu(EMenu::Select);
		else if (Row != Selection) Audio->Menu(EMenu::Navigate);
	};
	if (ProMod::FSettingsLayout::IsSettings(Page) && HandleSettingInput(Input)) return true;
	if (!bPress) return true;
	bGamepad = Key.IsGamepadKey();
	if (bEditing)
	{
		EditInput(Key);
		return true;
	}
	int32 Direction = 1;
	const int32 Click = Key == EKeys::LeftMouseButton ? PointerItem(&Direction) : INDEX_NONE;
	const bool bRight = Key == EKeys::Right || Key == EKeys::Gamepad_DPad_Right;
	// A host setting goes back on its left arrow, or with its key while Shift or the left trigger is held.
	const int32 Way = bReverse ? -1 : Direction;
	const bool bHostRow = Page == EFrontPage::SearchDestroy && Selection != BackItem() && ProMod::MatchDestinations[Selection].HostMode;
	if (bHostRow && !bMenuKey && (Click == ProMod::TeamsShortcut || Key == EKeys::T || Key == EKeys::Gamepad_FaceButton_Left))
	{
		Preferences.HostTeams = FieldFaction::Next(Preferences.HostTeams, Way);
		if (Teams == Preferences.HostTeams) SetNotice(TEXT("This build has no other teams yet."));
		else SavePreferences();
	}
	else if (bHostRow && !bMenuKey && (Click == ProMod::BotsShortcut || Key == EKeys::B || Key == EKeys::Gamepad_FaceButton_Top))
	{
		constexpr int32 Levels = ProMod::FPlayerPreferences::BotLevels + 1;
		Preferences.HostBots = (Preferences.HostBots + Way + Levels) % Levels;
		SavePreferences();
	}
	else if (bHostRow && !bMenuKey && OffersKnife() &&
		(Click == ProMod::KnifeShortcut || Key == EKeys::K || Key == EKeys::Gamepad_RightShoulder))
	{
		Preferences.bKnifeHost = !Preferences.bKnifeHost;
		SavePreferences();
	}
	else if (bHostRow && !bMenuKey && OffersWeather() &&
		(Click == ProMod::WeatherShortcut || Key == EKeys::W || Key == EKeys::Gamepad_RightShoulder))
	{
		Preferences.HostWeather = FieldWeather::NextTime(Preferences.HostWeather, Way);
		SavePreferences();
	}
	else if (bHostRow && !bMenuKey && OffersWeather() &&
		(Click == ProMod::RainShortcut || Key == EKeys::R || Key == EKeys::Gamepad_LeftShoulder))
	{
		Preferences.HostWeather = FieldWeather::SwitchRain(Preferences.HostWeather);
		SavePreferences();
	}
	else if (bHostRow && (Click == ProMod::RulesShortcut || bRight || Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left))
	{
		Preferences.bProModHost = !Preferences.bProModHost;
		SavePreferences();
	}
	else if (Page == EFrontPage::Classes && Click == INDEX_NONE && (bRight || Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left))
	{
		ChangeArms(bRight ? 1 : -1);
	}
	else if (const int32 Digit = Page == EFrontPage::Classes ? ProMod::FClassMenu::FromKey(Key, ClassMenu.bOwn) : INDEX_NONE; Digit != INDEX_NONE)
	{
		// One press chooses the class. The page closes when the server agrees.
		if (PendingClass == INDEX_NONE)
		{
			Selection = Digit;
			ChooseClass();
		}
	}
	else if (const int32 Item = bMenuKey ? INDEX_NONE : DigitItem(Key); Item != INDEX_NONE)
	{
		Selection = Item;
		// A value waits for Left or Right. Every other row acts at once.
		const bool bValue = ProMod::FSettingsLayout::Adjustable(Page, Item, ItemCount()) || Page == EFrontPage::Mouse ||
			(Page == EFrontPage::Profile && Item == 1);
		if (!bValue) Activate();
	}
	else if (Page == EFrontPage::Classes && Click != INDEX_NONE && Direction)
	{
		Selection = Click;
		ChangeArms(Direction);
	}
	else if (Key == EKeys::LeftMouseButton)
	{
		if (Click >= 0)
		{
			Selection = Click;
			Activate(Direction);
		}
	}
	else if (bMenuKey || Key == EKeys::BackSpace || Key == EKeys::RightMouseButton ||
		Key == EKeys::Gamepad_FaceButton_Right)
	{
		Back();
	}
	else if (Key == EKeys::Enter || Key == EKeys::Gamepad_FaceButton_Bottom)
	{
		Activate();
	}
	else if (Key == EKeys::Up || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::MouseScrollUp)
	{
		Selection = Page == EFrontPage::Classes ? ProMod::FClassMenu::Neighbor(Selection, -1, ItemCount(), ClassMenu.bOwn) :
			(Selection + ItemCount() - 1) % ItemCount();
	}
	else if (Key == EKeys::Down || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::MouseScrollDown)
	{
		Selection = Page == EFrontPage::Classes ? ProMod::FClassMenu::Neighbor(Selection, 1, ItemCount(), ClassMenu.bOwn) :
			(Selection + 1) % ItemCount();
	}
	else if (Page == EFrontPage::Team)
	{
		if (bRight) Selection = ProMod::FTeamMenu::Orange;
		else if (Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left) Selection = ProMod::FTeamMenu::Blue;
	}
	else if (Page == EFrontPage::Loadout)
	{
		const bool bLeft = Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left;
		using L = ProMod::FLoadoutLayout;
		if (bRight && Selection < L::Weapon)
		{
			ActivateLoadout();
			Selection = L::Weapon;
		}
		else if (bLeft && Selection == L::Name) Selection = Preferences.Loadouts.Active;
		else if ((bLeft || bRight) && (Selection == L::Weapon || Selection == L::Outfit)) ActivateLoadout(bLeft ? -1 : 1);
	}
	else if (Page == EFrontPage::Profile && Selection == 1)
	{
		if (Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left) Activate(-1);
		if (Key == EKeys::Right || Key == EKeys::Gamepad_DPad_Right) Activate();
	}
	else if (Page == EFrontPage::Demos && Selection == 0)
	{
		if (bRight || Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left) Activate();
	}
	return true;
}
