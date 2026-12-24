#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Editor.h"
#include "Engine/GameInstance.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "ImageUtils.h"
#include "Equipment/FieldArsenal.h"
#include "Equipment/PracticeEquipment.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "Misc/NetworkVersion.h"
#include "Online/NboSerializer.h"
#include "PlayInEditorDataTypes.h"
#include "Servers/ProModLanServers.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/DiagnosticsTests.h"
#include "UI/PracticeLevels.h"
#include "UI/ProModHUD.h"
#include "UI/SettingsLayout.h"
#include "UI/FieldRadar.h"
#include "UI/WeaponMarks.h"
#include "Tests/PlayViewportCapture.h"

// Exercise the real LAN reply parser without opening sockets in PIE.
struct FLanResponseFixture
{
	static void Send(UProModLanServers& Browser, uint32 Address)
	{
		FNboSerializeToBuffer Packet(64);
		Packet << FNetworkVersion::GetLocalNetworkVersion() << Address << 7777u << 2u;
		Browser.OnResponse(Packet, Packet.GetByteCount());
	}
};

namespace
{
	class FFrontEndSession : public IAutomationLatentCommand
	{
	public:
		explicit FFrontEndSession(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (Now > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Front end timed out at step %d, pending %s"), Step, *Shot.PendingPath()));
				return true;
			}
			if (Now < Next) return false;
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Pawn || !Pawn->HasActorBegunPlay() || !PC->IsLocalPlayerController()) return false;
			auto* HUD = Cast<AProModHUD>(PC->GetHUD());
			if (!Test.TestNotNull(TEXT("Startup game mode installed the front end"), HUD)) return true;
			if (Shot.IsPending()) return false;

			using EPage = ProMod::EFrontPage;
			auto Key = [PC](FKey Button, bool bDown)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
			};
			auto Check = [&](EPage Page, int32 Selection = INDEX_NONE)
			{
				const FString At = FString::Printf(TEXT("Step %d "), Step);
				Test.TestEqual(At + TEXT("page"), int32(HUD->GetPage()), int32(Page));
				if (Selection != INDEX_NONE) Test.TestEqual(At + TEXT("selection"), HUD->GetSelection(), Selection);
				const bool bMenu = Page != EPage::Play;
				Test.TestEqual(At + TEXT("move lock"), PC->IsMoveInputIgnored(), bMenu);
				Test.TestEqual(At + TEXT("look lock"), PC->IsLookInputIgnored(), bMenu);
				Test.TestEqual(At + TEXT("cursor"), PC->ShouldShowMouseCursor(), bMenu);
				if (bMenu)
				{
					Key(EKeys::Tab, true);
					Test.TestFalse(At + TEXT("Tab cannot show the board in a menu"), HUD->IsBoardVisible());
					Key(EKeys::Tab, false);
				}
			};
			auto Tap = [&](FKey Button)
			{
				if (Test.HasAnyErrors()) return;
				Key(Button, true);
				Key(Button, false);
			};
			auto CheckEquipment = [&](int32 Expected)
			{
				const auto* Equipment = PC->FindComponentByClass<UPracticeEquipment>();
				if (Test.TestNotNull(TEXT("Local practice equipment"), Equipment))
				{
					Test.TestEqual(TEXT("Equipped weapon"), int32(Equipment->GetEquippedIndex()), Expected);
				}
			};
			auto ChangeStartingWeapon = [&](int32 Slot)
			{
				Tap(EKeys::M);
				Check(EPage::Home, 0);
				Tap(EKeys::Five);
				Check(EPage::Loadout, Slot == 1 ? 0 : 1);
				Tap(Slot == 1 ? EKeys::Two : EKeys::One);
				Test.TestEqual(TEXT("Preset queued for next spawn"), int32(HUD->GetActiveLoadout().Weapon), Slot);
				Tap(EKeys::BackSpace);
				Check(EPage::Home, 4);
				Tap(EKeys::M);
				Check(EPage::Play);
			};

