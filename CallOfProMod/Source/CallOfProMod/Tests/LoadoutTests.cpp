#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Editor.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Equipment/FieldArsenal.h"
#include "Equipment/FieldView.h"
#include "Equipment/PracticeEquipment.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/ConfigCacheIni.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"
#include "UI/PracticeLevels.h"

// Supply a replicated-state snapshot without depending on the optional match mode in practice builds.
struct FLoadoutTestAccess
{
	static void Present(AProModHUD& HUD, const ProMod::FClassMenu& State) { HUD.UpdateClassMenu(State); }
	static void Present(AProModHUD& HUD, const ProMod::FTeamMenu& State) { HUD.UpdateTeamMenu(State); }
	static int32 Pending(const AProModHUD& HUD) { return HUD.PendingClass; }
	static int32 PendingTeam(const AProModHUD& HUD) { return HUD.PendingTeam; }
	static const ProMod::FLoadouts& Slots(const AProModHUD& HUD) { return HUD.Preferences.Loadouts; }
};

namespace LoadoutTests
{
	using namespace ProMod;
	using EPage = EFrontPage;
	using L = FLoadoutLayout;

	void Tap(APlayerController& PC, FKey Key)
	{
		PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
		PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
	}

	void OpenLoadouts(APlayerController& PC, bool bSolo)
	{
		for (int32 I = 0; I < UE_ARRAY_COUNT(HomeItems); ++I)
		{
			if (HomeItem(I, bSolo, false).Page == EPage::Loadout) break;
			Tap(PC, EKeys::Down);
		}
		Tap(PC, EKeys::Enter);
	}

	void CheckSlots(FAutomationTestBase& Test, const FLoadouts& Slots)
	{
		const FLoadouts Defaults;
		const int32 Weapons[] = { FieldArsenal::Next(0, -1), 0, 3, 2, 1, 4 };
		for (int32 I = 0; I < Slots.Count; ++I)
		{
			const auto& Slot = Slots.Presets[I];
			const auto Original = Defaults.Presets[I].Choice;
			Test.TestEqual(TEXT("Independent name"), Slot.Name, FString::Printf(TEXT("KIT %d"), I + 1));
			Test.TestEqual(TEXT("Independent weapon"), int32(Slot.Choice.Weapon), Weapons[I]);
			Test.TestEqual(TEXT("Independent outfit"), int32(Slot.Choice.Outfit), Original.Outfit ^ 1);
		}
	}

	void CheckGear(FAutomationTestBase& Test, UPracticeEquipment& Gear, bool bAlder, bool bHeritage)
	{
		Test.TestEqual(TEXT("Equipped slot"), Gear.GetEquippedIndex(), bAlder ? 1 : 0);
		Test.TestEqual(TEXT("Equipped outfit"), Gear.IsHeritage(), bHeritage);
		const auto* View = Gear.GetFieldView();
		if (!Test.TestNotNull(TEXT("Field view"), View) || !Test.TestNotNull(TEXT("Arms"), View->GetDriver()) ||
			!Test.TestNotNull(TEXT("Weapon"), View->GetWeapon())) return;
		const FName Arms = GetFNameSafe(View->GetDriver()->GetSkeletalMeshAsset());
		const FName Weapon = GetFNameSafe(View->GetWeapon()->GetSkeletalMeshAsset());
		Test.TestEqual(TEXT("Actual weapon"), Weapon, FName(bAlder ? TEXT("SKM_Alder") : TEXT("SKM_Kestrel")));
		Test.TestEqual(TEXT("Actual arms"), Arms, FName(bHeritage ? TEXT("SKM_FieldHeritage_Arms") : TEXT("SKM_FieldModern_Arms")));
		Test.AddInfo(FString::Printf(TEXT("Mounted %s / %s, ammo %d / %d"), *Weapon.ToString(), *Arms.ToString(),
			Gear.GetCombat().Ammo, Gear.GetCombat().Reserve));
	}

	class FSession final : public IAutomationLatentCommand
	{
	public:
		FSession(FAutomationTestBase& InTest, const FString& Path, bool bKeep, bool bRead)
			: Test(InTest), Ini(Path), bKeepProfile(bKeep), bReadback(bRead) {}

		~FSession()
		{
			FPlayerPreferences::SetTestProfile({});
			GConfig->UnloadFile(Ini);
			if (!bKeepProfile) IFileManager::Get().Delete(*Ini);
		}

		bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (Now > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Loadout PIE timed out at step %d, pending %s"), Step, *Shot.PendingPath()));
				return true;
			}
			if (Now < Next || Shot.IsPending()) return false;
			UWorld* World = nullptr;
			for (const auto& Context : GEditor->GetWorldContexts())
			{
				if (Context.WorldType == EWorldType::PIE) World = Context.World();
			}
			if (!World || !World->HasBegunPlay() || UGameplayStatics::GetCurrentLevelName(World, true) != Expected) return false;
			auto* PC = World->GetFirstPlayerController();
			if (!PC || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay()) return false;
			auto* HUD = Cast<AProModHUD>(PC->GetHUD());
			auto* Gear = PC->FindComponentByClass<UPracticeEquipment>();
			if (!Test.TestNotNull(TEXT("Front end"), HUD) || !Test.TestNotNull(TEXT("Equipment"), Gear)) return true;

