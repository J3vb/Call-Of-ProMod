#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Editor.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldGrenade.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"

#if DO_ENABLE_NET_TEST

namespace SearchDestroyNetcode
{
using namespace ProMod;

class FDelayed final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	const double Deadline = FPlatformTime::Seconds() + 120.;
	int32 Step = 0;
	double Next = 0.;
	FVector Held = FVector::ZeroVector;
	FRotator Aim = FRotator::ZeroRotator;

public:
	explicit FDelayed(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Netcode timeout at step %d"), Step));
			return true;
		}
		UWorld* Server = nullptr;
		TArray<APlayerController*, TInlineAllocator<2>> Clients;
		APlayerController* Runner = nullptr;
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			auto* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
			if (World->GetNetMode() == NM_DedicatedServer) Server = World;
			if (World->GetNetMode() != NM_Client || !World->GetGameState<ASearchDestroyGameState>()) continue;
			auto* PC = World->GetFirstPlayerController();
			auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PS->bPickTeam) PS->RequestTeam(0);
			if (!PS || !PS->Slot) continue;
			Clients.Add(PC);
			if (PS->Slot == 1) Runner = PC;
		}
		if (!Server || !Runner || Clients.Num() != 2 || Server->GetTimeSeconds() < Next) return false;
		const auto* ServerState = Server->GetGameState<ASearchDestroyGameState>();
		const auto* ClientState = Runner->GetWorld()->GetGameState<ASearchDestroyGameState>();
		APawn* Remote = nullptr;
		for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
		{
			const auto* PS = It->Get() ? It->Get()->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PS->Slot == 1) Remote = It->Get()->GetPawn();
		}
		if (!ServerState || (Step > 1 && (!Remote || !Runner->GetPawn()))) return false;
		const auto Press = [](APlayerController* PC, FKey Button, bool bDown)
		{
			if (const auto* HUD = Cast<AProModHUD>(PC->GetHUD())) Button = HUD->GetDesktopControls().KeyForAction(Button);
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
		};
		const double Now = Server->GetTimeSeconds();
		switch (Step)
		{
		case 0:
		{
			for (auto* PC : Clients)
			{
				const auto* HUD = Cast<AProModHUD>(PC->GetHUD());
				if (!HUD || HUD->GetPage() != EFrontPage::Classes ||
					!PC->GetPlayerState<ASearchDestroyPlayerState>()->CanSelectClass(0)) return false;
			}
			FPacketSimulationSettings Settings;
			Settings.PktLag = 80;
			Server->GetNetDriver()->SetPacketSimulationSettings(Settings);
			for (auto* PC : Clients)
			{
				PC->GetWorld()->GetNetDriver()->SetPacketSimulationSettings(Settings);
				PC->GetPlayerState<ASearchDestroyPlayerState>()->RequestClass(0);
			}
			break;
		}
		case 1:
			for (auto* PC : Clients)
			{
				if (!PC->GetPlayerState<ASearchDestroyPlayerState>()->bReadyForSpawn ||
					CastChecked<AProModHUD>(PC->GetHUD())->GetPage() != EFrontPage::Play) return false;
			}
			for (auto* PC : Clients)
			{
				Press(PC, EKeys::F, true);
				Press(PC, EKeys::F, false);
			}
			break;
		case 2:
			if (!ClientState->IsFrozen()) return false;
			Press(Runner, EKeys::W, true);
			Next = Now + 1.;
			break;
		case 3:
			Held = Remote->GetActorLocation();
			Test.TestTrue(TEXT("Both sides still wait"), ServerState->IsFrozen() && ClientState->IsFrozen());
			break;
		case 4:
			if (ClientState->IsFrozen()) return false;
			Test.TestFalse(TEXT("The server went live first"), ServerState->IsFrozen());
			// Without the fix the server already walked for the time that the news was on its way.
			Test.TestTrue(FString::Printf(TEXT("The server waits for the first real step, moved %.1f cm"),
				FVector::Dist2D(Remote->GetActorLocation(), Held)), FVector::Dist2D(Remote->GetActorLocation(), Held) < 2.);
			Next = Now + .8;
			break;
		case 5:
			Test.TestTrue(TEXT("The held key walks once the round is live"),
				FVector::Dist2D(Runner->GetPawn()->GetActorLocation(), Held) > 50. &&
				FVector::Dist2D(Remote->GetActorLocation(), Held) > 50.);
			Press(Runner, EKeys::W, false);
			Next = Now + .8;
			break;
		case 6:
			Test.TestTrue(TEXT("Both sides stop at the same place"),
				Runner->GetPawn()->GetActorLocation().Equals(Remote->GetActorLocation(), 3.));
			// Turn and throw in one frame. No move with the new view has left yet.
			Aim = FRotator(20., FRotator::NormalizeAxis(Runner->GetControlRotation().Yaw + 70.), 0.);
			Runner->SetControlRotation(Aim);
			Press(Runner, EKeys::Four, true);
			Press(Runner, EKeys::Four, false);
			break;
		default:
			for (TActorIterator<AFieldGrenade> It(Server); It; ++It)
			{
				const double Off = FMath::Abs(FRotator::NormalizeAxis(It->GetActorRotation().Yaw - Aim.Yaw));
				Test.TestTrue(FString::Printf(TEXT("The throw follows the turn, %.1f degrees off"), Off), Off < 1.);
				return true;
			}
			return false;
		}
		++Step;
		return Test.HasAnyErrors();
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyNetcode, "CallOfProMod.SearchDestroy.Netcode",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyNetcode::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(2);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17964);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 640;
	P.EditorPlaySettings->NewWindowHeight = 360;
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	P.AdditionalUrlOptions = TEXT("?ProModMode=SD?ProModRules=1?MaxPlayers=2");
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(SearchDestroyNetcode::FDelayed(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
#endif
