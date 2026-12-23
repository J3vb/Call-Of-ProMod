#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Editor.h"
#include "Engine/World.h"
#include "Equipment/FieldBlast.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"

namespace FieldBlastTests
{
	constexpr float Moments[] = { .02f, .06f, .12f, .22f, .4f, .7f, 1.1f, 1.6f, 2.2f };

	class FSession final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("BlastScreens"));
		const double Deadline = FPlatformTime::Seconds() + 120.;
		TWeakObjectPtr<AFieldBlast> Blast;
		FPlayViewportCapture Shot;
		const FieldBlast::FKind& Kind;
		UClass* const Class;
		double Next = 0.;
		int32 Step = 0;
		int32 Moment = 0;

		/** Reading the picture waits for the graphics card. */
		double Measure(UWorld& World)
		{
			FViewport* Viewport = World.GetGameViewport()->Viewport;
			TArray<double> Times;
			TArray<FColor> Pixels;
			World.SendAllEndOfFrameUpdates();
			for (int32 I = -3; I < 15; ++I)
			{
				const double Start = FPlatformTime::Seconds();
				Viewport->Draw(false);
				Viewport->ReadPixels(Pixels);
				if (I >= 0) Times.Add((FPlatformTime::Seconds() - Start) * 1000.);
			}
			Times.Sort();
			return Times[Times.Num() / 2];
		}

	public:
		FSession(FAutomationTestBase& InTest, const FieldBlast::FKind& InKind, UClass* InClass) : Test(InTest), Kind(InKind), Class(InClass) {}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Burst of a %s timed out at step %d"), Kind.Name, Step));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Pawn || !Pawn->HasActorBegunPlay() || World->GetTimeSeconds() < Next || Shot.IsPending()) return false;
			switch (Step)
			{
			case 0:
				if (PC->IsMoveInputIgnored())
				{
					PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, IE_Pressed, 1.f));
					PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, IE_Released, 0.f));
				}
				Next = World->GetTimeSeconds() + (bScreens ? 2.5 : .5);
				break;
			case 1:
			{
				// On the ground, seven metres ahead or before the first wall.
				FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldBlastTest), false, Pawn);
				const FVector Eye = Pawn->GetPawnViewLocation();
				const FVector Ahead = FRotator(0, PC->GetControlRotation().Yaw, 0).Vector();
				FHitResult Hit;
				const double Free = World->LineTraceSingleByChannel(Hit, Eye, Eye + Ahead * 900., ECC_Visibility, Query) ?
					FMath::Max(100., Hit.Distance - 200.) : 700.;
				const FVector Over = Eye + Ahead * Free;
				if (!Test.TestTrue(TEXT("Ground ahead"), World->LineTraceSingleByChannel(Hit, Over, Over - FVector(0, 0, 600),
					ECC_Visibility, Query))) return true;
				const FVector At = Hit.ImpactPoint + FVector(0, 0, 6);
				PC->SetControlRotation((At + FVector(0, 0, 110) - Eye).Rotation());
				Blast = World->SpawnActor<AFieldBlast>(Class, At, FRotator::ZeroRotator);
				if (!Test.TestTrue(TEXT("A burst waits unseen"), Blast.IsValid() && !Blast->IsLit())) return true;
				if (bScreens) Test.AddInfo(FString::Printf(TEXT("Without the burst: %.2f ms per frame"), Measure(*World)));
				const double Start = FPlatformTime::Seconds();
				Blast->Ignite(At);
				Test.AddInfo(FString::Printf(TEXT("Start of the burst: %.2f ms"), (FPlatformTime::Seconds() - Start) * 1000.));
				// The test sets the time from here.
				Blast->SetActorTickEnabled(false);
				TInlineComponentArray<UInstancedStaticMeshComponent*> Pieces(Blast.Get());
				int32 Count = 0;
				for (const auto* Part : Pieces) Count += Part->GetInstanceCount();
				Test.TestEqual(TEXT("All lumps and splinters"), Count, Kind.ShardCount + Kind.SparkCount);
				Test.TestNotNull(TEXT("A burnt spot on the ground"), Blast->FindComponentByClass<UDecalComponent>());
				const auto* Light = Blast->FindComponentByClass<UPointLightComponent>();
				Test.TestTrue(TEXT("Light at the start"), Light && Light->IsVisible() && Light->Intensity > 100.f);
				break;
			}
			case 2:
				if (!Test.TestTrue(TEXT("The burst stays"), Blast.IsValid())) return true;
				if (Moment < UE_ARRAY_COUNT(Moments))
				{
					const float Time = Moments[Moment++];
					Blast->Present(Time);
					if (bScreens)
					{
						// Both right after each other: the speed of the PC itself changes during the test.
						Blast->SetActorHiddenInGame(true);
						const double Without = Measure(*World);
						Blast->SetActorHiddenInGame(false);
						Test.AddInfo(FString::Printf(TEXT("%.2f s after the start: %.2f ms per frame, %.2f ms without the burst"),
							Time, Measure(*World), Without));
						Shot.Request(FString::Printf(TEXT("Blast/%s%d.png"), Kind.Name, Moment));
						Next = World->GetTimeSeconds() + .3;
					}
					return Test.HasAnyErrors();
				}
				Blast->Present(Kind.Seconds);
				for (const auto* Part : TInlineComponentArray<UPrimitiveComponent*>(Blast.Get()))
				{
					Test.TestFalse(TEXT("Nothing but the burnt spot after the end"), Part->IsVisible());
				}
				break;
			default:
				return true;
			}
			++Step;
			return Test.HasAnyErrors();
		}
	};
}

