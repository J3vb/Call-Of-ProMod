#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Editor.h"
#include "Effects/MapMood.h"
#include "Engine/DirectionalLight.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FileHelpers.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "HAL/IConsoleManager.h"
#include "ImageUtils.h"
#include "InputKeyEventArgs.h"
#include "Misc/FileHelper.h"
#include "PlayInEditorDataTypes.h"
#include "Scalability.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UnrealClient.h"

namespace CrashShadow
{
	constexpr const TCHAR* Map = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash");
	/** Running speed: 480 cm a second at 60 frames. */
	constexpr double Step = 8.;
	constexpr int32 FramesPerSample = 5;
	constexpr int32 FramesPerPicture = 50;
	constexpr double LongestWalk = 2400.;
	constexpr double Eye = 164.;
	constexpr int32 Columns = 48;
	constexpr int32 Rows = 16;

	struct FStart { FVector From; const TCHAR* Name; };
	const FStart Starts[] = {
		{{-1156,-911,186}, TEXT("Wreck")},
		{{1044,1889,213}, TEXT("Garden")},
		{{3911,-2644,254}, TEXT("Corner")},
		{{-422,1000,213}, TEXT("Service")},
		{{-120,2800,164}, TEXT("SiteA")},
		{{5140,-1850,170}, TEXT("Garage")}
	};

	struct FVariant
	{
		const TCHAR* Name;
		const TCHAR* Variable = nullptr;
		const TCHAR* Value = nullptr;
		int32 Mood = 0;
		float SunSize = 0.f;
		int32 Preset = 2;
	};
	/** Each changes one thing on High. Mood 0 is the light of builds up to 0.1.0.11. */
	const FVariant Variants[] = {
		{ .Name = TEXT("Base") },
		{ .Name = TEXT("Warm"), .Mood = 2 },
		{ .Name = TEXT("SmallSun"), .SunSize = .53f },
		// Before the variables below: a quality level cannot change a variable that was set by hand.
		{ .Name = TEXT("Epic"), .Preset = 3 },
		{ .Name = TEXT("NoLocalExposure"), .Variable = TEXT("r.LocalExposure"), .Value = TEXT("0") },
		{ .Name = TEXT("NoShortAO"), .Variable = TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO"), .Value = TEXT("0") },
		{ .Name = TEXT("NoScreenTraces"), .Variable = TEXT("r.Lumen.ScreenProbeGather.ScreenTraces"), .Value = TEXT("0") },
		{ .Name = TEXT("NoFog"), .Variable = TEXT("r.Fog"), .Value = TEXT("0") },
		{ .Name = TEXT("NoSunShadow") },
		{ .Name = TEXT("NoLumen"), .Variable = TEXT("r.DynamicGlobalIlluminationMethod"), .Value = TEXT("0") }
	};
	constexpr int32 NoSunShadow = 8;

	const TCHAR* Logged[] = {
		TEXT("r.Shadow.Virtual.Enable"), TEXT("r.Shadow.Virtual.MaxPhysicalPages"), TEXT("r.Shadow.RadiusThreshold"),
		TEXT("r.LocalExposure"), TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO"), TEXT("r.Lumen.ScreenProbeGather.ScreenTraces"),
		TEXT("r.Lumen.TraceMeshSDFs.Allow"), TEXT("r.Fog"), TEXT("r.ScreenPercentage")
	};

	struct FPoint { FVector At; FVector Normal; };

	struct FWalk
	{
		TArray<FVector> Eyes;
		FRotator Look = FRotator::ZeroRotator;
		TArray<FPoint> Points;
		/** One flag per point and sample: nothing stands between the eye and the point. */
		TArray<bool> Clear;
		int32 Samples() const { return (Eyes.Num() + FramesPerSample - 1) / FramesPerSample; }
	};

	/** The longest straight line from this place that a player can walk with his eyes at the same height above the floor. */
	void Plan(const UWorld* World, const FVector& From, FWalk& Walk)
	{
		const FCollisionQueryParams Params(NAME_None, true, World->GetFirstPlayerController()->GetPawn());
		const FCollisionShape Body = FCollisionShape::MakeSphere(35.f);
		for (int32 Turn = 0; Turn < 24; ++Turn)
		{
			const FRotator Look(0., Turn * 15., 0.);
			TArray<FVector> Eyes;
			FVector Last = From;
			for (double Distance = 0.; Distance < LongestWalk; Distance += Step)
			{
				FVector Next = From + Look.Vector() * Distance;
				Next.Z = Last.Z;
				FHitResult Floor;
				if (!World->LineTraceSingleByChannel(Floor, Next, Next - FVector(0, 0, 260), ECC_Visibility, Params)) break;
				// Slopes and kerbs, without a jump in the picture.
				Next.Z += FMath::Clamp(Floor.ImpactPoint.Z + Eye - Last.Z, -Step / 2., Step / 2.);
				if (World->SweepTestByChannel(Last, Next + Look.Vector() * 120., FQuat::Identity, ECC_Visibility, Body, Params)) break;
				Eyes.Add(Next);
				Last = Next;
			}
			if (Eyes.Num() <= Walk.Eyes.Num()) continue;
			Walk.Eyes = MoveTemp(Eyes);
			Walk.Look = Look;
		}
		if (Walk.Eyes.IsEmpty()) return;

		for (int32 I = 0; I < Columns * Rows; ++I)
		{
			const FRotator Ray(-24. + 32. * (I / Columns) / (Rows - 1), Walk.Look.Yaw - 38. + 76. * (I % Columns) / (Columns - 1), 0.);
			FHitResult Hit;
			if (!World->LineTraceSingleByChannel(Hit, Walk.Eyes[0], Walk.Eyes[0] + Ray.Vector() * 5000., ECC_Visibility, Params)) continue;
			if (Hit.Distance > 400.f) Walk.Points.Add({ Hit.ImpactPoint, Hit.ImpactNormal });
		}
		for (int32 Sample = 0; Sample < Walk.Samples(); ++Sample)
		{
			for (const FPoint& Point : Walk.Points)
			{
				Walk.Clear.Add(!World->LineTraceTestByChannel(Walk.Eyes[Sample * FramesPerSample], Point.At + Point.Normal * 2., ECC_Visibility, Params));
			}
		}
	}

	/** Walks through Crash and follows the brightness of fixed places on the ground and the walls. */
	class FTour final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("ShadowScreens"));
		const Scalability::FQualityLevels Quality = Scalability::GetQualityLevels();
		const double Deadline = FPlatformTime::Seconds() + (FParse::Param(FCommandLine::Get(), TEXT("ShadowScreens")) ? 1500. : 120.);
		const FString Folder = FPaths::ProjectSavedDir() / TEXT("CrashShadow");
		double Next = 0.;
		int32 Place = 0;
		int32 Variant = 0;
		int32 Frame = -1;
		bool bChecked = false;
		FWalk Walks[UE_ARRAY_COUNT(Starts)];
		FString Before;
		TArray<FString> Lines;
		TArray<FString> Values;
		TArray<FColor> Pixels;
		TWeakObjectPtr<ACameraActor> Camera;

