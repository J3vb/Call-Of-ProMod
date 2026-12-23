#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Editor.h"
#include "Effects/MapMood.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FileHelpers.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "PlayInEditorDataTypes.h"
#include "Scalability.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"

namespace CrashMood
{
	constexpr const TCHAR* Map = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash");

	struct FView { FVector From; FRotator Rotation; float Fov; const TCHAR* Name; bool bWindow = false; };
	// Standing eye height, except the wreck and the palms, which match the survey pictures of the map.
	const FView Views[] = {
		{{-1156,-911,186}, {4.2,41,0}, 82.f, TEXT("Wreck")},
		{{1044,1889,213}, {3.1,260,0}, 79.f, TEXT("Garden")},
		{{-6156,-1311,352}, {-6,26,0}, 73.f, TEXT("Palms")},
		{{3911,-2644,254}, {-1.7,134,0}, 81.f, TEXT("Corner")},
		{{-422,1000,213}, {1,61,0}, 79.f, TEXT("Service")},
		{{-120,2800,164}, {0,-40,0}, 90.f, TEXT("SiteA")}
	};

	// The room at bomb site A, twice from within and once from the garden through its window.
	const FView RoomViews[] = {
		{{-120,2800,164}, {0,-40,0}, 90.f, TEXT("SiteA")},
		{{427,2915,164}, {-4,-90,0}, 90.f, TEXT("SiteAEntry")},
		{{-650,2319,164}, {-2,0,0}, 50.f, TEXT("SiteAWindow"), true}
	};
	// Candelas of the lamps in that room.
	const float RoomLights[] = { 0.f, 1.5f, 3.f };

	/** A soldier in the plain pose of his mesh. Only the pictures use him. */
	AActor* AddSoldier(UWorld* World)
	{
		auto* Actor = World->SpawnActor<AActor>();
		USkeletalMeshComponent* Leader = nullptr;
		for (const TCHAR* Module : { TEXT("Body"), TEXT("Arms"), TEXT("Vest"), TEXT("Gear"), TEXT("Helmet") })
		{
			const FString Name = FString::Printf(TEXT("SKM_FieldHeritage_%s"), Module);
			auto* Mesh = LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/ProMod/Characters/Field/%s.%s"), *Name, *Name));
			if (!Mesh) return nullptr;
			auto* Part = NewObject<USkeletalMeshComponent>(Actor);
			Part->SetSkeletalMeshAsset(Mesh);
			Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			if (!Leader)
			{
				Leader = Part;
				Actor->SetRootComponent(Part);
			}
			else
			{
				Part->SetupAttachment(Leader);
				Part->SetLeaderPoseComponent(Leader);
			}
			Part->RegisterComponent();
		}
		return Actor;
	}

	/** Put him as far away as the view allows, up to 30 m. */
	double Place(AActor* Soldier, const FView& View)
	{
		UWorld* World = Soldier->GetWorld();
		const FCollisionQueryParams Params(NAME_None, true, World->GetFirstPlayerController()->GetPawn());
		for (double Distance : { 3000., 2400., 1800., 1300., 900., 600., 350. })
		{
			for (double Side : { 0., -8., 8., -16., 16. })
			{
				const FRotator Turn(0, View.Rotation.Yaw + Side, 0);
				const FVector Above = FVector(View.From.X, View.From.Y, View.From.Z) + Turn.Vector() * Distance;
				FHitResult Floor;
				if (!World->LineTraceSingleByChannel(Floor, Above, Above - FVector(0, 0, 420), ECC_Visibility, Params)) continue;
				const FVector Feet = Floor.ImpactPoint;
				if (World->LineTraceTestByChannel(View.From, Feet + FVector(0, 0, 165), ECC_Visibility, Params) ||
					World->LineTraceTestByChannel(View.From, Feet + FVector(0, 0, View.bWindow ? 120 : 40), ECC_Visibility, Params)) continue;
				Soldier->SetActorLocationAndRotation(Feet, FRotator(0, Turn.Yaw + 90, 0));
				return Distance;
			}
		}
		return 0.;
	}