namespace FieldBlastTests
{
static bool Start(FAutomationTestBase& Test, const FieldBlast::FKind& Kind, UClass* Class)
{
	const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("BlastScreens"));
	if (bScreens && !Test.TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	if (!Test.TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
	P.EditorPlaySettings->SetPlayNumberOfClients(1);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 1600;
	P.EditorPlaySettings->NewWindowHeight = 900;
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(FieldBlastTests::FSession(Test, Kind, Class));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldBlastTest, "CallOfProMod.Field.Blast",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldBlastTest::RunTest(const FString& Parameters)
{
	using namespace FieldBlast;
	FRandomStream One(12), Two(12);
	bool bSame = true, bUp = true;
	for (int32 I = 0; I < 200; ++I)
	{
		const FFling A = I % 2 ? Shard(One, Frag) : Spark(One, Frag);
		const FFling B = I % 2 ? Shard(Two, Frag) : Spark(Two, Frag);
		bSame &= A.Velocity == B.Velocity && A.Size == B.Size && A.Life == B.Life;
		bUp &= A.Velocity.Z > 0. && A.Velocity.Size() < 2601. && A.Life > 0.f && A.Life <= Frag.Seconds;
	}
	TestTrue(TEXT("The same numbers give the same pieces"), bSame);
	TestTrue(TEXT("Every piece flies up and has an end"), bUp);
	TestTrue(TEXT("A piece lands"), FMath::IsNearlyEqual(Landing(980., 0.), 2., 1.e-6) && Landing(0., 490.) == 1. && Landing(500., 100.) > Landing(500., 0.));

	FVector Move;
	float Near = 0.f, Far = 0.f;
	bool bSmall = true;
	for (int32 I = 0; I < 120; ++I)
	{
		const double Age = I / 120.;
		Near = FMath::Max(Near, FMath::Abs(Shake(Frag, 200., Age, Move)));
		bSmall &= Move.GetAbsMax() <= 3.;
		Far = FMath::Max(Far, FMath::Abs(Shake(Frag, 1200., Age, Move)));
	}
	TestTrue(TEXT("The view shakes less with distance"), bSmall && Near > 1.f && Near <= 3.f && Far < Near * .5f && Far > 0.f);
	TestTrue(TEXT("No shake out of reach, before or after"), Shake(Frag, Frag.ShakeReach, .02, Move) == 0.f && Move.IsZero() &&
		Shake(Frag, 100., -1., Move) == 0.f && Shake(Frag, 100., 1., Move) == 0.f && Move.IsZero());

	return FieldBlastTests::Start(*this, Frag, AFieldBlast::StaticClass());
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldFlashBlastTest, "CallOfProMod.Field.FlashBlast",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldFlashBlastTest::RunTest(const FString& Parameters)
{
	return FieldBlastTests::Start(*this, FieldBlast::Flash, AFieldFlashBlast::StaticClass());
}

#endif
