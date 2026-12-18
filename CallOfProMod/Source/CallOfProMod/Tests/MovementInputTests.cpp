#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "CallOfProModCharacter.h"
#include "Camera/PlayerCameraManager.h"
#include "Editor.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "Movement/ClassicMovementComponent.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"

namespace
{
	// Wait on the result of each key event instead of relying on the editor's frame rate.
	class FPlayMovementKeys : public IAutomationLatentCommand
	{
	public:
		explicit FPlayMovementKeys(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("PIE did not reach '%s'"), WaitingFor));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			auto* Pawn = PC ? Cast<ACallOfProModCharacter>(PC->GetPawn()) : nullptr;
			if (!Pawn || !PC->PlayerCameraManager || !Pawn->HasActorBegunPlay())
			{
				return false;
			}
			auto Key = [PC](const FKey& Button, bool bDown)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
			};
			const auto* Move = Pawn->GetClassicMovement();
			const float Roll = PC->PlayerCameraManager->GetCameraRotation().Roll;
			switch (Step)
			{
			case -1:
				if (!PC->GetHUD()) return false;
				Key(EKeys::Enter, true);
				Key(EKeys::Enter, false);
				WaitingFor = TEXT("practice with gameplay input restored");
				break;
			case 0:
				if (PC->IsMoveInputIgnored() || PC->IsLookInputIgnored()) return false;
				if (!Move->IsMovingOnGround() || World->GetTimeSeconds() < 0.25) return false;
				Key(EKeys::W, true);
				Key(EKeys::LeftShift, true);
				WaitingFor = TEXT("W + Shift sprint");
				break;
			case 1:
				if (!Move->IsSprinting() || Move->Velocity.Size2D() < 680) return false;
				PC->FlushPressedKeys();
				WaitingFor = TEXT("stop after input flush");
				break;
			case 2:
				if (Move->WantsSprint() || Move->Velocity.Size2D() > 1) return false;
				Key(EKeys::Q, true);
				WaitingFor = TEXT("left lean");
				break;
			case 3:
				if (Roll > -5) return false;
				Key(EKeys::E, true);
				WaitingFor = TEXT("both lean keys center view");
				break;
			case 4:
				if (Move->GetLeanDirection() != 0 || FMath::Abs(Roll) > 1) return false;
				Key(EKeys::Q, false);
				WaitingFor = TEXT("remaining key leans right");
				break;
			case 5:
				if (Roll < 5) return false;
				Key(EKeys::E, false);
				Key(EKeys::C, true);
				WaitingFor = TEXT("crouch");
				break;
			case 6:
				if (!Move->IsCrouching() || Move->IsProne()) return false;
				Key(EKeys::C, false);
				Key(EKeys::X, true);
				WaitingFor = TEXT("prone");
				break;
			case 7:
				if (!Move->IsProne()) return false;
				Key(EKeys::X, false);
				Key(EKeys::SpaceBar, true);
				WaitingFor = TEXT("Space to stand");
				break;
			case 8:
				if (Move->IsCrouching() || !Move->IsMovingOnGround()) return false;
				Key(EKeys::SpaceBar, false);
				ReleasedAt = World->GetTimeSeconds();
				WaitingFor = TEXT("fresh jump press");
				break;
			case 9:
				// Give Enhanced Input a full released interval between the two distinct taps.
				if (World->GetTimeSeconds() - ReleasedAt < 0.1 || PC->IsInputKeyDown(EKeys::SpaceBar)) return false;
				Key(EKeys::SpaceBar, true);
				WaitingFor = TEXT("jump");
				break;
			default:
				if (!Move->IsFalling() || Move->Velocity.Z <= 0) return false;
				Key(EKeys::SpaceBar, false);
				Test.AddInfo(TEXT("PIE sprint, flush, lean chords, crouch, prone, stand and jump passed"));
				return true;
			}
			++Step;
			Deadline = FPlatformTime::Seconds() + 5.0;
			return false;
		}

	private:
		FAutomationTestBase& Test;
		int32 Step = -1;
		double ReleasedAt = 0.0;
		const TCHAR* WaitingFor = TEXT("possessed grounded player");
		double Deadline = FPlatformTime::Seconds() + 30.0;
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FClassicMovementKeysTest, "CallOfProMod.Movement.DesktopKeys",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FClassicMovementKeysTest::RunTest(const FString& Parameters)
{
	const UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Open the default map and stop any active Play session first"),
		!GEditor->PlayWorld && World && World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap()))
	{
		return false;
	}

	FRequestPlaySessionParams Session;
	Session.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	Session.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
	Session.EditorPlaySettings->SetPlayNumberOfClients(1);
	Session.EditorPlaySettings->SetRunUnderOneProcess(true);
	Session.EditorPlaySettings->bLaunchSeparateServer = false;
	GEditor->RequestPlaySession(Session);
	ADD_LATENT_AUTOMATION_COMMAND(FPlayMovementKeys(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
