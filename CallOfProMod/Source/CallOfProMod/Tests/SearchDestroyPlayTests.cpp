#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Editor.h"
#include "Components/BoxComponent.h"
#include "Objective/ObjectiveCase.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/PracticeEquipment.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "Input/DesktopControls.h"
#include "Misc/ConfigCacheIni.h"
#include "InputKeyEventArgs.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Match/Weather.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"
#include "UI/ProModHUD.h"

namespace SearchDestroyTests
{
using namespace ProMod;

void Key(APlayerController* PC, FKey Button, bool bDown)
{
	if (const auto* HUD = Cast<AProModHUD>(PC->GetHUD()); HUD && HUD->GetPage() == EFrontPage::Play)
	{
		Button = HUD->GetDesktopControls().KeyForAction(Button);
	}
	PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
}

void Tap(APlayerController* PC, FKey Button)
{
	Key(PC, Button, true);
	Key(PC, Button, false);
}

void Start(int32 Clients, const TCHAR* Options)
{
	FRequestPlaySessionParams P;
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(Clients == 1 ? PIE_Standalone : PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(Clients);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17952);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = Clients == 1 ? 1600 : 640;
	P.EditorPlaySettings->NewWindowHeight = Clients == 1 ? 900 : 360;
	if (Clients > 1) P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	P.AdditionalUrlOptions = Options;
	GEditor->RequestPlaySession(P);
}

class FDrill final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	bool bCrash;
	const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("SearchScreens"));
	FPlayViewportCapture Capture;
	TWeakObjectPtr<AActor> Obstruction;
	double Deadline = FPlatformTime::Seconds() + 150;
	double Next = 0;
	// The server ignores presses that follow each other too fast in world time, which stands still during a hitch.
	double WorldNext = 0;
	int32 Step = 0;

	void Shot(const TCHAR* Name)
	{
		if (bScreens) Capture.Request(FString(TEXT("SearchDestroy/")) + (bCrash ? TEXT("Crash") : TEXT("Training")) + Name + TEXT(".png"));
	}