	class FTour final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		const bool bRoom = FParse::Param(FCommandLine::Get(), TEXT("RoomScreens"));
		const bool bScreens = bRoom || FParse::Param(FCommandLine::Get(), TEXT("MoodScreens"));
		const TConstArrayView<FView> Tour = bRoom ? MakeArrayView(RoomViews) : MakeArrayView(Views);
		const int32 Looks = bRoom ? int32(UE_ARRAY_COUNT(RoomLights)) : UMapMood::Count();
		const TCHAR* Folder = bRoom ? TEXT("CrashRoom") : TEXT("CrashMood");
		const Scalability::FQualityLevels Quality = Scalability::GetQualityLevels();
		const double Deadline = FPlatformTime::Seconds() + (bScreens ? 420. : 120.);
		double Next = 0.;
		int32 View = -1;
		int32 Mood = 0;
		int32 Step = 0;
		int32 Level = 3;
		bool bChecked = false;
		TWeakObjectPtr<ACameraActor> Camera;
		TWeakObjectPtr<AActor> Soldier;
		FPlayViewportCapture Picture;

		void Show(UMapMood* Moods, int32 Look) const
		{
			if (bRoom) Moods->SetRoomLight(RoomLights[Look]);
			else Moods->Apply(Look);
		}

		/** Every place where players stand in the room gets light from a lamp, so no corner hides anyone. */
		void CheckRoom(UWorld* World, UMapMood* Moods)
		{
			Test.TestEqual(TEXT("Lamps at bomb site A"), Moods->GetLamps().Num(), 3);
			const FCollisionQueryParams Params(NAME_None, true, World->GetFirstPlayerController()->GetPawn());
			for (const FVector& Chest : { FVector(185,2500,118), FVector(427,2490,118), FVector(-90,2200,118),
				FVector(-90,2915,118), FVector(447,2915,118) })
			{
				bool bLit = false;
				for (const USpotLightComponent* Lamp : Moods->GetLamps())
				{
					const FVector From = Lamp->GetComponentLocation();
					bLit |= Lamp->IsVisible() && Lamp->Intensity > 0.f && FVector::Dist(From, Chest) < .8 * Lamp->AttenuationRadius &&
						!World->LineTraceTestByChannel(From, Chest, ECC_Visibility, Params);
				}
				Test.TestTrue(FString::Printf(TEXT("Lamp light at %s"), *Chest.ToCompactString()), bLit);
			}
		}

		void Check(UWorld* World, UMapMood* Moods)
		{
			CheckRoom(World, Moods);
			TActorIterator<AExponentialHeightFog> Fog(World);
			if (!Test.TestTrue(TEXT("Crash has haze"), bool(Fog))) return;
			const int32 Start = Moods->GetIndex();
			Test.TestTrue(TEXT("A mood is active"), Start >= 0 && Start < UMapMood::Count());
			Moods->Apply(0);
			const float Saved = Fog->GetComponent()->FogDensity;
			for (int32 I = 1; I < UMapMood::Count(); ++I)
			{
				Test.TestTrue(TEXT("Mood applies"), Moods->Apply(I) && Moods->GetIndex() == I);
				for (float Distance : { 2000.f, 5000.f, 10000.f })
				{
					Test.TestTrue(FString::Printf(TEXT("%s hides no more at %.0f m than the level"), Moods->GetName(), Distance / 100.f),
						Moods->ClearView(I, Distance) >= Moods->ClearView(0, Distance));
				}
			}
			Test.TestFalse(TEXT("Unknown mood"), Moods->Apply(UMapMood::Count()));
			Test.TestTrue(TEXT("The level comes back"), Moods->Apply(0) && FMath::IsNearlyEqual(Fog->GetComponent()->FogDensity, Saved));
			Moods->Apply(Start);
		}

		/** The same place in every mood, in turns. Reading the picture waits for the graphics card. */
		void Measure(UWorld* World, UMapMood* Moods)
		{
			FViewport* Viewport = World->GetGameViewport()->Viewport;
			TArray<TArray<double>> Times;
			Times.SetNum(Looks);
			TArray<FColor> Pixels;
			for (int32 Round = 0; Round < 3; ++Round)
			{
				for (int32 I = 0; I < Looks; ++I)
				{
					Show(Moods, I);
					World->SendAllEndOfFrameUpdates();
					for (int32 Frame = -20; Frame < 20; ++Frame)
					{
						const double Start = FPlatformTime::Seconds();
						Viewport->Draw(false);
						Viewport->ReadPixels(Pixels);
						if (Frame >= 0) Times[I].Add((FPlatformTime::Seconds() - Start) * 1000.);
					}
				}
			}
			for (int32 I = 0; I < Times.Num(); ++I)
			{
				Times[I].Sort();
				Test.AddInfo(FString::Printf(TEXT("Quality %d, look %d: %.2f ms per frame at %d x %d"), Level, I,
					Times[I][Times[I].Num() / 2], Viewport->GetSizeXY().X, Viewport->GetSizeXY().Y));
			}
		}