			auto Press = [&](FKey Key) { if (!Test.HasAnyErrors()) Tap(*PC, Key); };
			auto Check = [&](EPage Page, int32 Row = INDEX_NONE)
			{
				const FString At = FString::Printf(TEXT("Step %d "), Step);
				Test.TestEqual(At + TEXT("page"), int32(HUD->GetPage()), int32(Page));
				Test.TestEqual(At + TEXT("move lock"), PC->IsMoveInputIgnored(), Page != EPage::Play);
				Test.TestEqual(At + TEXT("look lock"), PC->IsLookInputIgnored(), Page != EPage::Play);
				if (Row != INDEX_NONE) Test.TestEqual(At + TEXT("selection"), HUD->GetSelection(), Row);
			};
			const auto& Slots = FLoadoutTestAccess::Slots(*HUD);
			Next = Now + (bScreens ? .35 : 0);
			switch (Step++)
			{
			case 0:
				Check(EPage::Home);
				PC->SetControlRotation(FRotator(-7, 32, 0));
				if (bReadback)
				{
					CheckSlots(Test, Slots);
					Test.TestEqual(TEXT("Active preset across editor restart"), Slots.Active, 1);
					Press(EKeys::Enter);
					Step = 13;
					Next = Now + 1.5;
					break;
				}
				OpenLoadouts(*PC, true);
				Check(EPage::Loadout, 0);
				Next = Now + (bScreens ? 2 : 0);
				break;
			case 1:
				Capture(TEXT("Standard.png"));
				break;
			case 2:
			{
				const FKey Numbers[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six };
				for (int32 I = 0; I < Slots.Count; ++I)
				{
					Check(EPage::Loadout, I);
					Press(EKeys::Gamepad_DPad_Right);
					Check(EPage::Loadout, L::Weapon);
					Press(EKeys::Down);
					Press(EKeys::Down);
					Check(EPage::Loadout, L::Name);
					Press(EKeys::Gamepad_FaceButton_Bottom);
					if (I == 0)
					{
						Press(EKeys::Enter);
						Press(EKeys::Gamepad_DPad_Right);
						Press(EKeys::Gamepad_FaceButton_Right);
						Test.TestEqual(TEXT("Empty and cancelled drafts preserve name"), Slots.Current().Name, FString(TEXT("VANGUARD")));
						Press(EKeys::Enter);
					}
					for (FKey Key : { EKeys::K, EKeys::I, EKeys::T, EKeys::SpaceBar, Numbers[I], EKeys::Enter }) Press(Key);
					Press(EKeys::Up);
					Press(EKeys::Up);
					Press(I == 2 ? EKeys::Gamepad_DPad_Right : EKeys::Gamepad_DPad_Left);
					if (I == 4)
					{
						Press(EKeys::Left);
						Press(EKeys::Left);
					}
					if (I == 0)
					{
						Test.TestEqual(TEXT("Previous wraps to the last model"), int32(Slots.Current().Choice.Weapon), FieldArsenal::Next(0, -1));
						Press(EKeys::Right);
						Test.TestEqual(TEXT("Next wraps to Kestrel"), int32(Slots.Current().Choice.Weapon), 0);
						Press(EKeys::Left);
					}
					Press(EKeys::Down);
					Press(EKeys::Right);
					Press(EKeys::Down);
					Press(EKeys::Left);
					Check(EPage::Loadout, I);
					if (I + 1 < Slots.Count) Press(EKeys::Gamepad_DPad_Down);
				}
				CheckSlots(Test, Slots);
				if (bScreens)
				{
					int32 W, H;
					PC->GetViewportSize(W, H);
					const L Layout(W, H);
					const FVector2D Point = (Layout.Origin + Layout.Row(false, 4).GetCenter()) * Layout.Scale;
					PC->SetMouseLocation(FMath::RoundToInt(Point.X), FMath::RoundToInt(Point.Y));
					Press(EKeys::LeftMouseButton);
				}
				else
				{
					Press(EKeys::Up);
					Press(EKeys::Enter);
				}
				Test.TestEqual(TEXT("Selected fifth preset"), Slots.Active, 4);
				Test.TestEqual(TEXT("Menu cannot fire"), Gear->GetCombat().ShotCount, 0);
				break;
			}
			case 3:
				Check(EPage::Loadout, 4);
				Capture(TEXT("Custom.png"));
				break;
			case 4:
				Press(EKeys::RightMouseButton);
				Check(EPage::Home);
				for (int32 I = HUD->GetSelection(); I > 0; --I) Press(EKeys::Up);
				Press(EKeys::Enter);
				Check(EPage::Play);
				Next = Now + 1.5;
				break;
			case 5:
				CheckGear(Test, *Gear, true, true);
				Capture(TEXT("AlderHeritage.png"));
				break;
			case 6:
				Press(EKeys::LeftMouseButton);
				Next = Now + .2;
				break;
			case 7:
				Test.TestEqual(TEXT("Alder fired"), Gear->GetCombat().Ammo, 4);
				Reserve = Gear->GetCombat().Reserve;
				Press(EKeys::M);
				OpenLoadouts(*PC, true);
				Check(EPage::Loadout, 4);
				Press(EKeys::Seven);
				Check(EPage::Loadout, 4);
				Press(EKeys::Two);
				Check(EPage::Loadout, 1);
				Test.TestEqual(TEXT("Change active while playing"), Slots.Active, 1);
				Press(EKeys::BackSpace);
				Press(EKeys::M);
				Check(EPage::Play);
				Next = Now + .6;
				break;
			case 8:
				CheckGear(Test, *Gear, true, true);
				Test.TestEqual(TEXT("No magazine refill"), Gear->GetCombat().Ammo, 4);
				Test.TestEqual(TEXT("No reserve refill"), Gear->GetCombat().Reserve, Reserve);
				Test.TestTrue(TEXT("Flush isolated profile to disk"), GConfig->Flush(true, Ini));
				GConfig->LoadFile(Ini);
				Press(EKeys::M);
				Press(EKeys::Three);
				Check(EPage::Levels, 0);
				Press(EKeys::Down);
				Press(EKeys::Enter);
				Expected = TEXT("Lvl_Crash");
				break;
			case 9:
				Check(EPage::Play);
				CheckSlots(Test, Slots);
				Test.TestEqual(TEXT("Active after disk reload and map travel"), Slots.Active, 1);
				Next = Now + 1.5;
				break;
			case 10:
				CheckGear(Test, *Gear, false, false);
				if (Expected == TEXT("Lvl_Crash"))
				{
					Press(EKeys::LeftMouseButton);
					Next = Now + .2;
					break;
				}
				Capture(TEXT("WawaKestrelModern.png"));
				Step = 12;
				break;
			case 11:
				Test.TestEqual(TEXT("Saved Kestrel fires after travel to Crash"), Gear->GetCombat().Ammo, 29);
				Press(EKeys::M);
				Press(EKeys::Three);
				Check(EPage::Levels, 1);
				Press(EKeys::Down);
				Press(EKeys::Enter);
				Expected = TEXT("Lvl_Wawa");
				Step = 9;
				break;
			case 12:
				// A late profile change must also discard an open rename even with a confirmed kit.
				Press(EKeys::M);
				OpenLoadouts(*PC, true);
				Press(EKeys::Right);
				Press(EKeys::Down);
				Press(EKeys::Down);
				Press(EKeys::Enter);
				Press(EKeys::Z);
				ClassState.Confirmed = 0;
				FLoadoutTestAccess::Present(*HUD, ClassState);
				Check(EPage::Play);
				CheckSlots(Test, Slots);
				ClassState.Confirmed = INDEX_NONE;
				ClassState.bTeam = true;
				for (bool& Value : ClassState.Available) Value = true;
				ClassState.Available[1] = false;
				ClassState.Taken[1] = ClassState.Limits[1];
				FLoadoutTestAccess::Present(*HUD, ClassState);
				Check(EPage::Classes, 0);
				Capture(TEXT("Classes.png"));
				Step = 14;
				break;
			case 13:
				Check(EPage::Play);
				CheckGear(Test, *Gear, false, false);
				Test.AddInfo(TEXT("Fresh editor process restored the six edited presets and mounted the saved pair."));
				return true;
			case 14:
				Press(EKeys::BackSpace);
				Check(EPage::Classes, 0);
				Press(EKeys::Down);
				Press(EKeys::Enter);
				Test.TestEqual(TEXT("Full class cannot be requested"), FLoadoutTestAccess::Pending(*HUD), INDEX_NONE);
				ClassState.Available[1] = true;
				--ClassState.Taken[1];
				for (int32 I = 1; I < ClassState.Count; ++I)
				{
					ClassState.bRejected = false;
					FLoadoutTestAccess::Present(*HUD, ClassState);
					if (I > 1) Press(EKeys::Down);
					Press(EKeys::Enter);
					Check(EPage::Classes, I);
					Test.TestEqual(TEXT("Request for available class"), FLoadoutTestAccess::Pending(*HUD), I);
					if (I + 1 < ClassState.Count)
					{
						ClassState.bRejected = true;
						FLoadoutTestAccess::Present(*HUD, ClassState);
					}
				}
				Capture(TEXT("SniperPending.png"));
				break;
			case 15:
				ClassState.bRejected = true;
				FLoadoutTestAccess::Present(*HUD, ClassState);
				ClassState.bRejected = false;
				FLoadoutTestAccess::Present(*HUD, ClassState);
				Press(EKeys::Down);
				Check(EPage::Classes, FClassMenu::Sidearm);
				{
					const auto Sidearms = FClassMenu::Choices(FClassMenu::Sidearm);
					Press(EKeys::Right);
					Test.TestEqual(TEXT("Next sidearm"), FClassMenu::Weapon(Slots.Arms, FClassMenu::Sidearm), Sidearms[1 % Sidearms.Num()]);
					Press(EKeys::Left);
					Test.TestEqual(TEXT("Previous sidearm"), FClassMenu::Weapon(Slots.Arms, FClassMenu::Sidearm), FieldWeapon::Harrier);
				}
				Press(EKeys::Down);
				Check(EPage::Classes, FClassMenu::Special);
				Test.TestFalse(TEXT("Flash is the default"), Slots.bSmoke);
				Press(EKeys::Enter);
				Test.TestTrue(TEXT("Enter picks smoke without a class request"), Slots.bSmoke &&
					FLoadoutTestAccess::Pending(*HUD) == INDEX_NONE);
				Press(EKeys::Left);
				Test.TestFalse(TEXT("Left returns to flash"), Slots.bSmoke);
				Press(EKeys::Down);
				Check(EPage::Classes, 0);
				Press(EKeys::Gamepad_DPad_Right);
				Test.TestEqual(TEXT("Assault takes the Kestrel"), FClassMenu::Weapon(Slots.Arms, 0), FieldWeapon::Kestrel);
				Press(EKeys::Left);
				Test.TestEqual(TEXT("Back to the default"), FClassMenu::Weapon(Slots.Arms, 0), FieldWeapon::Falcon);
				Test.TestEqual(TEXT("A weapon choice requests no class"), FLoadoutTestAccess::Pending(*HUD), INDEX_NONE);
				Press(EKeys::Enter);
				Press(EKeys::Right);
				Test.TestEqual(TEXT("No change while a request is open"), FClassMenu::Weapon(Slots.Arms, 0), FieldWeapon::Falcon);
				Press(EKeys::M);
				Check(EPage::Classes, 0);
				Test.TestEqual(TEXT("Wait for server"), FLoadoutTestAccess::Pending(*HUD), 0);
				ClassState.bRejected = true;
				FLoadoutTestAccess::Present(*HUD, ClassState);
				Check(EPage::Classes);
				Test.TestEqual(TEXT("Rejection allows retry"), FLoadoutTestAccess::Pending(*HUD), INDEX_NONE);
				ClassState.bTeam = false;
				ClassState.bRejected = false;
				FLoadoutTestAccess::Present(*HUD, ClassState);
				Press(EKeys::Nine);
				Test.TestEqual(TEXT("Other digits request nothing"), FLoadoutTestAccess::Pending(*HUD), INDEX_NONE);
				Press(EKeys::Down);
				Press(EKeys::One);
				Test.TestEqual(TEXT("One digit requests its class"), FLoadoutTestAccess::Pending(*HUD), 0);
				Press(EKeys::Two);
				Check(EPage::Classes, 0);
				Test.TestEqual(TEXT("A second digit waits for the first answer"), FLoadoutTestAccess::Pending(*HUD), 0);
				ClassState.Confirmed = 0;
				FLoadoutTestAccess::Present(*HUD, ClassState);
				Check(EPage::Play);
				for (FKey Key : { EKeys::Two, EKeys::Three, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::One })
				{
					Press(Key);
					Test.TestEqual(TEXT("Fixed class ignores practice slots"), Gear->GetEquippedIndex(), 0);
				}
				Press(EKeys::M);
				OpenLoadouts(*PC, true);
				Check(EPage::Classes, 0);
				Capture(TEXT("Duel.png"));
				Step = 30;
				break;
			case 30:
				ClassState.bOwn = true;
				ClassState.Confirmed = FClassMenu::Own;
				FLoadoutTestAccess::Present(*HUD, ClassState);
				for (int32 I = 0; I < FClassMenu::Count; ++I) Press(EKeys::Down);
				Check(EPage::Classes, FClassMenu::Own);
				Press(EKeys::Right);
				Check(EPage::Loadout, Slots.Active);
				Press(EKeys::BackSpace);
				Check(EPage::Classes, FClassMenu::Own);
				Capture(TEXT("StandardClasses.png"));
				break;
			case 31:
				Press(EKeys::Down);
				Check(EPage::Classes, FClassMenu::Sidearm);
				Press(EKeys::Two);
				Test.TestEqual(TEXT("A standard match requests a class"), FLoadoutTestAccess::Pending(*HUD), 1);
				ClassState.Confirmed = 1;
				FLoadoutTestAccess::Present(*HUD, ClassState);
				Check(EPage::Play);
				Test.TestEqual(TEXT("Remember the class for the next match"), Slots.Kit, 1);
				Press(EKeys::M);
				OpenLoadouts(*PC, true);
				Check(EPage::Classes, 1);
				Press(EKeys::Five);
				Test.TestEqual(TEXT("Five requests the own loadout"), FLoadoutTestAccess::Pending(*HUD), int32(FClassMenu::Own));
				ClassState.Confirmed = FClassMenu::Own;
				FLoadoutTestAccess::Present(*HUD, ClassState);
				Check(EPage::Play);
				ClassState.bOwn = false;
				ClassState.Confirmed = 0;
				FLoadoutTestAccess::Present(*HUD, ClassState);
				Press(EKeys::M);
				OpenLoadouts(*PC, true);
				Check(EPage::Classes, 0);
				Step = 16;
				break;
			case 16:
				CheckSlots(Test, Slots);
				Test.TestEqual(TEXT("ProMod preserved active preset"), Slots.Active, 1);
				Press(EKeys::BackSpace);
				Check(EPage::Home);
				Press(EKeys::M);
				Check(EPage::Play);
				TeamState.bPick = true;
				for (int32 I = 0; I < PlayersPerTeam; ++I) TeamState.Names[0].Add(FString::Printf(TEXT("MARINE %d"), I + 1));
				TeamState.Names[1].Add(TEXT("OPFOR 1"));
				FLoadoutTestAccess::Present(*HUD, TeamState);
				Check(EPage::Team, FTeamMenu::Blue);
				Press(EKeys::Enter);
				Test.TestEqual(TEXT("Full team cannot be requested"), FLoadoutTestAccess::PendingTeam(*HUD), INDEX_NONE);
				Press(EKeys::Right);
				Capture(TEXT("Teams.png"));
				break;
			default:
				// Home stays reachable without a team. Resume asks again.
				Press(EKeys::M);
				Check(EPage::Home);
				Press(EKeys::M);
				Check(EPage::Team, FTeamMenu::Blue);
				Press(EKeys::Right);
				Press(EKeys::Enter);
				Check(EPage::Team, FTeamMenu::Orange);
				Test.TestEqual(TEXT("Wait for a seat"), FLoadoutTestAccess::PendingTeam(*HUD), int32(FTeamMenu::Orange));
				TeamState.Refused = 2;
				FLoadoutTestAccess::Present(*HUD, TeamState);
				Test.TestEqual(TEXT("A refused team allows another request"), FLoadoutTestAccess::PendingTeam(*HUD), INDEX_NONE);
				Press(EKeys::Enter);
				Test.TestEqual(TEXT("Ask for the same team again"), FLoadoutTestAccess::PendingTeam(*HUD), int32(FTeamMenu::Orange));
				TeamState.Names[1].Init(TEXT("OPFOR"), PlayersPerTeam);
				FLoadoutTestAccess::Present(*HUD, TeamState);
				Test.TestEqual(TEXT("A second refusal ends the request"), FLoadoutTestAccess::PendingTeam(*HUD), INDEX_NONE);
				TeamState.Names[1].SetNum(1);
				FLoadoutTestAccess::Present(*HUD, TeamState);
				Press(EKeys::Three);
				Test.TestEqual(TEXT("Request the smallest team"), FLoadoutTestAccess::PendingTeam(*HUD), int32(FTeamMenu::Automatic));
				TeamState.bPick = false;
				TeamState.Refused = 0;
				TeamState.Current = 2;
				FLoadoutTestAccess::Present(*HUD, TeamState);
				Check(EPage::Play);
				return true;
			}
			return Test.HasAnyErrors();
		}

