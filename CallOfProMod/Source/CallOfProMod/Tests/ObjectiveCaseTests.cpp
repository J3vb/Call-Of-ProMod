#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "Objective/ObjectiveCase.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"

namespace ObjectiveDemo
{
	struct FCue
	{
		const TCHAR* Shot;
		int32 Frames;
		float Progress;
		bool bDefusing;
		bool bArmed;
		int32 Seconds;
		int32 Pad;
	};

	// Director's samples, independent of any playable match durations.
	constexpr FCue Cues[] = {
		{TEXT("01_Idle"),          18, 0.f,  false, false, -1, -1},
		{TEXT("02_Press"),         18, .12f, false, false, -1,  6},
		{TEXT("03_Travel"),        14, .325f,false, false, -1, -1},
		{TEXT("04_Interrupted"),   21, 0.f,  false, false, -1, -1},
		{TEXT("05_Plant"),         52, .53f, false, false, -1,  3},
		{TEXT("06_LastPad"),       36, .94f, false, false, -1,  4},
		{TEXT("07_Armed"),         23, 0.f,  false, true,  32, -1},
		{TEXT("08_Reverse"),       18, .12f, true,  true,  31,  4},
		{TEXT("09_Interrupted"),   17, 0.f,  false, true,  30, -1},
		{TEXT("10_Defuse"),        53, .53f, true,  true,  28,  3},
		{TEXT("11_LastPad"),       36, .94f, true,  true,  27,  6},
		{TEXT("12_Safe"),          26, 1.f,  true,  false, -1, -1},
		{TEXT("13_Reset"),         21, 0.f,  false, false, -1, -1}
	};

	class FTimeline final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		FPlayViewportCapture Capture;
		const bool bScreens = FParse::Param(FCommandLine::Get(),TEXT("CaseScreens"));
		const bool bReel = FParse::Param(FCommandLine::Get(),TEXT("CaseReel"));
		const double Deadline = FPlatformTime::Seconds() + (bReel ? 600 : 90);
		TWeakObjectPtr<AObjectiveCase> Case;
		FTransform Stage;
		int32 Step = 0;
		int32 Frame = 0;
		int32 File = 0;
		double WaitUntil = 0;

		UStaticMeshComponent* Part(FName Name)
		{
			return Cast<UStaticMeshComponent>(Case->GetDefaultSubobjectByName(Name));
		}

		bool Start(UWorld& World, APlayerController& PC)
		{
			APawn* Pawn = PC.GetPawn();
			const FVector Start = Pawn->GetActorLocation() + Pawn->GetActorForwardVector()*190;
			FHitResult Hit;
			if (!Test.TestTrue(TEXT("Training floor"), World.LineTraceSingleByChannel(Hit, Start,
				Start-FVector(0,0,300), ECC_Visibility, FCollisionQueryParams(NAME_None,false,Pawn)))) return false;
			Stage = FTransform(FRotator(0,27,0), Hit.ImpactPoint);
			Case = World.SpawnActor<AObjectiveCase>(AObjectiveCase::StaticClass(),Stage);
			if (!Test.TestNotNull(TEXT("Local case"),Case.Get())) return false;
			Test.TestFalse(TEXT("Presentation stays local"), Case->GetIsReplicated());
			TInlineComponentArray<UStaticMeshComponent*> Parts(Case.Get());
			Test.TestEqual(TEXT("All mesh parts present"),Parts.Num(),14);
			for (auto* Mesh : Parts)
			{
				Test.TestNotNull(Mesh->GetName(),Mesh->GetStaticMesh().Get());
				Test.TestTrue(TEXT("No interaction physics"),Mesh->GetCollisionEnabled()==ECollisionEnabled::NoCollision);
			}
			if (Test.HasAnyErrors()) return false;
			if (auto* HUD = PC.GetHUD()) HUD->bShowHUD = false;
			Pawn->SetActorHiddenInGame(true);
			const FVector Eye = Stage.TransformPosition(FVector(-54,-11,53));
			const FVector Look = Stage.TransformPosition(FVector(1,0,12));
			auto* Camera = World.SpawnActor<ACameraActor>(Eye, (Look-Eye).Rotation());
			if (!Test.TestNotNull(TEXT("Case camera"),Camera)) return false;
			auto* Lens = Camera->GetCameraComponent();
			Lens->SetConstraintAspectRatio(false);
			Lens->SetAspectRatio(1.5f);
			Lens->bOverrideAspectRatioAxisConstraint = true;
			Lens->AspectRatioAxisConstraint = AspectRatio_MaintainYFOV;
			Lens->SetFieldOfView(60.f);
			Lens->PostProcessSettings.bOverride_MotionBlurAmount = true;
			Lens->PostProcessSettings.MotionBlurAmount = 0.f;
			PC.SetViewTarget(Camera);
			return true;
		}

