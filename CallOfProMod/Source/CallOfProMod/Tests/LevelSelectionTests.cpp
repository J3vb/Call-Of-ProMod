#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Editor.h"
#include "Engine/World.h"
#include "Equipment/PracticeEquipment.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"
#include "UnrealClient.h"

namespace LevelSelectionTests
{
	class FSession final : public IAutomationLatentCommand
	{
	public:
		explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (Now > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Level selection timed out at step %d, expecting %s, pending %s"),
					Step, *Expected, *PendingShot));
				return true;
			}
			if (Now < Next) return false;
			auto& Files = IFileManager::Get();
			if (bCaptureNextFrame)
			{
				PreviousStamp = Files.GetTimeStamp(*PendingShot);
				FScreenshotRequest::RequestScreenshot(PendingShot, false, false);
				bCaptureNextFrame = false;
				return false;
			}
			if (!PendingShot.IsEmpty() && (FScreenshotRequest::IsScreenshotRequested() ||
				Files.GetTimeStamp(*PendingShot) == PreviousStamp || Files.FileSize(*PendingShot) < 3000)) return false;
			PendingShot.Reset();

			// Travel replaces all three objects. Read them from the live PIE context on each update.
			UWorld* World = nullptr;
			for (const auto& Context : GEditor->GetWorldContexts())
			{
				if (Context.WorldType == EWorldType::PIE) World = Context.World();
			}
			if (!World || !World->HasBegunPlay() || UGameplayStatics::GetCurrentLevelName(World, true) != Expected) return false;
			auto* PC = World->GetFirstPlayerController();
			if (!PC || !PC->IsLocalPlayerController() || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay()) return false;
			auto* HUD = Cast<AProModHUD>(PC->GetHUD());
			if (!Test.TestNotNull(TEXT("Local practice HUD"), HUD)) return true;

			using EPage = ProMod::EFrontPage;
			auto Tap = [&](FKey Key)
			{
				if (Test.HasAnyErrors()) return;
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
			};
			auto Check = [&](EPage Page, int32 Row = INDEX_NONE)
			{
				const FString At = FString::Printf(TEXT("%s step %d "), *Expected, Step);
				Test.TestEqual(At + TEXT("page"), int32(HUD->GetPage()), int32(Page));
				if (Row != INDEX_NONE) Test.TestEqual(At + TEXT("row"), HUD->GetSelection(), Row);
				const bool bMenu = Page != EPage::Play;
				Test.TestEqual(At + TEXT("movement lock"), PC->IsMoveInputIgnored(), bMenu);
				Test.TestEqual(At + TEXT("look lock"), PC->IsLookInputIgnored(), bMenu);
				Test.TestEqual(At + TEXT("cursor"), PC->ShouldShowMouseCursor(), bMenu);
			};
			auto OpenLevels = [&](int32 Current)
			{
				Check(EPage::Home, 0);
				Tap(EKeys::Three);
				Check(EPage::Levels, Current);
			};
			auto Arrived = [&]()
			{
				Test.AddInfo(FString::Printf(TEXT("Entered %s via the level menu"), *Expected));
				Check(EPage::Play);
				Test.TestTrue(TEXT("Remained offline"), World->GetNetMode() == NM_Standalone);
				const auto* Gear = PC->FindComponentByClass<UPracticeEquipment>();
				if (Test.TestNotNull(TEXT("Practice equipment after travel"), Gear))
				{
					Test.TestTrue(TEXT("Field range active after travel"), Gear->IsFieldRange());
					Test.TestEqual(TEXT("Starting weapon equipped"), Gear->GetEquippedIndex(), 0);
				}
				if (bScreens) Next = Now + 2.0;
			};

			switch (Step++)
			{
			case 0:
				Check(EPage::Home, 0);
				if (bScreens) Next = Now + 2.0;
				break;
			case 1:
				Capture(TEXT("Home.png"));
				break;
			case 2:
				OpenLevels(0);
				Tap(EKeys::Up);
				Check(EPage::Levels, 3);
				Tap(EKeys::Enter);
				Check(EPage::Home, 2);
				Tap(EKeys::Enter);
				Tap(EKeys::Down);
				Check(EPage::Levels, 1);
				Capture(TEXT("Crash.png"));
				break;
			case 3:
				Tap(EKeys::Enter);
				Expected = TEXT("Lvl_Crash");
				break;
			case 4:
				Arrived();
				break;
			case 5:
				Capture(TEXT("PlayCrash.png"));
				break;
			case 6:
				// Confirming the current map should resume without respawning.
				OriginalPawn = PC->GetPawn();
				Tap(EKeys::M);
				OpenLevels(1);
				Tap(EKeys::Enter);
				Check(EPage::Play);
				break;
			case 7:
				Test.TestTrue(TEXT("Same pawn after resume"), OriginalPawn.Get() == PC->GetPawn());
				Tap(EKeys::Gamepad_Special_Right);
				Check(EPage::Home, 0);
				Tap(EKeys::Gamepad_DPad_Down);
				Tap(EKeys::Gamepad_DPad_Down);
				Tap(EKeys::Gamepad_FaceButton_Bottom);
				Check(EPage::Levels, 1);
				Tap(EKeys::Gamepad_FaceButton_Right);
				Check(EPage::Home, 2);
				Tap(EKeys::Gamepad_FaceButton_Bottom);
				Tap(EKeys::Gamepad_DPad_Down);
				Check(EPage::Levels, 2);
				Capture(TEXT("Wawa.png"));
				break;
			case 8:
				Tap(EKeys::Gamepad_FaceButton_Bottom);
				Expected = TEXT("Lvl_Wawa");
				break;
			case 9:
				Arrived();
				break;
			case 10:
				Capture(TEXT("PlayWawa.png"));
				break;
			case 11:
				Tap(EKeys::M);
				OpenLevels(2);
				Tap(EKeys::Up);
				Tap(EKeys::Up);
				Check(EPage::Levels, 0);
				Capture(TEXT("FirstPerson.png"));
				break;
			case 12:
				Tap(EKeys::Enter);
				Expected = TEXT("Lvl_FirstPerson");
				break;
			case 13:
				Arrived();
				Tap(EKeys::M);
				Check(EPage::Home, 0);
				Capture(TEXT("SoloMenu.png"));
				break;
			case 14:
				Tap(EKeys::Eight);
				break;
			default:
				// The same map loads again, so wait for the title menu of the new world.
				if (!HUD->IsMainMenu()) return false;
				Check(EPage::Home, 0);
				return true;
			}
			return Test.HasAnyErrors();
		}

	private:
		void Capture(const TCHAR* Filename)
		{
			if (!bScreens || Test.HasAnyErrors()) return;
			PendingShot = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Levels") / Filename);
			IFileManager::Get().MakeDirectory(*FPaths::GetPath(PendingShot), true);
			// Give newly opened previews time to upload before requesting a frame.
			bCaptureNextFrame = true;
			Next = FPlatformTime::Seconds() + .35;
		}

		FAutomationTestBase& Test;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("LevelScreens"));
		const double Deadline = FPlatformTime::Seconds() + 120;
		double Next = 0;
		int32 Step = 0;
		FString Expected = TEXT("Lvl_FirstPerson");
		TWeakObjectPtr<APawn> OriginalPawn;
		bool bCaptureNextFrame = false;
		FString PendingShot;
		FDateTime PreviousStamp;
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLevelSelectionTest, "CallOfProMod.UI.LevelSelection",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FLevelSelectionTest::RunTest(const FString& Parameters)
{
	const UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Open the default map and stop any active Play session first"),
		!GEditor->PlayWorld && World && World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap())) return false;
	if (FParse::Param(FCommandLine::Get(), TEXT("LevelScreens")) &&
		!TestTrue(TEXT("Screenshots require a renderer"), FApp::CanEverRender())) return false;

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
	ADD_LATENT_AUTOMATION_COMMAND(LevelSelectionTests::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
