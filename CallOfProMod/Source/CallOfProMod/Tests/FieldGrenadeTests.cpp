#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Editor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldBlast.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "Equipment/FieldHealthComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "InputKeyEventArgs.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/OwnLoadoutChoice.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"

namespace FieldGrenadeTests
{
	// A temporary lane high above the level keeps the bounce and sight lines
	// independent of map art. Only the server sees the collision fixtures.
	AActor* Block(UWorld& World, FVector Center, FVector Extent)
	{
		auto* Actor = World.SpawnActor<AActor>();
		if (!Actor) return nullptr;
		auto* Box = NewObject<UBoxComponent>(Actor);
		Actor->SetRootComponent(Box);
		Box->InitBoxExtent(Extent);
		Box->SetWorldLocation(Center);
		Box->SetCanEverAffectNavigation(false);
		Box->SetGenerateOverlapEvents(false);
		Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Box->SetCollisionObjectType(ECC_WorldStatic);
		Box->SetCollisionResponseToAllChannels(ECR_Block);
		Box->RegisterComponent();
		return Actor;
	}

	void Tap(APlayerController* PC, FKey Key)
	{
		if (const auto* HUD = Cast<AProModHUD>(PC->GetHUD())) Key = HUD->GetDesktopControls().KeyForAction(Key);
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
	}

	UFieldGrenadeComponent* Gear(APlayerController* PC)
	{
		return PC && PC->GetPawn() ? PC->GetPawn()->FindComponentByClass<UFieldGrenadeComponent>() : nullptr;
	}

	class FSession final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		const double Deadline = FPlatformTime::Seconds() + 90.;
		TWeakObjectPtr<AActor> Wall;
		int32 Step = 0;
		double Next = 0.;
		bool bObservedFlight = false;
		bool bObservedBounce = false;
		bool bKillMarked = false;

		/** Each player sees one burst of this kind and the server draws none. */
		template<class T>
		void CountBursts(UWorld* Server, APlayerController* const (&Clients)[2])
		{
			if (!FApp::CanEverRender()) return;
			for (UWorld* World : { Server, Clients[0]->GetWorld(), Clients[1]->GetWorld() })
			{
				int32 Lit = 0;
				for (TActorIterator<T> It(World); It; ++It) Lit += It->GetClass() == T::StaticClass() && It->IsLit();
				Test.TestEqual(FString::Printf(TEXT("Bursts of %s drawn"), *T::StaticClass()->GetName()), Lit, World == Server ? 0 : 1);
			}
		}