public:
	FDrill(FAutomationTestBase& InTest, bool bInCrash) : Test(InTest), bCrash(bInCrash) {}

	virtual bool Update() override
	{
		const double Now = FPlatformTime::Seconds();
		if (Now > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Drill timed out at step %d, pending %s"), Step, *Capture.PendingPath()));
			return true;
		}
		if (Now < Next || Capture.IsPending()) return false;
		UWorld* World = nullptr;
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			if (Context.WorldType == EWorldType::PIE) World = Context.World();
		}
		auto* PC = World ? World->GetFirstPlayerController() : nullptr;
		auto* HUD = PC ? Cast<AProModHUD>(PC->GetHUD()) : nullptr;
		if (!HUD || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay()) return false;
		if (Step == 0)
		{
			Test.TestFalse(TEXT("Training has no case"), bool(TActorIterator<AObjectiveCase>(World)));
			Tap(PC, EKeys::Two);
			if (!Test.TestTrue(TEXT("Multiplayer menu"), HUD->GetPage() == EFrontPage::SearchDestroy)) return true;
			Test.TestFalse(TEXT("Normal profile by default"), HUD->IsProModHostSelected());
			for (int32 I = 0; I < FieldWeather::Times; ++I)
			{
				Test.TestEqual(TEXT("Day, sunrise and night"), HUD->GetHostWeather(), I);
				Tap(PC, EKeys::W);
			}
			Test.TestEqual(TEXT("The time of day wraps around"), HUD->GetHostWeather(), FieldWeather::Day);
			Key(PC, EKeys::LeftShift, true);
			Tap(PC, EKeys::W);
			Test.TestEqual(TEXT("Shift goes back through the times"), HUD->GetHostWeather(), FieldWeather::Times - 1);
			Key(PC, EKeys::LeftShift, false);
			Tap(PC, EKeys::W);
			Test.TestEqual(TEXT("Forward again without Shift"), HUD->GetHostWeather(), FieldWeather::Day);
			Key(PC, EKeys::Gamepad_LeftTrigger, true);
			Tap(PC, EKeys::Gamepad_RightShoulder);
			Test.TestEqual(TEXT("The left trigger goes back too"), HUD->GetHostWeather(), FieldWeather::Times - 1);
			Key(PC, EKeys::Gamepad_LeftTrigger, false);
			Tap(PC, EKeys::Gamepad_RightShoulder);
			Test.TestEqual(TEXT("Forward again on the controller"), HUD->GetHostWeather(), FieldWeather::Day);
			Tap(PC, EKeys::R);
			Tap(PC, EKeys::W);
			Tap(PC, EKeys::W);
			Test.TestEqual(TEXT("Rain at night"), HUD->GetHostWeather(), FieldWeather::NightRain);
			Tap(PC, EKeys::W);
			Test.TestEqual(TEXT("The rain stays when the time changes"), HUD->GetHostWeather(), FieldWeather::Rain);
			Tap(PC, EKeys::R);
			Test.TestEqual(TEXT("The rain stops"), HUD->GetHostWeather(), FieldWeather::Day);
			Tap(PC, EKeys::Right);
			Test.TestTrue(TEXT("Host can enable ProMod"), HUD->IsProModHostSelected());
			Tap(PC, EKeys::W);
			Test.TestEqual(TEXT("No weather to choose in ProMod"), HUD->GetHostWeather(), FieldWeather::Day);
			Test.TestTrue(TEXT("Knife round by default"), HUD->IsKnifeHostSelected());
			Tap(PC, EKeys::K);
			Test.TestFalse(TEXT("Host can skip the knife round"), HUD->IsKnifeHostSelected());
			Tap(PC, EKeys::K);
			Test.TestTrue(TEXT("Host can bring it back"), HUD->IsKnifeHostSelected());
			Tap(PC, EKeys::Left);
			Tap(PC, EKeys::K);
			Test.TestTrue(TEXT("No knife round to switch without ProMod"), HUD->IsKnifeHostSelected());
			Test.TestFalse(TEXT("Host can return to normal"), HUD->IsProModHostSelected());
			Test.TestEqual(TEXT("Marines and OpFor by default"), HUD->GetHostTeams(), 0);
			Tap(PC, EKeys::T);
			Test.TestEqual(TEXT("Host can choose other teams"), HUD->GetHostTeams(), FieldFaction::Next(0, 1));
			for (int32 I = 0; I < FieldFaction::PairingCount && HUD->GetHostTeams(); ++I) Tap(PC, EKeys::T);
			Test.TestEqual(TEXT("The teams wrap around"), HUD->GetHostTeams(), 0);
			Key(PC, EKeys::LeftShift, true);
			Tap(PC, EKeys::T);
			Test.TestEqual(TEXT("Shift goes back through the teams"), HUD->GetHostTeams(), FieldFaction::Next(0, -1));
			Key(PC, EKeys::LeftShift, false);
			Tap(PC, EKeys::T);
			Test.TestEqual(TEXT("And forward to where it was"), HUD->GetHostTeams(), 0);
			for (int32 I = 0; I < 4; ++I)
			{
				Test.TestEqual(TEXT("Bots off, easy, normal and hard"), HUD->GetHostBots(), I);
				Tap(PC, EKeys::B);
			}
			Test.TestEqual(TEXT("The bots wrap around"), HUD->GetHostBots(), 0);
			Key(PC, EKeys::LeftShift, true);
			Tap(PC, EKeys::B);
			Test.TestEqual(TEXT("Shift goes back through the bots"), HUD->GetHostBots(), 3);
			Key(PC, EKeys::LeftShift, false);
			Tap(PC, EKeys::B);
			Test.TestEqual(TEXT("Bots off again"), HUD->GetHostBots(), 0);
			for (int32 I = 0; I < (bCrash ? 5 : 4); ++I) Tap(PC, EKeys::Down);
			Shot(TEXT("Routes"));
			++Step;
			Next = Now + .35;
			return false;
		}
		if (Step == 1)
		{
			Tap(PC, EKeys::Enter);
			++Step;
			return false;
		}
		const auto* GS = World->GetGameState<ASearchDestroyGameState>();
		const auto* PS = PC->GetPlayerState<ASearchDestroyPlayerState>();
		if (!GS || !PS || !GS->Snapshot().Round) return false;
		const auto View = GS->Snapshot();
		const FVector Site = bCrash ? GS->SiteB : GS->SiteA;
		const FVector Offset = bCrash ? FVector(0, -135, 105) : FVector(-135, 0, 105);
		if (World->GetTimeSeconds() < WorldNext) return false;
		WorldNext = World->GetTimeSeconds() + .1;
		APawn* Pawn = PC->GetPawn();
		auto Move = [&](FVector Floor, FVector Delta)
		{
			const FRotator Rotation = (-Delta).Rotation();
			Test.TestTrue(TEXT("Reachable drill position"), Pawn->TeleportTo(Floor + Delta, FRotator(0, Rotation.Yaw, 0)));
			PC->SetControlRotation(Rotation);
		};
		Next = Now + .18;
		switch (Step++)
		{
		case 2:
			Test.TestTrue(TEXT("Solo URL selects the right level"), World->GetMapName().EndsWith(bCrash ? TEXT("Lvl_Crash") : TEXT("Lvl_FirstPerson")));
			Test.TestTrue(TEXT("Drill starts live with carrier"), GS->bPractice && PS->bCarrier && View.Phase == EMatchPhase::Live &&
				View.RemainingMs > 99000 && View.RemainingMs <= 105000 && HUD->GetPage() == EFrontPage::Play);
			Test.TestNull(TEXT("Local range is absent"), PC->FindComponentByClass<UPracticeEquipment>());
			Next = Now + (bScreens ? 2. : .2);
			break;
		case 3:
			Shot(TEXT("Start"));
			Key(PC, EKeys::F, true);
			Test.TestFalse(TEXT("Cannot plant from spawn"), PS->bHolding);
			Key(PC, EKeys::F, false);
			break;
		case 4:
			Tap(PC, EKeys::G);
			Test.TestTrue(TEXT("Drop to ground"), GS->bDropped && !PS->bCarrier);
			Test.TestTrue(TEXT("Drop stays at feet"), FVector::Dist2D(Pawn->GetActorLocation(), GS->CaseLocation) < 10.);
			if (FApp::CanEverRender())
			{
				Next = Now + .4;
				Shot(TEXT("Drop"));
			}
			break;
		case 5:
			if (FApp::CanEverRender())
			{
				TActorIterator<AObjectiveCase> Case(World);
				Test.TestTrue(TEXT("Visible drop"), Case && !Case->IsHidden());
			}
			Tap(PC, EKeys::F);
			Test.TestTrue(TEXT("Recover dropped case"), PS->bCarrier && !GS->bDropped);
			Move(Site, Offset);
			break;
		case 6:
			Key(PC, EKeys::F, true);
			Test.TestTrue(TEXT("Plant begins in range"), PS->bHolding);
			break;
		case 7:
			Key(PC, EKeys::F, false);
			Test.TestFalse(TEXT("Release cancels"), PS->bHolding);
			break;
		case 8:
			Key(PC, EKeys::F, true);
			Move(bCrash ? GS->SiteA : GS->SiteB, FVector(0,0,105));
			break;
		case 9:
			Test.TestFalse(TEXT("Leaving cancels"), PS->bHolding);
			Key(PC, EKeys::F, false);
			Move(Site, Offset);
			break;
		case 10:
		{
			Key(PC, EKeys::F, true);
			Test.TestTrue(TEXT("Plant restarts in range"), PS->bHolding);
			Obstruction = World->SpawnActor<AActor>();
			auto* Blocker = NewObject<UBoxComponent>(Obstruction.Get());
			Obstruction->SetRootComponent(Blocker);
			Blocker->SetBoxExtent(FVector(15, 15, 105));
			Blocker->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			Blocker->SetCollisionResponseToAllChannels(ECR_Ignore);
			Blocker->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
			Blocker->SetWorldLocation(Site + Offset * .5 + FVector(0,0,45));
			Blocker->RegisterComponent();
			break;
		}
		case 11:
			Test.TestFalse(TEXT("Cover cancels an active plant while still in range"), PS->bHolding);
			Key(PC, EKeys::F, false);
			Obstruction->Destroy();
			break;
		case 12:
			Key(PC, EKeys::F, true);
			break;
		case 13:
			if (PS->HoldProgress() < .32f) { --Step; return false; }
			Shot(TEXT("Plant"));
			break;
		case 14:
			if (View.Phase == EMatchPhase::Live) { --Step; return false; }
			Test.TestTrue(TEXT("Full plant starts 45 seconds then hands control to defense"),
				View.Phase == EMatchPhase::Planted && View.ActiveSite == (bCrash ? ESite::B : ESite::A) &&
				View.RemainingMs > 43000 && View.RemainingMs <= 45000 && !PS->bCarrier && !PS->IsBlue());
			Key(PC, EKeys::F, false);
			Key(PC, EKeys::Tab, true);
			Shot(TEXT("Board"));
			break;
		case 15:
			Key(PC, EKeys::Tab, false);
			Key(PC, EKeys::F, true);
			break;
		case 16:
			if (PS->HoldProgress() < .45f) { --Step; return false; }
			Shot(TEXT("Defuse"));
			break;
		case 17:
			if (View.Phase == EMatchPhase::Planted) { --Step; return false; }
			Key(PC, EKeys::F, false);
			Test.TestTrue(TEXT("Defuse awards one point"), View.Phase == EMatchPhase::RoundOver &&
				View.Result == ERoundResult::Defused && View.OrangeScore == 1);
			Next = Now + .3;
			break;
		case 18:
			Shot(TEXT("Result"));
			break;
		default:
			if (View.Round == 1) { --Step; return false; }
			Test.TestTrue(TEXT("Next round restores attack"), View.Round == 2 && View.OrangeScore == 1 && PS->bCarrier);
			return true;
		}
		return Test.HasAnyErrors();
	}
};