			// Real time also advances when a menu suspends world time.
			Next = Now + (bScreens ? 0.35 : 0.0);
			switch (Step++)
			{
			case 0:
				Check(EPage::Home, 0);
				CheckGameDiagnostics(Test, *PC, *HUD);
				Check(EPage::Home, 0);
				PC->SetControlRotation(FRotator(-7, 32, 0));
				Next = Now + (bScreens ? 2.5 : 0.25);
				break;
			case 1:
				Capture(TEXT("StartMenu.png"));
				break;
			case 2:
				Start = Pawn->GetActorLocation();
				Key(EKeys::Down, true);
				Next = Now + 0.25;
				break;
			case 3:
				Key(EKeys::Down, false);
				Check(EPage::Home, 1);
				Tap(EKeys::Down);
				Tap(EKeys::Down);
				Check(EPage::Home, 3);
				Test.TestTrue(TEXT("Arrow navigation leaves pawn still"), (Pawn->GetActorLocation() - Start).Size2D() < 1);
				Tap(EKeys::Enter);
				break;
			case 4:
				Check(EPage::Servers);
				Test.TestTrue(TEXT("Browsing leaves the session offline"), World->GetNetMode() == NM_Standalone);
				Capture(TEXT("Servers.png"));
				break;
			case 5:
			{
				auto* Browser = World->GetGameInstance()->GetSubsystem<UProModLanServers>();
				if (!Test.TestNotNull(TEXT("LAN browser service"), Browser)) return true;
				Tap(EKeys::Down);
				Tap(EKeys::Down);
				Tap(EKeys::Enter);
				Tap(EKeys::Zero);
				Tap(EKeys::Enter);
				Check(EPage::Servers, 2);
				Test.TestFalse(TEXT("Invalid address cannot start travel"), Browser->IsBusy());
				Tap(EKeys::Gamepad_FaceButton_Right);
				Check(EPage::Servers, 2);
				Tap(EKeys::Down);
				Check(EPage::Servers, 3);
				FLanResponseFixture::Send(*Browser, 0xCB007101); // documentation-only, outside the LAN
				FLanResponseFixture::Send(*Browser, 0xC0A80001);
				FLanResponseFixture::Send(*Browser, 0xC0A80001);
				Test.TestEqual(TEXT("One unique LAN entry"), Browser->NumServers(), 1);
				Test.TestEqual(TEXT("LAN endpoint and population"), Browser->ServerLabel(0),
					FString(TEXT("192.168.0.1:7777   /   2 players")));
				Tap(EKeys::Enter);
				Test.TestFalse(TEXT("New results never turn Back into Join"), Browser->IsBusy());
				Check(EPage::Home, 3);
				Tap(EKeys::Gamepad_DPad_Down);
				Check(EPage::Home, 4);
				Tap(EKeys::Gamepad_FaceButton_Bottom);
				break;
			}
			case 6:
				Check(EPage::Loadout, 0);
				Capture(TEXT("Loadout.png"));
				break;
			case 7:
				Tap(EKeys::Gamepad_FaceButton_Right);
				Check(EPage::Home, 4);
				Tap(EKeys::Down);
				Check(EPage::Home, 5);
				Tap(EKeys::Enter);
				Check(EPage::Profile, 0);
				Tap(EKeys::Enter);
				for (const FKey& Letter : { EKeys::R, EKeys::O, EKeys::O, EKeys::K }) Tap(Letter);
				Tap(EKeys::Enter);
				break;
			case 8:
				Check(EPage::Profile, 0);
				Test.TestEqual(TEXT("Saved profile callsign"), HUD->GetCallsign(), FString(TEXT("ROOK")));
				Capture(TEXT("Profile.png"));
				break;
			case 9:
				Tap(EKeys::Enter);
				Tap(EKeys::M);
				Tap(EKeys::RightMouseButton);
				Check(EPage::Profile, 0);
				Test.TestEqual(TEXT("Cancelled edit preserves callsign"), HUD->GetCallsign(), FString(TEXT("ROOK")));
				Tap(EKeys::BackSpace);
				Check(EPage::Home, 5);
				Tap(EKeys::Down);
				Check(EPage::Home, 6);
				Tap(EKeys::Enter);
				Check(EPage::Settings, 0);
				Test.TestEqual(TEXT("Default scale"), HUD->GetScaleIndex(), 0);
				Tap(EKeys::Enter);
				break;
			case 10:
				Test.TestEqual(TEXT("Larger interface"), HUD->GetScaleIndex(), 1);
				Capture(TEXT("Settings.png"));
				break;
			case 11:
				Tap(EKeys::F6);
				Test.TestFalse(TEXT("No support shortcut over settings"), HUD->GetSupportConsole().IsOpen());
				Tap(EKeys::Enter);
				Test.TestEqual(TEXT("Largest interface"), HUD->GetScaleIndex(), 2);
				Tap(EKeys::Enter);
				Test.TestEqual(TEXT("Scale wraps"), HUD->GetScaleIndex(), 0);
				Tap(EKeys::Two);
				Check(EPage::Crosshair, 0);
				Tap(EKeys::BackSpace);
				Check(EPage::Settings, 1);
				Tap(EKeys::Eight);
				Check(EPage::Settings, 1);
				Tap(EKeys::Four);
				break;
			case 12:
				Check(EPage::Controls);
				Tap(EKeys::Three);
				Check(EPage::Controls, 0);
				Capture(TEXT("Controls.png"));
				break;
			case 13:
				Tap(EKeys::BackSpace);
				Check(EPage::Settings, 3);
				Tap(EKeys::BackSpace);
				Check(EPage::Home, 6);
				Tap(EKeys::Down);
				Check(EPage::Home, 7);
				Tap(EKeys::Down);
				Check(EPage::Home, 8);
				Tap(EKeys::Enter);
				Check(EPage::Quit, 0);
				Tap(EKeys::BackSpace);
				Check(EPage::Home, 8);
				Tap(EKeys::Two);
				Check(EPage::SearchDestroy, 0);
				Capture(TEXT("Multiplayer.png"));
				break;
			case 14:
				if (!bDemosSeen)
				{
					bDemosSeen = true;
					Tap(EKeys::BackSpace);
					Check(EPage::Home, 1);
					Tap(EKeys::Eight);
					Check(EPage::Demos, 0);
					Capture(TEXT("Demos.png"));
					Step = 14;
					break;
				}
				Tap(EKeys::BackSpace);
				Check(EPage::Home, 7);
				Tap(EKeys::Nine);
				Check(EPage::Quit, 0);
				Tap(EKeys::One);
				Check(EPage::Home, 8);
				Tap(EKeys::Down);
				Check(EPage::Home, 0);
				Tap(EKeys::Enter);
				if (bScreens) Next = Now + 1.0;
				break;
			case 15:
			{
				Check(EPage::Play);
				Test.TestFalse(TEXT("Practice starts without the board"), HUD->IsBoardVisible());
				const auto* Player = PC->GetPlayerState<APlayerState>();
				if (Test.TestNotNull(TEXT("Practice player state"), Player))
				{
					Test.TestEqual(TEXT("Practice player name"), Player->GetPlayerName(), FString(TEXT("ROOK")));
				}
				CheckEquipment(0);
				Capture(TEXT("Kestrel.png"));
				break;
			}
			case 16:
				Tap(EKeys::Two);
				if (bScreens) Next = Now + .8; // The rifle needs a moment to come up.
				break;
			case 17:
				CheckEquipment(1);
				Capture(TEXT("Alder.png"));
				break;
			case 18:
				Tap(EKeys::Three);
				break;
			case 19:
			{
				const FKey Keys[] = { EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
				const TCHAR* Names[] = { TEXT("Harrier.png"), TEXT("Shrike.png"), TEXT("Osprey.png"), TEXT("AlderScope.png") };
				if (ArsenalStep == 0) CheckEquipment(FieldTuning::Unarmed);
				if (ArsenalStep < 8)
				{
					const int32 I = ArsenalStep / 2;
					if (ArsenalStep % 2 == 0)
					{
						Tap(Keys[I]);
						Next = Now + (bScreens ? .8 : .1);
					}
					else
					{
						CheckEquipment(2 + I);
						Capture(Names[I]);
					}
				}
				else if (ArsenalStep == 8)
				{
					Key(EKeys::RightMouseButton, true);
					Next = Now + .9;
				}
				else if (ArsenalStep == 9)
				{
					const auto* Gear = PC->FindComponentByClass<UPracticeEquipment>();
					Test.TestTrue(TEXT("Alder scope fully raised"), Gear && Gear->GetCombat().Aim >= .95f);
					Capture(TEXT("Scope.png"));
				}
				else
				{
					Key(EKeys::RightMouseButton, false);
					Tap(EKeys::Gamepad_DPad_Left);
					CheckEquipment(FieldArsenal::Next(FieldWeapon::AlderScoped, 1));
					Tap(EKeys::One);
					break;
				}
				++ArsenalStep;
				Step = 19;
				break;
			}
			case 20:
				CheckEquipment(0);
				Key(EKeys::Tab, true);
				break;
			case 21:
				Check(EPage::Play);
				Test.TestTrue(TEXT("Held practice board"), HUD->IsBoardVisible());
				Capture(TEXT("Practice.png"));
				break;
			case 22:
				Key(EKeys::Tab, false);
				break;
			case 23:
				Test.TestFalse(TEXT("Released practice board"), HUD->IsBoardVisible());
				Key(EKeys::Tab, true);
				PC->FlushPressedKeys();
				Test.TestFalse(TEXT("Focus loss clears a held board"), HUD->IsBoardVisible());
				Key(EKeys::Tab, false);
				Tap(EKeys::M);
				Check(EPage::Home, 0);
				Start = Pawn->GetActorLocation();
				Key(EKeys::Up, true);
				Key(EKeys::W, true);
				Next = Now + 0.25;
				break;
			case 24:
				Key(EKeys::Up, false);
				Key(EKeys::W, false);
				Test.TestTrue(TEXT("Reopened menu consumes movement"), (Pawn->GetActorLocation() - Start).Size2D() < 1);
				Tap(EKeys::M);
				Check(EPage::Play);
				ChangeStartingWeapon(1);
				break;
			case 25:
				CheckEquipment(0);
				Capture(TEXT("QueuedLoadout.png"));
				break;
			case 26:
				ChangeStartingWeapon(0);
				break;
			case 27:
				CheckEquipment(0);
				HUD->PresentMatch(ProMod::ExampleScoreboard(), 102);
				Key(EKeys::Tab, true);
				break;
			case 28:
				Test.TestTrue(TEXT("Held match board"), HUD->IsBoardVisible());
				Capture(TEXT("Match.png"));
				break;
			case 29:
				Key(EKeys::Tab, false);
				break;
			case 30:
				Check(EPage::Play);
				Test.TestFalse(TEXT("Released match board"), HUD->IsBoardVisible());
				Tap(EKeys::F6);
				Test.TestFalse(TEXT("Support never opens directly over gameplay"), HUD->GetSupportConsole().IsOpen());
				Tap(EKeys::M);
				Tap(EKeys::F6);
				Tap(EKeys::Up);
				Tap(EKeys::Enter);
				Test.TestTrue(TEXT("Support available from match menu"), HUD->GetSupportConsole().IsOpen());
				break;
			case 31:
				if (FParse::Param(FCommandLine::Get(), TEXT("SupportScreen"))) Shot.Request(TEXT("FrontEnd/Support.png"));
				break;
			default:
				Tap(EKeys::F6);
				Check(EPage::Home);
				Tap(EKeys::M);
				Check(EPage::Play);
				return true;
			}
			return Test.HasAnyErrors();
		}

