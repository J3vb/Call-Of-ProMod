#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Editor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FileHelpers.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PawnMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UnrealClient.h"

namespace Crash
{
	constexpr const TCHAR* Map = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash");

	void CheckStreets(FAutomationTestBase& Test, UWorld* World)
	{
		int32 Starts = 0, Garage = 0, Apartments = 0;
		for (TActorIterator<APlayerStart> It(World); It; ++It)
		{
			++Starts;
			const FVector Pos = It->GetActorLocation();
			if (Pos.X > 4500 && Pos.Y < -1750 && It->GetActorForwardVector().X < -.9) ++Garage;
			if (Pos.X < -5100 && Pos.Y > 1200 && It->GetActorForwardVector().X > .9) ++Apartments;
			FCollisionQueryParams Params(NAME_None, false, *It);
			Params.AddIgnoredActor(World->GetFirstPlayerController()->GetPawn());
			Test.TestFalse(TEXT("Standing clearance"), World->OverlapBlockingTestByChannel(Pos,
				FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(36, 96), Params));
			FHitResult Hit;
			Test.TestTrue(TEXT("Spawn above the road"), World->LineTraceSingleByChannel(Hit, Pos,
				Pos - FVector(0, 0, 125), ECC_Pawn, Params) && FMath::Abs(Hit.ImpactPoint.Z) < 1);
		}
		Test.TestEqual(TEXT("Player starts"), Starts, 10);
		Test.TestEqual(TEXT("Southwest garage starts facing in"), Garage, 5);
		Test.TestEqual(TEXT("Northeast apartment starts facing in"), Apartments, 5);

		// UE's default ray query uses render triangles. Test the simple shapes the pawn uses.
		const FCollisionQueryParams Simple(NAME_None, false);
		FHitResult Hit;
		Test.TestTrue(TEXT("Cockpit blocks movement"), World->LineTraceSingleByChannel(Hit,
			FVector(250,-325,124), FVector(-360,-325,124), ECC_Pawn, Simple) &&
			FMath::Abs(Hit.ImpactPoint.X) < 130);
		Test.TestFalse(TEXT("Gap between the two halves"), World->SweepTestByChannel(
			FVector(267,-87,104), FVector(-267,87,104), FQuat::Identity, ECC_Pawn,
			FCollisionShape::MakeCapsule(36,96), Simple));
		Test.TestFalse(TEXT("Clear passage inside the hold"), World->SweepTestByChannel(
			FVector(62,190,122), FVector(228,702,122), FQuat::Identity, ECC_Pawn,
			FCollisionShape::MakeCapsule(36,96), Simple));
		Test.TestFalse(TEXT("Exterior stair landing opens into the upper room"), World->SweepTestByChannel(
			FVector(-356,2931,449), FVector(-116,2931,449), FQuat::Identity, ECC_Pawn,
			FCollisionShape::MakeCapsule(36,96), Simple));
		// UE mirrors Blender X. Verify that upper-floor plates and the cargo floor
		// still carry simple collision after FBX conversion.
		for (const FVector& Floor : { FVector(-1222,778,1034), FVector(144,443,20.2),
			FVector(-1702,1159,350) })
		{
			Test.TestTrue(TEXT("Walkable floor height"), World->LineTraceSingleByChannel(Hit,
				Floor + FVector(0,0,45), Floor - FVector(0,0,35), ECC_Pawn, Simple) &&
				FMath::Abs(Hit.ImpactPoint.Z - Floor.Z) < 1);
		}
	}

	// Trace against the active PIE physics scene. Screenshot capture is opt-in.
	class FPlayStreets final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		double Deadline = FPlatformTime::Seconds() + 180;
		double Next = 0;
		int32 Step = 0;
		double WalkDeadline = 0;
		FString Pending;
		FDateTime Previous;
		const bool bScreens = FParse::Param(FCommandLine::Get(),TEXT("CrashScreens"));

