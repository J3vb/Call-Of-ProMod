#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Audio/GameAudio.h"
#include "AudioDevice.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Editor.h"
#include "Engine/Engine.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "GameFramework/WorldSettings.h"
#include "GameMapsSettings.h"
#include "HAL/PlatformProcess.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Movement/ClassicMovementComponent.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"

namespace AudioNetworkTests
{
	// Match the floor's network name in the three transient worlds so simulated
	// proxies can resolve their movement base. Leave the actual level untouched.
	void AddLane(UWorld& World)
	{
		World.GetWorldSettings()->MaxUndilatedFrameTime = .05f;
		auto* Floor = NewObject<UBoxComponent>(World.GetWorldSettings(), TEXT("AudioTestLane"), RF_Transient);
		Floor->SetNetAddressable();
		Floor->SetMobility(EComponentMobility::Static);
		Floor->SetCanEverAffectNavigation(false);
		Floor->SetGenerateOverlapEvents(false);
		Floor->SetCollisionProfileName(TEXT("BlockAll"));
		Floor->InitBoxExtent(FVector(1500, 1000, 10));
		Floor->SetWorldLocation(FVector(0, 0, 3990));
		Floor->RegisterComponent();
	}

	ACharacter* Player(UWorld& World, int32 Id)
	{
		for (TActorIterator<ACharacter> It(&World); It; ++It)
		{
			if (It->GetPlayerState() && It->GetPlayerState()->GetPlayerId() == Id) return *It;
		}
		return nullptr;
	}

	struct FLevels
	{
		double Left = 0, Right = 0, Peak = 0, DifferenceEnergy = 0;
	};

	// The main submix is recorded before -MuteAudio clears the final output.
	FLevels Measure(FAutomationTestBase& Test, FAudioDevice& Device, const TCHAR* Label)
	{
		float Channels = 0, Rate = 0;
		const auto& PCM = Device.StopRecording(nullptr, Channels, Rate);
		FLevels Result;
		if (!Test.TestTrue(TEXT("Complete stereo buffer"), Channels == 2 && Rate == 48000 &&
			PCM.Num() >= 24000 && PCM.Num() % 2 == 0)) return Result;
		for (int32 I = 0; I < PCM.Num(); I += 2)
		{
			const double L = PCM[I], R = PCM[I + 1];
			Result.Left += L * L;
			Result.Right += R * R;
			if (I >= 2) Result.DifferenceEnergy += FMath::Square(R - PCM[I - 1]);
			Result.Peak = FMath::Max3(Result.Peak, FMath::Abs(L), FMath::Abs(R));
		}
		if (Result.Right > 0) Result.DifferenceEnergy /= Result.Right;
		Result.Left = FMath::Sqrt(Result.Left / (PCM.Num() / 2));
		Result.Right = FMath::Sqrt(Result.Right / (PCM.Num() / 2));
		Test.AddInfo(FString::Printf(TEXT("%s, %d stereo frames at %.0f Hz, RMS L %.7f R %.7f, peak %.7f"),
			Label, PCM.Num() / 2, Rate, Result.Left, Result.Right, Result.Peak));
		Test.TestTrue(TEXT("Finite samples with headroom"), FMath::IsFinite(Result.Left) &&
			FMath::IsFinite(Result.Right) && Result.Peak < 1.);
		return Result;
	}

	class FSession final : public IAutomationLatentCommand
	{
	public:
		FSession(FAutomationTestBase& InTest, bool bInCapture) : Test(InTest), bCapture(bInCapture) {}

		bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Audio PIE timed out in phase %d"), int32(Phase)));
				return true;
			}
			UWorld* Server = nullptr;
			TArray<APlayerController*> Clients;
			for (const auto& Context : GEditor->GetWorldContexts())
			{
				auto* World = Context.World();
				if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
				if (World->GetNetMode() == NM_DedicatedServer) Server = World;
				auto* PC = World->GetFirstPlayerController();
				if (World->GetNetMode() == NM_Client && PC && PC->IsLocalPlayerController() &&
					PC->PlayerState && PC->GetPawn() && PC->GetHUD()) Clients.Add(PC);
			}
			if (!Server || Server->GetNumPlayerControllers() != 2 || Clients.Num() != 2) return false;
			Clients.Sort([](const APlayerController& A, const APlayerController& B)
			{
				return A.PlayerState->GetPlayerId() < B.PlayerState->GetPlayerId();
			});
			const int32 Id = Clients[0]->PlayerState->GetPlayerId();
			auto* Owner = Clients[0]->GetWorld();
			auto* Listener = Clients[1]->GetWorld();
			auto* Runner = Player(*Owner, Id);
			auto* Proxy = Player(*Listener, Id);
			auto* Authority = Player(*Server, Id);
			auto* Observer = Player(*Server, Clients[1]->PlayerState->GetPlayerId());
			if (!Runner || !Proxy || !Authority || !Observer || !Runner->IsLocallyControlled()) return false;
			auto* Local = Owner->GetSubsystem<UGameAudio>();
			auto* Remote = Listener->GetSubsystem<UGameAudio>();
			auto* Dedicated = Server->GetSubsystem<UGameAudio>();
			if (!Test.TestTrue(TEXT("Listener worlds have audio"), Local && Remote && Local != Remote)) return true;
			if (Dedicated && (Dedicated->LocalSteps || Dedicated->RemoteSteps))
			{
				Test.AddError(TEXT("Dedicated server emitted footsteps"));
				return true;
			}
			auto Device = Listener->GetAudioDevice();
			if (bCapture && (!Device || !Device->IsNonRealtime() || !Owner->GetAudioDevice() ||
				!Owner->GetAudioDevice()->IsNonRealtime() || Device.GetDeviceID() == Owner->GetAudioDevice().GetDeviceID()))
			{
				Test.AddError(TEXT("Expected an isolated offline device for the observer"));
				return true;
			}
			if (bCapture)
			{
				// Without a viewport draw, mirror GameViewportClient's listener update.
				FVector Ear, Front, Right;
				Clients[1]->GetAudioListenerPosition(Ear, Front, Right);
				FTransform Pose(FRotationMatrix::MakeFromXY(Front, Right));
				Pose.SetTranslation(Ear);
				Device->SetListener(Listener, 0, Pose, Listener->GetDeltaSeconds());
			}
			const double Now = Server->GetTimeSeconds();
			const FVector Start(-450, 350, 4100);
			const FVector EarBase(0, 0, 4100);
			switch (Phase)
			{
			case EPhase::Join:
				Local->bMuteAmbienceForTest = Remote->bMuteAmbienceForTest = true;
				for (auto* World : {Server, Owner, Listener}) AddLane(*World);
				Test.TestTrue(TEXT("Place walker"), Authority->TeleportTo(Start, FRotator::ZeroRotator));
				Test.TestTrue(TEXT("Place observer"), Observer->TeleportTo(EarBase, FRotator::ZeroRotator));
				Clients[1]->SetControlRotation(FRotator::ZeroRotator);
				// Competitive player capsules block shots. They must not block their own audio.
				Proxy->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
				CastChecked<ACharacter>(Clients[1]->GetPawn())->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
				Phase = EPhase::Settle;
				Since = Now;
				break;
			case EPhase::Settle:
				if (Now - Since < 1. || !Runner->GetActorLocation().Equals(Start, 15.) ||
					!Proxy->GetActorLocation().Equals(Start, 15.) ||
					!Clients[1]->GetPawn()->GetActorLocation().Equals(EarBase, 15.) ||
					!Runner->GetCharacterMovement()->IsMovingOnGround()) return false;
				Test.TestTrue(TEXT("Observer sees simulated proxy"), Proxy->GetLocalRole() == ROLE_SimulatedProxy);
				Test.TestTrue(TEXT("Joining and positioning emit no steps"), Local->RemoteSteps == 0 &&
					Local->LocalSteps == 0 && Remote->RemoteSteps == 0 && Remote->LocalSteps == 0);
#if DO_ENABLE_NET_TEST
				{
					FPacketSimulationSettings Lag;
					Lag.PktLag = 35;
					Lag.PktLoss = 2;
					Server->GetNetDriver()->SetPacketSimulationSettings(Lag);
					Test.AddInfo(TEXT("Dedicated server and two PIE clients with 35 ms outgoing delay and 2% loss"));
				}
#endif
				if (bCapture) Device->StartRecording(nullptr, 4.f);
				Phase = EPhase::Walk;
				break;
			case EPhase::Walk:
				// Only the owning client supplies movement. Neither replica is driven by the test.
				if (Runner->GetActorLocation().X < Start.X + 900.)
				{
					Runner->AddMovementInput(FVector::ForwardVector);
					return false;
				}
				Phase = EPhase::Brake;
				break;
			case EPhase::Brake:
				if (Runner->GetVelocity().Size2D() > 1 || Proxy->GetVelocity().Size2D() > 1 ||
					Authority->GetActorLocation().X < Start.X + 850. ||
					!Proxy->GetActorLocation().Equals(Authority->GetActorLocation(), 15.)) return false;
				Since = Now;
				Phase = EPhase::Drain;
				break;
			case EPhase::Drain:
				if (Now - Since < .8) return false;
				Contacts = Remote->RemoteSteps;
				OwnContacts = Local->LocalSteps;
				Test.AddInfo(FString::Printf(TEXT("Walked %.1f cm, owner %d contacts, observer %d"),
					Proxy->GetActorLocation().X - Start.X, OwnContacts, Contacts));
				// At 163 cm per footfall this path spans 5.5 contacts. Allow a boundary
				// at either end, but never a second stream from prediction or replay.
				Test.TestTrue(TEXT("One cadence on owner and observer"), Contacts >= 4 && Contacts <= 7 &&
					OwnContacts >= 5 && OwnContacts <= 7 && FMath::Abs(OwnContacts - Contacts) <= 1);
				Test.TestTrue(TEXT("No mirrored roles"), Local->RemoteSteps == 0 && Remote->LocalSteps == 0);
				if (bCapture)
				{
					const auto Walk = Measure(Test, *Device, TEXT("Remote walk"));
					Test.TestTrue(TEXT("Observer hears movement to the right"), Walk.Right > .00001 && Walk.Right > Walk.Left);
					BeginCapture(*Device);
				}
				Since = Now;
				Phase = EPhase::Still;
				break;
			case EPhase::Still:
				if (Now - Since < 1. || (bCapture && Device->GetAudioClock() - Clock < .5)) return false;
				Test.TestTrue(TEXT("Standing still produces no additional contacts"), OwnContacts == Local->LocalSteps &&
					Contacts == Remote->RemoteSteps && !Local->RemoteSteps && !Remote->LocalSteps);
				if (bCapture) Test.TestTrue(TEXT("Silence after settling"),
					Measure(Test, *Device, TEXT("Stationary")).Peak < .00001);
				Clients[0]->SetControlRotation(FRotator(0,180,0));
				Phase = EPhase::Gait;
				if (bCapture) BeginCapture(*Device);
				break;
			case EPhase::Gait:
			{
				// Return towards the listener, then stay within the 6 m soft radius.
				auto* Move = CastChecked<UClassicMovementComponent>(Runner->GetCharacterMovement());
				Move->SetSprintHeld(Gait == 0);
				Move->SetLowStance(Gait == 1, Gait == 2);
				const double Direction = Gait == 1 ? 1. : -1.;
				const double End[] = {-300., 180., -180.};
				if ((End[Gait] - Runner->GetActorLocation().X) * Direction > 0)
				{
					Runner->AddMovementInput(FVector(Direction,0,0));
					return false;
				}
				Since = Now;
				Phase = EPhase::Rest;
				break;
			}
			case EPhase::Rest:
			{
				if (Now - Since < .85 || Proxy->GetVelocity().Size2D() > 1.) return false;
				// Releasing forward input before the final braking contact can turn it into a walk.
				const TCHAR* Expected[] = { TEXT("Movement.Concrete.Sprint"), TEXT("Movement.Concrete.Soft"), TEXT("Movement.Stance.Crawl") };
				const int32 Matched = Remote->RemoteContacts.FindRef(Expected[Gait]);
				const int32 Total = Remote->RemoteSteps - Contacts;
				Test.AddInfo(FString::Printf(TEXT("Observer %s, %d of %d contacts"), Expected[Gait], Matched, Total));
				Test.TestTrue(TEXT("Observer resolves the replicated gait"), Matched >= 2 && Matched >= Total - 1);
				Remote->RemoteContacts.Reset();
				Contacts = Remote->RemoteSteps;
				if (bCapture)
				{
					const auto Moving = Measure(Test, *Device, Expected[Gait]);
					Test.TestTrue(TEXT("Gait audible from the correct side"), Moving.Right > .000001 && Moving.Right > Moving.Left);
					BeginCapture(*Device);
				}
				Phase = ++Gait == 3 ? EPhase::Prone : EPhase::Gait;
				Since = Now;
				break;
			}
			case EPhase::Prone:
				if (Now - Since < 1.) return false;
				Test.TestTrue(TEXT("Prone at rest stays silent"), Contacts == Remote->RemoteSteps);
				if (!bCapture) return true;
				Test.TestTrue(TEXT("No prone loop"), Measure(Test, *Device, TEXT("Prone still")).Peak < .00001);
				Phase = EPhase::Probe;
				break;
			case EPhase::Probe:
				if (Device->GetAudioClock() - Clock < .6) return false;
				CheckProbe(Measure(Test, *Device, Labels[Probe]));
				if (++Probe == int32(UE_ARRAY_COUNT(Labels))) return true;
				break;
			}
			if (Phase == EPhase::Probe)
			{
				FVector Ear, Front, Right;
				Clients[1]->GetAudioListenerPosition(Ear, Front, Right);
				BeginCapture(*Device);
				if (Probe == 0)
				{
					using ProMod::FieldAudio::EProfile;
					Test.TestFalse(TEXT("Beyond 32 m"), Remote->ProbeStep(Ear + FVector(0, 3201, 0)));
					Test.TestFalse(TEXT("Beyond 22 m"), Remote->ProbeStep(Ear + FVector(0, 2201, 0), EProfile::Step));
					Test.TestFalse(TEXT("Beyond 6 m"), Remote->ProbeStep(Ear + FVector(0, 601, 0), EProfile::Soft));
				}
				if (Probe == 4)
				{
					auto* Wall = NewObject<UBoxComponent>(Listener->GetWorldSettings(), NAME_None, RF_Transient);
					Wall->InitBoxExtent(FVector(80, 8, 80));
					Wall->SetCanEverAffectNavigation(false);
					Wall->SetGenerateOverlapEvents(false);
					Wall->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
					Wall->SetCollisionResponseToAllChannels(ECR_Ignore);
					Wall->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
					Wall->SetWorldLocation(Ear + FVector(0,100,0));
					Wall->RegisterComponent();
				}
				const int32 Voices[] = {1, 1, 4, 10, 1};
				for (int32 I = 0; I < Voices[Probe]; ++I)
				{
					Test.TestTrue(TEXT("Accepted mono sprint contact"), Remote->ProbeStep(Ear + FVector(0, Probe ? 200 : -200, 0)));
				}
			}
			return Test.HasAnyErrors();
		}

	private:
		void BeginCapture(FAudioDevice& Device)
		{
			Device.StartRecording(nullptr, 1.f);
			Clock = Device.GetAudioClock();
		}

		void CheckProbe(const FLevels& Levels)
		{
			if (Probe == 0) Test.TestTrue(TEXT("Left source"), Levels.Left > .00001 && Levels.Left > 2 * Levels.Right);
			else Test.TestTrue(TEXT("Right source"), Levels.Right > .00001 && Levels.Right > 2 * Levels.Left);
			if (Probe == 1)
			{
				SinglePeak = Levels.Peak;
				OpenDifference = Levels.DifferenceEnergy;
			}
			if (Probe == 4)
			{
				Test.TestTrue(TEXT("Cover reduces the same contact"), Levels.Peak < .55 * SinglePeak);
				Test.TestTrue(TEXT("Cover rolls off high frequencies"), Levels.DifferenceEnergy < OpenDifference * .9);
			}
			else if (Probe >= 2)
			{
				Test.TestTrue(TEXT("Simultaneous voices share four contacts of headroom"),
					Levels.Peak > 3 * SinglePeak && Levels.Peak < 4.5 * SinglePeak);
			}
		}

		enum class EPhase { Join, Settle, Walk, Brake, Drain, Still, Gait, Rest, Prone, Probe };
		EPhase Phase = EPhase::Join;
		FAutomationTestBase& Test;
		const bool bCapture;
		const double Deadline = FPlatformTime::Seconds() + 90;
		double Since = 0, Clock = 0, SinglePeak = 0, OpenDifference = 0;
		int32 Contacts = 0, OwnContacts = 0, Probe = 0, Gait = 0;
		const TCHAR* Labels[5] = {TEXT("Left"), TEXT("Right"), TEXT("Four aligned"), TEXT("Ten aligned"), TEXT("Behind cover")};
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGameAudioNetworkTest, "CallOfProMod.Audio.Network",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGameAudioNetworkTest::RunTest(const FString& Parameters)
{
	const UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Open the default map and stop PIE first"),
		!GEditor->PlayWorld && World && World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap())) return false;
	const bool bCapture = FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio"));
	if (bCapture && !TestTrue(TEXT("Offline capture requires -MuteAudio and an enabled mixer"),
		FParse::Param(FCommandLine::Get(), TEXT("MuteAudio")) && GEngine->UseSound())) return false;
	FRequestPlaySessionParams P;
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(2);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(uint16(20000 + FPlatformProcess::GetCurrentProcessId() % 20000));
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->EnableGameSound = bCapture;
	P.EditorPlaySettings->SoloAudioInFirstPIEClient = false;
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(AudioNetworkTests::FSession(*this, bCapture));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