		void SetQuality(int32 InLevel)
		{
			Level = InLevel;
			Scalability::FQualityLevels Levels;
			Levels.SetFromSingleQualityLevel(Level);
			Scalability::SetQualityLevels(Levels, true);
		}

	public:
		explicit FTour(FAutomationTestBase& InTest) : Test(InTest) {}
		virtual ~FTour() override
		{
			if (bScreens) Scalability::SetQualityLevels(Quality);
		}

		virtual bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (Now > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Crash mood timeout at view %d, step %d"), View, Step));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			if (Now < Next || !PC || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay() || Picture.IsPending()) return false;
			auto* Moods = World->GetSubsystem<UMapMood>();
			if (!Test.TestNotNull(TEXT("Map mood"), Moods)) return true;
			if (!bChecked)
			{
				bChecked = true;
				Check(World, Moods);
				if (!bScreens || Test.HasAnyErrors()) return true;
				// Leave the menu, which pauses the world.
				for (bool bDown : { true, false })
				{
					PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
				}
				if (auto* HUD = PC->GetHUD()) HUD->bShowHUD = false;
				PC->GetPawn()->SetActorHiddenInGame(true);
				Camera = World->SpawnActor<ACameraActor>();
				Soldier = AddSoldier(World);
				if (!Test.TestTrue(TEXT("Camera and soldier"), Camera.IsValid() && Soldier.IsValid())) return true;
				Camera->GetCameraComponent()->SetAspectRatio(16.f / 9.f);
				Camera->GetCameraComponent()->SetConstraintAspectRatio(true);
				PC->SetViewTarget(Camera.Get());
				SetQuality(3);
				// The last extra capture of the sky light can come 14 seconds after the map starts.
				Next = Now + 16.;
				View = 0;
				return false;
			}
			if (View >= Tour.Num())
			{
				// Frame times at the first view: Epic, High, Medium and Low.
				Camera->SetActorLocationAndRotation(Tour[0].From, Tour[0].Rotation);
				Camera->GetCameraComponent()->SetFieldOfView(Tour[0].Fov);
				if (Step == 0)
				{
					Step = 1;
					Next = Now + 2.;
					return false;
				}
				Measure(World, Moods);
				if (Level == 0) return true;
				SetQuality(Level - 1);
				Next = Now + 2.;
				return false;
			}
			const FView& At = Tour[View];
			switch (Step++)
			{
			case 0:
			{
				Camera->SetActorLocationAndRotation(At.From, At.Rotation);
				Camera->GetCameraComponent()->SetFieldOfView(At.Fov);
				Soldier->SetActorHiddenInGame(true);
				Show(Moods, Mood);
				Next = Now + 2.5;
				break;
			}
			case 1:
				Picture.Request(FString::Printf(TEXT("%s/%s_%d.png"), Folder, At.Name, Mood));
				break;
			case 2:
			{
				const double Distance = Place(Soldier.Get(), At);
				Test.TestTrue(FString::Printf(TEXT("%s has room for a soldier"), At.Name), Distance > 0.);
				if (Mood == 0) Test.AddInfo(FString::Printf(TEXT("%s: soldier at %.0f m"), At.Name, Distance / 100.));
				Soldier->SetActorHiddenInGame(false);
				Next = Now + 1.;
				break;
			}
			case 3:
				Picture.Request(FString::Printf(TEXT("%s/%s_%d_soldier.png"), Folder, At.Name, Mood));
				break;
			default:
				Step = 0;
				if (++Mood == Looks)
				{
					Mood = 0;
					++View;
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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCrashMoodTest, "CallOfProMod.Crash.Mood",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FCrashMoodTest::RunTest(const FString& Parameters)
{
	TArray<UPackage*> Dirty;
	FEditorFileUtils::GetDirtyWorldPackages(Dirty);
	UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Save edits and stop play first"), !GEditor->PlayWorld && Dirty.IsEmpty() && World)) return false;
	if ((FParse::Param(FCommandLine::Get(), TEXT("MoodScreens")) || FParse::Param(FCommandLine::Get(), TEXT("RoomScreens"))) &&
		!TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	const bool bLoad = World->GetPackage()->GetName() != CrashMood::Map;
	if (bLoad) World = UEditorLoadingAndSavingUtils::LoadMap(CrashMood::Map);
	if (!TestNotNull(TEXT("Crash loads"), World)) return false;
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
	ADD_LATENT_AUTOMATION_COMMAND(CrashMood::FTour(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	if (bLoad) ADD_LATENT_AUTOMATION_COMMAND(CrashMood::FRestoreStartup());
	return !HasAnyErrors();
}
#endif
