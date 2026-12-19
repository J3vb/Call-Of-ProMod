#include "UI/ProModHUD.h"
#include "TimerManager.h"
#include "UI/PracticeLevels.h"
#include "UI/SettingsLayout.h"

#include "Engine/GameInstance.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Equipment/PracticeEquipment.h"
#include "Servers/ProModLanServers.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "ImageUtils.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/PackageName.h"
#include "Widgets/Input/SVirtualJoystick.h"

#if WITH_EDITOR
#include "Editor.h"
#endif

using ProMod::EFrontPage;

namespace
{
constexpr const TCHAR* PracticeOption = TEXT("ProModPractice");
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
	ApplyVolume();
	if (const auto* Gear = PC->FindComponentByClass<UPracticeEquipment>())
	{
		bFieldRange = Gear->IsFieldRange();
		if (bFieldRange) PC->OnPossessedPawnChanged.AddDynamic(this, &AProModHUD::OnLoadoutPawnChanged);
	}
	Controls.ScaleIndex = Preferences.ScaleIndex;
	Controls.Highlight = Preferences.HighlightColor();
	if (!Preferences.Callsign.IsEmpty()) PC->SetName(Preferences.Callsign);
	const FString Level = UGameplayStatics::GetCurrentLevelName(this, true);
	for (int32 I = 0; I < ProMod::PracticeLevelCount; ++I)
	{
		if (Level == FPackageName::GetShortName(ProMod::PracticeLevels[I].Package))
		{
			CurrentLevel = I;
			break;
		}
	}
	// A direct launch shows Home. A menu selection already confirmed Play.
	bEnteredPlay = !CanChooseLevel() || GetWorld()->URL.HasOption(PracticeOption);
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

void AProModHUD::SetMenuOpen(bool bOpen)
{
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
	NextPracticeUpdate = FPlatformTime::Seconds() + 0.5;
}

UProModLanServers* AProModHUD::Servers() const
{
	return GetGameInstance()->GetSubsystem<UProModLanServers>();
}

void AProModHUD::Equip(int32 WeaponIndex)
{
	if (auto* Gear = GetOwningPlayerController()->FindComponentByClass<UPracticeEquipment>())
	{
		Gear->Equip(WeaponIndex);
	}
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
	case EFrontPage::Home: return UE_ARRAY_COUNT(ProMod::HomeItems) - (CanChooseLevel() ? 0 : 1);
	case EFrontPage::Levels: return ProMod::PracticeLevelCount + 1;
	case EFrontPage::Servers:
		if (GetNetMode() != NM_Standalone) return 2;
		return 4 + (Servers() ? Servers()->NumServers() : 0);
	case EFrontPage::Loadout: return ProMod::FLoadoutLayout::Count;
	case EFrontPage::Classes: return ProMod::FClassMenu::Count + (ClassMenu.Confirmed != INDEX_NONE ? 1 : 0);
	case EFrontPage::Profile: return 3;
	case EFrontPage::Settings: return 8;
	case EFrontPage::Controls: return Preferences.Desktop.Count() + 2;
	case EFrontPage::Mouse: return 5;
	case EFrontPage::Video: return Video.Count() + 2;
	case EFrontPage::ConfirmVideo:
	case EFrontPage::ResetBindings: return 2;
	case EFrontPage::Quit: return 2;
	default: return 1; // Back
	}
}

bool AProModHUD::IsBoardVisible() const
{
	return Page == EFrontPage::Play && (bTab || bView);
}

int32 AProModHUD::BackItem() const
{
	if (Page == EFrontPage::Classes && ClassMenu.Confirmed == INDEX_NONE) return INDEX_NONE;
	// Discovery may complete between hover and click. Always append results
	// below the fixed action rows so Back can never turn into Join.
	if (Page == EFrontPage::Servers) return GetNetMode() == NM_Standalone ? 3 : 1;
	if (Page == EFrontPage::Quit) return 0;
	if (Page == EFrontPage::Home) return INDEX_NONE;
	return ItemCount() - 1;
}

