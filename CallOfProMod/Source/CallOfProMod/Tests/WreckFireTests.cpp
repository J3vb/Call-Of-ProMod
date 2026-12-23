#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Effects/WreckFire.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Materials/Material.h"
#include "PlayInEditorDataTypes.h"
#include "Scalability.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"

namespace WreckFireTests
{
	struct FView { FVector From; FRotator Rotation; float Fov; const TCHAR* Name; };
	const FView Views[] = {
		{{-1156, -911, 186}, {4.2, 41, 0}, 82.f, TEXT("Street")},
		{{-650, -850, 170}, {6, 62, 0}, 75.f, TEXT("Nose")},
		{{690, 620, 166}, {5, 206, 0}, 90.f, TEXT("Tail")},
		{{-700, -300, 170}, {24, 60, 0}, 70.f, TEXT("Smoke")}
	};

	class FSession final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("FireScreens"));
		const Scalability::FQualityLevels Quality = Scalability::GetQualityLevels();
		const double Deadline = FPlatformTime::Seconds() + (FParse::Param(FCommandLine::Get(), TEXT("FireScreens")) ? 300. : 120.);
		TWeakObjectPtr<AWreckFire> Fire;
		TWeakObjectPtr<ACameraActor> Camera;
		TArray<float> Glow;
		FPlayViewportCapture Shot;
		double Next = 0.;
		int32 Step = 0;
		int32 View = 0;
		int32 Picture = 0;
		int32 Level = 3;

		TArray<float> Shine() const
		{
			TArray<float> Result;
			for (const auto* Light : TInlineComponentArray<UPointLightComponent*>(Fire.Get())) Result.Add(Light->Intensity);
			return Result;
		}

		/** With and without the fire in turns. Reading the picture waits for the graphics card. */
		void Measure(UWorld& World)
		{
			FViewport* Viewport = World.GetGameViewport()->Viewport;
			TArray<double> Times[2];
			TArray<FColor> Pixels;
			for (int32 Round = 0; Round < 6; ++Round)
			{
				const int32 On = Round % 2;
				Fire->SetActorHiddenInGame(!On);
				World.SendAllEndOfFrameUpdates();
				for (int32 I = -5; I < 15; ++I)
				{
					const double Start = FPlatformTime::Seconds();
					Viewport->Draw(false);
					Viewport->ReadPixels(Pixels);
					if (I >= 0) Times[On].Add((FPlatformTime::Seconds() - Start) * 1000.);
				}
			}
			for (auto& List : Times) List.Sort();
			Test.AddInfo(FString::Printf(TEXT("%s, quality %d: %.2f ms per frame with the fire, %.2f ms without, at %d x %d"),
				Views[View].Name, Level, Times[1][Times[1].Num() / 2], Times[0][Times[0].Num() / 2],
				Viewport->GetSizeXY().X, Viewport->GetSizeXY().Y));
		}

		void SetQuality(int32 InLevel)
		{
			Level = InLevel;
			Scalability::FQualityLevels Levels;
			Levels.SetFromSingleQualityLevel(Level);
			Scalability::SetQualityLevels(Levels, true);
		}

		void Look()
		{
			Camera->SetActorLocationAndRotation(Views[View].From, Views[View].Rotation);
			Camera->GetCameraComponent()->SetFieldOfView(Views[View].Fov);
		}

	public:
		explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}
		virtual ~FSession() override
		{
			if (bScreens) Scalability::SetQualityLevels(Quality);
		}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Wreck fire timed out at step %d"), Step));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Pawn || !Pawn->HasActorBegunPlay() || World->GetTimeSeconds() < Next || Shot.IsPending()) return false;
			switch (Step)
			{
			case 0:
				// Leave the menu, which pauses the world.
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, IE_Pressed, 1.f));
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, IE_Released, 0.f));
				Next = World->GetTimeSeconds() + .5;
				break;
			case 1:
			{
				Fire = const_cast<AWreckFire*>(World->GetSubsystem<UWreckFireStarter>()->GetFire());
				if (!Test.TestTrue(TEXT("The wreck burns"), Fire.IsValid() && Fire->IsReady())) return true;
				TInlineComponentArray<UStaticMeshComponent*> Cubes(Fire.Get());
				Test.TestEqual(TEXT("All flames and columns"), Cubes.Num(), WreckFire::Flames().Num() + WreckFire::Columns().Num());
				for (const auto* Cube : Cubes)
				{
					Test.TestTrue(TEXT("Fire never stops a player or a bullet"), Cube->GetCollisionEnabled() == ECollisionEnabled::NoCollision);
					float Room = 0.f;
					const FString Paint = Cube->GetMaterial(0)->GetBaseMaterial()->GetName();
					Test.TestTrue(TEXT("The flames know what is behind them"), Paint != TEXT("M_WreckFlame") ||
						Cube->GetMaterial(0)->GetBaseMaterial()->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Room")), Room));
					Test.TestTrue(TEXT("The fire is at the wreck"), FVector::Dist2D(Cube->GetComponentLocation(), Fire->GetHeart()) < 900.);
				}
				int32 Coals = 0;
				for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
				{
					const auto* Part = It->GetStaticMeshComponent();
					if (!Part->GetStaticMesh() || Part->GetStaticMesh()->GetName() != TEXT("SM_Embers")) continue;
					++Coals;
					for (const TCHAR* Slot : { TEXT("coal"), TEXT("glow") })
					{
						const int32 Index = Part->GetMaterialIndex(Slot);
						Test.TestTrue(TEXT("The still flames are gone"), Index != INDEX_NONE && Part->GetMaterial(Index)->GetName() == TEXT("M_WreckCoal"));
					}
				}
				Test.TestTrue(TEXT("Coals in the map"), Coals > 0);
				Glow = Shine();
				Test.TestTrue(TEXT("The fire gives light"), Glow.Num() > 0);
				Next = World->GetTimeSeconds() + .4;
				break;
			}
			case 2:
				Test.TestTrue(TEXT("The light flickers"), Shine() != Glow);
				if (!bScreens || Test.HasAnyErrors()) return true;
				if (auto* HUD = PC->GetHUD()) HUD->bShowHUD = false;
				Pawn->SetActorHiddenInGame(true);
				Camera = World->SpawnActor<ACameraActor>();
				Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
				PC->SetViewTarget(Camera.Get());
				SetQuality(3);
				Look();
				Next = World->GetTimeSeconds() + 6.;
				break;
			case 3:
				// Three pictures of each view, a third of a second apart, to see the flames move.
				if (Picture < 3)
				{
					Shot.Request(FString::Printf(TEXT("WreckFire/%s_%d.png"), Views[View].Name, ++Picture));
					Next = World->GetTimeSeconds() + .33;
					return false;
				}
				Measure(*World);
				Picture = 0;
				if (++View < UE_ARRAY_COUNT(Views))
				{
					Look();
					Next = World->GetTimeSeconds() + 2.;
					return false;
				}
				View = 1;
				Look();
				SetQuality(1);
				Next = World->GetTimeSeconds() + 2.;
				break;
			case 4:
				// The same fire on Medium and Low, close by.
				if (Picture == 0)
				{
					Picture = 1;
					Shot.Request(FString::Printf(TEXT("WreckFire/Quality%d.png"), Level));
					return false;
				}
				Measure(*World);
				if (Level == 0) return true;
				Picture = 0;
				SetQuality(0);
				Next = World->GetTimeSeconds() + 2.;
				return false;
			default:
				return true;
			}
			++Step;
			return Test.HasAnyErrors();
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWreckFireTest, "CallOfProMod.Crash.Fire",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FWreckFireTest::RunTest(const FString& Parameters)
{
	using namespace WreckFire;
	for (const FFlame& Flame : Flames())
	{
		// The nose is a closed block for players up to 2.1 m, so the fire in it hides nobody.
		const bool bInNose = Flame.Foot.X > -6.2 && Flame.Foot.X < -1.8 && FMath::Abs(Flame.Foot.Y) < 1.1;
		const double Top = Flame.Foot.Z + Flame.Height;
		TestTrue(TEXT("A fire is low, above the heads or in the closed nose"), Top < 1.4 || Flame.Foot.Z > 2.2 || bInNose);
	}
	for (const FSmoke& Column : Columns())
	{
		TestTrue(TEXT("Smoke starts above the street"), Column.Foot.Z >= 3.);
		TestTrue(TEXT("Smoke is thin at the height of the upper floors"), Column.Foot.Z + Column.Roof >= 9.3);
	}
	float Low = 1.f, High = 0.f;
	for (int32 I = 0; I < 2000; ++I)
	{
		const float Now = Flicker(I * .025, 3.1f);
		Low = FMath::Min(Low, Now);
		High = FMath::Max(High, Now);
	}
	TestTrue(TEXT("The light flickers and never goes out"), Low >= .6f && High <= 1.f && High - Low > .1f);

	const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("FireScreens"));
	if (bScreens && !TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
	P.EditorPlaySettings->SetPlayNumberOfClients(1);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 1920;
	P.EditorPlaySettings->NewWindowHeight = 1080;
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(WreckFireTests::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
