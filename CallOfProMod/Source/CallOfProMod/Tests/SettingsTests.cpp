#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Editor.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputSubsystems.h"
#include "Equipment/PracticeEquipment.h"
#include "FileHelpers.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "HAL/IConsoleManager.h"
#include "Input/DesktopControls.h"
#include "Equipment/FieldWeapons.h"
#include "Input/DigitRow.h"
#include "InputAction.h"
#include "InputKeyEventArgs.h"
#include "Misc/ConfigCacheIni.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"
#include "UI/VideoOptions.h"
#include "Tests/PlayViewportCapture.h"

namespace SettingsTests
{
	constexpr const TCHAR* Map = TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa");

	void CheckProfile(FAutomationTestBase& Test, const ProMod::FDesktopControls& Controls)
	{
		// Exercise the real config serializer without reading or writing a player's profile.
		const FString Ini = FConfigCacheIni::NormalizeConfigIniPath(
			FPaths::CreateTempFilename(*FPaths::ProjectSavedDir(), TEXT("Controls-"), TEXT(".ini")));
		const FConfigFile Empty;
		GConfig->SetFile(Ini, &Empty);
		Controls.Save(Ini);
		if (Test.TestTrue(TEXT("Write separate input profile"), GConfig->Flush(true, Ini) &&
			IFileManager::Get().FileSize(*Ini) > 0))
		{
			GConfig->LoadFile(Ini);
			ProMod::FDesktopControls Restored;
			Restored.Load(Ini);
			Test.TestEqual(TEXT("Saved sensitivity"), Restored.Sensitivity, Controls.Sensitivity);
			Test.TestEqual(TEXT("Saved ADS sensitivity"), Restored.AdsSensitivity, Controls.AdsSensitivity);
			Test.TestEqual(TEXT("Saved scope sensitivity"), Restored.ScopeSensitivity, Controls.ScopeSensitivity);
			Test.TestEqual(TEXT("Saved inversion"), Restored.bInvertY, Controls.bInvertY);
			for (int32 I = 0; I < Controls.Count(); ++I)
			{
				Test.TestTrue(FString(TEXT("Saved binding for ")) + Controls.Label(I), Restored.Key(I) == Controls.Key(I));
			}
			const TCHAR* Section = TEXT("CallOfProMod.DesktopControls");
			GConfig->RemoveKey(Section, TEXT("Harrier"), Ini);
			GConfig->RemoveKey(Section, TEXT("AlderScope"), Ini);
			GConfig->SetString(Section, TEXT("Jump"), TEXT("Six"), Ini);
			GConfig->SetString(Section, TEXT("Reload"), TEXT("Nine"), Ini);
			Restored.Load(Ini);
			Test.TestTrue(TEXT("Old profiles keep custom number keys and receive usable slots"),
				Restored.KeyForAction(EKeys::SpaceBar) == EKeys::Six && Restored.KeyForAction(EKeys::R) == EKeys::Nine &&
				Restored.KeyForAction(EKeys::Six) != EKeys::Six && Restored.KeyForAction(EKeys::Nine) != EKeys::Nine);
			for (FKey Action : { EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine })
			{
				FKey Key = Restored.KeyForAction(Action);
				Test.TestTrue(TEXT("Weapon shortcut routes to the requested slot"), Restored.Route(Key) && Key == Action);
			}
			// Profiles from before the knife still have the outfit on V.
			GConfig->RemoveKey(Section, TEXT("Melee"), Ini);
			GConfig->SetString(Section, TEXT("Outfit"), TEXT("V"), Ini);
			Restored.Load(Ini);
			Test.TestTrue(TEXT("The knife takes V and the outfit keeps a key"), Restored.KeyForAction(EKeys::V) == EKeys::V &&
				Restored.KeyForAction(EKeys::B).IsValid() && Restored.KeyForAction(EKeys::B) != EKeys::V);
			GConfig->SetString(Section, TEXT("Outfit"), TEXT("H"), Ini);
			GConfig->SetString(Section, TEXT("Crouch"), TEXT("V"), Ini);
			Restored.Load(Ini);
			Test.TestTrue(TEXT("The knife never takes V from another action"), Restored.KeyForAction(EKeys::C) == EKeys::V &&
				Restored.KeyForAction(EKeys::B) == EKeys::H && Restored.KeyForAction(EKeys::V).IsValid());
			// A hand-edited profile must not leave movement and shooting on the same button.
			GConfig->SetString(TEXT("CallOfProMod.DesktopControls"), TEXT("Forward"), TEXT("K"), Ini);
			GConfig->SetInt(TEXT("CallOfProMod.DesktopControls"), TEXT("Sensitivity"), -10, Ini);
			GConfig->SetInt(TEXT("CallOfProMod.DesktopControls"), TEXT("ScopeSensitivity"), 401, Ini);
			Restored.Load(Ini);
			Test.TestTrue(TEXT("Invalid profile recovers usable defaults"), Restored.Sensitivity == 100 && Restored.ScopeSensitivity == 100 &&
				Restored.Key(0) == EKeys::W && Restored.Key(10) == EKeys::LeftMouseButton);
			GConfig->UnloadFile(Ini);
		}
		IFileManager::Get().Delete(*Ini);
	}

