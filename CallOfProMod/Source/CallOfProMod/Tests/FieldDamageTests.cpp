#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Editor.h"
#include "Engine/Engine.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldTuning.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "GameFramework/WorldSettings.h"
#include "GameMapsSettings.h"
#include "HAL/PlatformProcess.h"
#include "Kismet/GameplayStatics.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"

namespace FieldDamageTests
{
	// Identify the same pawn in all three worlds even when the login order varies.
	ACharacter* FindPlayer(UWorld& World, int32 PlayerId)
	{
		for (TActorIterator<ACharacter> It(&World); It; ++It)
		{
			if (It->GetPlayerState() && It->GetPlayerState()->GetPlayerId() == PlayerId) return *It;
		}
		return nullptr;
	}

	UFieldHealthComponent* Prepare(ACharacter& Player, const FVector& Position)
	{
		// Isolate a clear lane above the map, independent of the chosen spawn points.
		Player.GetCharacterMovement()->DisableMovement();
		Player.SetActorLocation(Position, false, nullptr, ETeleportType::TeleportPhysics);
		Player.GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		auto* Health = Player.FindComponentByClass<UFieldHealthComponent>();
		if (!Health)
		{
			Health = NewObject<UFieldHealthComponent>(&Player);
			Health->RegisterComponent();
		}
		return Health;
	}

	struct FEvents
	{
		int32 Server = 0;
		int32 Clients = 0;
		int32 Wounds = 0;
		bool bAttribution = false;
	};

	class FSession final : public IAutomationLatentCommand
	{
	public:
		explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Field damage timed out waiting for %s"), WaitingFor));
				return true;
			}
			UWorld* Server = nullptr;
			TArray<UWorld*> Clients;
			for (const FWorldContext& Context : GEngine->GetWorldContexts())
			{
				auto* World = Context.World();
				if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
				if (World->GetNetMode() == NM_DedicatedServer) Server = World;
				if (World->GetNetMode() == NM_Client) Clients.Add(World);
			}
			if (!Server || Clients.Num() != 2) return false;
			if (Step == 0)
			{
				TArray<ACharacter*> Players;
				for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
				{
					auto* Player = It->IsValid() ? Cast<ACharacter>(It->Get()->GetPawn()) : nullptr;
					if (Player && Player->GetPlayerState()) Players.Add(Player);
				}
				if (Players.Num() != 2) return false;
				// Keep recovery observable across editor hitches. These are transient PIE worlds.
				Server->GetWorldSettings()->MaxUndilatedFrameTime = .05f;
				for (auto* Client : Clients) Client->GetWorldSettings()->MaxUndilatedFrameTime = .05f;
#if DO_ENABLE_NET_TEST
				FPacketSimulationSettings Lag;
				Lag.PktLag = 35;
				Lag.PktLoss = 2;
				Server->GetNetDriver()->SetPacketSimulationSettings(Lag);
				Test.TestEqual(TEXT("Server outgoing delay (ms)"), Server->GetNetDriver()->PacketSimulationSettings.PktLag, 35);
				Test.TestEqual(TEXT("Server outgoing loss (%)"), Server->GetNetDriver()->PacketSimulationSettings.PktLoss, 2);
				Test.AddInfo(TEXT("Server configured for 35 ms outgoing delay and 2% packet loss"));
#endif
				ShooterId = Players[0]->GetPlayerState()->GetPlayerId();
				VictimId = Players[1]->GetPlayerState()->GetPlayerId();
				Prepare(*Players[0], FVector(0, 0, 3000));
				auto* Health = Prepare(*Players[1], FVector(500, 0, 3000));
				Health->OnWounded.AddLambda([Record = Events](FVector) { ++Record->Wounds; });
				Health->OnEliminated.AddLambda([Record = Events, Victim = Players[1], Shooter = Players[0],
					Controller = Players[0]->GetController()](AActor* Actor, AController* Instigator, AActor* Causer)
				{
					++Record->Server;
					Record->bAttribution = Actor == Victim && Instigator == Controller && Causer == Shooter;
				});
				WaitingFor = TEXT("replicated health components");
				++Step;
				return Test.HasAnyErrors();
			}