		void Check(const FCue& Cue)
		{
			const bool bOpen = Cue.bArmed || Cue.Progress > 0.f;
			const bool bHand = Cue.Progress > 0.f && Cue.Progress < 1.f;
			const FCaseReadout View = Case->GetReadout();
			const TCHAR* Expected = !bOpen ? TEXT("IDLE") : !bHand ? (Cue.bArmed ? TEXT("ARMED") : TEXT("SAFE"))
				: Cue.bDefusing ? TEXT("DEFUSE") : TEXT("PLANT");
			Test.TestEqual(TEXT("Panel status"),FString(View.Label),FString(Expected));
			if (Cue.Progress == .53f) Test.TestEqual(TEXT("Exact percentage"),View.Percent,53);
			if (!bHand) Test.TestEqual(TEXT("Settled percentage"),View.Percent,bOpen ? 100 : 0);
			Test.TestEqual(TEXT("Match time rounds up"),View.Seconds,Cue.Seconds);
			Test.TestTrue(TEXT("Root fixed"),Stage.Equals(Case->GetActorTransform()));
			Test.TestTrue(TEXT("Lid angle"),Part(TEXT("Lid"))->GetRelativeTransform().GetRotation().Equals(
				FRotator(bOpen ? -114 : 0,0,0).Quaternion(),.0001));
			Test.TestEqual(TEXT("Hand visibility"),Part(TEXT("Glove"))->IsVisible(),bHand);
			const auto* Tip = Part(TEXT("Fingertip"));
			const FVector Contact = Stage.InverseTransformPosition(Tip->GetComponentTransform().TransformPosition(FVector(3.5,0,-2.4)));
			for (int32 I=0; I<9; ++I)
			{
				const auto* Key = Part(*FString::Printf(TEXT("Pad%d"),I));
				const FVector At = Key->GetRelativeLocation();
				Test.TestTrue(TEXT("Only touched pad travels"),FMath::IsNearlyEqual(At.Z,I==Cue.Pad ? 5.44 : 5.7,.01));
				if (!bOpen) Test.TestTrue(TEXT("Closed panel clears cap"),At.Z + 1.01 < 6.81);
				if (I==Cue.Pad) Test.TestTrue(TEXT("Tip meets pressed pad"),Contact.Equals(At+FVector(0,0,1.01),.02));
			}
			if (bHand && Cue.Pad < 0) Test.TestTrue(TEXT("Knuckles lift tip clear"),Contact.Z > 8.);
			Test.AddInfo(FString::Printf(TEXT("%s progress %.3f, pad %d, tip Z %.2f"),Cue.Shot,Cue.Progress,Cue.Pad,Contact.Z));
		}

	public:
		explicit FTimeline(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (Now > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Case cue %d timed out. Pending %s"),Step,*Capture.PendingPath()));
				return true;
			}
			if (Now < WaitUntil) return false;
			if (Capture.IsPending())
			{
				// Offscreen PIE can stop painting the window while other editors are active.
				auto* Game = GEditor->PlayWorld ? GEditor->PlayWorld->GetGameViewport() : nullptr;
				if (Game && Game->Viewport) Game->Viewport->Draw(false);
				return false;
			}
			if (Step >= UE_ARRAY_COUNT(Cues)) return true;
			if (!Case.IsValid())
			{
				UWorld* World = GEditor->PlayWorld;
				auto* PC = World ? World->GetFirstPlayerController() : nullptr;
				if (!PC || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay() || !PC->GetHUD()) return false;
				if (!Start(*World,*PC)) return true;
				WaitUntil = Now + (bScreens || bReel ? 2. : .1);
				return false;
			}

			const auto& Cue = Cues[Step];
			const float Previous = Step ? Cues[Step-1].Progress : 0.f;
			if (bReel || Frame == 0)
			{
				++Frame;
				const float Target = bReel && Cue.Progress > 0.f && Cue.Progress < 1.f
					? FMath::Lerp(Previous,Cue.Progress,float(Frame)/Cue.Frames) : Cue.Progress;
				Case->SetPresentation(Target,Cue.bDefusing,Cue.bArmed);
				Case->SetRemainingSeconds(Cue.Seconds-.25f);
				if (bReel)
				{
					// Advance the cosmetic easing by one film frame regardless of PNG write latency.
					Case->SetActorTickEnabled(false);
					Case->Tick(1.f/24.f);
					Capture.Request(FString::Printf(TEXT("ObjectiveCase/Frames/%04d.png"),File++));
					if (Frame < Cue.Frames) return false;
				}
				else return false;
			}
			if (!bReel && Case->IsActorTickEnabled()) return false;
			Check(Cue);
			if (bScreens) Capture.Request(FString::Printf(TEXT("ObjectiveCase/%s.png"),Cue.Shot));
			Frame = 0;
			++Step;
			WaitUntil = Now + (bScreens ? .35 : 0.);
			return false;
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FObjectiveCaseTest, "CallOfProMod.Objective.Case",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FObjectiveCaseTest::RunTest(const FString& Parameters)
{
	const bool bScreens = FParse::Param(FCommandLine::Get(),TEXT("CaseScreens"));
	const bool bReel = FParse::Param(FCommandLine::Get(),TEXT("CaseReel"));
	if (!TestTrue(TEXT("Select one capture mode with rendering enabled"),
		!(bScreens && bReel) && (!(bScreens || bReel) || FApp::CanEverRender()))) return false;
	UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Open Training and stop PIE before running this demo"),!GEditor->PlayWorld &&
		World && World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap())) return false;

	FRequestPlaySessionParams P;
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
	P.EditorPlaySettings->SetPlayNumberOfClients(1);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = bReel ? 1200 : 1620;
	P.EditorPlaySettings->NewWindowHeight = bReel ? 800 : 1080;
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(ObjectiveDemo::FTimeline(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
#endif