	void CheckDigitRow(FAutomationTestBase& Test)
	{
		using ProMod::FDigitRow;
		// Belgian AZERTY from 0 through 9. The layout is a parameter, so any test machine can check it.
		const FKey Azerty[] = { EKeys::A_AccentGrave, EKeys::Ampersand, EKeys::E_AccentAigu, EKeys::Quote, EKeys::Apostrophe,
			EKeys::LeftParantheses, EKeys::Section, EKeys::E_AccentGrave, EKeys::Exclamation, EKeys::C_Cedille };
		const FKey Digits[] = { EKeys::Zero, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four,
			EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
		for (int32 I = 0; I < UE_ARRAY_COUNT(Digits); ++I)
		{
			Test.TestTrue(TEXT("AZERTY number row selects its digit"), FDigitRow::Normalize(Azerty[I], Azerty) == Digits[I]);
			Test.TestTrue(TEXT("QWERTY digits stay digits"), FDigitRow::Normalize(Digits[I], Digits) == Digits[I]);
			Test.TestTrue(TEXT("Digits stay digits on the active layout"), FDigitRow::Normalize(Digits[I]) == Digits[I]);
		}
		for (const FKey Key : { EKeys::A, EKeys::Semicolon, EKeys::NumPadOne, EKeys::LeftMouseButton, FKey() })
		{
			Test.TestTrue(TEXT("Other keys keep their names"), FDigitRow::Normalize(Key, Azerty) == Key);
		}
	}

	void CheckVideoDraft(FAutomationTestBase& Test)
	{
		ProMod::FVideoOptions Draft;
		Draft.Begin(true);
		constexpr int32 Dlss = ProMod::FVideoOptions::MaxRows - 1;
		const FString Scale = Draft.Value(3);
		Test.TestTrue(TEXT("DLSS is a row of its own and starts off"),
			Draft.Count() == Dlss + 1 && Draft.Label(Dlss) == TEXT("NVIDIA DLSS") && Draft.Value(Dlss) == TEXT("OFF"));
		Draft.Change(Dlss, 1);
		Test.TestTrue(TEXT("DLSS sets the render scale"), Draft.IsDirty() && Draft.Value(Dlss) == TEXT("QUALITY") && Draft.Value(3) == TEXT("67%"));
		Draft.Change(3, 1);
		Test.TestEqual(TEXT("Render scale is locked under DLSS"), Draft.Value(3), FString(TEXT("67%")));
		Draft.Change(Dlss, -1);
		Test.TestTrue(TEXT("Own render scale returns without DLSS"), !Draft.IsDirty() && Draft.Value(3) == Scale);
		Draft.Begin(false);
		Test.TestTrue(TEXT("No DLSS row where it cannot run"), Draft.Count() == Dlss && Draft.Label(Dlss).IsEmpty());
		Draft.Begin();
		Test.TestFalse(TEXT("Video starts clean"), Draft.IsDirty());
		Draft.Change(0, 1);
		Test.TestTrue(TEXT("Preset selects a named quality level"), Draft.Value(0) != TEXT("CUSTOM"));
		Draft.Change(6, 1);
		Test.TestTrue(TEXT("Texture override makes a custom draft"), Draft.IsDirty() && Draft.Value(0) == TEXT("CUSTOM"));
		const FString Limit = Draft.Value(5);
		const FString Sync = Draft.Value(4);
		Draft.Change(4, 1);
		Draft.Change(5, 1);
		Test.TestTrue(TEXT("V-sync and frame limit can be adjusted"), Draft.Value(4) != Sync && Draft.Value(5) != Limit);
		Draft.Begin();
		Test.TestTrue(TEXT("Reopening video discards the draft"), !Draft.IsDirty() && Draft.Value(4) == Sync && Draft.Value(5) == Limit);
		constexpr int32 Occlusion = 17, Fog = 18, MotionBlur = 19, DepthOfField = 20;
		Test.TestTrue(TEXT("Blur starts off"), Draft.Value(MotionBlur) == TEXT("OFF") && Draft.Value(DepthOfField) == TEXT("OFF"));
		for (int32 Row = Occlusion; Row <= DepthOfField; ++Row)
		{
			const FString Before = Draft.Value(Row);
			Draft.Change(Row, 1);
			Test.TestTrue(Draft.Label(Row) + TEXT(" is a switch of its own"), Draft.IsDirty() && Draft.Value(Row) != Before);
			Draft.Change(Row, -1);
			Test.TestTrue(Draft.Label(Row) + TEXT(" switches back"), !Draft.IsDirty() && Draft.Value(Row) == Before);
		}
		Draft.Change(MotionBlur, 1);
		for (int32 I = 0; I < 5 && Draft.Value(0) != TEXT("LOW"); ++I) Draft.Change(0, 1);
		Test.TestTrue(TEXT("Low drops fog and occlusion and keeps the player's blur"), Draft.Value(0) == TEXT("LOW") &&
			Draft.Value(Occlusion) == TEXT("OFF") && Draft.Value(Fog) == TEXT("OFF") && Draft.Value(MotionBlur) == TEXT("ON"));
		for (const TCHAR* Name : ProMod::FPictureOptions::Variables())
		{
			Test.TestNotNull(FString(TEXT("The engine has ")) + Name, IConsoleManager::Get().FindConsoleVariable(Name));
		}
		Draft.Begin();
		Draft.Change(1, 1);
		Test.TestFalse(TEXT("PIE cannot apply display changes"), Draft.CanApply());
		if (!Draft.CanApply())
		{
			Test.TestFalse(TEXT("PIE does not enter display confirmation"), Draft.Apply());
			Test.TestFalse(TEXT("No pending mode change"), Draft.IsConfirming());
		}
	}

	class FSession final : public IAutomationLatentCommand
	{
	public:
		explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Settings timed out at step %d, pending %s"), Step, *Shot.PendingPath()));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Pawn || !Pawn->HasActorBegunPlay() || !PC->GetHUD() || World->GetTimeSeconds() < Next) return false;
			if (Shot.IsPending()) return false;

			auto* HUD = Cast<AProModHUD>(PC->GetHUD());
			auto* Gear = PC->FindComponentByClass<UPracticeEquipment>();
			if (!Test.TestNotNull(TEXT("Settings HUD"), HUD) || !Test.TestNotNull(TEXT("Field equipment"), Gear)) return true;
			const auto& Controls = HUD->GetDesktopControls();
			const auto& Combat = Gear->GetCombat();
			using EPage = ProMod::EFrontPage;
			auto Check = [&](EPage Expected, int32 Index)
			{
				const FString At = FString::Printf(TEXT("Step %d "), Step);
				Test.TestEqual(At + TEXT("page"), int32(HUD->GetPage()), int32(Expected));
				Test.TestEqual(At + TEXT("selection"), HUD->GetSelection(), Index);
				Test.TestEqual(At + TEXT("look lock"), PC->IsLookInputIgnored(), Expected != EPage::Play);
				Test.TestEqual(At + TEXT("move lock"), PC->IsMoveInputIgnored(), Expected != EPage::Play);
			};
			auto Key = [PC](FKey Button, bool bDown)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
			};
			auto Tap = [&](FKey Button, int32 Times = 1)
			{
				for (int32 I = 0; I < Times && !Test.HasAnyErrors(); ++I)
				{
					Key(Button, true);
					Key(Button, false);
				}
			};
			// Inject the same enhanced mouse action each time to avoid OS acceleration and smoothing.
			auto Mouse = [&]()
			{
				auto* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer());
				auto* Look = LoadObject<UInputAction>(nullptr, TEXT("/Game/Input/Actions/IA_MouseLook.IA_MouseLook"));
				if (!Test.TestNotNull(TEXT("Local input"), Input) || !Test.TestNotNull(TEXT("Mouse action"), Look)) return;
				BeforeLook = PC->GetControlRotation();
				Input->InjectInputForAction(Look, FInputActionValue(FVector2D(4, 2)), {}, {});
			};
			const FRotator Turn = (PC->GetControlRotation() - BeforeLook).GetNormalized();
			float Delay = .1f;
			switch (Step)
			{
			case 0:
				Test.TestTrue(TEXT("Field range is active"), Gear->IsFieldRange());
				Check(EPage::Home, 0);
				Tap(EKeys::Enter);
				Delay = .8f;
				break;
			case 1:
				Check(EPage::Play, 0);
				SpawnRotation = PC->GetControlRotation();
				Mouse();
				break;
			case 2:
				Baseline = Turn;
				Test.TestTrue(TEXT("Mouse moves both axes"), FMath::Abs(Turn.Yaw) > .01 && FMath::Abs(Turn.Pitch) > .01);
				Tap(EKeys::M);
				Tap(EKeys::Down, 6);
				Tap(EKeys::Enter);
				Check(EPage::Settings, 0);
				Delay = bScreens ? 1.f : .1f;
				break;
			case 3:
				Capture(TEXT("Settings.png"));
				break;
			case 4:
			{
				using ProMod::FCrosshair;
				const FCrosshair& Look = HUD->GetCrosshair();
				Tap(EKeys::Two);
				Check(EPage::Crosshair, 0);
				Test.TestTrue(TEXT("The default crosshair is a cross that follows the spread"), Look.HasCross() && !Look.HasDot() && Look.FollowsSpread());
				Tap(EKeys::Right);
				Test.TestTrue(TEXT("Next style adds a dot"), Look.HasCross() && Look.HasDot());
				Tap(EKeys::Right);
				Test.TestEqual(TEXT("Styles wrap"), Look.Values[FCrosshair::Style], int32(FCrosshair::Off));
				Tap(EKeys::Left);
				Tap(EKeys::Two);
				Tap(EKeys::Right);
				Test.TestFalse(TEXT("Fixed crosshair"), Look.FollowsSpread());
				Tap(EKeys::Three);
				Tap(EKeys::Right);
				Tap(EKeys::Four);
				Tap(EKeys::Right, 5);
				Tap(EKeys::Six);
				Tap(EKeys::Left, 50);
				Check(EPage::Crosshair, 5);
				Test.TestTrue(TEXT("Color, length and gap"), Look.Values[FCrosshair::Color] == 1 && Look.Values[FCrosshair::Length] == 30 &&
					Look.Values[FCrosshair::Gap] == 0);
				Capture(TEXT("Crosshair.png"));
				break;
			}
			case 5:
				Tap(EKeys::Up, 7);
				Check(EPage::Crosshair, 9);
				Tap(EKeys::Enter);
				for (int32 I = 0; I < ProMod::FCrosshair::Count; ++I)
				{
					Test.TestEqual(FString(TEXT("Default ")) + ANSI_TO_TCHAR(ProMod::FCrosshair::Rows[I].Label),
						HUD->GetCrosshair().Values[I], ProMod::FCrosshair::Rows[I].Default);
				}
				Tap(EKeys::BackSpace);
				Check(EPage::Settings, 1);
				break;
			case 6:
				Tap(EKeys::Down, 2);
				Tap(EKeys::Enter);
				Check(EPage::Controls, 0);
				Capture(TEXT("Bindings.png"));
				break;
			case 7:
				Tap(EKeys::Enter);
				Capture(TEXT("BindingPrompt.png"));
				break;
			case 8:
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::LeftMouseButton, IE_DoubleClick, 1.f));
				Tap(EKeys::BackSpace);
				Check(EPage::Controls, 0);
				Test.TestTrue(TEXT("Cancel preserves forward"), Controls.Key(0) == EKeys::W);
				Tap(EKeys::Enter);
				Tap(EKeys::S);
				Test.TestTrue(TEXT("Occupied key swaps actions"), Controls.Key(0) == EKeys::S && Controls.Key(1) == EKeys::W);
				Tap(EKeys::Up, 2);
				Tap(EKeys::Enter);
				Check(EPage::ResetBindings, 0);
				Tap(EKeys::Enter);
				Test.TestTrue(TEXT("Default reset choice keeps edits"), Controls.Key(0) == EKeys::S);
				Tap(EKeys::Enter);
				Tap(EKeys::Right);
				Tap(EKeys::Enter);
				Check(EPage::Controls, 0);
				Test.TestTrue(TEXT("Confirmed reset restores defaults"), Controls.Key(0) == EKeys::W && Controls.Key(1) == EKeys::S);
				Tap(EKeys::Enter);
				PC->FlushPressedKeys();
				Tap(EKeys::Z);
				Test.TestTrue(TEXT("Focus loss cancels key capture"), Controls.Key(0) == EKeys::W);
				Tap(EKeys::Enter);
				Tap(EKeys::Z);
				Tap(EKeys::Right);
				Check(EPage::Controls, 13);
				Tap(EKeys::Up, 3);
				Tap(EKeys::Enter);
				Tap(EKeys::K);
				Test.TestTrue(TEXT("Movement and fire rebound"), Controls.Key(0) == EKeys::Z && Controls.Key(10) == EKeys::K);
				Tap(EKeys::BackSpace);
				Check(EPage::Settings, 3);
				Tap(EKeys::Down);
				Tap(EKeys::Enter);
				Check(EPage::Mouse, 0);
				break;
			case 9:
				Tap(EKeys::Right, 10);
				Tap(EKeys::Down);
				Tap(EKeys::Left, 10);
				Tap(EKeys::Down);
				Tap(EKeys::Right, 20);
				Tap(EKeys::Down);
				Tap(EKeys::Enter);
				Test.TestEqual(TEXT("Mouse speed"), Controls.Sensitivity, 150);
				Test.TestEqual(TEXT("ADS speed"), Controls.AdsSensitivity, 50);
				Test.TestEqual(TEXT("Scope speed"), Controls.ScopeSensitivity, 200);
				Test.TestTrue(TEXT("Invert vertical look"), Controls.bInvertY);
				CheckProfile(Test, Controls);
				CheckDigitRow(Test);
				Capture(TEXT("Mouse.png"));
				break;
			case 10:
				Tap(EKeys::BackSpace);
				Check(EPage::Settings, 4);
				Tap(EKeys::Down);
				Tap(EKeys::Enter);
				Check(EPage::Video, 0);
				Tap(EKeys::Right);
				Capture(TEXT("Video.png"));
				break;
			case 11:
				Tap(EKeys::BackSpace);
				Check(EPage::Settings, 5);
				Tap(EKeys::BackSpace);
				Tap(EKeys::M);
				Check(EPage::Play, 0);
				CheckVideoDraft(Test);
				Delay = .3f;
				break;
			case 12:
				Mouse();
				break;
			case 13:
				Test.TestTrue(TEXT("150% mouse and inverted pitch"), FMath::IsNearlyEqual(Turn.Yaw, Baseline.Yaw * 1.5, .01) &&
					FMath::IsNearlyEqual(Turn.Pitch, Baseline.Pitch * -1.5, .01));
				Key(EKeys::RightMouseButton, true);
				Delay = .5f;
				break;
			case 14:
				Test.TestTrue(TEXT("Aiming down sights"), Combat.Aim > .99f);
				Mouse();
				break;
			case 15:
				Key(EKeys::RightMouseButton, false);
				Test.AddInfo(FString::Printf(TEXT("Yaw default %.3f, 150%% with half-speed ADS %.3f"), Baseline.Yaw, Turn.Yaw));
				Test.TestTrue(TEXT("ADS multiplies mouse speed"), FMath::IsNearlyEqual(Turn.Yaw, Baseline.Yaw * .75, .01) &&
					FMath::IsNearlyEqual(Turn.Pitch, Baseline.Pitch * -.75, .01));
				Tap(EKeys::Nine);
				Delay = 1.f;
				break;
			case 16:
				Test.TestEqual(TEXT("Scoped rifle in hand"), Gear->GetEquippedIndex(), FieldWeapon::AlderScoped);
				Key(EKeys::RightMouseButton, true);
				Delay = .8f;
				break;
			case 17:
				Test.TestTrue(TEXT("Looking through the scope"), Combat.Aim > .99f);
				Mouse();
				break;
			case 18:
			{
				Key(EKeys::RightMouseButton, false);
				// 150% mouse speed and 200% in the scope. The multiplier for other sights has no part in it.
				const double Scoped = 1.5 * 2. * FieldTuning::Spec(FieldWeapon::AlderScoped).Zoom;
				Test.TestTrue(TEXT("The scope has its own mouse speed"), FMath::IsNearlyEqual(Turn.Yaw, Baseline.Yaw * Scoped, .01) &&
					FMath::IsNearlyEqual(Turn.Pitch, Baseline.Pitch * -Scoped, .01));
				Tap(EKeys::One);
				Delay = 1.f;
				break;
			}
			case 19:
				PC->SetControlRotation(SpawnRotation);
				Start = Pawn->GetActorLocation();
				Key(EKeys::W, true);
				Tap(EKeys::LeftMouseButton);
				Delay = .35f;
				break;
			case 20:
				Key(EKeys::W, false);
				Test.TestTrue(TEXT("Old forward key is inactive"), (Pawn->GetActorLocation() - Start).Size2D() < 1.);
				Test.TestFalse(TEXT("Old trigger is inactive"), PC->IsInputKeyDown(EKeys::LeftMouseButton));
				Test.TestEqual(TEXT("No shots on the old trigger"), Combat.ShotCount, 0);
				Key(EKeys::Z, true);
				Tap(EKeys::K);
				Delay = .38f;
				break;
			default:
				Key(EKeys::Z, false);
				Test.TestTrue(TEXT("Z moves forward"), FVector::DotProduct(Pawn->GetActorLocation() - Start,
					SpawnRotation.Vector().GetSafeNormal2D()) > 50.);
				Test.TestTrue(TEXT("K fires exactly once"), Combat.ShotCount == 1 && Combat.Ammo == 29);
				Test.TestFalse(TEXT("Releasing K clears the trigger"), PC->IsInputKeyDown(EKeys::LeftMouseButton));
				Tap(EKeys::M);
				Tap(EKeys::Down, 6);
				Tap(EKeys::Enter);
				Tap(EKeys::Down, 3);
				Tap(EKeys::Enter);
				Tap(EKeys::Up, 4);
				Check(EPage::Controls, 24);
				Tap(EKeys::Enter);
				Tap(EKeys::J);
				Test.TestTrue(TEXT("Scope shortcut is rebindable"), Controls.KeyForAction(EKeys::Nine) == EKeys::J);
				Tap(EKeys::Up, 6);
				Check(EPage::Controls, 18);
				Tap(EKeys::Enter);
				Tap(EKeys::P);
				Tap(EKeys::BackSpace, 2);
				Tap(EKeys::P);
				Check(EPage::Play, 0);
				Tap(EKeys::Nine);
				Test.TestEqual(TEXT("Old scope shortcut inactive"), Gear->GetEquippedIndex(), 0);
				Tap(EKeys::J);
				Test.TestEqual(TEXT("Rebound scope shortcut active"), Gear->GetEquippedIndex(), 5);
				Tap(EKeys::M);
				Check(EPage::Play, 0);
				Tap(EKeys::P);
				Check(EPage::Home, 0);
				Tap(EKeys::P);
				Check(EPage::Play, 0);
				return true;
			}
			Next = World->GetTimeSeconds() + Delay;
			++Step;
			return Test.HasAnyErrors();
		}

	private:
		void Capture(const TCHAR* Name)
		{
			if (bScreens) Shot.Request(FString(TEXT("Options")) / Name);
		}

		FAutomationTestBase& Test;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("SettingsScreens"));
		const double Deadline = FPlatformTime::Seconds() + 90;
		float Next = 0;
		int32 Step = 0;
		FVector Start = FVector::ZeroVector;
		FRotator SpawnRotation = FRotator::ZeroRotator;
		FRotator BeforeLook = FRotator::ZeroRotator;
		FRotator Baseline = FRotator::ZeroRotator;
		FPlayViewportCapture Shot;
	};

	class FRestore final : public IAutomationLatentCommand
	{
	public:
		virtual bool Update() override
		{
			if (GEditor->PlayWorld) return false;
			UEditorLoadingAndSavingUtils::LoadMap(UGameMapsSettings::GetGameDefaultMap());
			return true;
		}
	};
}

