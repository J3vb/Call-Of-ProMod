#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Misc/App.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"

namespace KnifeRoundTests
{
using namespace ProMod;

void Tap(APlayerController* PC, FKey Key)
{
	if (const auto* HUD = Cast<AProModHUD>(PC->GetHUD())) Key = HUD->GetDesktopControls().KeyForAction(Key);
	PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
	PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
}

/** What the body, and for the own player the arms too, hold on this client. */
void CountHeld(const APawn& Pawn, int32& Knives, int32& Guns)
{
	Knives = Guns = 0;
	for (const auto* Part : TInlineComponentArray<UStaticMeshComponent*>(&Pawn))
	{
		Knives += Part->GetAttachSocketName() == TEXT("hand_l") && Part->IsVisible();
	}
	for (const auto* Part : TInlineComponentArray<USkeletalMeshComponent*>(&Pawn))
	{
		Guns += Part->GetAttachSocketName() == TEXT("weapon_r") && Part->IsVisible();
	}
}

/** Two clients: ready up, one kill with the knife, the winner defends and round one starts from zero. */
class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	double Deadline = FPlatformTime::Seconds() + 120.;
	double Next = 0.;
	int32 Step = 0;
	int32 Ammo = 0;

public:
	explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Knife round timed out at step %d"), Step));
			return true;
		}
		UWorld* Server = nullptr;
		APlayerController* Client[2] = {};
		APlayerController* Owner[2] = {};
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
			if (World->GetNetMode() == NM_DedicatedServer) Server = World;
			if (World->GetNetMode() != NM_Client || !World->GetGameState<ASearchDestroyGameState>()) continue;
			auto* PC = World->GetFirstPlayerController();
			auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PS->bPickTeam) PS->RequestTeam(0);
			if (PS && (PS->Slot == 1 || PS->Slot == 6)) Client[PS->Slot == 1 ? 0 : 1] = PC;
		}
		if (!Server || !Client[0] || !Client[1] || Server->GetTimeSeconds() < Next) return false;
		for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
		{
			auto* PC = It->Get();
			const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && (PS->Slot == 1 || PS->Slot == 6)) Owner[PS->Slot == 1 ? 0 : 1] = PC;
		}
		const auto* State = Server->GetGameState<ASearchDestroyGameState>();
		if (!State || !Owner[0] || !Owner[1]) return false;
		const auto View = State->Snapshot();
		const double Now = Server->GetTimeSeconds();
		const auto Seen = [&](int32 I) { return Client[I]->GetWorld()->GetGameState<ASearchDestroyGameState>(); };
		const auto Place = [&](int32 I, const FVector& At, double Yaw)
		{
			const FRotator Look(0, Yaw, 0);
			APawn* Pawn = Owner[I]->GetPawn();
			Test.TestTrue(TEXT("Clear position"), Pawn->TeleportTo(At, Look));
			Owner[I]->SetControlRotation(Look);
			Owner[I]->ClientSetLocation(Pawn->GetActorLocation(), Look);
			Client[I]->SetControlRotation(Look);
		};
		switch (Step)
		{
		case 0:
			for (auto* PC : Client)
			{
				const auto* HUD = Cast<AProModHUD>(PC->GetHUD());
				if (!HUD || HUD->GetPage() != EFrontPage::Classes ||
					!PC->GetPlayerState<ASearchDestroyPlayerState>()->CanSelectClass(0)) return false;
			}
			for (auto* PC : Client) PC->GetPlayerState<ASearchDestroyPlayerState>()->RequestClass(0);
			break;
		case 1:
			for (auto* PC : Client)
			{
				if (!PC->GetPlayerState<ASearchDestroyPlayerState>()->bReadyForSpawn ||
					CastChecked<AProModHUD>(PC->GetHUD())->GetPage() != EFrontPage::Play) return false;
			}
			for (auto* PC : Client) Tap(PC, EKeys::F);
			break;
		case 2:
		{
			for (int32 I = 0; I < 2; ++I)
			{
				if (!Seen(I)->IsKnifeRound() || !Owner[I]->GetPawn() || !Client[I]->GetPawn()) return false;
				const auto* Kit = Client[I]->GetPawn()->FindComponentByClass<UFieldGrenadeComponent>();
				if (!Kit || Kit->GetFragCount() || Kit->GetFlashCount()) return false;
			}
			const auto* Gun = Owner[0]->GetPawn()->FindComponentByClass<USearchDestroyCombat>();
			Test.TestTrue(TEXT("The knife round comes first, without a case"), !View.Round && !State->bDropped && !View.CarrierId);
			Test.TestTrue(TEXT("Everybody holds a sidearm"), FieldTuning::IsSidearm(Gun->GetWeaponIndex()));
			Ammo = Gun->GetAmmo();
			const FVector Point = State->SiteA + FVector(-120, 0, 105);
			Place(0, Point, 90);
			Place(1, Point + FVector(0, 360, 0), -90);
			Next = Now + .8;
			break;
		}
		case 3:
			// Out of reach of the knife. A shot would hit.
			Tap(Client[0], EKeys::LeftMouseButton);
			Next = Now + 1.2;
			break;
		case 4:
			Test.TestTrue(TEXT("The fire button does not shoot"), View.Players[5].bAlive &&
				Owner[0]->GetPawn()->FindComponentByClass<USearchDestroyCombat>()->GetAmmo() == Ammo);
			for (auto* PC : Client)
			{
				if (!FApp::CanEverRender()) break;
				int32 Bodies = 0;
				for (TActorIterator<APawn> It(PC->GetWorld()); It; ++It)
				{
					if (!It->GetPlayerState()) continue;
					int32 Knives, Guns;
					CountHeld(**It, Knives, Guns);
					++Bodies;
					Test.TestEqual(TEXT("The knife is in hand between attacks"), Knives, *It == PC->GetPawn() ? 2 : 1);
					Test.TestEqual(TEXT("The sidearm is out of sight"), Guns, 0);
				}
				Test.TestEqual(TEXT("Both players in view"), Bodies, 2);
			}
			Place(1, State->SiteA + FVector(-120, 110, 105), -90);
			Next = Now + .8;
			break;
		case 5:
			Tap(Client[0], EKeys::LeftMouseButton);
			break;
		case 6:
		{
			if (!IsSideChoice(Seen(0)->Snapshot()) || !IsSideChoice(Seen(1)->Snapshot())) return false;
			const auto* Winner = Owner[0]->GetPlayerState<ASearchDestroyPlayerState>();
			const auto* Loser = Owner[1]->GetPlayerState<ASearchDestroyPlayerState>();
			Test.TestTrue(TEXT("Blue wins with the knife"), View.Winner == ETeam::Blue && State->Kills.Num() &&
				State->Kills.Last().Cause == FFieldKill::Knife);
			Test.TestTrue(TEXT("Nothing counts"), !View.BlueScore && !View.OrangeScore && !Winner->Kills && !Loser->Deaths &&
				Winner->GetScore() == 0.f);
			Test.TestTrue(TEXT("Time to pick a side"), State->SideSeconds() > 5);
			Tap(Client[1], EKeys::F);
			Next = Now + .6;
			break;
		}
		case 7:
			Test.TestTrue(TEXT("The losers have no choice"), IsSideChoice(View));
			Tap(Client[0], EKeys::G);
			break;
		case 8:
			if (View.Round != 1 || !Owner[0]->GetPawn() || !Owner[1]->GetPawn()) return false;
			if (FApp::CanEverRender())
			{
				int32 Knives, Guns;
				if (Seen(0)->Snapshot().Round != 1 || !Client[0]->GetPawn()) return false;
				CountHeld(*Client[0]->GetPawn(), Knives, Guns);
				// The body and the arms of the new pawn follow a few frames later.
				if (Guns != 2) return false;
				Test.TestEqual(TEXT("The knife is gone in round one"), Knives, 0);
			}
			Test.TestTrue(TEXT("The pick starts round one from zero"), View.Attackers == ETeam::Orange && !View.BlueScore &&
				!View.OrangeScore && State->bDropped);
			Test.TestTrue(TEXT("Blue starts at the defending end"), Owner[0]->GetPawn()->GetActorLocation().X < -5000. &&
				Owner[1]->GetPawn()->GetActorLocation().X > 3500.);
			Test.TestTrue(TEXT("The class weapon and grenades are back"),
				!FieldTuning::IsSidearm(Owner[0]->GetPawn()->FindComponentByClass<USearchDestroyCombat>()->GetWeaponIndex()) &&
				Owner[0]->GetPawn()->FindComponentByClass<UFieldGrenadeComponent>()->GetFragCount() == 1);
			return true;
		}
		++Step;
		return Test.HasAnyErrors();
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FKnifeRoundTest, "CallOfProMod.SearchDestroy.KnifeRound",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FKnifeRoundTest::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(2);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17971);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 640;
	P.EditorPlaySettings->NewWindowHeight = 360;
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	P.AdditionalUrlOptions = TEXT("?ProModMode=SD?ProModRules=1?MaxPlayers=2?ProModKnife=1");
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(KnifeRoundTests::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