		static UDirectionalLightComponent* Sun(UWorld* World)
		{
			TActorIterator<ADirectionalLight> It(World);
			return It ? Cast<UDirectionalLightComponent>(It->GetLightComponent()) : nullptr;
		}

		static void SetQuality(int32 Preset)
		{
			Scalability::FQualityLevels Levels;
			Levels.SetFromSingleQualityLevel(Preset);
			Scalability::SetQualityLevels(Levels, true);
		}

		void LogVariables(const TCHAR* Title)
		{
			for (const TCHAR* Name : Logged)
			{
				const auto* Variable = IConsoleManager::Get().FindConsoleVariable(Name);
				Test.AddInfo(FString::Printf(TEXT("%s: %s = %s"), Title, Name, Variable ? *Variable->GetString() : TEXT("not in this engine")));
			}
		}

		void Begin(UWorld* World, UMapMood* Moods)
		{
			const FVariant& Now = Variants[Variant];
			SetQuality(Now.Preset);
			Moods->Apply(Now.Mood);
			if (Now.SunSize > 0.f) Sun(World)->SetLightSourceAngle(Now.SunSize);
			Sun(World)->SetCastShadows(Variant != NoSunShadow);
			if (!Now.Variable) return;
			auto* Variable = IConsoleManager::Get().FindConsoleVariable(Now.Variable);
			if (!Variable)
			{
				Test.AddWarning(FString::Printf(TEXT("%s is not in this engine"), Now.Variable));
				return;
			}
			Before = Variable->GetString();
			Variable->Set(Now.Value, ECVF_SetByConsole);
		}