bool Ready(FAutomationTestBase& Test)
{
	const auto* World = GEditor->GetEditorWorldContext().World();
	return Test.TestTrue(TEXT("Start on Training outside PIE"), !GEditor->PlayWorld && World &&
		World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap());
}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyDrill, "CallOfProMod.SearchDestroy.Drill",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyDrill::RunTest(const FString& Parameters)
{
	const FString Ini = FConfigCacheIni::NormalizeConfigIniPath(
		FPaths::CreateTempFilename(*FPaths::ProjectSavedDir(), TEXT("LegacyControls-"), TEXT(".ini")));
	const FConfigFile Empty;
	GConfig->SetFile(Ini, &Empty);
	GConfig->SetString(TEXT("CallOfProMod.DesktopControls"), TEXT("Reload"), TEXT("F"), Ini);
	GConfig->SetString(TEXT("CallOfProMod.DesktopControls"), TEXT("Jump"), TEXT("G"), Ini);
	ProMod::FDesktopControls Legacy;
	Legacy.Load(Ini);
	TestTrue(TEXT("Preserve pre-objective bindings"), Legacy.KeyForAction(EKeys::R) == EKeys::F &&
		Legacy.KeyForAction(EKeys::SpaceBar) == EKeys::G && Legacy.KeyForAction(EKeys::F) != Legacy.KeyForAction(EKeys::G));
	GConfig->UnloadFile(Ini);
	IFileManager::Get().Delete(*Ini);
	if (!SearchDestroyTests::Ready(*this)) return false;
	if (FParse::Param(FCommandLine::Get(), TEXT("SearchScreens")) && !TestTrue(TEXT("Renderer required"), FApp::CanEverRender())) return false;
	SearchDestroyTests::Start(1, TEXT(""));
	ADD_LATENT_AUTOMATION_COMMAND(SearchDestroyTests::FDrill(*this, false));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyCrashDrill, "CallOfProMod.SearchDestroy.DrillCrash",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyCrashDrill::RunTest(const FString& Parameters)
{
	if (!SearchDestroyTests::Ready(*this)) return false;
	SearchDestroyTests::Start(1, TEXT(""));
	ADD_LATENT_AUTOMATION_COMMAND(SearchDestroyTests::FDrill(*this, true));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
#endif