static bool RunSettingsSession(FAutomationTestBase& Test, bool bWawa)
{
	if (FParse::Param(FCommandLine::Get(), TEXT("SettingsScreens")) &&
		!Test.TestTrue(TEXT("Captures require a renderer"), FApp::CanEverRender())) return false;
	TArray<UPackage*> Dirty;
	FEditorFileUtils::GetDirtyWorldPackages(Dirty);
	UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!Test.TestTrue(TEXT("Save current level and stop PIE first"), !GEditor->PlayWorld && Dirty.IsEmpty() && World)) return false;
	const bool bRestore = bWawa && World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap();
	if (bRestore) World = UEditorLoadingAndSavingUtils::LoadMap(SettingsTests::Map);
	const FString Expected = bWawa ? FString(SettingsTests::Map) : UGameMapsSettings::GetGameDefaultMap();
	if (!Test.TestTrue(TEXT("Open the expected practice map"), World && World->GetPackage()->GetName() == Expected)) return false;

	FRequestPlaySessionParams P;
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
	P.EditorPlaySettings->SetPlayNumberOfClients(1);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 1680;
	P.EditorPlaySettings->NewWindowHeight = 1050;
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(SettingsTests::FSession(Test));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	if (bRestore)
	{
		ADD_LATENT_AUTOMATION_COMMAND(SettingsTests::FRestore());
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDesktopSettingsTest, "CallOfProMod.UI.Settings",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FDesktopSettingsTest::RunTest(const FString& Parameters)
{
	return RunSettingsSession(*this, true);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingSettingsTest, "CallOfProMod.UI.TrainingSettings",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FTrainingSettingsTest::RunTest(const FString& Parameters)
{
	return RunSettingsSession(*this, false);
}

#endif