		void End()
		{
			if (Before.IsEmpty()) return;
			if (auto* Variable = IConsoleManager::Get().FindConsoleVariable(Variants[Variant].Variable)) Variable->Set(*Before, ECVF_SetByConsole);
			Before.Reset();
		}

		/** Average brightness of about 25 cm around each place, or nothing when it is hidden or out of view. */
		void Sample(APlayerController* PC, const FWalk& Walk, int32 Index)
		{
			FViewport* Viewport = PC->GetWorld()->GetGameViewport()->Viewport;
			Viewport->Draw(false);
			const FIntPoint Size = Viewport->GetSizeXY();
			if (!Viewport->ReadPixels(Pixels) || Pixels.Num() != Size.X * Size.Y)
			{
				Test.AddError(TEXT("The picture could not be read"));
				return;
			}
			const FVector& From = Walk.Eyes[Index * FramesPerSample];
			for (int32 I = 0; I < Walk.Points.Num(); ++I)
			{
				Values[I] += TEXT(",");
				FVector2D Pixel;
				if (!Walk.Clear[Index * Walk.Points.Num() + I] || !PC->ProjectWorldLocationToScreen(Walk.Points[I].At, Pixel)) continue;
				const int32 Radius = FMath::Clamp(FMath::RoundToInt32(12.5 * Size.X / 2. / FVector::Dist(From, Walk.Points[I].At)), 2, 40);
				const int32 X = FMath::RoundToInt32(Pixel.X), Y = FMath::RoundToInt32(Pixel.Y);
				if (X < Radius || Y < Radius || X >= Size.X - Radius || Y >= Size.Y - Radius) continue;
				int64 Sum = 0;
				int32 Count = 0;
				for (int32 V = Y - Radius; V <= Y + Radius; V += 1 + Radius / 8)
				{
					for (int32 U = X - Radius; U <= X + Radius; U += 1 + Radius / 8)
					{
						const FColor& Colour = Pixels[V * Size.X + U];
						Sum += Colour.R * 2 + Colour.G * 5 + Colour.B;
						++Count;
					}
				}
				Values[I] += FString::Printf(TEXT("%.1f"), Sum / 8. / Count);
			}
			if (Index % (FramesPerPicture / FramesPerSample) != 0) return;
			for (FColor& Colour : Pixels) Colour.A = 255;
			TArray64<uint8> Png;
			FImageUtils::PNGCompressImageArray(Size.X, Size.Y, TArrayView64<const FColor>(Pixels.GetData(), Pixels.Num()), Png);
			FFileHelper::SaveArrayToFile(Png, *(Folder / FString::Printf(TEXT("%s_%s_%02d.png"),
				Starts[Place].Name, Variants[Variant].Name, FMath::RoundToInt32(Index * FramesPerSample * Step / 100.))));
		}

		void Finish(const FWalk& Walk)
		{
			for (int32 I = 0; I < Walk.Points.Num(); ++I)
			{
				const FPoint& Point = Walk.Points[I];
				Lines.Add(FString::Printf(TEXT("%s,%s,%.0f,%.0f,%.0f,%.2f%s"), Starts[Place].Name, Variants[Variant].Name,
					Point.At.X, Point.At.Y, Point.At.Z, Point.Normal.Z, *Values[I]));
			}
		}

		void Leave()
		{
			Frame = -1;
			if (++Place < UE_ARRAY_COUNT(Starts)) return;
			Place = 0;
			End();
			++Variant;
		}

	public:
		explicit FTour(FAutomationTestBase& InTest) : Test(InTest) {}
		virtual ~FTour() override
		{
			End();
			if (bScreens) Scalability::SetQualityLevels(Quality);
		}