void AProModHUD::Back()
{
	if (Page == EFrontPage::Classes && (ClassMenu.Confirmed == INDEX_NONE || PendingClass != INDEX_NONE)) return;
	CancelSettingInput();
	Notice.Reset();
	if (Page == EFrontPage::ConfirmVideo)
	{
		FinishVideo(false);
	}
	else if (Page == EFrontPage::ResetBindings)
	{
		Page = EFrontPage::Controls;
		Selection = Preferences.Desktop.Count();
	}
	else if (Page == EFrontPage::Controls || Page == EFrontPage::Mouse || Page == EFrontPage::Video)
	{
		Selection = Page == EFrontPage::Controls ? 3 : Page == EFrontPage::Mouse ? 4 : 5;
		Page = EFrontPage::Settings;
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

void AProModHUD::ActivateLevel()
{
	if (!CanChooseLevel() || Selection == BackItem())
	{
		Back();
		return;
	}
	if (Selection == CurrentLevel)
	{
		SetMenuOpen(false);
		return;
	}
	if (Servers() && Servers()->IsBusy())
	{
		SetNotice(TEXT("Wait for the LAN operation to finish."));
		return;
	}
	const TCHAR* Package = ProMod::PracticeLevels[Selection].Package;
	if (!FPackageName::DoesPackageExist(Package))
	{
		SetNotice(TEXT("This map is missing from this installation."));
		return;
	}
	UGameplayStatics::OpenLevel(this, FName(Package), true, PracticeOption);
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
		Browser->Leave();
	}
	else if (Selection == 0)
	{
		Browser->Refresh();
	}
	else if (Selection == 1)
	{
		Browser->Host();
	}
	else if (Selection == 2)
	{
		Draft = LastAddress;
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
	const int32 Limit = bLoadout ? ProMod::FLoadouts::MaxNameLength : bProfile ? 16 : 21;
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
			NextPracticeUpdate = 0;
		}
		else
		{
			if (!Servers() || !UProModLanServers::IsValidAddress(Draft))
			{
				EditError = TEXT("Enter an IPv4 address and optional port.");
				return;
			}
			LastAddress = Draft;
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
		const FString Alphabet = bLoadout ? TEXT("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_ ") :
			bProfile ? TEXT("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_") : TEXT("0123456789.:");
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
	else if (Key == EKeys::Colon || Key == EKeys::Semicolon) Draft.AppendChar(':');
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
		HomeSelection = Selection;
		Page = ProMod::HomeItem(Selection, CanChooseLevel()).Page;
		Selection = 0;
		if (Page == EFrontPage::Loadout)
		{
			if (bClassRules)
			{
				Page = EFrontPage::Classes;
				Selection = FMath::Max(0, ClassMenu.Confirmed);
			}
			else Selection = Preferences.Loadouts.Active;
		}
		if (Page == EFrontPage::Levels)
		{
			Selection = FMath::Max(0, CurrentLevel);
			if (LevelPreviews.IsEmpty() && FApp::CanEverRender())
			{
				const FString Root = FPaths::ProjectDir() / TEXT("Resources/FrontEnd");
				for (const auto& Level : ProMod::PracticeLevels)
				{
					LevelPreviews.Add(FImageUtils::ImportFileAsTexture2D(Root / Level.Preview));
				}
			}
		}
	}
	else if (Page == EFrontPage::Levels)
	{
		ActivateLevel();
	}
	else if (Page == EFrontPage::Servers)
	{
		ActivateServer();
	}
	else if (Page == EFrontPage::Loadout)
	{
		ActivateLoadout();
	}
	else if (Page == EFrontPage::Classes)
	{
		ChooseClass();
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
	const bool bPress = Input.Event == IE_Pressed;
	// InputKey translates gameplay keys only. Keep physical menu navigation available after a swap.
	const bool bNavigation = Key == EKeys::Up || Key == EKeys::Down || Key == EKeys::Left || Key == EKeys::Right;
	const bool bMenuKey = Key == EKeys::Gamepad_Special_Right || Key == EKeys::Escape ||
		(Page == EFrontPage::Play ? Key == EKeys::M : !bNavigation && Key == Preferences.Desktop.Key(18));
	if (Page == EFrontPage::Play)
	{
		if (bPress && bMenuKey && GetGameInstance()->GetNumLocalPlayers() == 1)
		{
			bGamepad = Key.IsGamepadKey();
			SetMenuOpen(true);
			return true;
		}
		if (Key == EKeys::Tab || Key == EKeys::Gamepad_Special_Left)
		{
			if (bPress || Input.Event == IE_Released)
			{
				(Key == EKeys::Tab ? bTab : bView) = bPress;
				NextPracticeUpdate = 0;
			}
			return true;
		}
		if (bPress)
		{
			// The match controller routes slots to server combat and disables practice equipment.
			if (UsesMatchLoadouts()) return false;
			if (Key == EKeys::One || Key == EKeys::Gamepad_DPad_Up) { Equip(bFieldRange ? 0 : Preferences.Primary); return true; }
			if (Key == EKeys::Two || Key == EKeys::Gamepad_DPad_Right) { Equip(bFieldRange ? 1 : 2); return true; }
			if (Key == EKeys::Three || Key == EKeys::Gamepad_DPad_Down) { Equip(3); return true; }
		}
		return false;
	}

	// Consume every menu event before Enhanced Input sees it, including movement axes.
	if (ProMod::FSettingsLayout::IsSettings(Page) && HandleSettingInput(Input)) return true;
	if (!bPress) return true;
	bGamepad = Key.IsGamepadKey();
	if (bEditing)
	{
		EditInput(Key);
		return true;
	}
	if (Key == EKeys::LeftMouseButton)
	{
		const int32 Item = PointerItem();
		if (Item != INDEX_NONE)
		{
			Selection = Item;
			Activate();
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
		Selection = (Selection + ItemCount() - 1) % ItemCount();
	}
	else if (Key == EKeys::Down || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::MouseScrollDown)
	{
		Selection = (Selection + 1) % ItemCount();
	}
	else if (Page == EFrontPage::Loadout)
	{
		const bool bLeft = Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left;
		const bool bRight = Key == EKeys::Right || Key == EKeys::Gamepad_DPad_Right;
		using L = ProMod::FLoadoutLayout;
		if (bRight && Selection < L::Name)
		{
			ActivateLoadout();
			Selection = L::Name;
		}
		else if (bLeft && Selection == L::Name) Selection = Preferences.Loadouts.Active;
		else if ((bLeft || bRight) && (Selection == L::Weapon || Selection == L::Outfit)) ActivateLoadout();
	}
	else if (Page == EFrontPage::Profile && Selection == 1)
	{
		if (Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left) Activate(-1);
		if (Key == EKeys::Right || Key == EKeys::Gamepad_DPad_Right) Activate();
	}
	return true;
}
