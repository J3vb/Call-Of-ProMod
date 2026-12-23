#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Audio/GameAudio.h"
#include "Components/SkeletalMeshComponent.h"
#include "Editor.h"
#include "Effects/SkyLightCheck.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "Equipment/FieldView.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Misc/App.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/FieldMatchHud.h"
#include "UI/ProModHUD.h"

namespace SearchDestroyNetwork
{
using namespace ProMod;

class FMatch final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	int32 Step = 0;
	double Deadline = FPlatformTime::Seconds() + 180.;
	double Next = 0.;
	FVector Held = FVector::ZeroVector;
	double Start = 0.;
	int32 LastStep = -1;
	TWeakObjectPtr<APawn> FirstCarrier;
	int32 FirstWatched = 0;
	FString ViewFault;

public:
	explicit FMatch(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		UWorld* Server = nullptr;
		APlayerController* Clients[11] = {};
		APlayerController* Owners[11] = {};
		int32 Connected = 0;
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			auto* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
			if (World->GetNetMode() == NM_DedicatedServer) Server = World;
			if (World->GetNetMode() != NM_Client || !World->GetGameState<ASearchDestroyGameState>()) continue;
			auto* PC = World->GetFirstPlayerController();
			auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PS->bPickTeam) PS->RequestTeam(0);
			if (!PS || !PS->Slot || PS->Slot > 10 || Clients[PS->Slot]) continue;
			Clients[PS->Slot] = PC;
			++Connected;
		}
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("5v5 timeout at step %d, server=%d, clients=%d. %s"), Step, !!Server, Connected, *ViewFault));
			return true;
		}
		if (!Server || Server->GetTimeSeconds() < Next) return false;
		const auto Press = [](APlayerController* PC, FKey Button, bool bDown)
		{
			if (const auto* HUD = Cast<AProModHUD>(PC->GetHUD())) Button = HUD->GetDesktopControls().KeyForAction(Button);
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
		};
		if (Step >= 20)
		{
			auto* GS = Server->GetGameState<ASearchDestroyGameState>();
			if (Connected != 9 || !GS || GS->PlayerArray.Num() != 9 || !Clients[2]) return false;
			const auto* Remote = Clients[2]->GetWorld()->GetGameState<ASearchDestroyGameState>();
			if (Step == 21)
			{
				if (!Remote->bPaused) return false;
				Test.TestTrue(TEXT("A timeout waits up to five minutes for nine players"), Remote->TimeoutTeam == 2 &&
					Remote->TimeoutSeconds() > 290 && Remote->TimeoutSeconds() <= 300 && Remote->SecondsToStart() == INDEX_NONE);
				for (int32 I = 2; I <= 10; ++I)
				{
					Press(Clients[I], EKeys::F, true);
					Press(Clients[I], EKeys::F, false);
				}
				Deadline = FPlatformTime::Seconds() + 30.;
				++Step;
				return Test.HasAnyErrors();
			}
			if (Step == 22)
			{
				const auto View = Remote->Snapshot();
				if (View.Round != 3 || View.Phase != EMatchPhase::Live) return false;
				Test.TestTrue(TEXT("Everybody ready ends the timeout early"), !Remote->bPaused && !Remote->TimeoutTeam && Remote->Timeouts == 1);
				Test.TestTrue(TEXT("Four against five start the next round"),
					View.OrangeScore == 2 && !View.Players[0].bAlive && View.Players[1].bAlive && View.Players[9].bAlive);
				Clients[10]->GetPlayerState<ASearchDestroyPlayerState>()->RequestTeam(1);
				Deadline = FPlatformTime::Seconds() + 15.;
				++Step;
				return Test.HasAnyErrors();
			}
			if (Step == 23)
			{
				if (Clients[10] || !Clients[1]) return false;
				const auto* Changed = Clients[1]->GetPlayerState<ASearchDestroyPlayerState>();
				const auto View = GS->Snapshot();
				Test.TestTrue(TEXT("A team change costs the current life and keeps an open class"),
					Changed->IsBlue() && Changed->bReadyForSpawn && Changed->SelectedClass == 0 &&
					!View.Players[0].bAlive && !View.Players[9].bAlive && View.Phase == EMatchPhase::Live);
				return true;
			}
			if (!Remote->bDropped) return false;
			Test.TestTrue(TEXT("Disconnect drops at the carrier and removes its life"),
				GS->bDropped && FVector::Dist2D(GS->CaseLocation, GS->SiteA + FVector(-120,0,0)) < 10. &&
				!GS->Snapshot().Players[0].bAlive && Remote->CaseLocation.Equals(GS->CaseLocation, 1.));
			Test.AddInfo(TEXT("Carrier left the server. Nine connected clients remain and slot two sees the drop."));
			auto* Mode = Server->GetAuthGameMode<ASearchDestroyGameMode>();
			for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
			{
				auto* PC = It->Get();
				const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
				if (PS && PS->IsBlue()) Mode->Eliminate(PC->GetPawn(), nullptr);
			}
			Deadline = FPlatformTime::Seconds() + 30.;
			++Step;
			return Test.HasAnyErrors();
		}
		if (Connected < 10) return false;
		for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
		{
			auto* PC = It->Get();
			const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PS->Slot && PS->Slot <= 10) Owners[PS->Slot] = PC;
		}
		for (int32 I = 1; I <= 10; ++I) if (!Owners[I]) return false;
		auto* GS = Server->GetGameState<ASearchDestroyGameState>();
		auto* Mode = Server->GetAuthGameMode<ASearchDestroyGameMode>();
		if (!Test.TestNotNull(TEXT("Authoritative mode"), Mode) || !Test.TestNotNull(TEXT("Match state"), GS)) return true;

		const auto View = GS->Snapshot();
		auto ClientState = [&](int32 Id) { return Clients[Id]->GetWorld()->GetGameState<ASearchDestroyGameState>(); };
		auto Player = [&](int32 Id) { return Clients[Id]->GetPlayerState<ASearchDestroyPlayerState>(); };
		auto Equipped = [&](int32 Id, int32 Slot)
		{
			for (auto* PC : {Owners[Id], Clients[Id]})
			{
				const auto* Gun = PC->GetPawn() ? PC->GetPawn()->FindComponentByClass<USearchDestroyCombat>() : nullptr;
				if (!Gun || Gun->GetWeaponIndex() != Slot) return false;
			}
			return true;
		};
		// Slots three and ten first try to exceed a specialist limit, then complete these lineups.
		constexpr uint8 Classes[] = {255, 0,3,1,1,2, 1,2,3,1,0};
		// Slot one picks the Kestrel for its Assault class. The others keep the default of their class.
		auto Carries = [&](int32 Id, uint8 Class)
		{
			return Equipped(Id, Id == 1 ? FieldWeapon::Kestrel : FieldTuning::ClassWeapon(Class));
		};
		auto Key = [&](int32 Id, FKey Button, bool bDown) { Press(Clients[Id], Button, bDown); };
		auto Move = [&](int32 Id, FVector At, double Yaw)
		{
			const FRotator Rotation(0, Yaw, 0);
			APawn* Pawn = Owners[Id]->GetPawn();
			if (Test.TestNotNull(TEXT("Move active operator"), Pawn))
			{
				Test.TestTrue(TEXT("Clear lane position"), Pawn->TeleportTo(At, Rotation));
				Owners[Id]->SetControlRotation(Rotation);
				Owners[Id]->ClientSetLocation(Pawn->GetActorLocation(), Rotation);
			}
		};
		// The slot that a dead player watches, or zero.
		auto Watched = [&](int32 Id) -> int32
		{
			const auto* Target = Cast<APawn>(Clients[Id]->GetViewTarget());
			const auto* PS = Target && Target != Clients[Id]->GetPawn() ? Target->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			return PS ? PS->Slot : 0;
		};
		// Arms for the own soldier and the watched one, a visible body for everybody else.
		auto DrawsRight = [&](int32 Id)
		{
			if (!FApp::CanEverRender()) return true;
			const int32 Through = Watched(Id);
			for (const APlayerState* Other : ClientState(Id)->PlayerArray)
			{
				const auto* PS = Cast<ASearchDestroyPlayerState>(Other);
				const APawn* Pawn = PS ? PS->GetPawn() : nullptr;
				const auto* Gun = Pawn ? Pawn->FindComponentByClass<USearchDestroyCombat>() : nullptr;
				if (!Gun || !PS->Slot) continue;
				const bool bThrough = PS->Slot == Through;
				if ((ProMod::WatchedCombat(*Clients[Id]) == Gun) != bThrough) return false;
				const auto* Body = Gun->GetBody();
				if (!Body || Body->bHiddenInGame != bThrough || Gun->IsWatched() != bThrough ||
					(Gun->GetArms() != nullptr) != (bThrough || PS->Slot == Id))
				{
					ViewFault = FString::Printf(TEXT("Client %d watches slot %d. Slot %d: body %d, hidden %d, watched %d, arms %d"), Id, Through,
						PS->Slot, !!Body, Body && Body->bHiddenInGame, Gun->IsWatched(), !!Gun->GetArms());
					return false;
				}
				for (const USceneComponent* Part : Body->GetAttachChildren())
				{
					if (Part && Part->IsA<USkeletalMeshComponent>() && Part->bHiddenInGame != bThrough)
					{
						ViewFault = FString::Printf(TEXT("Client %d, slot %d: a part of the body is wrong"), Id, PS->Slot);
						return false;
					}
				}
				if (bThrough && Gun->GetArms()->bOnlyOwnerSee) return false;
			}
			ViewFault.Reset();
			return true;
		};
		const double Now = Server->GetTimeSeconds();
		const FVector Point = GS->SiteA + FVector(-120,0,105);
		if (Step != LastStep)
		{
			Deadline = FPlatformTime::Seconds() + 22.;
			LastStep = Step;
			UE_LOG(LogTemp, Display, TEXT("5v5 step %d round %u phase %d at %.2f"), Step, View.Round, int32(View.Phase), Now);
		}
		Next = Now + .15;
		switch (Step++)
		{
		case 0:
			for (int32 I = 1; I <= 10; ++I)
			{
				const auto* HUD = Cast<AProModHUD>(Clients[I]->GetHUD());
				if (!HUD || HUD->GetPage() != EFrontPage::Classes || !Player(I)->CanSelectClass(0))
				{
					--Step;
					return false;
				}
			}
			Test.TestTrue(TEXT("Full lobby waits for classes"), View.Phase == EMatchPhase::WarmUp && GS->bProMod && GS->bPaused);
#if DO_ENABLE_NET_TEST
			if (FParse::Param(FCommandLine::Get(), TEXT("SearchLatency")))
			{
				FPacketSimulationSettings Settings;
				Settings.PktLag = 40;
				Settings.PktLoss = 2;
				Server->GetNetDriver()->SetPacketSimulationSettings(Settings);
				for (int32 I = 1; I <= 10; ++I)
				{
					Clients[I]->GetWorld()->GetNetDriver()->SetPacketSimulationSettings(Settings);
				}
				Test.AddInfo(TEXT("Dedicated server and all ten clients simulate 40 ms and 2% loss each way"));
			}
#endif
			for (int32 I = 1; I <= 10; ++I)
			{
				Test.TestNull(TEXT("No life before class selection"), Owners[I]->GetPawn());
				Test.TestFalse(TEXT("Unselected class is not ready"), Player(I)->bReadyForSpawn);
				if (I != 1 && I != 3 && I != 10) Player(I)->RequestClass(Classes[I]);
			}
			break;
		case 1:
			// Confirm through the real pre-spawn menu on the carrier's client.
			if (Player(1)->SelectedClass == 255)
			{
				Key(1, EKeys::Enter, true);
				Key(1, EKeys::Enter, false);
				--Step;
				return false;
			}
			if (Player(3)->ClassCount(3) != 1 || Player(10)->ClassCount(1) != 2)
			{
				--Step;
				return false;
			}
			Test.TestTrue(TEXT("Team limits close full classes in the menu"),
				!Player(3)->CanSelectClass(3) && !Player(10)->CanSelectClass(1));
			Player(3)->RequestClass(3);
			Player(10)->RequestClass(1);
			Player(2)->RequestTeam(2);
			Player(2)->RequestLoadout(1, 1);
			break;
		case 2:
			if (!Player(3)->bClassRejected || !Player(10)->bClassRejected || !Player(2)->RefusedTeam)
			{
				--Step;
				return false;
			}
			Test.TestTrue(TEXT("A full team refuses a change"), Player(2)->RefusedTeam == 2 && Player(2)->Slot == 2);
			Test.TestTrue(TEXT("Server rejects a second sniper and a third Spec Ops"),
				Player(2)->SelectedClass == 3 && Player(3)->SelectedClass == 255 && Player(10)->SelectedClass == 255 &&
				!Player(3)->bReadyForSpawn && !Player(10)->bReadyForSpawn && View.Phase == EMatchPhase::WarmUp);
			Player(3)->RequestClass(Classes[3]);
			Player(10)->RequestClass(Classes[10]);
			break;
		case 3:
			for (int32 I = 1; I <= 10; ++I)
			{
				if (!Player(I)->bReadyForSpawn || CastChecked<AProModHUD>(Clients[I]->GetHUD())->GetPage() != EFrontPage::Play)
				{
					--Step;
					return false;
				}
			}
			// Every menu has sent its saved choices by now. These requests replace two of them.
			Player(1)->RequestArms(0, FieldWeapon::Kestrel, FieldWeapon::Harrier);
			// The server keeps a class to its own weapons, whatever a client asks for.
			Player(1)->RequestArms(0, FieldWeapon::Merlin, FieldWeapon::Harrier);
			Player(1)->RequestArms(0, FieldWeapon::Falcon, FieldWeapon::Shrike);
			Player(1)->RequestArms(255, FieldWeapon::Falcon, FieldWeapon::Harrier);
			Player(7)->RequestArms(Classes[7], FieldWeapon::Osprey, FieldWeapon::Wren);
			for (int32 I = 1; I <= 9; ++I)
			{
				Key(I, EKeys::F, true);
				Key(I, EKeys::F, false);
			}
			Next = Now + .6;
			break;
		case 4:
			for (int32 I = 1; I <= 9; ++I) if (!Player(I)->bReadyUp) { --Step; return false; }
			Test.TestTrue(TEXT("Nine ready players wait for the tenth"), !Player(10)->bReadyUp &&
				View.Phase == EMatchPhase::WarmUp && GS->SecondsToStart() == INDEX_NONE);
			for (int32 I = 1; I <= 10; ++I)
			{
				Test.TestTrue(TEXT("Everybody plays the warm-up while they wait"), Owners[I]->GetPawn() && Mode->CanFight(Owners[I]->GetPawn(), 0));
			}
			Key(10, EKeys::F, true);
			Key(10, EKeys::F, false);
			Start = Now;
			break;
		case 5:
			for (int32 I = 1; I <= 10; ++I)
			{
				if (!Clients[I]->GetPawn() || !Owners[I]->GetPawn() || !ClientState(I)->IsFrozen()) { --Step; return false; }
			}
			Test.TestTrue(TEXT("Five second countdown after the last player"), Now >= Start + 4.9 && Now < Start + 8. && !GS->bPaused);
			Test.TestTrue(TEXT("The case waits on the ground beside the attackers"), View.Round == 1 && GS->bDropped && !View.CarrierId &&
				GS->CanReach(Owners[1]->GetPawn(), GS->CaseLocation, 180) && !GS->CanReach(Owners[6]->GetPawn(), GS->CaseLocation, 180));
			Test.TestFalse(TEXT("No weapons before the round goes live"), Mode->CanFight(Owners[1]->GetPawn(), View.Round));
			Held = Owners[1]->GetPawn()->GetActorLocation();
			Key(1, EKeys::W, true);
			Key(1, EKeys::F, true);
			Key(1, EKeys::F, false);
			Next = Now + 1.;
			break;
		case 6:
			Test.TestTrue(TEXT("Players hold still and leave the case during strategy time"), GS->IsFrozen() && !Player(1)->bCarrier &&
				FVector::Dist2D(Owners[1]->GetPawn()->GetActorLocation(), Held) < 2. &&
				FVector::Dist2D(Clients[1]->GetPawn()->GetActorLocation(), Held) < 5.);
			Key(1, EKeys::W, false);
			break;
		case 7:
			if (View.Phase != EMatchPhase::Live || ClientState(1)->IsFrozen()) { --Step; return false; }
			Test.TestTrue(TEXT("The full round clock starts after strategy time"), View.RemainingMs > 103000);
			Key(1, EKeys::F, true);
			Key(1, EKeys::F, false);
			break;
		case 8:
		{
			for (int32 I = 1; I <= 10; ++I)
			{
				if (!Clients[I]->GetPawn() || ClientState(I)->Snapshot().Round != 1 ||
					!Owners[I]->GetPawn() || CastChecked<AProModHUD>(Clients[I]->GetHUD())->GetPage() != EFrontPage::Play ||
					!Player(I)->bReadyForSpawn || !Player(1)->bCarrier || Player(I)->SelectedClass != Classes[I] ||
					!Carries(I, Classes[I]) ||
					Clients[I]->GetPawn()->FindComponentByClass<USearchDestroyCombat>()->GetClassId() != Classes[I] ||
					Clients[I]->GetPawn()->FindComponentByClass<USearchDestroyCombat>()->GetHealth() != 100) { --Step; return false; }
			}
			Test.AddInfo(TEXT("Dedicated server plus 10 connected clients, 5v5 live"));
			FCollisionQueryParams Query(SCENE_QUERY_STAT(CrashObjectiveStarts), false);
			for (int32 I = 1; I <= 10; ++I)
			{
				const APawn* Pawn = Owners[I]->GetPawn();
				Query.AddIgnoredActor(Pawn);
				const FVector Zone = I <= 5 ? FVector(3975,-2246,0) : FVector(-5593,-855,0);
				Test.TestTrue(TEXT("Crash objective start in the marked zone facing inward"),
					FVector::Dist2D(Pawn->GetActorLocation(), Zone) < 550. &&
					Pawn->GetActorForwardVector().X * (I <= 5 ? -1. : 1.) > .9);
				const auto* Remote = ClientState(I);
				Test.TestTrue(TEXT("North room A and palm court B replicated"), Remote &&
					Remote->SiteA.Equals(GS->SiteA, 1.) && Remote->SiteB.Equals(GS->SiteB, 1.) &&
					GS->SiteA.Equals(FVector(185,2500,8), 1.) && GS->SiteB.Equals(FVector(-4690,-1040,0), 1.));
				// Joined players once kept the dark sky light from loading.
				const auto* Sky = Clients[I]->GetWorld()->GetSubsystem<USkyLightCheck>();
				Test.TestTrue(TEXT("Joined player captures the sky light again"), Sky && Sky->GetCaptures() > 0);
			}
			int32 Exposed = 0;
			for (int32 Attacker = 1; Attacker <= 5; ++Attacker)
				for (int32 Defender = 6; Defender <= 10; ++Defender)
					if (!Server->LineTraceTestByChannel(Owners[Attacker]->GetPawn()->GetPawnViewLocation(),
						Owners[Defender]->GetPawn()->GetPawnViewLocation(), ECC_Visibility, Query)) ++Exposed;
			Test.AddInfo(FString::Printf(TEXT("Crash S&D clear enemy spawn sight lines %d/25"), Exposed));
			Test.TestEqual(TEXT("Opposing objective starts have cover"), Exposed, 0);
			Test.TestTrue(TEXT("Full roster with unique carrier and ProMod friendly fire"),
				!GS->bPractice && !Player(2)->bCarrier && Mode->CanDamage(Owners[1]->GetPawn(), Owners[2]->GetPawn()));
			Player(2)->RequestClass(0);
			Test.TestTrue(TEXT("ProMod keeps the scoped rifle despite custom loadout and class requests"), Equipped(2, FieldWeapon::Merlin));
			Key(2, EKeys::Seven, true);
			Key(2, EKeys::Seven, false);
			Key(7, EKeys::Six, true);
			Key(7, EKeys::Six, false);
			Move(1, Point, 180);
			FirstCarrier = Owners[1]->GetPawn();
			Move(6, Point + FVector(0,360,0), -90);
			// Aim at the chest, so the hip spread of the burst stays on the body.
			Owners[6]->ClientSetRotation(FRotator(-7., -90., 0.));
			Next = Now + .8;
			break;
		}
		case 9:
			if (!Equipped(7, FieldWeapon::Wren) || Player(2)->SelectedClass != 0) { --Step; return false; }
			Test.TestTrue(TEXT("Sniper cannot switch to Shrike"), Equipped(2, FieldWeapon::Merlin));
			Key(1, EKeys::F, true);
			Key(2, EKeys::Two, true);
			Key(2, EKeys::Two, false);
			break;
		case 10:
			if (!Player(1)->bHolding || !Equipped(2, FieldWeapon::Harrier)) { --Step; return false; }
			Test.TestTrue(TEXT("Plant blocks new fire but keeps earlier throws live"),
				!Mode->CanFight(Owners[1]->GetPawn(), View.Round) && Mode->CanDamage(Owners[1]->GetPawn(), Owners[6]->GetPawn()));
			Test.TestTrue(TEXT("Both sidearm shortcuts draw the chosen sidearm"),
				Equipped(2, FieldWeapon::Harrier) && Equipped(7, FieldWeapon::Wren));
			// The planter went down on one knee. A level burst passes over.
			Clients[6]->SetControlRotation(FRotator(-13., -90., 0.));
			Key(6, EKeys::LeftMouseButton, true);
			// A rejected switch must leave a held automatic burst running.
			Key(6, EKeys::Eight, true);
			Key(6, EKeys::Eight, false);
			Start = Now;
			break;
		case 11:
			if (Owners[1]->GetPawn() && Now < Start + 2.) { --Step; return false; }
			Key(6, EKeys::LeftMouseButton, false);
			Key(1, EKeys::F, false);
			Test.TestTrue(TEXT("Forbidden Osprey switch preserves the Shrike burst"), Equipped(6, FieldWeapon::Shrike) &&
				Owners[6]->GetPawn()->FindComponentByClass<USearchDestroyCombat>()->GetAmmo() <= FieldTuning::Spec(FieldWeapon::Shrike, true).Capacity - 2);
			Test.TestTrue(TEXT("Server shots kill carrier, cancel plant and drop case"),
				!View.Players[0].bAlive && GS->bDropped && !Owners[1]->GetPawn() && View.Phase == EMatchPhase::Live);
			Test.TestTrue(TEXT("Eliminated Field body is non-blocking and cannot recover"),
				FirstCarrier.IsValid() && !FirstCarrier->GetActorEnableCollision() && !FirstCarrier->CanBeDamaged() &&
				FirstCarrier->FindComponentByClass<USearchDestroyCombat>()->GetHealth() == 0);
			Mode->RestartPlayer(Owners[1]);
			Test.TestNull(TEXT("Eliminated player cannot request a life"), Owners[1]->GetPawn());
			Test.TestTrue(TEXT("Spectate only living teammates"),
				Mode->CanSpectate(Owners[1], Owners[2]->PlayerState) &&
				!Mode->CanSpectate(Owners[1], Owners[6]->PlayerState) &&
				!Mode->CanSpectate(nullptr, Owners[2]->PlayerState) &&
				!Mode->CanSpectate(Owners[1], Owners[1]->PlayerState));
			// Allow the trigger release to reach the server before entering its line of fire.
			Next = Now + .45;
			break;
		case 12:
			if (!ClientState(2)->bDropped || !ClientState(6)->bDropped) { --Step; return false; }
			Test.TestNotNull(TEXT("Eliminated player watches a teammate"), Cast<APawn>(Owners[1]->GetViewTarget()));
			if (!Watched(1))
			{
				ViewFault = FString::Printf(TEXT("Client 1 looks at %s, the server at %s, pawn %s"), *GetNameSafe(Clients[1]->GetViewTarget()),
					*GetNameSafe(Owners[1]->GetViewTarget()), *GetNameSafe(Clients[1]->GetPawn()));
				--Step;
				return false;
			}
			if (!DrawsRight(1)) { --Step; return false; }
			if (!FirstWatched)
			{
				Test.TestTrue(TEXT("Only the watcher loses the body of the watched teammate"), DrawsRight(2) && DrawsRight(6));
				FirstWatched = Watched(1);
				Owners[1]->SetViewTarget(Owners[FirstWatched == 3 ? 4 : 3]->GetPawn());
				--Step;
				return false;
			}
			if (Watched(1) == FirstWatched) { --Step; return false; }
			Test.AddInfo(TEXT("The watcher got the arms of a second teammate, and the body of the first came back."));
			Key(2, EKeys::One, true);
			Key(2, EKeys::One, false);
			Move(2, Point, 180);
			Next = Now + .6;
			break;
		case 13:
			if (!Equipped(2, FieldWeapon::Merlin)) { --Step; return false; }
			Test.TestTrue(TEXT("A watcher hears what the watched teammate hears"), Watched(1) != 0 &&
				Clients[1]->GetWorld()->GetSubsystem<UGameAudio>()->GetHearing() == Clients[1]->GetViewTarget());
			Test.AddInfo(TEXT("Both teams equipped all four classes. A new class waits for the next life. Harrier switched back to Merlin. Shrike stopped the plant."));
			Test.TestTrue(FString::Printf(TEXT("Living carrier replacement near case %s, pawn %s"),
				*GS->CaseLocation.ToString(), Owners[2]->GetPawn() ? *Owners[2]->GetPawn()->GetActorLocation().ToString() : TEXT("absent")),
				View.Players[1].bAlive && GS->CanReach(Owners[2]->GetPawn(), GS->CaseLocation, 180));
			Key(2, EKeys::F, true);
			Key(2, EKeys::F, false);
			break;
		case 14:
			if (!Player(2)->bCarrier) { --Step; return false; }
			Key(2, EKeys::F, true);
			Start = Now;
			break;
		case 15:
			if (View.Phase == EMatchPhase::Live) { --Step; return false; }
			Key(2, EKeys::F, false);
			Test.TestTrue(TEXT("Full remote plant"), View.ActiveSite == ESite::A && Now >= Start + 4.99 && View.RemainingMs > 44000);
			Move(2, Point - FVector(0, 300, 0), 0);
			Move(6, Point, 0);
			Next = Now + .6;
			break;
		case 16:
			Test.TestTrue(TEXT("Replicated plant and synchronized clock"), ClientState(2)->Snapshot().ActiveSite == ESite::A &&
				ClientState(6)->Snapshot().ActiveSite == ESite::A && FMath::Abs(int32(ClientState(6)->Snapshot().RemainingMs) - int32(View.RemainingMs)) < 1000);
			Key(6, EKeys::F, true);
			Start = Now;
			break;
		case 17:
			if (View.Phase == EMatchPhase::Planted) { --Step; return false; }
			Key(6, EKeys::F, false);
			Test.TestTrue(TEXT("Remote defender holds seven seconds"), View.Result == ERoundResult::Defused &&
				View.OrangeScore == 1 && Now >= Start + 6.99);
			break;
		case 18:
			for (int32 I = 1; I <= 10; ++I)
			{
				const auto Local = ClientState(I)->Snapshot();
				if (Local.Round != 2 || Local.OrangeScore != 1 || Local.Phase != EMatchPhase::Live ||
					!Carries(I, I == 2 ? 0 : Classes[I]))
				{
					--Step;
					return false;
				}
			}
			for (int32 I = 1; I <= 10; ++I) if (Watched(I) || !DrawsRight(I)) { --Step; return false; }
			if (Player(2)->GetScore() != 3.f || Player(6)->GetScore() != 8.f) { --Step; return false; }
			Test.TestEqual(TEXT("Interrupted plant has no personal award"), Player(1)->GetScore(), 0.f);
			Test.AddInfo(TEXT("Ten clients agree on 0-1 after drop, pickup, plant, defuse and restart. Planter +3, killer and defuser +8."));
			Test.TestFalse(TEXT("Eliminated body has expired"), FirstCarrier.IsValid());
			Player(6)->RequestTimeout();
			Key(1, EKeys::F, true);
			Key(1, EKeys::F, false);
			break;
		default:
			if (!Player(1)->bCarrier || GS->TimeoutTeam != 2) { --Step; return false; }
			Test.TestTrue(TEXT("Orange spends its timeout and the round goes on"), GS->Timeouts == 1 && !GS->bPaused && View.Phase == EMatchPhase::Live);
			Move(1, Point, 0);
			// Leave via absolute client travel so UE tears down the connection
			// and calls PawnLeavingGame and Logout in its normal order.
			UGameplayStatics::OpenLevel(Clients[1], FName(UGameMapsSettings::GetGameDefaultMap()), true);
			Deadline = FPlatformTime::Seconds() + 30.;
			break;
		}
		return Test.HasAnyErrors();
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyNetwork, "CallOfProMod.SearchDestroy.FiveVsFive",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyNetwork::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(10);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17952);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 640;
	P.EditorPlaySettings->NewWindowHeight = 360;
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	P.AdditionalUrlOptions = TEXT("?ProModMode=SD?ProModRules=1?MaxPlayers=10");
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(SearchDestroyNetwork::FMatch(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
#endif