		virtual bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (Now > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Crash shadow timeout at place %d, variant %d, frame %d"), Place, Variant, Frame));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			if (Now < Next || !PC || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay()) return false;
			auto* Moods = World->GetSubsystem<UMapMood>();
			if (!Test.TestNotNull(TEXT("Map mood"), Moods) || !Test.TestNotNull(TEXT("Sun"), Sun(World))) return true;
			if (!bChecked)
			{
				bChecked = true;
				Test.TestTrue(TEXT("The sun casts shadows"), Sun(World)->CastShadows && Sun(World)->CastDynamicShadows);
				int32 Good = 0;
				for (int32 I = 0; I < UE_ARRAY_COUNT(Starts); ++I)
				{
					FWalk& Walk = Walks[I];
					Plan(World, Starts[I].From, Walk);
					Test.AddInfo(FString::Printf(TEXT("%s: %.1f m towards %.0f degrees, %d places to follow"), Starts[I].Name,
						Walk.Eyes.Num() * Step / 100., Walk.Look.Yaw, Walk.Points.Num()));
					if (Walk.Eyes.Num() * Step < 500. || Walk.Points.IsEmpty()) Walk.Eyes.Reset();
					Good += !Walk.Eyes.IsEmpty();
				}
				Test.TestTrue(TEXT("Room for at least four walks"), Good >= 4);
				if (!bScreens || Test.HasAnyErrors()) return true;
				// Leave the menu, which pauses the world.
				for (bool bDown : { true, false })
				{
					PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
				}
				if (auto* HUD = PC->GetHUD()) HUD->bShowHUD = false;
				PC->GetPawn()->SetActorHiddenInGame(true);
				Camera = World->SpawnActor<ACameraActor>();
				if (!Test.TestTrue(TEXT("Camera"), Camera.IsValid())) return true;
				Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
				Camera->GetCameraComponent()->SetFieldOfView(90.f);
				PC->SetViewTarget(Camera.Get());
				for (int32 Preset : { 3, 2 })
				{
					SetQuality(Preset);
					LogVariables(Preset == 3 ? TEXT("Epic") : TEXT("High"));
				}
				const FIntPoint Size = World->GetGameViewport()->Viewport->GetSizeXY();
				Test.AddInfo(FString::Printf(TEXT("Picture size %d x %d"), Size.X, Size.Y));
				// The last extra capture of the sky light can come 14 seconds after the map starts.
				Next = Now + 16.;
				return false;
			}
			if (Variant >= UE_ARRAY_COUNT(Variants))
			{
				Test.TestTrue(TEXT("Brightness saved"), FFileHelper::SaveStringArrayToFile(Lines, *(Folder / TEXT("walk.csv"))));
				return true;
			}
			const FWalk& Walk = Walks[Place];
			if (Frame < 0)
			{
				if (Place == 0) Begin(World, Moods);
				if (Walk.Eyes.IsEmpty())
				{
					Leave();
					return false;
				}
				Camera->SetActorLocationAndRotation(Walk.Eyes[0], Walk.Look);
				Values.Reset();
				Values.SetNum(Walk.Points.Num());
				Frame = 0;
				// Stand still until the light and the smoothing over frames have settled.
				Next = Now + (Place == 0 ? 3. : 2.);
				return false;
			}
			// The camera moved here in the update before, so this frame is drawn while walking.
			if (Frame % FramesPerSample == 0) Sample(PC, Walk, Frame / FramesPerSample);
			if (++Frame < Walk.Eyes.Num())
			{
				Camera->SetActorLocation(Walk.Eyes[Frame]);
				return false;
			}
			Finish(Walk);
			Leave();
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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCrashShadowTest, "CallOfProMod.Crash.Shadows",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FCrashShadowTest::RunTest(const FString& Parameters)
{
	TArray<UPackage*> Dirty;
	FEditorFileUtils::GetDirtyWorldPackages(Dirty);
	UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Save edits and stop play first"), !GEditor->PlayWorld && Dirty.IsEmpty() && World)) return false;
	if (FParse::Param(FCommandLine::Get(), TEXT("ShadowScreens")) &&
		!TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	const bool bLoad = World->GetPackage()->GetName() != CrashShadow::Map;
	if (bLoad) World = UEditorLoadingAndSavingUtils::LoadMap(CrashShadow::Map);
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
	FParse::Value(FCommandLine::Get(), TEXT("ShadowWidth="), P.EditorPlaySettings->NewWindowWidth);
	FParse::Value(FCommandLine::Get(), TEXT("ShadowHeight="), P.EditorPlaySettings->NewWindowHeight);
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(CrashShadow::FTour(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	if (bLoad) ADD_LATENT_AUTOMATION_COMMAND(CrashShadow::FRestoreStartup());
	return !HasAnyErrors();
}
#endif