			auto* Shooter = FindPlayer(*Server, ShooterId);
			auto* Victim = FindPlayer(*Server, VictimId);
			auto* Health = Victim ? Victim->FindComponentByClass<UFieldHealthComponent>() : nullptr;
			auto* Source = Shooter ? Shooter->FindComponentByClass<UFieldHealthComponent>() : nullptr;
			if (!Source || !Health || !Shooter->GetController() || !Victim->GetController()) return false;
			TArray<UFieldHealthComponent*> Replicas;
			ACharacter* LocalShooter = nullptr;
			ACharacter* RemoteVictim = nullptr;
			for (UWorld* Client : Clients)
			{
				auto* From = FindPlayer(*Client, ShooterId);
				auto* To = FindPlayer(*Client, VictimId);
				if (!From || !To || !(From->IsLocallyControlled() || To->IsLocallyControlled())) return false;
				auto* Copy = To->FindComponentByClass<UFieldHealthComponent>();
				if (!Copy || !From->FindComponentByClass<UFieldHealthComponent>()) return false;
				Replicas.Add(Copy);
				if (From->IsLocallyControlled())
				{
					LocalShooter = From;
					RemoteVictim = To;
				}
			}
			if (!LocalShooter) return false;
			auto BothSee = [&](float Expected)
			{
				for (auto* Copy : Replicas)
				{
					if (Copy->GetHealth() != Expected || Copy->IsAlive() != (Expected > 0)) return false;
				}
				return true;
			};
			auto Fire = [&](ACharacter& From, ACharacter& To, float Damage, bool bInsertCover = false)
			{
				const FVector Eye = From.GetPawnViewLocation();
				const FVector End = To.GetActorLocation();
				FHitResult Hit;
				From.GetWorld()->LineTraceSingleByChannel(Hit, Eye, End, ECC_Visibility,
					FCollisionQueryParams(NAME_None, false, &From));
				if (!Test.TestTrue(TEXT("Clear shot to player capsule"), Hit.GetActor() == &To)) return;
				// Reuse a real clear hit after the server lane closes. The receiver must reject it.
				AActor* Cover = nullptr;
				if (bInsertCover)
				{
					FActorSpawnParameters Params;
					Params.ObjectFlags |= RF_Transient;
					Cover = Server->SpawnActor<AActor>(Params);
					if (!Test.TestNotNull(TEXT("Temporary server cover"), Cover)) return;
					auto* Box = NewObject<UBoxComponent>(Cover);
					Cover->SetRootComponent(Box);
					Box->InitBoxExtent(FVector(10, 100, 100));
					Box->SetWorldLocation((Eye + End) * .5);
					Box->SetCanEverAffectNavigation(false);
					Box->SetGenerateOverlapEvents(false);
					Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
					Box->SetCollisionResponseToAllChannels(ECR_Ignore);
					Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
					Box->RegisterComponent();
				}
				UGameplayStatics::ApplyPointDamage(&To, Damage, (End - Eye).GetSafeNormal(), Hit, From.GetController(), &From, nullptr);
				if (Cover) Cover->Destroy();
			};
			const double Now = Server->GetTimeSeconds();
			const double Elapsed = Now - HitTime;
			const float HP = Health->GetHealth();
			switch (Step)
			{
			case 1:
			{
				if (!LocalShooter->GetActorLocation().Equals(Shooter->GetActorLocation(), 10.) ||
					!RemoteVictim->GetActorLocation().Equals(Victim->GetActorLocation(), 10.)) return false;
				Test.TestTrue(TEXT("All start alive at 100 HP"), BothSee(100) && Health->IsAlive() && Health->GetHealth() == 100 &&
					Source->IsAlive() && Source->GetHealth() == 100);
				for (auto* Copy : Replicas)
				{
					Copy->OnEliminated.AddLambda([Record = Events](AActor*, AController*, AActor*) { ++Record->Clients; });
				}
				RemoteVictim->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
				FHitResult Head;
				Server->LineTraceSingleByChannel(Head, Shooter->GetPawnViewLocation(), Victim->GetPawnViewLocation(),
					ECC_Visibility, FCollisionQueryParams(NAME_None, false, Shooter));
				Test.TestTrue(TEXT("Server eye-height trace hits the player's head"), Head.GetActor() == Victim &&
					FieldTuning::BulletDamage(0, Head.Distance, FieldTuning::HitZone(Head)) == 78);
				Fire(*LocalShooter, *RemoteVictim, 100);
				Test.TestTrue(TEXT("Client cannot inflict point damage"), BothSee(100) && Health->GetHealth() == 100);
				Fire(*Shooter, *Victim, 27, true);
				Test.TestTrue(TEXT("Server rejects stale shot through cover"), Health->GetHealth() == 100 && Events->Wounds == 0);
				Fire(*Shooter, *Victim, 42);
				Test.TestTrue(TEXT("One wound from nonlethal point damage"), Health->IsAlive() && Health->GetHealth() == 58 &&
					Events->Server == 0 && Events->Wounds == 1);
				HitTime = Now;
				WaitingFor = TEXT("58 HP on both clients");
				break;
			}
			case 2:
				if (!BothSee(58)) return false;
				for (auto* Copy : Replicas)
				{
					if (Copy->GetOwner() == RemoteVictim)
					{
						Test.TestTrue(TEXT("Observer gets no incoming direction"), Copy->GetDamageAge() == MAX_flt);
					}
					else
					{
						if (Copy->GetDamageAge() == MAX_flt) return false;
						Test.TestTrue(TEXT("Victim gets private bearing back to source"), Copy->GetDamageAge() < 2.f &&
							FMath::Abs(FMath::FindDeltaAngleDegrees(Copy->GetDamageYaw(), 180.f)) < 2.f);
					}
				}
				WaitingFor = TEXT("normal recovery");
				break;
			case 3:
				if (HP == 58 && Elapsed < 5.2) return false;
				Test.AddInfo(FString::Printf(TEXT("Normal recovery from 58 to %.0f HP at %.3f s"), HP, Elapsed));
				Test.TestTrue(TEXT("Above 55 HP recovers in one step after five seconds"), HP == 100 && Elapsed >= 4.99 && Elapsed < 5.2);
				WaitingFor = TEXT("normal recovery on both clients");
				break;
			case 4:
				if (!BothSee(100)) return false;
				Fire(*Shooter, *Victim, 56);
				Test.TestEqual(TEXT("Enter low health"), Health->GetHealth(), 44.f);
				HitTime = Now;
				WaitingFor = TEXT("44 HP on both clients");
				break;
			case 5:
				if (!BothSee(44) || Elapsed < .75) return false;
				Fire(*Shooter, *Victim, 42);
				Test.TestEqual(TEXT("Second wound restarts recovery"), Health->GetHealth(), 2.f);
				HitTime = Now;
				WaitingFor = TEXT("2 HP on both clients");
				break;
			case 6:
				if (!BothSee(2)) return false;
				WaitingFor = TEXT("staged recovery");
				break;
			case 7:
				// A sample can span several timer callbacks. Check the step size and cadence
				// against the most recent hit, without requiring each packet to carry a step.
				if (HP == 2 && Elapsed < 5.2) return false;
				if (HP > 2 && HP < 100 && Elapsed < 5.7)
				{
					const float Pulses = (HP - 2.f) / 10.f;
					if (!bSawIntermediate) Test.AddInfo(FString::Printf(TEXT("First observed step from 2 to %.0f HP at %.3f s"), HP, Elapsed));
					Test.TestTrue(TEXT("10 HP every 50 ms after a fresh five-second delay"),
						Elapsed >= 4.99 && FMath::IsNearlyEqual(Pulses, float(FMath::RoundToInt(Pulses))) &&
						FMath::Abs(Elapsed - (5. + Pulses * .05)) <= .12);
					bSawIntermediate = true;
					return Test.HasAnyErrors();
				}
				Test.AddInfo(FString::Printf(TEXT("Staged recovery ended at %.0f HP after %.3f s"), HP, Elapsed));
				Test.TestTrue(TEXT("Low health reaches 100 through intermediate steps"),
					bSawIntermediate && HP == 100 && Elapsed >= 5.44 && Elapsed < 5.7);
				WaitingFor = TEXT("staged recovery on both clients");
				break;
			case 8:
				if (!BothSee(100)) return false;
				Test.TestTrue(TEXT("Healing does not emit wound or elimination events"), Events->Wounds == 3 && Events->Server == 0);
				Fire(*Shooter, *Victim, 27);
				Test.TestEqual(TEXT("One more wound before elimination"), Health->GetHealth(), 73.f);
				WaitingFor = TEXT("73 HP on both clients");
				break;
			case 9:
				if (!BothSee(73)) return false;
				Fire(*Shooter, *Victim, 100);
				Test.TestTrue(TEXT("Lethal overkill clamps to zero"), !Health->IsAlive() && Health->GetHealth() == 0);
				Fire(*Shooter, *Victim, 27);
				Fire(*Victim, *Shooter, 100);
				Test.TestTrue(TEXT("Dead shooter and dead victim rejected"), Source->GetHealth() == 100 && Health->GetHealth() == 0);
				Test.TestTrue(TEXT("One attributed elimination"), Events->Server == 1 && Events->bAttribution && Events->Wounds == 4);
				HitTime = Now;
				WaitingFor = TEXT("elimination on owner and observer");
				break;
			case 10:
				if (!BothSee(0)) return false;
				for (auto* Copy : Replicas) Copy->ResetForRound();
				Test.TestTrue(TEXT("Clients cannot revive"), BothSee(0) && !Health->IsAlive());
				WaitingFor = TEXT("six seconds without a round reset");
				break;
			case 11:
				Test.TestTrue(TEXT("Elimination cancels healing and prevents automatic respawn"), BothSee(0) && !Health->IsAlive() && HP == 0);
				if (Elapsed < 6.) return Test.HasAnyErrors();
				Health->ResetForRound();
				Test.TestTrue(TEXT("Server round reset"), Health->IsAlive() && Health->GetHealth() == 100);
				WaitingFor = TEXT("round reset on both clients");
				break;
			default:
				if (!BothSee(100)) return false;
				Test.TestTrue(TEXT("Elimination only on server, once"), Events->Server == 1 && Events->Clients == 0);
				Test.AddInfo(TEXT("Dedicated server, owner and observer agreed at 100, 58, 100, 44, 2, 100, 73, 0 and 100 HP"));
				return true;
			}
			++Step;
			return Test.HasAnyErrors();
		}

	private:
		FAutomationTestBase& Test;
		const double Deadline = FPlatformTime::Seconds() + 120.;
		const TCHAR* WaitingFor = TEXT("dedicated server and two possessed clients");
		TSharedRef<FEvents> Events = MakeShared<FEvents>();
		int32 Step = 0, ShooterId = INDEX_NONE, VictimId = INDEX_NONE;
		double HitTime = 0.;
		bool bSawIntermediate = false;
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldDamageTest, "CallOfProMod.Equipment.FieldDamage",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldDamageTest::RunTest(const FString& Parameters)
{
	const UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Open the default map and stop PIE first"),
		!GEditor->PlayWorld && World && World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap())) return false;
	FRequestPlaySessionParams P;
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(2);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(uint16(20000 + FPlatformProcess::GetCurrentProcessId() % 20000));
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(FieldDamageTests::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
