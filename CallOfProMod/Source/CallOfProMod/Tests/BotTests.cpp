#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Bots/ProModBot.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/OwnLoadoutChoice.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/PlayerPreferences.h"

namespace BotTests
{
// One player who stands still on a listen server. The bots play the rest.
class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	const bool bDuel;
	const int32 Seats;
	const double Deadline = FPlatformTime::Seconds() + 420.;
	int32 Step = 0;
	double NextNote = 0.;
	FVector Origins[10];
	TWeakObjectPtr<const APawn> Lives[10];
	bool bMoved[10] = {};
	bool bCarried = false;
	bool bPlanted = false;
	bool bKnives = false;
	bool bStabbed = false;
	TWeakObjectPtr<AStaticMeshActor> Roof;
	TWeakObjectPtr<const APawn> Climber;
	double Ground = 0.;
	double RoofUntil = 0.;
	int32 Rests = 0;
	bool bRested = false;

	// The bot keeps roaming around a player who stands still. Then it stands on a block that its map doesn't know and has to find a way down.
	bool LeavesRoof(APlayerController& PC, const ASearchDestroyGameState& State)
	{
		constexpr double Height = 180.;
		if (Roof.IsValid())
		{
			const double Now = PC.GetWorld()->GetTimeSeconds();
			if (!Climber.IsValid())
			{
				Test.AddError(TEXT("The bot on the unknown roof is gone"));
				return true;
			}
			const bool bDown = Climber->GetActorLocation().Z < Ground + Height - 60.;
			if (!bDown && Now < RoofUntil) return false;
			Test.TestTrue(FString::Printf(TEXT("A bot leaves a roof that its map does not know, %.0f cm above the floor"),
				Climber->GetActorLocation().Z - Ground), bDown);
			Roof->Destroy();
			return true;
		}
		// Nobody to fight, so that it has to plan.
		auto* Own = Cast<ACharacter>(PC.GetPawn());
		if (!Own) return false;
		Own->SetCanBeDamaged(false);
		Own->GetCharacterMovement()->DisableMovement();
		Own->SetActorEnableCollision(false);
		for (const APlayerState* Entry : State.PlayerArray)
		{
			auto* Pawn = IsValid(Entry) && Entry->IsABot() ? Cast<ACharacter>(Entry->GetPawn()) : nullptr;
			const auto* Bot = Pawn ? Cast<AProModBot>(Pawn->GetController()) : nullptr;
			if (!Bot) continue;
			const bool bRests = Bot->IsResting();
			if (bRests && !bRested) ++Rests;
			bRested = bRests;
			// The third route starts after a rest around the same place.
			if (Rests < 3 || !bRests || !Pawn->GetCharacterMovement()->IsMovingOnGround()) continue;
			const FVector At = Pawn->GetActorLocation();
			const double Half = Pawn->GetSimpleCollisionHalfHeight();
			if (!Pawn->TeleportTo(At + FVector(0, 0, Height + 5.), Pawn->GetActorRotation())) return false;
			auto* Block = PC.GetWorld()->SpawnActor<AStaticMeshActor>(At + FVector(0, 0, .5 * Height - Half), FRotator::ZeroRotator);
			if (!Block) return false;
			Block->SetMobility(EComponentMobility::Movable);
			Block->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
			Block->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAll"));
			Block->SetActorScale3D(FVector(3., 3., .01 * Height));
			Pawn->SetCanBeDamaged(false);
			Roof = Block;
			Climber = Pawn;
			Ground = At.Z;
			RoofUntil = PC.GetWorld()->GetTimeSeconds() + 20.;
			return false;
		}
		return false;
	}

	int32 Moved() const
	{
		int32 Count = 0;
		for (const bool bOne : bMoved) Count += bOne ? 1 : 0;
		return Count;
	}