	private:
		void Capture(const TCHAR* File)
		{
			if (bScreens) Shot.Request(FString(TEXT("Loadouts")) / File);
		}

		FAutomationTestBase& Test;
		FString Ini;
		bool bKeepProfile;
		bool bReadback;
		bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("LoadoutScreens"));
		double Deadline = FPlatformTime::Seconds() + 120;
		double Next = 0;
		int32 Step = 0;
		int32 Reserve = 0;
		FString Expected = TEXT("Lvl_FirstPerson");
		FPlayViewportCapture Shot;
		FClassMenu ClassState;
		FTeamMenu TeamState;
	};

	class FClients final : public IAutomationLatentCommand
	{
	public:
		explicit FClients(FAutomationTestBase& InTest) : Test(InTest) {}

		bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(TEXT("Dedicated PIE server and two clients did not become ready"));
				return true;
			}
			int32 Servers = 0;
			TArray<APlayerController*> Clients;
			for (const auto& Context : GEditor->GetWorldContexts())
			{
				UWorld* World = Context.World();
				if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
				if (World->GetNetMode() == NM_DedicatedServer && World->GetNumPlayerControllers() == 2) ++Servers;
				auto* PC = World->GetFirstPlayerController();
				if (World->GetNetMode() == NM_Client && PC && PC->IsLocalPlayerController() && PC->PlayerState &&
					PC->GetPawn() && Cast<AProModHUD>(PC->GetHUD())) Clients.Add(PC);
			}
			if (Servers != 1 || Clients.Num() != 2) return false;
			auto* First = CastChecked<AProModHUD>(Clients[0]->GetHUD());
			auto* Other = CastChecked<AProModHUD>(Clients[1]->GetHUD());
			auto* Gear = Clients[0]->FindComponentByClass<UPracticeEquipment>();
			if (!Test.TestNotNull(TEXT("Template preview"), Gear)) return true;
			auto* OtherGear = Clients[1]->FindComponentByClass<UPracticeEquipment>();
			if (!Test.TestNotNull(TEXT("Second template preview"), OtherGear)) return true;
			if (Original != INDEX_NONE)
			{
				Test.TestEqual(TEXT("No client-side template weapon swap"), Gear->GetEquippedIndex(), Original);
				Test.TestEqual(TEXT("Second client kit unchanged"), OtherGear->GetEquippedIndex(), OtherOriginal);
				Test.AddInfo(TEXT("Dedicated server plus two remote PIE players. Local preset change left both live kits alone."));
				return true;
			}
			Original = Gear->GetEquippedIndex();
			OtherOriginal = OtherGear->GetEquippedIndex();
			Tap(*Clients[0], EKeys::M);
			OpenLoadouts(*Clients[0], false);
			Test.TestTrue(TEXT("Client opened loadout menu"), First->GetPage() == EPage::Loadout);
			Tap(*Clients[0], EKeys::Down);
			Tap(*Clients[0], EKeys::Enter);
			Tap(*Clients[0], EKeys::BackSpace);
			Tap(*Clients[0], EKeys::M);
			Test.TestEqual(TEXT("Client one queued Alder"), int32(First->GetActiveLoadout().Weapon), 1);
			Test.TestEqual(TEXT("Client two retains Kestrel"), int32(Other->GetActiveLoadout().Weapon), 0);
			Tap(*Clients[0], EKeys::M);
			Tap(*Clients[0], EKeys::Six);
			Test.TestTrue(TEXT("Online menu offers Disconnect"), First->GetPage() == EPage::Leave);
			Test.TestEqual(TEXT("Disconnect starts on Cancel"), First->GetSelection(), 0);
			Tap(*Clients[0], EKeys::One);
			Test.TestTrue(TEXT("Cancel returns to the menu"), First->GetPage() == EPage::Home);
			Tap(*Clients[0], EKeys::M);
			Test.TestTrue(TEXT("Both menus closed"), First->GetPage() == EPage::Play && Other->GetPage() == EPage::Play);
			return false;
		}

	private:
		FAutomationTestBase& Test;
		double Deadline = FPlatformTime::Seconds() + 60;
		int32 Original = INDEX_NONE;
		int32 OtherOriginal = INDEX_NONE;
	};

	void StartSession(bool bNetwork)
	{
		FRequestPlaySessionParams Session;
		Session.bAllowOnlineSubsystem = false;
		auto* Settings = NewObject<ULevelEditorPlaySettings>();
		Session.EditorPlaySettings = Settings;
		Settings->SetPlayNetMode(bNetwork ? PIE_Client : PIE_Standalone);
		Settings->SetPlayNumberOfClients(bNetwork ? 2 : 1);
		Settings->SetRunUnderOneProcess(true);
		Settings->bLaunchSeparateServer = false;
		if (bNetwork) Settings->SetServerPort(28538);
		Settings->NewWindowWidth = bNetwork ? 800 : 1600;
		Settings->NewWindowHeight = bNetwork ? 450 : 900;
		GEditor->RequestPlaySession(Session);
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLoadoutTest, "CallOfProMod.UI.Loadouts",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FLoadoutTest::RunTest(const FString& Parameters)
{
	using namespace ProMod;
	const auto* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Start on the default map with PIE stopped"),
		!GEditor->PlayWorld && World && World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap())) return false;
	if (FParse::Param(FCommandLine::Get(), TEXT("LoadoutNetwork")))
	{
		LoadoutTests::StartSession(true);
		ADD_LATENT_AUTOMATION_COMMAND(LoadoutTests::FClients(*this));
		ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
		return true;
	}

	TestTrue(TEXT("Valid name"), FLoadouts::IsValidName(TEXT("LONG LANE_01-ABC")));
	for (const TCHAR* Name : { TEXT(""), TEXT(" "), TEXT("BAD\nNAME"), TEXT("A=B"), TEXT("12345678901234567") })
	{
		TestFalse(TEXT("Reject unsafe or oversized name"), FLoadouts::IsValidName(Name));
	}
	for (uint8 I = 0; I < FieldTuning::WeaponCount; ++I) TestTrue(TEXT("Valid standard weapon"), FLoadoutChoice{ I, 0 }.IsValid());
	TestFalse(TEXT("Unarmed is not a starting weapon"), FLoadoutChoice{ uint8(FieldTuning::Unarmed), 0 }.IsValid());
	using Layout = FLoadoutLayout;
	const FVector2D Assault = Layout::Row(true, 0).Min;
	const FVector2D Sidearm = Layout::Row(true, FClassMenu::Sidearm).Min;
	TestTrue(TEXT("Arrows beside a class weapon and the sidearm"),
		Layout::ArmsStep(0, Assault + FVector2D(Layout::ClassPreviousX, 40)) == -1 &&
		Layout::ArmsStep(0, Assault + FVector2D(Layout::ClassNextX, 40)) == 1 &&
		Layout::ArmsStep(FClassMenu::Sidearm, Sidearm + FVector2D(Layout::SidearmPreviousX, 24)) == -1 &&
		Layout::ArmsStep(FClassMenu::Sidearm, Sidearm + FVector2D(Layout::SidearmNextX, 24)) == 1);
	TestTrue(TEXT("The rest of a class row chooses the class"), !Layout::ArmsStep(0, Assault + FVector2D(120, 40)) &&
		!Layout::ArmsStep(0, Assault + FVector2D(360, 40)) && !Layout::ArmsStep(FClassMenu::Items, FVector2D(110, 580)));
	const auto Special = Layout::Row(true, FClassMenu::Special);
	TestTrue(TEXT("The flash and smoke row has no arrows"), !Layout::ArmsStep(FClassMenu::Special, Special.Min + FVector2D(Layout::SidearmPreviousX, 24)));
	TestTrue(TEXT("Digits follow the order of the classes"), FClassMenu::FromKey(EKeys::One) == 0 &&
		FClassMenu::FromKey(EKeys::Four) == 3 && FClassMenu::FromKey(EKeys::Five) == INDEX_NONE);
	TestTrue(TEXT("Only a standard match has the own loadout on five"), FClassMenu::FromKey(EKeys::Five, true) == FClassMenu::Own &&
		FClassMenu::FromKey(EKeys::Four, true) == 3);
	constexpr int32 Rows = FClassMenu::Own + 2;
	TestTrue(TEXT("The own loadout follows the classes"), FClassMenu::Neighbor(3, 1, Rows, true) == FClassMenu::Own &&
		FClassMenu::Neighbor(FClassMenu::Own, 1, Rows, true) == FClassMenu::Sidearm &&
		FClassMenu::Neighbor(FClassMenu::Sidearm, -1, Rows, true) == FClassMenu::Own && FClassMenu::Neighbor(0, -1, Rows, true) == Rows - 1);
	for (int32 I = 0; I < Rows; ++I)
	{
		for (int32 Other = 0; Other < I; ++Other)
		{
			TestFalse(TEXT("Rows of a standard match stay clear of each other"), Layout::Row(true, I, true).Intersect(Layout::Row(true, Other, true)));
		}
	}
	TestTrue(TEXT("The own loadout opens with its right arrow"),
		Layout::ArmsStep(FClassMenu::Own, Layout::Row(true, FClassMenu::Own, true).Min + FVector2D(Layout::ClassNextX, 34), true) == 1 &&
		!Layout::ArmsStep(FClassMenu::Own, Layout::Row(true, FClassMenu::Own, true).Min + FVector2D(Layout::ClassPreviousX, 34), true));
	for (int32 I = 0; I < FClassMenu::Items; ++I)
	{
		TestFalse(TEXT("Class rows stay clear of each other"), Layout::Row(true, I).Intersect(Layout::Row(true, I + 1)));
	}
	TestFalse(TEXT("Invalid class cannot index the roster"), FClassMenu::HasWeapon(-1) || FClassMenu::HasWeapon(4));
	TestFalse(TEXT("Unknown outfit"), FLoadoutChoice{ 1, 255 }.IsValid());

	FTeamMenu Teams;
	Teams.bPick = true;
	TestTrue(TEXT("Server values for each team row"), Teams.Request(Teams.Blue) == 1 && Teams.Request(Teams.Orange) == 2 && !Teams.Request(Teams.Automatic));
	TestTrue(TEXT("A new player may take any open team"), Teams.CanRequest(Teams.Blue) && Teams.CanRequest(Teams.Orange) && Teams.CanRequest(Teams.Automatic));
	Teams.Names[0].Init(TEXT("PLAYER"), PlayersPerTeam);
	TestTrue(TEXT("A full team leaves the other rows open"), !Teams.CanRequest(Teams.Blue) && Teams.CanRequest(Teams.Orange) && Teams.CanRequest(Teams.Automatic));
	Teams.bPick = false;
	Teams.Current = 2;
	TestFalse(TEXT("A seated player cannot rejoin or balance"), Teams.CanRequest(Teams.Orange) || Teams.CanRequest(Teams.Automatic) || Teams.CanRequest(Teams.Back));

	// An optional GUID joins two independent editor processes without accepting an arbitrary file path.
	FString Token;
	const bool bKeep = FParse::Value(FCommandLine::Get(), TEXT("LoadoutWrite="), Token);
	const bool bRead = !bKeep && FParse::Value(FCommandLine::Get(), TEXT("LoadoutRead="), Token);
	FGuid Id = FGuid::NewGuid();
	if ((bKeep || bRead) && !TestTrue(TEXT("Probe ID"), FGuid::ParseExact(Token, EGuidFormats::Digits, Id))) return false;
	const FString Ini = FConfigCacheIni::NormalizeConfigIniPath(FPaths::ConvertRelativePathToFull(
		FPaths::ProjectSavedDir() / (TEXT("LoadoutTest-") + Id.ToString(EGuidFormats::Digits) + TEXT(".ini"))));
	if (!TestEqual(TEXT("Isolated profile existence"), IFileManager::Get().FileExists(*Ini), bRead)) return false;
	FPlayerPreferences::SetTestProfile(Ini);
	if (bRead) GConfig->LoadFile(Ini);
	else
	{
		const FConfigFile Empty;
		GConfig->SetFile(Ini, &Empty);
		FPlayerPreferences Preferences;
		Preferences.Callsign = TEXT("SCOUT");
		Preferences.Desktop.Rebind(12, EKeys::T);
		Preferences.Desktop.Sensitivity = 147;
		Preferences.Primary = 1;
		Preferences.Volume = 71;
		Preferences.bProModHost = true;
		Preferences.HostTeams = 2;
		Preferences.HostBots = 3;
		Preferences.HostWeather = 2;
		Preferences.bKnifeHost = false;
		for (int32 I = 0; I < FCrosshair::Count; ++I) Preferences.Crosshair.Set(I, FCrosshair::Rows[I].Min);
		Preferences.Crosshair.Set(FCrosshair::Opacity, 999);
		Preferences.ServerAddress = TEXT("192.168.1.5:7777");
		Preferences.Save();
		const TCHAR* Section = TEXT("CallOfProMod.Loadouts");
		GConfig->SetString(Section, TEXT("Active"), TEXT("6"), Ini);
		GConfig->SetString(Section, TEXT("Weapon0"), TEXT("257"), Ini);
		GConfig->SetString(Section, TEXT("Outfit0"), TEXT("-1"), Ini);
		GConfig->SetString(Section, TEXT("Name0"), TEXT("BAD=NAME"), Ini);
		GConfig->SetString(Section, TEXT("Name1"), TEXT("OTHER"), Ini);
		GConfig->SetString(Section, TEXT("Class0"), TEXT("6"), Ini);
		GConfig->SetString(Section, TEXT("Class1"), TEXT("9"), Ini);
		GConfig->SetString(Section, TEXT("Sidearm"), TEXT("3"), Ini);
		Preferences.Load();
		const auto& Slots = Preferences.Loadouts;
		TestTrue(TEXT("Corrupt fields recover independently"), Slots.Active == 0 &&
			Slots.Current().Name == TEXT("VANGUARD") && Slots.Current().Choice.Weapon == 0 &&
			Slots.Current().Choice.Outfit == 0 && Slots.Presets[1].Name == TEXT("OTHER"));
		TestTrue(TEXT("A class keeps to its own weapons"), Slots.Arms.Weapons[0] == FieldWeapon::Falcon &&
			Slots.Arms.Weapons[1] == FieldWeapon::Swift && Slots.Arms.Sidearm == FieldWeapon::Harrier);
		FClassArms Arms;
		Arms.Weapons[0] = FieldWeapon::Kestrel;
		Arms.Sidearm = FieldWeapon::Wren;
		Preferences.Loadouts.Arms = Arms;
		Preferences.Loadouts.bSmoke = true;
		Preferences.Loadouts.Kit = 2;
		Preferences.SaveLoadouts();
		Preferences.Loadouts = {};
		Preferences.Load();
		TestTrue(TEXT("Class weapons and sidearm saved"), Preferences.Loadouts.Arms == Arms);
		TestTrue(TEXT("Smoke is remembered"), Preferences.Loadouts.bSmoke);
		TestEqual(TEXT("The class of a standard match is remembered"), Preferences.Loadouts.Kit, 2);
		Preferences.Loadouts = {};
		Preferences.SaveLoadouts();
		GConfig->Flush(true, Ini);
		GConfig->LoadFile(Ini);
	}
	FPlayerPreferences Restored;
	Restored.Load();
	TestTrue(TEXT("Profile, template preview, controls and settings preserved"), Restored.Callsign == TEXT("SCOUT") &&
		Restored.Primary == 1 && Restored.Desktop.Key(12) == EKeys::T && Restored.Volume == 71 &&
		Restored.Desktop.Sensitivity == 147 && Restored.bProModHost && Restored.HostTeams == 2 && !Restored.bKnifeHost &&
		Restored.HostBots == 3 && Restored.HostWeather == 2 && Restored.ServerAddress == TEXT("192.168.1.5:7777"));
	for (int32 I = 0; I < FCrosshair::Count; ++I)
	{
		TestEqual(FString(TEXT("Crosshair preserved: ")) + ANSI_TO_TCHAR(FCrosshair::Rows[I].Label), Restored.Crosshair.Values[I],
			I == FCrosshair::Opacity ? FCrosshair::Rows[I].Default : FCrosshair::Rows[I].Min);
	}
	LoadoutTests::StartSession(false);
	ADD_LATENT_AUTOMATION_COMMAND(LoadoutTests::FSession(*this, Ini, bKeep, bRead));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