	private:
		void Capture(const TCHAR* Filename)
		{
			if (bScreens) Shot.Request(FString(TEXT("FrontEnd")) / Filename);
		}

		FAutomationTestBase& Test;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("FrontEndScreens"));
		const double Deadline = FPlatformTime::Seconds() + 90;
		double Next = 0;
		int32 Step = 0;
		int32 ArsenalStep = 0;
		bool bDemosSeen = false;
		FVector Start = FVector::ZeroVector;
		FPlayViewportCapture Shot;
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFrontEndTest, "CallOfProMod.UI.FrontEnd",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFrontEndTest::RunTest(const FString& Parameters)
{
	for (const int32 Level : {0, 1, 2})
	{
		const auto* Radar = ProMod::RadarFor(Level);
		if (!TestNotNull(TEXT("Local level has a minimap"), Radar)) return false;
		const FString Path = FPaths::ProjectDir() / TEXT("Resources/FrontEnd") / Radar->File;
		TestTrue(TEXT("Radar plate is staged"), IFileManager::Get().FileSize(*Path) > 1024);
		const FVector Center(Radar->Center, 100);
		TestTrue(TEXT("Radar centre"), Radar->UV(Center).Equals(FVector2D(.5,.5)));
		for (double Yaw : {0., 90., -90., 180., -74.83})
		{
			const FVector2D Delta = Radar->UV(Center + FRotator(0,Yaw,0).Vector()*100) - Radar->UV(Center);
			TestTrue(TEXT("Camera points along projected movement"),
				(Delta * Radar->Span).GetSafeNormal().Equals(ProMod::FFieldRadar::Heading(Yaw), 1.e-5));
		}
	}
	using Grid = ProMod::FMenuLayout;
	TestTrue(TEXT("Number keys count from the first row"), Grid::Digit(EKeys::One) == 0 && Grid::Digit(EKeys::Nine) == 8 &&
		Grid::Digit(EKeys::Zero) == INDEX_NONE && Grid::Digit(EKeys::A) == INDEX_NONE);
	TestEqual(TEXT("Plain label"), Grid::Plain(TEXT("MELEE (PROMOD)")), FString(TEXT("Melee (ProMod)")));
	TestEqual(TEXT("Plain title"), Grid::Plain(TEXT("US RANGERS"), true), FString(TEXT("US Rangers")));
	const auto Apart = [this](const TCHAR* Menu, int32 Count, TFunctionRef<FBox2D(int32)> Row)
	{
		const FBox2D Screen(FVector2D::ZeroVector, FVector2D(1280, 720));
		for (int32 I = 0; I < Count; ++I)
		{
			TestTrue(FString(Menu) + TEXT(" rows fit the screen"), Screen.IsInside(Row(I)));
			for (int32 Other = I + 1; Other < Count; ++Other)
			{
				TestFalse(FString::Printf(TEXT("%s rows %d and %d stay apart"), Menu, I, Other), Row(I).Intersect(Row(Other)));
			}
		}
	};
	using EPage = ProMod::EFrontPage;
	using Options = ProMod::FSettingsLayout;
	const auto HomeRow = [](EPage Wanted, bool bSolo, bool bTitle)
	{
		for (int32 I = 0; I < ProMod::HomeCount(bSolo, bTitle); ++I) if (ProMod::HomeItem(I, bSolo, bTitle).Page == Wanted) return I;
		return int32(INDEX_NONE);
	};
	TestEqual(TEXT("The title menu has nothing to leave"), HomeRow(EPage::Leave, true, true), int32(INDEX_NONE));
	TestEqual(TEXT("Quit game is the last title row"), HomeRow(EPage::Quit, true, true), 8);
	TestEqual(TEXT("Quit to menu stands above Quit game solo"), HomeRow(EPage::Leave, true, false), 7);
	TestEqual(TEXT("Quit game is the last solo row"), HomeRow(EPage::Quit, true, false), 8);
	TestEqual(TEXT("Disconnect stands above Quit game online"), HomeRow(EPage::Leave, false, false), 5);
	TestEqual(TEXT("Quit game is the last online row"), HomeRow(EPage::Quit, false, false), 6);
	TestEqual(TEXT("Demos stand above Quit game on the title menu"), HomeRow(EPage::Demos, true, true), 7);
	TestEqual(TEXT("No demos while you play solo"), HomeRow(EPage::Demos, true, false), int32(INDEX_NONE));
	TestEqual(TEXT("No demos during a match"), HomeRow(EPage::Demos, false, false), int32(INDEX_NONE));
	TestTrue(TEXT("Every home row has a number key"), ProMod::HomeCount(true, true) <= 9 && ProMod::HomeCount(true, false) <= 9 &&
		ProMod::HomeCount(false, false) <= 9);
	Apart(TEXT("Settings"), 8, [](int32 I) { return Options::Row(EPage::Settings, I, 8); });
	Apart(TEXT("Crosshair"), ProMod::FCrosshair::Count + 2, [](int32 I) { return Options::Row(EPage::Crosshair, I, ProMod::FCrosshair::Count + 2); });
	Apart(TEXT("Controls"), ProMod::FDesktopControls::Count(), [](int32 I) { return Options::Row(EPage::Controls, I, ProMod::FDesktopControls::Count()); });
	Apart(TEXT("Graphics"), ProMod::FVideoOptions().Count() + 2, [](int32 I) { return Options::Row(EPage::Video, I, ProMod::FVideoOptions().Count() + 2); });
	Apart(TEXT("Graphics with DLSS"), ProMod::FVideoOptions::MaxRows + 2, [](int32 I) { return Options::Row(EPage::Video, I, ProMod::FVideoOptions::MaxRows + 2); });
	Apart(TEXT("Loadout"), ProMod::FLoadoutLayout::Count, [](int32 I) { return ProMod::FLoadoutLayout::Row(false, I); });
	Apart(TEXT("Team"), ProMod::FTeamMenu::Count, [](int32 I) { return ProMod::FTeamMenu::Row(I); });
	TestEqual(TEXT("Every weapon has a mark"), ProMod::WeaponMarkCount, int32(UE_ARRAY_COUNT(FieldTuning::Weapons)));
	for (int32 Weapon = 0; Weapon < ProMod::WeaponMarkCount; ++Weapon)
	{
		const FString Path = AProModHUD::WeaponArtFile(Weapon);
		TestTrue(*FString::Printf(TEXT("%s is staged"), *Path), IFileManager::Get().FileSize(*Path) > 1024);
	}
	const TPair<const TCHAR*, FIntPoint> Sheets[] = {
		{ TEXT("WeaponMarks.png"), FIntPoint(int32(2*ProMod::FWeaponSheet::MarkWidth), int32(2*ProMod::FWeaponSheet::MarkHeight)) },
		{ TEXT("WeaponSmall.png"), FIntPoint(int32(2*ProMod::FWeaponSheet::SmallWidth), int32(2*ProMod::FWeaponSheet::SmallHeight)) }
	};
	for (const auto& [File, Cell] : Sheets)
	{
		const auto* Sheet = FImageUtils::ImportFileAsTexture2D(FPaths::ProjectDir() / TEXT("Resources/FrontEnd") / File);
		TestTrue(File, Sheet && Sheet->GetSizeX() == Cell.X*ProMod::FWeaponSheet::Columns &&
			Sheet->GetSizeY() == Cell.Y*ProMod::FWeaponSheet::Rows);
	}
	// North is the top of the plate, which is +Y in Unreal. East is -X.
	for (const TPair<double, double>& Case : { TPair<double, double>(90., 0.), TPair<double, double>(180., 90.),
		TPair<double, double>(-90., 180.), TPair<double, double>(0., -90.) })
	{
		TestTrue(TEXT("Compass bearing"),
			FMath::IsNearlyZero(FRotator::NormalizeAxis(ProMod::FFieldRadar::Bearing(Case.Key) - Case.Value), 1.e-4));
	}
	TestTrue(TEXT("A shot dot holds, fades and disappears"), ProMod::ShotDotAlpha(0.) == 1.f &&
		ProMod::ShotDotAlpha(.5) == 1.f && FMath::IsNearlyEqual(ProMod::ShotDotAlpha(1.5), .5f) &&
		ProMod::ShotDotAlpha(2.5) == 0.f && ProMod::ShotDotAlpha(100.) == 0.f);
	const auto* Streets = ProMod::RadarFor(1);
	{
		const FVector Viewer(500, 300, 100);
		const ProMod::FRadarWindow Window(*Streets, Viewer, FVector2D(196, 176), 1.5);
		TestTrue(TEXT("The player stands in the middle"), Window.At(Viewer).Equals(FVector2D(147, 132), 1.e-6));
		TestTrue(TEXT("The window is full inside the map"), Window.Visible().GetSize().Equals(FVector2D(294, 264), 1.e-6));
		TestTrue(TEXT("A far site waits at the edge"), !Window.Contains(Window.At(FVector(-9000, 300, 0))) &&
			Window.Contains(Window.Clamp(Window.At(FVector(-9000, 300, 0)), 7.), 6.9));
		TestFalse(TEXT("Nothing is drawn far outside the map"),
			bool(ProMod::FRadarWindow(*Streets, FVector(90000, 0, 0), FVector2D(196, 176), 1.).Visible().bIsValid));
	}
	TestTrue(TEXT("Southwest start is left and below wreck"),
		Streets->UV({3980,-2240,105}).X < .2 && Streets->UV({3980,-2240,105}).Y > .7);
	TestTrue(TEXT("North site lies above street and altitude does not shift the marker"),
		Streets->UV({185,2500,8}).Y < .16 && Streets->UV({185,2500,8}) == Streets->UV({185,2500,350}));
	for (const TCHAR* Address : { TEXT("127.0.0.1"), TEXT("192.168.10.12:65535") })
	{
		TestTrue(Address, UProModLanServers::IsValidAddress(Address));
	}
	for (const TCHAR* Address : { TEXT("0.0.0.0"), TEXT("127.00.0.1"), TEXT("224.0.0.1"),
		TEXT("10.0.0.1:0"), TEXT("10.0.0.1:65536"), TEXT("10.0.0.1?listen"), TEXT("10.0.0.256") })
	{
		TestFalse(Address, UProModLanServers::IsValidAddress(Address));
	}
	TestTrue(TEXT("Profile accepts safe characters"), ProMod::FPlayerPreferences::IsCallsign(TEXT("ROOK_2-A")));
	TestFalse(TEXT("Reject empty callsign"), ProMod::FPlayerPreferences::IsCallsign(TEXT("")));
	TestFalse(TEXT("Reject long callsign"), ProMod::FPlayerPreferences::IsCallsign(TEXT("ABCDEFGHIJKLMNOPQ")));
	TestFalse(TEXT("Reject control characters"), ProMod::FPlayerPreferences::IsCallsign(TEXT("A\nB")));
	const UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Open the default map and stop any active Play session first"),
		!GEditor->PlayWorld && World && World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap()))
	{
		return false;
	}

	FRequestPlaySessionParams Session;
	Session.bAllowOnlineSubsystem = false;
	Session.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	Session.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
	Session.EditorPlaySettings->SetPlayNumberOfClients(1);
	Session.EditorPlaySettings->SetRunUnderOneProcess(true);
	Session.EditorPlaySettings->bLaunchSeparateServer = false;
	Session.EditorPlaySettings->NewWindowWidth = 1600;
	Session.EditorPlaySettings->NewWindowHeight = 900;
	GEditor->RequestPlaySession(Session);
	ADD_LATENT_AUTOMATION_COMMAND(FFrontEndSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