	// Every seat is taken, by one player and otherwise by bots with their own names.
	bool IsFull(const ASearchDestroyGameState& State) const
	{
		TSet<uint32> Slots;
		TSet<FString> Names;
		int32 Bots = 0;
		for (const APlayerState* Entry : State.PlayerArray)
		{
			const auto* Player = Cast<ASearchDestroyPlayerState>(Entry);
			if (!IsValid(Player) || !Player->Slot) return false;
			Slots.Add(Player->Slot);
			if (!Player->IsABot()) continue;
			++Bots;
			Names.Add(Player->GetPlayerName());
			if (!ProMod::FPlayerPreferences::IsCallsign(Player->GetPlayerName())) return false;
		}
		return Slots.Num() == Seats && Bots == Seats - 1 && Names.Num() == Bots;
	}

	void Watch(const ASearchDestroyGameState& State)
	{
		bPlanted |= State.Snapshot().Phase == ProMod::EMatchPhase::Planted;
		for (const APlayerState* Entry : State.PlayerArray)
		{
			const auto* Player = Cast<ASearchDestroyPlayerState>(Entry);
			if (!IsValid(Player) || !Player->IsABot() || !Player->Slot || !Player->GetPawn()) continue;
			const int32 Index = int32(Player->Slot) - 1;
			const APawn* Pawn = Player->GetPawn();
			const FVector At = Pawn->GetActorLocation();
			// A respawn elsewhere is not a walk.
			if (Lives[Index] != Pawn)
			{
				Lives[Index] = Pawn;
				Origins[Index] = At;
			}
			bMoved[Index] |= FVector::Dist2D(At, Origins[Index]) > 800.;
			bCarried |= Player->bCarrier;
		}
	}

public:
	FSession(FAutomationTestBase& InTest, bool bInDuel) : Test(InTest), bDuel(bInDuel), Seats(bInDuel ? 2 : 10) {}

