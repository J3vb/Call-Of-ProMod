#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Editor.h"
#include "Effects/MapMood.h"
#include "Engine/DirectionalLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FileHelpers.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "GameMapsSettings.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Misc/FileHelper.h"
#include "PlayInEditorDataTypes.h"
#include "Scalability.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"

namespace CrashShadow
{
	constexpr const TCHAR* Map = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash");
	constexpr double Half = 200.;
	constexpr int32 MaskSize = 40;
	constexpr double Distances[] = { 4000., 2800., 2000., 1400., 1000., 700., 500., 300. };

	struct FVariant
	{
		const TCHAR* Name;
		const TCHAR* Variable = nullptr;
		const TCHAR* Value = nullptr;
		int32 Mood = 0;
		float SunSize = 0.f;
		int32 ShadowQuality = 2;
		int32 Preset = 2;
	};
	/** Each changes one thing on High. Mood 0 is the light of builds up to 0.1.0.11. */
	const FVariant Variants[] = {
		{ .Name = TEXT("Base") },
		{ .Name = TEXT("Warm"), .Mood = 2 },
		{ .Name = TEXT("SmallSun"), .SunSize = .53f },
		// Before the variables below: a quality level cannot change a variable that was set by hand.
		{ .Name = TEXT("EpicShadows"), .ShadowQuality = 3 },
		{ .Name = TEXT("Epic"), .ShadowQuality = 3, .Preset = 3 },
		{ .Name = TEXT("HardEdge"), .Variable = TEXT("r.Shadow.Virtual.SMRT.RayCountDirectional"), .Value = TEXT("0") },
		{ .Name = TEXT("LongRays"), .Variable = TEXT("r.Shadow.Virtual.SMRT.RayLengthScaleDirectional"), .Value = TEXT("10") },
		{ .Name = TEXT("FineMap"), .Variable = TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"), .Value = TEXT("-1.5") },
		{ .Name = TEXT("MorePages"), .Variable = TEXT("r.Shadow.Virtual.MaxPhysicalPages"), .Value = TEXT("8192") },
		{ .Name = TEXT("AllCasters"), .Variable = TEXT("r.Shadow.RadiusThreshold"), .Value = TEXT("0") },
		{ .Name = TEXT("NoLumen"), .Variable = TEXT("r.DynamicGlobalIlluminationMethod"), .Value = TEXT("0") }
	};

	const TCHAR* Logged[] = {
		TEXT("r.ShadowQuality"), TEXT("r.Shadow.Virtual.Enable"), TEXT("r.Shadow.DistanceScale"), TEXT("r.Shadow.RadiusThreshold"),
		TEXT("r.Shadow.Virtual.MaxPhysicalPages"), TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"),
		TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving"), TEXT("r.Shadow.Virtual.DynamicRes.MaxResolutionLodBias"),
		TEXT("r.Shadow.Virtual.Clipmap.FirstLevel"), TEXT("r.Shadow.Virtual.Clipmap.LastLevel"),
		TEXT("r.Shadow.Virtual.SMRT.RayCountDirectional"), TEXT("r.Shadow.Virtual.SMRT.SamplesPerRayDirectional"),
		TEXT("r.Shadow.Virtual.SMRT.RayLengthScaleDirectional"), TEXT("r.Shadow.Virtual.SMRT.TexelDitherScaleDirectional"),
		TEXT("r.Shadow.Virtual.SMRT.MaxSlopeBiasDirectional"), TEXT("r.DynamicGlobalIlluminationMethod"),
		TEXT("r.Lumen.TraceMeshSDFs.Allow"), TEXT("r.DistanceFieldAO"), TEXT("r.ContactShadows"), TEXT("r.ScreenPercentage")
	};

	/** A flat piece of ground with the edge of a sun shadow on it, and a clear view of it from 40 m to 3 m. */
	struct FSpot
	{
		const TCHAR* Name;
		FVector Centre = FVector::ZeroVector;
		FVector Back = FVector::ZeroVector;
		double Caster = 0.;
		double Score = 0.;
	};

	bool Ground(const UWorld* World, const FVector& At, const FCollisionQueryParams& Params, FVector& Out)
	{
		FHitResult Hit;
		if (!World->LineTraceSingleByChannel(Hit, At + FVector(0, 0, 60), At - FVector(0, 0, 60), ECC_Visibility, Params) ||
			Hit.bStartPenetrating || Hit.ImpactNormal.Z < .95f) return false;
		Out = Hit.ImpactPoint;
		return true;
	}

	/** Distance to whatever keeps the sun away, or zero in the light. */
	double Shade(const UWorld* World, const FVector& At, const FVector& ToSun, const FCollisionQueryParams& Params)
	{
		FHitResult Hit;
		return World->LineTraceSingleByChannel(Hit, At + FVector(0, 0, 2), At + ToSun * 20000., ECC_Visibility, Params)
			? FMath::Max(1., double(Hit.Distance)) : 0.;
	}

	void FindSpots(UWorld* World, const FVector& ToSun, FSpot& Low, FSpot& High)
	{
		const FCollisionQueryParams Params(NAME_None, true, World->GetFirstPlayerController()->GetPawn());
		for (TActorIterator<APlayerStart> Start(World); Start; ++Start)
		{
			for (int32 Cell = 0; Cell < 121; ++Cell)
			{
				FVector Centre;
				const FVector Guess = Start->GetActorLocation() + FVector((Cell % 11 - 5) * 300., (Cell / 11 - 5) * 300., -90.);
				if (!Ground(World, Guess, Params, Centre)) continue;
				int32 Shaded = 0;
				double Caster = 0.;
				bool bFlat = true;
				for (int32 I = 0; I < 49 && bFlat; ++I)
				{
					FVector Point;
					bFlat = Ground(World, Centre + FVector((I % 7 - 3) * Half / 3., (I / 7 - 3) * Half / 3., 0.), Params, Point) &&
						FMath::Abs(Point.Z - Centre.Z) < 8.;
					const double Distance = bFlat ? Shade(World, Point, ToSun, Params) : 0.;
					Shaded += Distance > 0.;
					Caster += Distance;
				}
				const double Part = Shaded / 49.;
				if (!bFlat || Part < .25 || Part > .75) continue;
				Caster /= Shaded;
				FSpot& Best = Caster < 400. ? Low : High;
				const double Score = 1. - FMath::Abs(Part - .5);
				if ((Caster >= 400. && Caster < 600.) || Score <= Best.Score) continue;
				for (int32 Turn = 0; Turn < 16; ++Turn)
				{
					const FVector Back = FRotator(30., Turn * 22.5, 0.).Vector();
					if (World->LineTraceTestByChannel(Centre + Back * 60., Centre + Back * (Distances[0] + 50.), ECC_Visibility, Params)) continue;
					Best.Centre = Centre;
					Best.Back = Back;
					Best.Caster = Caster;
					Best.Score = Score;
					break;
				}
			}
		}
	}

	class FTour final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("ShadowScreens"));
		const Scalability::FQualityLevels Quality = Scalability::GetQualityLevels();
		const double Deadline = FPlatformTime::Seconds() + (FParse::Param(FCommandLine::Get(), TEXT("ShadowScreens")) ? 1500. : 120.);
		double Next = 0.;
		int32 Spot = 0;
		int32 Variant = 0;
		int32 Stop = 0;
		int32 Step = 0;
		bool bChecked = false;
		FSpot Spots[2] = { { TEXT("Low") }, { TEXT("High") } };
		FString Before;
		TArray<FString> Lines;
		TWeakObjectPtr<ACameraActor> Camera;
		FPlayViewportCapture Picture;