	public:
		explicit FPlayStreets(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (Now > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Crash PIE timeout, step %d"), Step));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			if (Now < Next || !PC || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay()) return false;
			auto& Files = IFileManager::Get();
			if (!Pending.IsEmpty() && (FScreenshotRequest::IsScreenshotRequested() ||
				Files.GetTimeStamp(*Pending) == Previous || Files.FileSize(*Pending) < 3000)) return false;
			Pending.Reset();
			auto Key = [PC](FKey Button, bool bDown)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
			};
			auto Capture = [&](const TCHAR* Name)
			{
				Pending = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Crash") / Name);
				Previous = Files.GetTimeStamp(*Pending);
				FScreenshotRequest::RequestScreenshot(Pending, false, false);
			};
			struct FView { FVector From; FRotator Rotation; float Fov; const TCHAR* Name; };
			const FView Views[] = {
				{{-1156,-911,186}, {4.2,41,0}, 82.f, TEXT("UE_01_Wreck.png")},
				{{1044,1889,213}, {3.1,260,0}, 79.f, TEXT("UE_02_Garden.png")},
				{{956,244,176}, {2,288,0}, 80.f, TEXT("UE_03_Pharmacy.png")},
				{{-6156,-1311,352}, {-6,26,0}, 73.f, TEXT("UE_04_Palms.png")},
				{{-4444,667,172}, {3,73,0}, 83.f, TEXT("UE_05_Archway.png")},
				{{-422,1000,213}, {1,61,0}, 79.f, TEXT("UE_06_Service.png")},
				{{3911,-2644,254}, {-1.7,134,0}, 81.f, TEXT("UE_07_Corner.png")},
				{{-711,156,517}, {-2,164,0}, 85.f, TEXT("UE_08_Cafe.png")},
				{{689,622,166}, {-1,206,0}, 90.f, TEXT("UE_09_Tail.png")},
				{{-2000,-5022,5100}, {-43,69,0}, 77.f, TEXT("UE_Aerial.png")}
			};
			Next = Now + .45;
			switch (Step++)
			{
			case 0:
				CheckStreets(Test,World);
				Key(EKeys::Enter,true);
				Key(EKeys::Enter,false);
				Next = Now + (bScreens ? 3. : .20);
				break;
			case 1:
				Test.TestFalse(TEXT("Play unlocks controls"), PC->IsMoveInputIgnored());
				if (!Test.TestTrue(TEXT("Clear approach to cafe stairwell"),
					PC->GetPawn()->TeleportTo(FVector(-1702, 405, 106), FRotator(0, 90, 0)))) return true;
				PC->SetControlRotation(FRotator(0, 90, 0));
				// Let the pawn reacquire its floor and input focus after teleportation.
				break;
			case 2:
				Test.AddInfo(FString::Printf(TEXT("Stair approach %s, paused=%d, input ignored=%d, grounded=%d"),
					*PC->GetPawn()->GetActorLocation().ToString(), World->IsPaused(), PC->IsMoveInputIgnored(),
					PC->GetPawn()->GetMovementComponent()->IsMovingOnGround()));
				Key(EKeys::W,true);
				WalkDeadline = Now + 10;
				break;
			case 3:
			{
				const FVector At = PC->GetPawn()->GetActorLocation();
				if (At.Y < 1080 && Now < WalkDeadline)
				{
					--Step;
					Next = Now;
					return false;
				}
				Key(EKeys::W,false);
				Test.AddInfo(FString::Printf(TEXT("Stair landing %s"), *At.ToString()));
				Test.TestTrue(TEXT("Walked up 18 steps to the upper landing"),
					At.Y >= 1080 && FMath::Abs(At.Z - 448) < 12);
				if (!bScreens) return true;
				PC->GetPawn()->GetMovementComponent()->StopMovementImmediately();
				if (!Test.TestTrue(TEXT("Plaza view clear"),
					PC->GetPawn()->TeleportTo(FVector(-1156,-911,105), FRotator(0,41,0)))) return true;
				PC->SetControlRotation(FRotator(4.2,41,0));
				Next = Now + 2.0;
				break;
			}
			case 4:
				Capture(TEXT("UE_Player.png"));
				break;
			default:
			{
				const int32 Index = (Step - 6) / 2;
				if (Index >= UE_ARRAY_COUNT(Views)) return true;
				const FView& View = Views[Index];
				if (Step % 2 == 1)
				{
					Capture(View.Name);
					break;
				}
				if (auto* HUD = PC->GetHUD()) HUD->bShowHUD = false;
				PC->GetPawn()->SetActorHiddenInGame(true);
				auto* Camera = World->SpawnActor<ACameraActor>(View.From, View.Rotation);
				if (!Test.TestNotNull(TEXT("Survey camera"), Camera)) return true;
				Camera->GetCameraComponent()->SetAspectRatio(16.f / 9.f);
				Camera->GetCameraComponent()->SetConstraintAspectRatio(true);
				Camera->GetCameraComponent()->SetFieldOfView(View.Fov);
				PC->SetViewTarget(Camera);
				Next = Now + 1.6;
			}
			}
			return false;
		}
	};

	class FRestoreStartup final : public IAutomationLatentCommand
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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLocalCrashTest, "CallOfProMod.Crash.Traversal",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FLocalCrashTest::RunTest(const FString& Parameters)
{
	TArray<UPackage*> Dirty;
	FEditorFileUtils::GetDirtyWorldPackages(Dirty);
	UWorld* World = GEditor->GetEditorWorldContext().World();
	const FString DefaultMap = UGameMapsSettings::GetGameDefaultMap();
	if (!TestTrue(TEXT("Save edits and open the default map or Crash first"), !GEditor->PlayWorld &&
		Dirty.IsEmpty() && World && (World->GetPackage()->GetName() == DefaultMap || World->GetPackage()->GetName() == Crash::Map))) return false;
	if (FParse::Param(FCommandLine::Get(),TEXT("CrashScreens")) &&
		!TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	const bool bLoad = World->GetPackage()->GetName() != Crash::Map;
	if (bLoad) World = UEditorLoadingAndSavingUtils::LoadMap(Crash::Map);
	if (!TestNotNull(TEXT("Crash loads"), World)) return false;
	{
		FRequestPlaySessionParams P;
		P.bAllowOnlineSubsystem = false;
		P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
		P.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
		P.EditorPlaySettings->SetPlayNumberOfClients(1);
		P.EditorPlaySettings->SetRunUnderOneProcess(true);
		P.EditorPlaySettings->bLaunchSeparateServer = false;
		P.EditorPlaySettings->NewWindowWidth = 1920;
		P.EditorPlaySettings->NewWindowHeight = 1080;
		GEditor->RequestPlaySession(P);
		ADD_LATENT_AUTOMATION_COMMAND(Crash::FPlayStreets(*this));
		ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	}
	if (bLoad)
	{
		ADD_LATENT_AUTOMATION_COMMAND(Crash::FRestoreStartup());
	}
	return !HasAnyErrors();
}
#endif
