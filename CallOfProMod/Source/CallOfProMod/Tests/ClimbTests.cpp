#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "CallOfProModCharacter.h"
#include "Editor.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Movement/ClassicMovementComponent.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"
#include "UnrealClient.h"

namespace CrashClimb
{
class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	int32 Step = 0;
	double Deadline = FPlatformTime::Seconds() + 150.;
	double Next = 0.;
	double HoldZ = 0.;
	bool bOtherSide = false;
	FString Pending;
	FDateTime Previous;

	void Capture(APlayerController* PC, const TCHAR* Name)
	{
		if (!FParse::Param(FCommandLine::Get(), TEXT("LadderScreens"))) return;
		auto* Game = PC->GetWorld()->GetGameViewport();
		if (!Test.TestTrue(TEXT("Climber viewport ready"), Game && Game->Viewport && FApp::CanEverRender())) return;
		Pending = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Crash") / Name);
		auto& Files = IFileManager::Get();
		Files.MakeDirectory(*FPaths::GetPath(Pending), true);
		Previous = Files.GetTimeStamp(*Pending);
		auto& Rendered = UGameViewportClient::OnViewportRendered();
		const FDelegateHandle Handle = Rendered.AddLambda([this, Game](FViewport* Viewport)
		{
			if (Viewport == Game->Viewport) FScreenshotRequest::RequestScreenshot(Pending, false, false);
		});
		Game->Viewport->Draw(false);
		Rendered.Remove(Handle);
	}

public:
	explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Ladder PIE timeout at step %d"), Step));
			return true;
		}
		if (!Pending.IsEmpty())
		{
			auto& Files = IFileManager::Get();
			if (FScreenshotRequest::IsScreenshotRequested() || Files.GetTimeStamp(*Pending) == Previous ||
				Files.FileSize(*Pending) < 3000) return false;
			Pending.Reset();
		}

		// Follow one remote player on the server, owning client and observing client.
		ACallOfProModCharacter* Climber[3] = {};
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
			for (TActorIterator<ACallOfProModCharacter> It(World); It; ++It)
			{
				const auto* PS = It->GetPlayerState<ASearchDestroyPlayerState>();
				if (PS && PS->Slot == 6)
					Climber[It->HasAuthority() ? 0 : It->IsLocallyControlled() ? 1 : 2] = *It;
			}
		}
		if (!Climber[0] || !Climber[1] || !Climber[2]) return false;
		auto* Server = Cast<APlayerController>(Climber[0]->GetController());
		auto* PC = Cast<APlayerController>(Climber[1]->GetController());
		if (!Server || !PC || PC->IsMoveInputIgnored()) return false;
		const double Now = Server->GetWorld()->GetTimeSeconds();
		if (Now < Next) return false;
		const auto Key = [&](FKey Button, bool bDown)
		{
			if (const auto* HUD = Cast<AProModHUD>(PC->GetHUD())) Button = HUD->GetDesktopControls().KeyForAction(Button);
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
		};
		const auto At = Climber[1]->GetActorLocation();
		const auto* Move = Climber[1]->GetClassicMovement();
		const FRotator Facing(21, -90, 0);
		const FRotator Oblique(0., bOtherSide ? -120. : -60., 0.);
		const FRotator FromPallets(10., -49.5, 0.);
		const FKey Strafe = bOtherSide ? EKeys::D : EKeys::A;
		switch (Step)
		{
		case 0:
		{
			// Only set up the approach. Every centimetre afterwards is normal movement.
			const FRotator Away(0, 90, 0);
			const FVector Street(-3220, -691, 102);
			if (!Test.TestTrue(TEXT("Street approach clear"), Climber[0]->TeleportTo(Street, Away))) return true;
			Server->SetControlRotation(Away);
			Server->ClientSetLocation(Climber[0]->GetActorLocation(), Away);
			Next = Now + .6;
			break;
		}
		case 1:
			if (!Move->IsMovingOnGround() || FMath::Abs(At.Y + 691.) > 10.) return false;
			Key(EKeys::S, true);
			Next = Now + .35;
			break;
		case 2:
			Key(EKeys::S, false);
			Test.TestTrue(TEXT("Backing into a ladder does not mount it"), Move->IsMovingOnGround() && At.Z < 105.);
			PC->SetControlRotation(Facing);
			Next = Now + .3;
			break;
		case 3:
			Key(EKeys::W, true);
			break;
		case 4:
			if (Move->MovementMode != MOVE_Custom || At.Z < 166.) return false;
			Key(EKeys::W, false);
			Next = Now + .35;
			break;
		case 5:
			HoldZ = At.Z;
			Capture(PC, TEXT("LadderFoot.png"));
			Next = Now + .3;
			break;
		case 6:
			for (const auto* Player : Climber)
			{
				Test.TestTrue(TEXT("Releasing forward holds a rung on all peers"),
					Player->GetClassicMovement()->IsClimbing() && HoldZ < 428. &&
					FMath::Abs(Player->GetActorLocation().Z - HoldZ) < 5.);
			}
			PC->SetControlRotation(FRotator(-7, -90, 0));
			Key(EKeys::W, true);
			break;
		case 7:
			if (!Move->IsMovingOnGround() || At.Z < 440.) return false;
			Key(EKeys::W, false);
			Next = Now + .55;
			break;
		case 8:
			for (const auto* Player : Climber)
			{
				const FVector Roof = Player->GetActorLocation();
				Test.TestTrue(TEXT("Terrace landing replicated"), Player->GetClassicMovement()->IsMovingOnGround()
					&& !Player->GetClassicMovement()->IsClimbing() && Roof.Y < -842. && FMath::Abs(Roof.Z - 448.) < 5.);
			}
			Capture(PC, TEXT("LadderRoof.png"));
			break;
		case 9:
			Key(EKeys::S, true);
			break;
		case 10:
			if (Move->MovementMode != MOVE_Custom || At.Z > 385.) return false;
			break;
		case 11:
			if (!Move->IsMovingOnGround() || At.Z > 105.) return false;
			Key(EKeys::S, false);
			Next = Now + .6;
			break;
		case 12:
			for (const auto* Player : Climber)
				Test.TestTrue(TEXT("Back on the street on all peers"),
					Player->GetClassicMovement()->IsMovingOnGround() &&
					FMath::Abs(Player->GetActorLocation().Z - 98.) < 5.);
			break;
		case 13:
		case 16:
			// Start at the foot again after moving sideways away from the rungs.
			if (!Test.TestTrue(TEXT("Oblique approach clear"),
				Climber[0]->TeleportTo(FVector(-3220, -691, 102), Oblique))) return true;
			Server->SetControlRotation(Oblique);
			Server->ClientSetLocation(Climber[0]->GetActorLocation(), Oblique);
			Next = Now + .55;
			break;
		case 14:
			Key(Strafe, true);
			Next = Now + .25;
			break;
		case 15:
			Key(Strafe, false);
			for (const auto* Player : Climber)
				Test.TestTrue(TEXT("Strafing at an angle cannot climb"),
					Player->GetClassicMovement()->IsMovingOnGround() && Player->GetActorLocation().Z < 105.);
			Next = Now + .4;
			break;
		case 17:
			Key(EKeys::W, true);
			break;
		case 18:
			if (Move->MovementMode != MOVE_Custom || At.Z < 171.) return false;
			Key(EKeys::W, false);
			Next = Now + .45;
			break;
		case 19:
			for (const auto* Player : Climber)
				Test.TestTrue(TEXT("Forward grips at an angle"),
					Player->GetClassicMovement()->MovementMode == MOVE_Custom && Player->GetActorLocation().Z > 160.);
			Key(Strafe, true);
			Next = Now + .25;
			break;
		case 20:
			Key(Strafe, false);
			Next = Now + .9;
			break;
		case 21:
			for (const auto* Player : Climber)
				Test.TestTrue(TEXT("Strafing releases the ladder at an angle"),
					Player->GetClassicMovement()->IsMovingOnGround() && Player->GetActorLocation().Z < 105.);
			if (bOtherSide) break;
			bOtherSide = true;
			Step = 12;
			break;
		case 22:
			// On the pallets beside the ladder, looking at its side.
			if (!Test.TestTrue(TEXT("Pallets clear"),
				Climber[0]->TeleportTo(FVector(-3330, -615, 230), FromPallets))) return true;
			Server->SetControlRotation(FromPallets);
			Server->ClientSetLocation(Climber[0]->GetActorLocation(), FromPallets);
			Next = Now + .6;
			break;
		case 23:
			if (!Test.TestTrue(TEXT("Stands on the pallets"), Move->IsMovingOnGround() && At.Z > 220.)) return true;
			PC->SetControlRotation(FromPallets);
			Key(EKeys::W, true);
			Key(EKeys::SpaceBar, true);
			break;
		case 24:
			if (!Test.TestFalse(TEXT("Falls past the ladder"), Move->IsMovingOnGround() && At.Z < 110.)) return true;
			if (!Move->IsClimbing()) return false;
			Key(EKeys::SpaceBar, false);
			Key(EKeys::W, false);
			Next = Now + .6;
			break;
		case 25:
			for (const auto* Player : Climber)
			{
				const FVector Grip = Player->GetActorLocation();
				Test.TestTrue(TEXT("A jump from the pallets grips the ladder on all peers"),
					Player->GetClassicMovement()->IsClimbing() && Grip.Z > 166. &&
					FMath::Abs(Grip.X + 3220.) < 5. && FMath::Abs(Grip.Y + 691.) < 5.);
			}
			Capture(PC, TEXT("LadderJump.png"));
			break;
		case 26:
			Key(EKeys::W, true);
			break;
		case 27:
			if (!Move->IsMovingOnGround() || At.Z < 440.) return false;
			Key(EKeys::W, false);
			Next = Now + .5;
			break;
		case 28:
			// Drop past the rungs with the back to them.
			if (!Test.TestTrue(TEXT("Drop clear"),
				Climber[0]->TeleportTo(FVector(-3220, -691, 330), FRotator(0, 90, 0)))) return true;
			Server->SetControlRotation(FRotator(0, 90, 0));
			Server->ClientSetLocation(Climber[0]->GetActorLocation(), FRotator(0, 90, 0));
			PC->SetControlRotation(FRotator(0, 90, 0));
			Next = Now + .15;
			break;
		case 29:
			if (!Test.TestTrue(TEXT("Still falling past the rungs"), Move->IsFalling())) return true;
			Key(EKeys::W, true);
			break;
		case 30:
			if (!Test.TestFalse(TEXT("No grip with the back to the ladder"), Move->IsClimbing())) return true;
			if (!Move->IsMovingOnGround() || At.Z > 110.) return false;
			Key(EKeys::W, false);
			break;
		default:
			return true;
		}
		Test.AddInfo(FString::Printf(TEXT("Ladder %d at %.2f s, client %s, server %s"),
			Step, Now, *At.ToString(), *Climber[0]->GetActorLocation().ToString()));
		++Step;
		Deadline = FPlatformTime::Seconds() + 35.;
		return Test.HasAnyErrors();
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCrashClimbTest, "CallOfProMod.Crash.Ladder",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FCrashClimbTest::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_ListenServer);
	P.EditorPlaySettings->SetPlayNumberOfClients(3);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17965);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = FApp::CanEverRender() ? 1280 : 640;
	P.EditorPlaySettings->NewWindowHeight = FApp::CanEverRender() ? 720 : 360;
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	P.AdditionalUrlOptions = TEXT("?Practice=1?ProModMode=SD?ProModRules=0");
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(CrashClimb::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
