#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FileHelpers.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UnrealClient.h"

namespace Wawa
{
	constexpr const TCHAR* Map = TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa");

	void CheckCourt(FAutomationTestBase& Test, UWorld* World)
	{
		int32 Starts = 0;
		for (TActorIterator<APlayerStart> It(World); It; ++It)
		{
			++Starts;
			const FVector Pos = It->GetActorLocation();
			FCollisionQueryParams Params(NAME_None, false, *It);
			Params.AddIgnoredActor(World->GetFirstPlayerController()->GetPawn());
			Test.TestFalse(TEXT("Standing clearance"), World->OverlapBlockingTestByChannel(Pos,
				FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(36, 96), Params));
			FHitResult Hit;
			Test.TestTrue(TEXT("Spawn above the court"), World->LineTraceSingleByChannel(Hit, Pos,
				Pos - FVector(0, 0, 125), ECC_Pawn, Params) && FMath::Abs(Hit.ImpactPoint.Z) < 1);
		}
		Test.TestEqual(TEXT("Player starts"), Starts, 4);

		// UE's default ray query uses render triangles. Test the simple shapes the pawn uses.
		const FCollisionQueryParams Simple(NAME_None, false);
		int32 Cover = 0;
		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			const auto* Mesh = It->GetStaticMeshComponent();
			const FVector Center = It->GetActorLocation();
			if (!It->ActorHasTag(TEXT("WawaCover"))) continue;
			++Cover;
			FHitResult Hit;
			const bool bHit = World->LineTraceSingleByChannel(Hit, Center + FVector(0, 0, 360),
				Center + FVector(0, 0, 30), ECC_Pawn, Simple);
			Test.TestTrue(FString::Printf(TEXT("%s trace hit %s at %.1f, expected %.1f"), *It->GetActorLabel(),
				*GetNameSafe(Hit.GetActor()), Hit.ImpactPoint.Z, Mesh->Bounds.GetBox().Max.Z), bHit && Hit.GetActor() == *It &&
				FMath::Abs(Hit.ImpactPoint.Z - Mesh->Bounds.GetBox().Max.Z) < 6);
		}
		Test.TestEqual(TEXT("Solid obstacles"), Cover, 13);
		for (const FVector& Edge : { FVector(1225,0,0), FVector(-1225,0,0), FVector(0,1345,0), FVector(0,-1345,0) })
		{
			const FVector Eye(0, 0, 155);
			FHitResult Hit;
			Test.TestTrue(TEXT("Perimeter blocks movement"), World->LineTraceSingleByChannel(Hit,
				Eye + Edge * .96, Eye + Edge * 1.05, ECC_Pawn, Simple));
		}
	}

	// Trace against the active PIE physics scene. Screenshot capture is opt-in.
	class FPlayCourt final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		double Deadline = FPlatformTime::Seconds() + 180;
		double Next = 0;
		int32 Step = 0;
		FVector Start = FVector::ZeroVector;
		FString Pending;
		FDateTime Previous;
		const bool bScreens = FParse::Param(FCommandLine::Get(),TEXT("WawaScreens"));

	public:
		explicit FPlayCourt(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (Now > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Wawa PIE timeout, step %d"), Step));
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
				Pending = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Wawa") / Name);
				Previous = Files.GetTimeStamp(*Pending);
				FScreenshotRequest::RequestScreenshot(Pending, false, false);
			};
			struct FView { FVector From; FRotator Rotation; float Fov; const TCHAR* Name; };
			const FView Views[] = {
				{{964,1309,381}, {-4.59,228.9,0}, 86.8f, TEXT("UE_01_South.png")},
				{{1004,-1029,818}, {-26.98,136.06,0}, 86.8f, TEXT("UE_02_East.png")},
				{{-1161,-1221,379}, {-4.64,42.6,0}, 90.f, TEXT("UE_03_West.png")},
				{{-94,103,3100}, {-90,90,0}, 80.5f, TEXT("UE_04_Plan.png")}
			};
			Next = Now + .45;
			switch (Step++)
			{
			case 0:
				CheckCourt(Test,World);
				Key(EKeys::Enter,true);
				Key(EKeys::Enter,false);
				Next = Now + (bScreens ? 3. : .20);
				break;
			case 1:
				Start = PC->GetPawn()->GetActorLocation();
				Test.TestFalse(TEXT("Play unlocks controls"), PC->IsMoveInputIgnored());
				Key(EKeys::W,true);
				Next = Now + .38;
				break;
			case 2:
			{
				Key(EKeys::W,false);
				const double Travel = (PC->GetPawn()->GetActorLocation() - Start).Size2D();
				Test.AddInfo(FString::Printf(TEXT("Walked %.1f cm from %s"), Travel, *Start.ToString()));
				Test.TestTrue(TEXT("Forward movement"), Travel > 50);
				Test.TestTrue(TEXT("Still standing in the yard"), FMath::Abs(PC->GetPawn()->GetActorLocation().Z - 95) < 15);
				if (!bScreens) return true;
				break;
			}
			case 3:
				Capture(TEXT("UE_Player.png"));
				break;
			default:
			{
				const int32 Index = (Step - 5) / 2;
				if (Index >= UE_ARRAY_COUNT(Views)) return true;
				const FView& View = Views[Index];
				if (Step % 2 == 0)
				{
					Capture(View.Name);
					break;
				}
				if (auto* HUD = PC->GetHUD()) HUD->bShowHUD = false;
				PC->GetPawn()->SetActorHiddenInGame(true);
				auto* Camera = World->SpawnActor<ACameraActor>(View.From, View.Rotation);
				if (!Test.TestNotNull(TEXT("Survey camera"), Camera)) return true;
				Camera->GetCameraComponent()->SetAspectRatio(1.6f);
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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWawaCourtTest, "CallOfProMod.Wawa.Court",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FWawaCourtTest::RunTest(const FString& Parameters)
{
	TArray<UPackage*> Dirty;
	FEditorFileUtils::GetDirtyWorldPackages(Dirty);
	UWorld* World = GEditor->GetEditorWorldContext().World();
	const FString DefaultMap = UGameMapsSettings::GetGameDefaultMap();
	if (!TestTrue(TEXT("Save edits and open the default map or Wawa first"), !GEditor->PlayWorld &&
		Dirty.IsEmpty() && World && (World->GetPackage()->GetName() == DefaultMap || World->GetPackage()->GetName() == Wawa::Map))) return false;
	const bool bLoad = World->GetPackage()->GetName() != Wawa::Map;
	if (bLoad) World = UEditorLoadingAndSavingUtils::LoadMap(Wawa::Map);
	if (!TestNotNull(TEXT("Wawa loads"), World)) return false;
	if (FParse::Param(FCommandLine::Get(),TEXT("WawaScreens")) &&
		!TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	{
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
		ADD_LATENT_AUTOMATION_COMMAND(Wawa::FPlayCourt(*this));
		ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	}
	if (bLoad)
	{
		ADD_LATENT_AUTOMATION_COMMAND(Wawa::FRestoreStartup());
	}
	return !HasAnyErrors();
}
#endif
