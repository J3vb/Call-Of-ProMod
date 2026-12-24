#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Effects/MapMood.h"
#include "Effects/MapWeather.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldSmoke.h"
#include "FileHelpers.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "Match/Weather.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "PlayInEditorDataTypes.h"
#include "Scalability.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"

namespace CrashMood
{
	constexpr const TCHAR* Map = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash");

	struct FView { FVector From; FRotator Rotation; float Fov; const TCHAR* Name; };
	// Standing eye height, except the wreck and the palms, which match the survey pictures of the map.
	const FView Views[] = {
		{{-1156,-911,186}, {4.2,41,0}, 82.f, TEXT("Wreck")},
		{{1044,1889,213}, {3.1,260,0}, 79.f, TEXT("Garden")},
		{{-6156,-1311,352}, {-6,26,0}, 73.f, TEXT("Palms")},
		{{3911,-2644,254}, {-1.7,134,0}, 81.f, TEXT("Corner")},
		{{-422,1000,213}, {1,61,0}, 79.f, TEXT("Service")},
		{{-120,2800,164}, {0,-40,0}, 90.f, TEXT("SiteA")}
	};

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

	/** A full-grown smoke cloud without the grenade, made like AFieldGrenade does it. Only the pictures use it. */
	AActor* AddCloud(UWorld* World)
	{
		const FString Name = FPackageName::GetShortName(FieldSmoke::MaterialPackage);
		auto* Material = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("%s.%s"), FieldSmoke::MaterialPackage, *Name));
		if (!Material) return nullptr;
		Material->EnsureIsComplete();
		auto* Actor = World->SpawnActor<AActor>();
		auto* Cube = NewObject<UStaticMeshComponent>(Actor);
		Cube->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
		Cube->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Cube->SetCastShadow(false);
		Cube->SetReceivesDecals(false);
		Cube->SetVisibleInRayTracing(false);
		Cube->SetTranslucentSortPriority(100);
		auto* Look = Cube->CreateDynamicMaterialInstance(0, Material);
		for (int32 I = 0; I < FieldSmoke::PuffCount; ++I)
		{
			const auto& Puff = FieldSmoke::Puff(I);
			const FVector At = (Puff.Offset - FieldSmoke::Middle) / FieldSmoke::CubeScale;
			Look->SetVectorParameterValue(*FString::Printf(TEXT("Puff%d"), I),
				FLinearColor(float(At.X), float(At.Y), float(At.Z), float(Puff.Radius / FieldSmoke::CubeScale)));
		}
		Look->SetScalarParameterValue(TEXT("Swell"), FieldSmoke::Swell);
		Look->SetScalarParameterValue(TEXT("Thickness"), FieldSmoke::Extinction);
		Look->SetScalarParameterValue(TEXT("Age"), 5.f);
		Look->SetScalarParameterValue(TEXT("Daylight"), World->GetSubsystem<UMapMood>()->GetDaylight());
		Actor->SetRootComponent(Cube);
		Cube->RegisterComponent();
		Actor->SetActorScale3D(FVector(FieldSmoke::CubeScale));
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
					World->LineTraceTestByChannel(View.From, Feet + FVector(0, 0, 40), ECC_Visibility, Params)) continue;
				Soldier->SetActorLocationAndRotation(Feet, FRotator(0, Turn.Yaw + 90, 0));
				return Distance;
			}
		}
		return 0.;
	}

	class FTour final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("MoodScreens"));
		const Scalability::FQualityLevels Quality = Scalability::GetQualityLevels();
		const double Deadline = FPlatformTime::Seconds() + (FParse::Param(FCommandLine::Get(), TEXT("MoodScreens")) ? 900. : 120.);
		double Next = 0.;
		int32 View = -1;
		int32 Mood = 0;
		int32 Step = 0;
		int32 Level = 3;
		bool bChecked = false;
		TWeakObjectPtr<ACameraActor> Camera;
		TWeakObjectPtr<AActor> Soldier;
		TWeakObjectPtr<AActor> Cloud;
		FPlayViewportCapture Picture;

		void Check(UWorld* World, UMapMood* Moods)
		{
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
			Moods->Apply(UMapMood::ForWeather(FieldWeather::Day));
			Test.TestEqual(TEXT("Smoke by day stays as it is"), Moods->GetDaylight(), 1.f);
			Moods->Apply(UMapMood::ForWeather(FieldWeather::Night));
			Test.TestTrue(TEXT("Smoke is darker at night"), Moods->GetDaylight() > 0.f && Moods->GetDaylight() < .5f);
			const AMapWeather* Weather = Moods->GetWeather();
			if (!Test.TestTrue(TEXT("Night and rain have their materials"), Weather && Weather->IsReady())) return;
			Test.TestEqual(TEXT("A lamp at nine posts and in every room"), Weather->CountLamps(), 9 + AMapWeather::CountRooms());
			Moods->Apply(UMapMood::ForWeather(FieldWeather::Rain));
			Test.TestFalse(TEXT("Dry at bombsite A"), Weather->IsOpen(FVector(185, 2500, 20)));
			Test.TestTrue(TEXT("Rain on bombsite B"), Weather->IsOpen(FVector(-4690, -1040, 10)));
			Test.TestFalse(TEXT("Dry in the pharmacy"), Weather->IsOpen(FVector(2000, -280, 20)));
			Test.TestTrue(TEXT("Rain at sunrise and at night"), Moods->Apply(UMapMood::ForWeather(FieldWeather::SunriseRain)) &&
				Moods->Apply(UMapMood::ForWeather(FieldWeather::NightRain)) && Moods->GetDaylight() < .5f);
			Test.TestFalse(TEXT("Unknown mood"), Moods->Apply(UMapMood::Count()));
			Test.TestTrue(TEXT("The level comes back"), Moods->Apply(0) && FMath::IsNearlyEqual(Fog->GetComponent()->FogDensity, Saved));
			Moods->Apply(Start);
		}

		/** The same place in every mood, in turns. Reading the picture waits for the graphics card. */
		void Measure(UWorld* World, UMapMood* Moods)
		{
			FViewport* Viewport = World->GetGameViewport()->Viewport;
			TArray<TArray<double>> Times;
			Times.SetNum(UMapMood::Count());
			TArray<FColor> Pixels;
			for (int32 Round = 0; Round < 3; ++Round)
			{
				for (int32 I = 0; I < UMapMood::Count(); ++I)
				{
					Moods->Apply(I);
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
				Test.AddInfo(FString::Printf(TEXT("Quality %d, mood %d: %.2f ms per frame at %d x %d"), Level, I,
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
			if (View >= UE_ARRAY_COUNT(Views))
			{
				// Frame times at the wreck: Epic, High, Medium and Low.
				Camera->SetActorLocationAndRotation(Views[0].From, Views[0].Rotation);
				Camera->GetCameraComponent()->SetFieldOfView(Views[0].Fov);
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
			const FView& At = Views[View];
			switch (Step++)
			{
			case 0:
			{
				Camera->SetActorLocationAndRotation(At.From, At.Rotation);
				Camera->GetCameraComponent()->SetFieldOfView(At.Fov);
				Soldier->SetActorHiddenInGame(true);
				Moods->Apply(Mood);
				Next = Now + 2.5;
				break;
			}
			case 1:
				Picture.Request(FString::Printf(TEXT("CrashMood/%s_%d.png"), At.Name, Mood));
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
				Picture.Request(FString::Printf(TEXT("CrashMood/%s_%d_soldier.png"), At.Name, Mood));
				break;
			case 4:
				// One view also shows the smoke grenade, beside the soldier.
				if (View != 1) break;
				Cloud = AddCloud(World);
				if (!Test.TestTrue(TEXT("Smoke cloud"), Cloud.IsValid())) return true;
				Cloud->SetActorLocation(Soldier->GetActorLocation() + FieldSmoke::Middle +
					FRotationMatrix(At.Rotation).GetScaledAxis(EAxis::Y) * 450.);
				Next = Now + 1.;
				break;
			case 5:
				if (View == 1) Picture.Request(FString::Printf(TEXT("CrashMood/%s_%d_smoke.png"), At.Name, Mood));
				break;
			default:
				if (Cloud.IsValid()) Cloud->Destroy();
				Step = 0;
				if (++Mood == UMapMood::Count())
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
	if (FParse::Param(FCommandLine::Get(), TEXT("MoodScreens")) &&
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