	virtual bool Update() override
	{
		const double Now = FPlatformTime::Seconds();
		UWorld* World = nullptr;
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			if (Context.WorldType == EWorldType::PIE && Context.World() && Context.World()->GetNetMode() == NM_ListenServer) World = Context.World();
		}
		auto* PC = World && World->HasBegunPlay() ? World->GetFirstPlayerController() : nullptr;
		auto* Mode = World ? World->GetAuthGameMode<ASearchDestroyGameMode>() : nullptr;
		const auto* State = World ? World->GetGameState<ASearchDestroyGameState>() : nullptr;
		auto* Own = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
		if (Now > Deadline)
		{
			const auto View = State ? State->Snapshot() : ProMod::FMatchSnapshot();
			Test.AddError(FString::Printf(TEXT("Bots timed out at step %d: %d players, phase %d, round %u, score %u to %u, %d bots moved, carried %d, %d rests"),
				Step, State ? State->PlayerArray.Num() : 0, int32(View.Phase), View.Round, View.BlueScore, View.OrangeScore, Moved(), bCarried ? 1 : 0, Rests));
			return true;
		}
		if (!PC || !Mode || !State || !Own) return false;
		const auto View = State->Snapshot();
		if (Now > NextNote)
		{
			NextNote = Now + 15.;
			Test.AddInfo(FString::Printf(TEXT("Step %d, phase %d, round %u, score %u to %u, %d bots moved, carried %d, planted %d"), Step,
				int32(View.Phase), View.Round, View.BlueScore, View.OrangeScore, Moved(), bCarried ? 1 : 0, bPlanted ? 1 : 0));
		}
		switch (Step)
		{
		case 0:
			if (!bDuel)
			{
				if (!Own->bPickTeam) return false;
				Test.TestEqual(TEXT("Bots wait for the first player"), State->PlayerArray.Num(), 1);
				Own->RequestTeam(1);
				Own->RequestClass(0);
			}
			++Step;
			return false;
		case 1:
			if (bDuel) ChooseOwnLoadout(*PC);
			if (!IsFull(*State) || !Own->bReadyForSpawn) return false;
			if (!bDuel)
			{
				Watch(*State);
				if (!State->bPaused || View.Phase != ProMod::EMatchPhase::WarmUp || !PC->GetPawn() || Moved() < 5) return false;
				Test.TestFalse(TEXT("The warm-up has no case"), bCarried);
				// The match waits for the player only.
				for (const APlayerState* Entry : State->PlayerArray)
				{
					const auto* Player = Cast<ASearchDestroyPlayerState>(Entry);
					if (Player && Player->IsABot() && !Player->bReadyUp) return false;
				}
				Test.TestFalse(TEXT("Nobody marks the player as ready"), Own->bReadyUp);
				Mode->Objective(PC, View.Round, true, false);
			}
			++Step;
			return false;
		case 2:
			if (!bDuel && State->IsKnifeRound())
			{
				bKnives = true;
				Watch(*State);
				for (const auto& Kill : State->Kills) bStabbed |= Kill.Cause == FFieldKill::Knife;
			}
			if (View.Phase != ProMod::EMatchPhase::Live || !PC->GetPawn()) return false;
			if (!bDuel)
			{
				Test.TestTrue(TEXT("The knife round comes first, without a case"), bKnives && !bCarried);
				Test.TestTrue(TEXT("A bot kills with its knife"), bStabbed);
				Test.AddInfo(View.Attackers == ProMod::ETeam::Blue ? TEXT("Blue attacks first") : TEXT("Orange attacks first"));
				for (const APlayerState* Entry : State->PlayerArray)
				{
					Test.TestTrue(TEXT("Everybody has a body when the round goes live"), IsValid(Entry) && Entry->GetPawn());
				}
				PC->GetPawn()->SetCanBeDamaged(false);
				for (bool& bOne : bMoved) bOne = false;
			}
			++Step;
			return false;
		case 3:
			Watch(*State);
			if (bDuel)
			{
				// The bot has to find a player who stands still and win a point.
				if (!View.OrangeScore && !View.BlueScore) return false;
				Test.TestTrue(TEXT("The bot scores, not the player"), View.OrangeScore == 1 || (!Own->IsBlue() && View.BlueScore == 1));
				++Step;
				return false;
			}
			if (View.Round < 2 && View.Phase != ProMod::EMatchPhase::RoundOver) return false;
			{
				int32 Deaths = 0;
				for (const APlayerState* Entry : State->PlayerArray)
				{
					if (const auto* Player = Cast<ASearchDestroyPlayerState>(Entry)) Deaths += Player->Deaths;
				}
				Test.TestTrue(FString::Printf(TEXT("At least seven of nine bots leave their start, %d did"), Moved()), Moved() >= 7);
				Test.TestTrue(TEXT("A bot picks up the case"), bCarried);
				Test.TestTrue(FString::Printf(TEXT("Bots fight, %d deaths"), Deaths), Deaths > 0);
				Test.AddInfo(bPlanted ? TEXT("A bot planted the case") : TEXT("The round ended before a plant"));
			}
			Own->RequestTeam(2);
			Test.TestFalse(TEXT("A bot makes room on the other team"), Own->IsBlue());
			++Step;
			return false;
		default:
			return bDuel ? LeavesRoof(*PC, *State) : IsFull(*State);
		}
	}
};

bool Run(FAutomationTestBase& Test, bool bDuel)
{
	if (!Test.TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = bDuel ? TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa.Lvl_Wawa") : TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_ListenServer);
	P.EditorPlaySettings->SetPlayNumberOfClients(1);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17957);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 640;
	P.EditorPlaySettings->NewWindowHeight = 360;
	P.AdditionalUrlOptions = bDuel ? TEXT("?ProModMode=DM?MaxPlayers=2?ProModBots=3") : TEXT("?ProModMode=SD?MaxPlayers=10?ProModRules=1?ProModKnife=1?ProModBots=3");
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(FSession(Test, bDuel));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyBotsTest, "CallOfProMod.SearchDestroy.Bots",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyBotsTest::RunTest(const FString& Parameters)
{
	return BotTests::Run(*this, false);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyBotDuelTest, "CallOfProMod.SearchDestroy.BotDuel",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyBotDuelTest::RunTest(const FString& Parameters)
{
	return BotTests::Run(*this, true);
}

#endif
