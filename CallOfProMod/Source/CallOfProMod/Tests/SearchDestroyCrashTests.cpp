#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Editor.h"
#include "Effects/MapMood.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Objective/ObjectiveCase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Match/Weather.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/OwnLoadoutChoice.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"

namespace SearchDestroyCrash
{
bool OnStart(APawn* Pawn, uint32 Slot)
{
	if (!Pawn || !Pawn->HasActorBegunPlay()) return false;
	const FName Tag(*FString::Printf(TEXT("Quarter%u"), Slot));
	for (TActorIterator<APlayerStart> It(Pawn->GetWorld()); It; ++It)
	{
		if (It->PlayerStartTag == Tag) return FVector::Dist(It->GetActorLocation(), Pawn->GetActorLocation()) < 30.;
	}
	return false;
}

class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	const bool bFFA;
	const int32 Count;
	const uint32 Victim;
	const double Deadline = FPlatformTime::Seconds() + 150.;
	int32 Step = 0;
	int32 WarmUp = 0;
	uint64 DownAt = 0;
	FVector Occupied = FVector::ZeroVector;
	FString WinnerName;
	TSet<uint32> SawDeath;

	bool Agrees(UWorld* World, int32 Score, bool bAlive) const
	{
		auto* GS = World->GetGameState<ASearchDestroyGameState>();
		if (!GS || GS->Mode != (bFFA ? EFieldMode::FreeForAll : EFieldMode::TeamDeathmatch) ||
			GS->bPractice || GS->bProMod || GS->PlayerArray.Num() != Count) return false;
		const auto View = GS->Snapshot();
		if (View.Phase != ProMod::EMatchPhase::Live || View.OrangeScore ||
			View.BlueScore != uint32(bFFA ? 0 : Score) || (bFFA && View.Kills[0] != uint32(Score))) return false;
		for (const auto& Player : View.Players)
		{
			// A partial FFA roster fills slots 1, 6, 2 in that order.
			const bool bPresent = !bFFA || Player.Id == 1 || Player.Id == 6 || Player.Id == 2;
			if (Player.bAlive != (bPresent && (Player.Id != Victim || bAlive))) return false;
		}
		for (const APlayerState* Player : GS->PlayerArray)
		{
			const auto* PS = Cast<ASearchDestroyPlayerState>(Player);
			if (!PS || !PS->Slot || PS->SelectedClass != 255 || !PS->CanSelectClass(0) || !PS->CanSelectClass(3) ||
				PS->Kills != (PS->Slot == 1 ? Score : 0) || PS->Deaths != (PS->Slot == Victim ? Score : 0)) return false;
		}
		return true;
	}

	// Everybody plays without a score until the last player is ready.
	void PassWarmUp(ASearchDestroyGameMode& Mode, const TMap<uint32, UWorld*>& Clients, const TMap<uint32, APawn*>& Pawns, uint64 Now)
	{
		const auto* GS = Mode.GetGameState<ASearchDestroyGameState>();
		const auto Ready = [&Clients](uint32 First, uint32 Last)
		{
			for (uint32 Slot = First; Slot <= Last; ++Slot)
			{
				auto* PC = Clients[Slot]->GetFirstPlayerController();
				FKey Key = EKeys::F;
				if (const auto* HUD = Cast<AProModHUD>(PC->GetHUD())) Key = HUD->GetDesktopControls().KeyForAction(Key);
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
			}
		};
		if (WarmUp == 0)
		{
			if (Pawns.Num() != Count) return;
			for (const auto& Client : Clients)
			{
				const auto* State = Client.Value->GetGameState<ASearchDestroyGameState>();
				const auto* PC = Client.Value->GetFirstPlayerController();
				const auto* HUD = Cast<AProModHUD>(PC->GetHUD());
				if (State->Snapshot().Phase != ProMod::EMatchPhase::WarmUp || !State->bPaused || !PC->GetPawn() ||
					!HUD || HUD->GetPage() != ProMod::EFrontPage::Play) return;
			}
			Test.TestTrue(TEXT("Opponents can fight in the warm-up"), Mode.CanDamage(Pawns[1], Pawns[Victim]));
			DownAt = Now;
			Mode.Eliminate(Pawns[Victim], Pawns[1]);
			Test.TestTrue(TEXT("The warm-up shows the kill"), GS->Kills.Num() == 1 && !GS->Snapshot().Players[Victim - 1].bAlive);
			++WarmUp;
		}
		else if (WarmUp == 1)
		{
			if (!Pawns.Contains(Victim)) return;
			Test.TestTrue(TEXT("The warm-up respawns after three seconds"), Now - DownAt >= 3000 && Now - DownAt < 4000);
			Ready(1, Count - 1);
			DownAt = Now;
			++WarmUp;
		}
		else if (WarmUp == 2)
		{
			// Longer than the countdown, so nine ready players clearly do not start the match.
			if (Now - DownAt < 6000) return;
			Test.TestTrue(TEXT("The match waits for the last player"), GS->Snapshot().Phase == ProMod::EMatchPhase::WarmUp &&
				GS->SecondsToStart() == INDEX_NONE);
			for (const APlayerState* Player : GS->PlayerArray)
			{
				const auto* PS = CastChecked<ASearchDestroyPlayerState>(Player);
				Test.TestEqual(TEXT("Everybody but the last player is ready"), bool(PS->bReadyUp), PS->Slot != uint32(Count));
			}
			Ready(Count, Count);
			++WarmUp;
		}
		else if (GS->Snapshot().Phase != ProMod::EMatchPhase::WarmUp)
		{
			Test.TestTrue(TEXT("The match starts with an empty kill list"), GS->Kills.IsEmpty() && !GS->bPaused);
			++WarmUp;
		}
	}

public:
	FSession(FAutomationTestBase& InTest, bool bIndividual)
		: Test(InTest), bFFA(bIndividual), Count(bFFA ? 3 : 10), Victim(bFFA ? 2 : 6) {}