	public:
		explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Grenade duel timed out at step %d"), Step));
				return true;
			}
			UWorld* Server = nullptr;
			APlayerController* Clients[2] = {};
			APlayerController* Owners[2] = {};
			for (const auto& Context : GEditor->GetWorldContexts())
			{
				auto* World = Context.World();
				if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
				if (World->GetNetMode() == NM_DedicatedServer) Server = World;
				if (World->GetNetMode() != NM_Client) continue;
				auto* PC = World->GetFirstPlayerController();
				const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
				if (!PS || (PS->Slot != 1 && PS->Slot != 6)) continue;
				ChooseOwnLoadout(*PC);
				Clients[PS->Slot == 1 ? 0 : 1] = PC;
			}
			if (!Server || !Clients[0] || !Clients[1]) return false;
			// The marker fades within half a second, so look at every frame, also while a step waits.
			if (const auto* Combat = Clients[1]->GetPawn() ? Clients[1]->GetPawn()->FindComponentByClass<USearchDestroyCombat>() : nullptr)
				bKillMarked |= Combat->GetHitFeedback() > 0.f && Combat->IsHitKill();
			if (Server->GetTimeSeconds() < Next) return false;
			for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
			{
				auto* PC = It->Get();
				const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
				if (PS && (PS->Slot == 1 || PS->Slot == 6)) Owners[PS->Slot == 1 ? 0 : 1] = PC;
			}
			const double Now = Server->GetTimeSeconds();
			const auto* State = Server->GetGameState<ASearchDestroyGameState>();
			if (!State || !Owners[0] || !Owners[1] || !Gear(Owners[1]) || !Gear(Clients[1])) return false;
			if (Step < 6 && (!Gear(Owners[0]) || !Gear(Clients[0]))) return false;
			switch (Step)
			{
			case 0:
				if (State->Snapshot().Phase != ProMod::EMatchPhase::Live) return false;
				Test.TestTrue(TEXT("Duel mode"), State->Mode == EFieldMode::Duel);
				Server->GetWorldSettings()->MaxUndilatedFrameTime = .05f;
				if (!Test.TestNotNull(TEXT("Floor"), Block(*Server, FVector(200, 0, 2980), FVector(900, 600, 20)))) return true;
				Wall = Block(*Server, FVector(205, 0, 3160), FVector(12, 300, 160));
				if (!Test.TestTrue(TEXT("Cover"), Wall.IsValid())) return true;
				for (int32 I = 0; I < 2; ++I)
				{
					auto* Pawn = CastChecked<ACharacter>(Owners[I]->GetPawn().Get());
					Pawn->GetCharacterMovement()->DisableMovement();
					const FVector Center(I * 410, 0, 3100);
					const FRotator Rotation(-69, I == 0 ? 0 : 180, 0);
					Pawn->SetActorLocation(Center, false, nullptr, ETeleportType::TeleportPhysics);
					Owners[I]->SetControlRotation(Rotation);
					Owners[I]->ClientSetLocation(Center, Rotation);
					Clients[I]->SetControlRotation(Rotation);
					Test.TestTrue(TEXT("New life has both charges"), Gear(Clients[I])->GetFragCount() && Gear(Clients[I])->GetFlashCount());
				}
				Next = Now + .45;
				break;
			case 1:
				Tap(Clients[0], EKeys::Five);
				Tap(Clients[0], EKeys::Five);
				Tap(Clients[0], EKeys::Four);
				break;
			case 2:
			{
				int32 Count = 0;
				for (TActorIterator<AFieldGrenade> It(Server); It; ++It)
				{
					++Count;
					bObservedBounce |= It->GetVelocity().Z > 100.;
					Test.TestTrue(TEXT("Server spawns the correct throw"), !It->IsFrag() && It->GetInstigator() == Owners[0]->GetPawn());
				}
				if (Count > 1)
				{
					Test.AddError(TEXT("Duplicate or simultaneous grenade accepted"));
					return true;
				}
				bObservedFlight |= bool(TActorIterator<AFieldGrenade>(Clients[1]->GetWorld()));
				if (Gear(Clients[0])->GetFlashAlpha() < 1.f) return Test.HasAnyErrors();
				Test.TestTrue(TEXT("Remote flight and server bounce"), bObservedFlight && bObservedBounce);
				Test.TestTrue(TEXT("Only one charge consumed"), !Gear(Clients[0])->GetFlashCount() && Gear(Clients[0])->GetFragCount());
				Test.TestTrue(TEXT("Wall blocks the other player's flash"), Gear(Clients[1])->GetFlashAlpha() == 0.f);
				Next = Now + FieldGrenadeTuning::FlashLongest + .2;
				break;
			}
			case 3:
				CountBursts<AFieldFlashBlast>(Server, Clients);
				Test.TestTrue(TEXT("Flash dissipates"), Gear(Clients[0])->GetFlashAlpha() == 0.f);
				Test.TestTrue(TEXT("No delayed wash behind cover"), Gear(Clients[1])->GetFlashAlpha() == 0.f);
				if (!Test.TestTrue(TEXT("Cover must persist"), Wall.IsValid())) return true;
				Wall->Destroy();
				Tap(Clients[1], EKeys::Five);
				break;
			case 4:
				if (Gear(Clients[0])->GetFlashAlpha() < .5f) return false;
				Test.TestTrue(TEXT("Clear lane reaches opponent"), !Gear(Clients[1])->GetFlashCount());
				Tap(Clients[1], EKeys::Four);
				break;
			case 5:
				if (Gear(Owners[1])->GetFragCount()) return false;
				Next = Now + .8;
				break;
			case 6:
				Test.TestFalse(TEXT("No marker for a flash or before the fuse"), bKillMarked);
				if (!Test.TestTrue(TEXT("Opponent is still alive before fuse"), Gear(Owners[0]) && Gear(Clients[0]))) return true;
				Tap(Clients[0], EKeys::Four);
				break;
			case 7:
				if (!Test.TestNotNull(TEXT("Late throw belongs to the first life"), Gear(Owners[0]))) return true;
				if (Gear(Owners[0])->GetFragCount()) return false;
				break;
			case 8:
				if (Owners[0]->GetPawn()) return false;
				Test.TestTrue(TEXT("One frag elimination for the correct player"), State->Snapshot().OrangeScore == 1);
				Next = Now + 1.3;
				break;
			case 9:
			{
				const auto* Health = Owners[1]->GetPawn()->FindComponentByClass<UFieldHealthComponent>();
				Test.TestTrue(TEXT("A frag kill marks the crosshair of the thrower"), bKillMarked);
				Test.TestTrue(TEXT("Late throw cannot damage after owner dies"), Health && Health->GetHealth() == 100.f);
				// The late throw never burst.
				CountBursts<AFieldBlast>(Server, Clients);
				Test.TestTrue(TEXT("No refill during a match life"), !Gear(Clients[1])->GetFragCount() && !Gear(Clients[1])->GetFlashCount());
				break;
			}
			default:
				if (!Gear(Clients[0]) || !Gear(Owners[0])) return false;
				Test.TestTrue(TEXT("Fresh charges on respawn"), Gear(Clients[0])->GetFragCount() && Gear(Clients[0])->GetFlashCount());
				Test.TestTrue(TEXT("Surviving player stays out of charges"), !Gear(Owners[1])->GetFragCount() && !Gear(Owners[1])->GetFlashCount());
				Test.AddInfo(TEXT("Dedicated Wawa duel: flight, cover, fade, open flash, frag score and lifetime validated"));
				return true;
			}
			++Step;
			return Test.HasAnyErrors();
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldGrenadeTest, "CallOfProMod.Field.Grenades",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldGrenadeTest::RunTest(const FString& Parameters)
{
	using namespace FieldGrenadeTuning;
	TestTrue(TEXT("Frag damage is bounded and falls off"), Damage(0.f) == 130.f && Damage(300.f) > Damage(450.f) &&
		Damage(450.f) > 0.f && Damage(FragRange) == 0.f && Damage(-1.f) == 0.f);
	TestTrue(TEXT("ProMod frag runs from 270 to 67.5 over 256 inches"), Damage(0.f, true) == 270.f &&
		Damage(325.12f, true) == 169.f && Damage(650.f, true) == 68.f && Damage(650.24f, true) == 0.f && Damage(-1.f, true) == 0.f);
	TestTrue(TEXT("A flash is full nearby and at least half when looking away"), Exposure(500.f, 1.f) == 1.f &&
		Exposure(500.f, -1.f) == .5f && Exposure(1270.f, 1.f) == .5f && Exposure(FlashRange, 1.f) == 0.f && Exposure(-1.f, 1.f) == 0.f);
	TestTrue(TEXT("A flash first hides everything"), Fade(1.f, 0.f) == 1.f && Fade(1.f, 2.9f) == 1.f && Fade(.1f, .2f) == 1.f);
	TestTrue(TEXT("A weak flash is shorter, not paler"), FlashSeconds(1.f) == 6.f && Fade(.5f, 1.4f) == 1.f &&
		Fade(.5f, 2.9f) > 0.f && Fade(.5f, 3.f) == 0.f && Fade(1.f, 5.9f) > 0.f && Fade(1.f, 6.f) == 0.f);
	for (const int32 Rate : { 60, 90, 144, 240 })
	{
		const double Dt = 1. / Rate;
		FGlide Glide;
		Glide.Reset(FVector::ZeroVector);
		FVector Sent = FVector::ZeroVector, Drawn = FVector::ZeroVector;
		double NextSend = 0.;
		bool bEven = true, bNear = true;
		for (int32 Frame = 1; Frame <= Rate; ++Frame)
		{
			const double Time = Frame * Dt;
			const FVector Real(MatchRules.Speed * Time, 0., 0.);
			if (Time >= NextSend)
			{
				Sent = Real;
				NextSend += 1. / 45.;
			}
			const FVector Next = Glide.Step(Sent, Dt);
			if (Time > .2)
			{
				bEven &= FMath::Abs((Next.X - Drawn.X) / (MatchRules.Speed * Dt) - 1.) < .05;
				bNear &= Real.X - Next.X < MatchRules.Speed * .05;
			}
			Drawn = Next;
		}
		TestTrue(TEXT("A client draws an even flight close behind the server"), bEven && bNear);
		for (int32 Frame = 0; Frame < Rate; ++Frame) Drawn = Glide.Step(Sent, Dt);
		TestTrue(TEXT("The drawing comes to rest on the grenade"), Drawn == Sent);
	}
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa.Lvl_Wawa");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(2);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17956);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 640;
	P.EditorPlaySettings->NewWindowHeight = 360;
	P.AdditionalUrlOptions = TEXT("?ProModMode=DM?MaxPlayers=2");
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(FieldGrenadeTests::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