		static UDirectionalLightComponent* Sun(UWorld* World)
		{
			TActorIterator<ADirectionalLight> It(World);
			return It ? Cast<UDirectionalLightComponent>(It->GetLightComponent()) : nullptr;
		}

		static void SetQuality(int32 Shadows, int32 Preset = 2)
		{
			Scalability::FQualityLevels Levels;
			Levels.SetFromSingleQualityLevel(Preset);
			Levels.ShadowQuality = Shadows;
			Scalability::SetQualityLevels(Levels, true);
		}

		int32 First() const { return Spots[0].Score > 0. ? 0 : 1; }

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
			SetQuality(Now.ShadowQuality, Now.Preset);
			Moods->Apply(Now.Mood);
			if (Now.SunSize > 0.f) Sun(World)->SetLightSourceAngle(Now.SunSize);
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

		/** What the sun really does on the ground, by tracing the models. One row per line, 1 is shade. */
		void SaveTruth(UWorld* World)
		{
			const FCollisionQueryParams Params(NAME_None, true, World->GetFirstPlayerController()->GetPawn());
			const FVector ToSun = -Sun(World)->GetForwardVector();
			for (const FSpot& At : Spots)
			{
				if (At.Score <= 0.) continue;
				TArray<FString> Rows;
				for (int32 Y = 0; Y < MaskSize; ++Y)
				{
					FString Row;
					for (int32 X = 0; X < MaskSize; ++X)
					{
						const FVector Offset((X + .5) / MaskSize * 2. - 1., (Y + .5) / MaskSize * 2. - 1., 0.);
						FVector Point = At.Centre + Offset * Half;
						Ground(World, Point, Params, Point);
						Row += Shade(World, Point, ToSun, Params) > 0. ? TEXT("1") : TEXT("0");
					}
					Rows.Add(Row);
				}
				FFileHelper::SaveStringArrayToFile(Rows, *(FPaths::ProjectSavedDir() / TEXT("CrashShadow") / At.Name + TEXT("_truth.txt")));
			}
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
				Test.AddError(FString::Printf(TEXT("Crash shadow timeout at spot %d, variant %d, stop %d"), Spot, Variant, Stop));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			if (Now < Next || !PC || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay() || Picture.IsPending()) return false;
			auto* Moods = World->GetSubsystem<UMapMood>();
			if (!Test.TestNotNull(TEXT("Map mood"), Moods) || !Test.TestNotNull(TEXT("Sun"), Sun(World))) return true;
			if (!bChecked)
			{
				bChecked = true;
				Test.TestTrue(TEXT("The sun casts shadows"), Sun(World)->CastShadows && Sun(World)->CastDynamicShadows);
				FindSpots(World, -Sun(World)->GetForwardVector(), Spots[0], Spots[1]);
				for (const FSpot& At : Spots)
				{
					Test.AddInfo(FString::Printf(TEXT("Spot %s at %s, caster at %.1f m, score %.2f"), At.Name, *At.Centre.ToCompactString(),
						At.Caster / 100., At.Score));
				}
				if (!Test.TestTrue(TEXT("A shadow edge to look at"), Spots[0].Score > 0. || Spots[1].Score > 0.) || !bScreens) return true;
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
				Camera->GetCameraComponent()->SetFieldOfView(80.f);
				PC->SetViewTarget(Camera.Get());
				SaveTruth(World);
				for (int32 Shadows : { 3, 2 })
				{
					SetQuality(Shadows);
					LogVariables(Shadows == 3 ? TEXT("Epic shadows") : TEXT("High"));
				}
				Spot = First();
				// The last extra capture of the sky light can come 14 seconds after the map starts.
				Next = Now + 16.;
				return false;
			}
			if (Variant >= UE_ARRAY_COUNT(Variants))
			{
				Test.TestTrue(TEXT("List of pictures saved"), FFileHelper::SaveStringArrayToFile(Lines,
					*(FPaths::ProjectSavedDir() / TEXT("CrashShadow/pictures.csv"))));
				return true;
			}
			const FSpot& At = Spots[Spot];
			const FString Name = FString::Printf(TEXT("%s_%s_%02d.png"), At.Name, Variants[Variant].Name, FMath::RoundToInt32(Distances[Stop] / 100.));
			switch (Step++)
			{
			case 0:
				if (Stop == 0 && Spot == First()) Begin(World, Moods);
				Camera->SetActorLocationAndRotation(At.Centre + At.Back * Distances[Stop], (-At.Back).Rotation());
				// Time for the light and the smoothing over frames to settle.
				Next = Now + (Stop == 0 ? 3. : 1.5);
				break;
			case 1:
			{
				// Corners of the square of ground in the picture, in the order of the truth: X first, then Y.
				FString Line = Name;
				for (const FVector2D Corner : { FVector2D(-1, -1), FVector2D(1, -1), FVector2D(1, 1), FVector2D(-1, 1) })
				{
					FVector2D Pixel = FVector2D::ZeroVector;
					Test.TestTrue(TEXT("Ground in view"), PC->ProjectWorldLocationToScreen(At.Centre + FVector(Corner * Half, 0.), Pixel));
					Line += FString::Printf(TEXT(",%.2f,%.2f"), Pixel.X, Pixel.Y);
				}
				Lines.Add(Line);
				Picture.Request(TEXT("CrashShadow/") + Name);
				break;
			}
			default:
				Step = 0;
				if (++Stop < UE_ARRAY_COUNT(Distances)) break;
				Stop = 0;
				if (++Spot < UE_ARRAY_COUNT(Spots) && Spots[Spot].Score > 0.) break;
				End();
				++Variant;
				Spot = First();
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