	virtual bool Update() override
	{
		UWorld* Server = nullptr;
		TMap<uint32, UWorld*> Clients;
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			auto* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay() ||
				!World->GetMapName().EndsWith(TEXT("Lvl_Crash"))) continue;
			if (World->GetNetMode() == NM_DedicatedServer) Server = World;
			if (World->GetNetMode() != NM_Client) continue;
			auto* PC = World->GetFirstPlayerController();
			auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PS->bPickTeam) PS->RequestTeam(0);
			if (!PS || !PS->Slot || !PC->IsLocalPlayerController()) continue;
			ChooseOwnLoadout(*PC);
			Clients.Add(PS->Slot, World);
		}
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Crash timeout at step %d, %d/%d clients, %d saw death"),
				Step, Clients.Num(), Count, SawDeath.Num()));
			return true;
		}
		if (!Server) return false;
		if (Step == 4)
		{
			if (Clients.Num() != Count - 1 || Clients.Contains(1)) return false;
			for (const auto& Client : Clients)
			{
				const auto* GS = Client.Value->GetGameState<ASearchDestroyGameState>();
				if (!GS || GS->PlayerArray.Num() != Count - 1 || GS->FinalNames.IsEmpty()) return false;
				Test.TestTrue(TEXT("FFA winner survives disconnect"), GS->Snapshot().WinnerId == 1 &&
					GS->Snapshot().Kills[0] == 20 && GS->FinalNames[0] == WinnerName);
				Test.TestTrue(TEXT("Final board counts down to the next match"), GS->SecondsToStart() > 0 && GS->SecondsToStart() <= 15);
			}
			++Step;
			return Test.HasAnyErrors();
		}
		if (Step == 5)
		{
			// The same map restarts in place. Both remaining clients stay connected.
			for (const auto& Client : Clients)
			{
				const auto* GS = Client.Value->GetGameState<ASearchDestroyGameState>();
				if (!GS || !GS->FinalNames.IsEmpty() || GS->Snapshot().Phase != ProMod::EMatchPhase::Live ||
					!Client.Value->GetFirstPlayerController()->GetPawn()) return false;
				const auto* PS = Client.Value->GetFirstPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
				if (PS->Deaths || PS->Kills) return false;
				const auto View = GS->Snapshot();
				Test.TestTrue(TEXT("A finished match restarts from zero"), !View.WinnerId && !View.Kills[0] &&
					!View.Players[0].bAlive && View.Players[1].bAlive && View.Players[5].bAlive && GS->SecondsToStart() == INDEX_NONE);
			}
			return Clients.Num() == Count - 1;
		}
		if (Clients.Num() != Count) return false;
		auto* Mode = Server->GetAuthGameMode<ASearchDestroyGameMode>();
		if (!Test.TestNotNull(TEXT("Authoritative Crash mode"), Mode)) return true;
		TMap<uint32, APawn*> Pawns;
		for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
		{
			auto* PC = It->Get();
			auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PC->GetPawn()) Pawns.Add(PS->Slot, PC->GetPawn());
		}
		const uint64 Now = uint64(Server->GetTimeSeconds() * 1000.);
		if (!bFFA && WarmUp < 4)
		{
			PassWarmUp(*Mode, Clients, Pawns, Now);
			return Test.HasAnyErrors();
		}
		if (Step == 3)
		{
			const auto View = Server->GetGameState<ASearchDestroyGameState>()->Snapshot();
			if (View.Phase != ProMod::EMatchPhase::MatchOver)
			{
				if (Pawns.Contains(Victim)) Mode->Eliminate(Pawns[Victim], Pawns[1]);
				return false;
			}
			UGameplayStatics::SetGlobalTimeDilation(Server, 1.f);
			Test.TestTrue(TEXT("First to twenty wins FFA"), View.WinnerId == 1 && View.Kills[0] == 20);
			WinnerName = Pawns[1]->GetPlayerState()->GetPlayerName();
			UGameplayStatics::OpenLevel(Clients[1], FName(UGameMapsSettings::GetGameDefaultMap()), true);
			++Step;
			return Test.HasAnyErrors();
		}
		if (Step == 1)
		{
			for (const auto& Client : Clients)
			{
				if (Agrees(Client.Value, 1, false)) SawDeath.Add(Client.Key);
			}
			if (!Pawns.Contains(Victim)) return false;
			Test.TestTrue(TEXT("Three second respawn"), Now - DownAt >= 3000 && Now - DownAt < 4000);
			Test.TestEqual(TEXT("All clients saw the scored elimination"), SawDeath.Num(), Count);
			if (bFFA)
			{
				Test.TestTrue(TEXT("FFA avoids an occupied respawn"),
					FVector::Dist2D(Pawns[Victim]->GetActorLocation(), Occupied) > 800.);
			}
			else
			{
				FCollisionQueryParams Query(SCENE_QUERY_STAT(SearchDestroyCrashRespawn), false);
				for (const auto& Player : Pawns) Query.AddIgnoredActor(Player.Value);
				const FVector Head = Pawns[Victim]->GetActorLocation() + FVector(0,0,60);
				for (uint32 Slot = 1; Slot <= 5; ++Slot)
				{
					Test.TestTrue(TEXT("Respawn out of sight and range of every opponent"), Pawns.Contains(Slot) &&
						FVector::Dist2D(Pawns[Slot]->GetActorLocation(), Head) > 1500. &&
						Server->LineTraceTestByChannel(Pawns[Slot]->GetPawnViewLocation(), Head, ECC_Visibility, Query));
				}
			}
			Test.AddInfo(FString::Printf(TEXT("Crash respawn after %llu server ms"), Now - DownAt));
			++Step;
			return Test.HasAnyErrors();
		}
		const int32 Score = Step == 0 ? 0 : 1;
		if (Pawns.Num() != Count || !Agrees(Server, Score, true)) return false;
		for (const auto& Client : Clients)
		{
			if (!Client.Value->GetFirstPlayerController()->GetPawn() || !Agrees(Client.Value, Score, true)) return false;
		}
		if (Step == 2)
		{
			Test.AddInfo(FString::Printf(TEXT("Server and %d Crash clients agree on score and respawn"), Count));
			if (bFFA)
			{
				UGameplayStatics::SetGlobalTimeDilation(Server, 3.f);
				++Step;
				return false;
			}
			return true;
		}
		Test.TestFalse(TEXT("No objective in a respawn mode"), bool(TActorIterator<AObjectiveCase>(Server)));
		for (const auto& Client : Clients)
		{
			Test.TestFalse(TEXT("No objective on clients"), bool(TActorIterator<AObjectiveCase>(Client.Value)));
			const auto* Mood = Client.Value->GetSubsystem<UMapMood>();
			Test.TestTrue(TEXT("Every client has the weather of the match"), Mood &&
				Mood->GetIndex() == UMapMood::ForWeather(bFFA ? FieldWeather::Night : FieldWeather::Day));
		}
		for (const auto& Player : Pawns)
		{
			if (!bFFA)
			{
				Test.TestTrue(FString::Printf(TEXT("Slot %u at its Crash start"), Player.Key), OnStart(Player.Value, Player.Key));
				const FVector Pos = Player.Value->GetActorLocation();
				Test.TestTrue(TEXT("Team spawns at garage or apartments"), Player.Key <= 5 ?
					Pos.X > 4500. && Pos.Y < -1750. : Pos.X < -5100. && Pos.Y > 1200.);
			}
			else for (const auto& Other : Pawns)
			{
				if (Player.Key == Other.Key) continue;
				Test.TestTrue(TEXT("FFA players spawn apart"), FVector::Dist2D(Player.Value->GetActorLocation(),
					Other.Value->GetActorLocation()) > 800.);
			}
		}
		if (!Test.TestTrue(TEXT("Required seats"), Pawns.Contains(1) && Pawns.Contains(2) && Pawns.Contains(6))) return true;
		Test.TestEqual(TEXT("Same column can fight only in FFA"), Mode->CanDamage(Pawns[1], Pawns[2]), bFFA);
		Test.TestTrue(TEXT("Opposing columns can fight"), Mode->CanDamage(Pawns[1], Pawns[6]));
		if (!bFFA)
		{
			FCollisionQueryParams Query(SCENE_QUERY_STAT(SearchDestroyCrashSpawns), false);
			for (const auto& Player : Pawns) Query.AddIgnoredActor(Player.Value);
			int32 Exposed = 0;
			for (uint32 Blue = 1; Blue <= 5; ++Blue)
			{
				for (uint32 Orange = 6; Orange <= 10; ++Orange)
				{
					if (!Server->LineTraceTestByChannel(Pawns[Blue]->GetPawnViewLocation(),
						Pawns[Orange]->GetPawnViewLocation(), ECC_Visibility, Query)) ++Exposed;
				}
			}
			for (const FTransform& Point : Mode->GetSpawnPoints())
			{
				const FVector At = Point.GetLocation();
				Test.TestFalse(FString::Printf(TEXT("Room to respawn at %s"), *At.ToCompactString()),
					Server->OverlapBlockingTestByChannel(At, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(48.f, 98.f), Query));
				FHitResult Floor;
				Test.TestTrue(FString::Printf(TEXT("Floor below respawn %s"), *At.ToCompactString()),
					Server->LineTraceSingleByChannel(Floor, At, At - FVector(0,0,130), ECC_Pawn, Query) && Floor.Distance > 90.);
			}
			Test.TestEqual(TEXT("Crash respawn points"), Mode->GetSpawnPoints().Num(), 26);
			Test.AddInfo(FString::Printf(TEXT("Crash clear enemy spawn sight lines %d/25"), Exposed));
			Test.TestEqual(TEXT("Opposing Crash starts have cover"), Exposed, 0);
			Mode->Eliminate(Pawns[2], Pawns[1]);
			Test.TestTrue(TEXT("Friendly kill rejected"), Agrees(Server, 0, true) && IsValid(Pawns[2]));
		}
		DownAt = Now;
		Occupied = Pawns[Victim]->GetActorLocation();
		Mode->Eliminate(Pawns[Victim], Pawns[1]);
		if (bFFA) Test.TestTrue(TEXT("Occupy old start"), Pawns[1]->TeleportTo(Occupied, FRotator::ZeroRotator));
		Test.TestTrue(TEXT("One scoring elimination"), Agrees(Server, 1, false));
		++Step;
		return Test.HasAnyErrors();
	}
};


bool Start(FAutomationTestBase& Test, bool bFFA)
{
	if (!Test.TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(bFFA ? 3 : 10);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(bFFA ? 17955 : 17954);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 480;
	P.EditorPlaySettings->NewWindowHeight = 270;
	P.AdditionalUrlOptions = bFFA ? TEXT("?ProModMode=DM?ProModWeather=2") : TEXT("?ProModMode=TDM");
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(FSession(Test, bFFA));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyCrashTDM, "CallOfProMod.SearchDestroy.CrashTDMPIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyCrashTDM::RunTest(const FString& Parameters)
{
	return SearchDestroyCrash::Start(*this, false);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyCrashFFA, "CallOfProMod.SearchDestroy.CrashFFAPIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyCrashFFA::RunTest(const FString& Parameters)
{
	return SearchDestroyCrash::Start(*this, true);
}

#endif
