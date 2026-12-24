#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Editor.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "Equipment/FieldShot.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "Kismet/GameplayStatics.h"
#include "Match/FieldScore.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UObject/UnrealType.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldScoreTest, "CallOfProMod.Match.FieldScore",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldScoreTest::RunTest(const FString& Parameters)
{
	using namespace ProMod;
	using Mode = EFieldMode;
	using Award = EFieldAward;
	auto Check = [this](Mode Game, bool bProMod, Award Event, int32 Score, int32 Popup)
	{
		const auto Points = FieldPoints(Game, bProMod, Event);
		TestTrue(FString::Printf(TEXT("Mode %d, ProMod %d, event %d gives %d points and +%d"),
			int32(Game), int32(bProMod), int32(Event), Score, Popup), Points.Score == Score && Points.Popup == Popup);
	};
	Check(Mode::SearchDestroy, false, Award::Kill, 5, 50);
	Check(Mode::SearchDestroy, false, Award::Assist, 2, 20);
	Check(Mode::TeamDeathmatch, false, Award::Kill, 10, 10);
	Check(Mode::TeamDeathmatch, false, Award::Assist, 2, 2);
	for (const Mode Game : {Mode::SearchDestroy, Mode::TeamDeathmatch, Mode::Duel, Mode::FreeForAll})
	{
		const bool bTeam = Game == Mode::SearchDestroy || Game == Mode::TeamDeathmatch;
		Check(Game, true, Award::Kill, 5, 5);
		Check(Game, true, Award::Assist, bTeam ? 3 : 0, bTeam ? 3 : 0);
		if (!bTeam)
		{
			Check(Game, false, Award::Kill, 5, 5);
			Check(Game, false, Award::Assist, 0, 0);
		}
		for (const Award Event : {Award::Plant, Award::Defuse})
		{
			const bool bSearch = Game == Mode::SearchDestroy;
			Check(Game, false, Event, bSearch ? 10 : 0, bSearch ? 100 : 0);
			Check(Game, true, Event, bSearch ? 3 : 0, bSearch ? 3 : 0);
		}
	}

	TestTrue(TEXT("A lost score popup is sent again before it fades"),
		GetDefault<ASearchDestroyPlayerState>()->GetNetUpdateFrequency() >= 10.f);

	FFieldWounds Wounds;
	for (uint32 Shooter : {0u, 1u, 2u, 5u, 6u, 6u, 7u, 9u, 10u, 11u}) Wounds.Record(1, Shooter);
	Wounds.Leave(7);
	TestEqual(TEXT("Distinct enemy helpers except the killer and departed seat"),
		int32(Wounds.TakeAssists(1, 9)), (1 << 5) | (1 << 9));
	TestEqual(TEXT("Repeated death has no helpers"), int32(Wounds.TakeAssists(1, 9)), 0);
	Wounds.Record(10, 2);
	Wounds.Clear(10);
	TestEqual(TEXT("Recovered victim"), int32(Wounds.TakeAssists(10, 1)), 0);
	Wounds.Record(10, 2);
	Wounds.Leave(10);
	TestEqual(TEXT("New occupant of victim seat"), int32(Wounds.TakeAssists(10, 1)), 0);
	Wounds.Record(10, 2);
	TestEqual(TEXT("Life removed without killer"), int32(Wounds.TakeAssists(10, 0)), 0);
	TestEqual(TEXT("Removal clears contributions"), int32(Wounds.TakeAssists(10, 1)), 0);

	FFieldScorePopup Burst;
	float Alpha = 0.f;
	for (int32 I = 1; I <= 3; ++I)
	{
		Burst.Add(5, I * .5);
		TestEqual(TEXT("Accumulate during a burst"), Burst.Read(I * .5, Alpha), I * 5);
	}
	TestTrue(TEXT("Full brightness from last event"), Burst.Read(2.24, Alpha) == 15 && Alpha == 1.f);
	TestTrue(TEXT("Halfway through fade"), Burst.Read(2.4, Alpha) == 15 && FMath::IsNearlyEqual(Alpha, .5f));
	Burst.Add(0, 2.45);
	TestTrue(TEXT("Rejected event cannot prolong feedback"), Burst.Read(2.56, Alpha) == 0 && Alpha == 0.f);
	Burst.Add(3, 3.);
	TestEqual(TEXT("Fresh burst"), Burst.Read(3., Alpha), 3);
	return !HasAnyErrors();
}

namespace FieldScoreTests
{
using namespace ProMod;
using PS = ASearchDestroyPlayerState;

PS* Find(UWorld* World, uint32 Slot)
{
	for (APlayerState* Other : World->GetGameState()->PlayerArray)
	{
		auto* Player = Cast<PS>(Other);
		if (Player && Player->Slot == Slot) return Player;
	}
	return nullptr;
}

// Damage 0 asks for the headshot of the weapon in hand.
void Hit(FAutomationTestBase& Test, APawn* From, APawn* To, float Damage = 0.f)
{
	FieldHitbox::FPose Body;
	const auto* Combat = To->FindComponentByClass<USearchDestroyCombat>();
	if (!Test.TestTrue(TEXT("Living body on the server"), Combat &&
		Combat->GetHitPose(USearchDestroyCombat::ShotDelay(*From), Body))) return;
	const FVector Direction = (Body.At(FieldHitbox::Head) - From->GetPawnViewLocation()).GetSafeNormal();
	const auto Shot = FieldShot::Resolve(*From, Direction);
	if (!Test.TestTrue(TEXT("Clear server lane at head height"), Shot.Hit.GetActor() == To)) return;
	if (!Damage)
	{
		Damage = float(Shot.Damage(0));
		if (!Test.TestEqual(TEXT("Close Kestrel headshot"), Damage, 78.f)) return;
	}
	UGameplayStatics::ApplyPointDamage(To, Damage, Direction, Shot.Hit, From->GetController(), From, nullptr);
}

class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	int32 Step = 0;
	const double Deadline = FPlatformTime::Seconds() + 120.;
	bool bSawKill = false;
	bool bSawAssist = false;

	bool Agrees(UWorld* World, int32 Round)
	{
		const auto View = World->GetGameState<ASearchDestroyGameState>()->Snapshot();
		const auto* Killer = Find(World, 1);
		const auto* Helper = Find(World, 2);
		const auto* Victim = Find(World, 6);
		return View.Phase == EMatchPhase::RoundOver && View.BlueScore == uint32(Round) && !View.OrangeScore &&
			Killer && Killer->GetScore() == Round * 5 && Killer->Kills == Round && !Killer->Assists &&
			Helper && Helper->GetScore() == 3 && !Helper->Kills && Helper->Assists == 1 &&
			Victim && Victim->GetScore() == 0 && Victim->Deaths == Round;
	}

public:
	explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Scoring timeout at step %d, kill popup %d, assist popup %d"),
				Step, int32(bSawKill), int32(bSawAssist)));
			return true;
		}
		UWorld* Server = nullptr;
		UWorld* Clients[11] = {};
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			auto* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay() ||
				!World->GetGameState<ASearchDestroyGameState>()) continue;
			if (World->GetNetMode() == NM_DedicatedServer) Server = World;
			if (World->GetNetMode() != NM_Client) continue;
			auto* PC = World->GetFirstPlayerController();
			const auto* Local = PC ? PC->GetPlayerState<PS>() : nullptr;
			if (Local && Local->Slot <= 10) Clients[Local->Slot] = World;
		}
		if (!Server || !Clients[1] || !Clients[2] || !Clients[6]) return false;
		auto* Killer = Find(Server, 1);
		auto* Helper = Find(Server, 2);
		auto* Victim = Find(Server, 6);
		if (!Killer || !Helper || !Victim) return false;
		auto Local = [&](int32 Slot) { return Clients[Slot]->GetFirstPlayerController()->GetPlayerState<PS>(); };
		if (Step == 0)
		{
			for (auto* World : {Server, Clients[1], Clients[2], Clients[6]})
			{
				World->GetWorldSettings()->MaxUndilatedFrameTime = .05f;
#if DO_ENABLE_NET_TEST
				FPacketSimulationSettings Settings;
				Settings.PktLag = 40;
				Settings.PktLoss = 2;
				World->GetNetDriver()->SetPacketSimulationSettings(Settings);
#endif
			}
#if DO_ENABLE_NET_TEST
			Test.AddInfo(TEXT("Dedicated server plus three clients, 40 ms and 2% loss per direction"));
#endif
			// Partial lobbies need one player per side. Ready both attackers first.
			Local(1)->RequestClass(0);
			Local(2)->RequestClass(0);
			++Step;
			return false;
		}
		if (Step == 1)
		{
			if (!Killer->bReadyForSpawn || !Helper->bReadyForSpawn) return false;
			Local(6)->RequestClass(0);
			++Step;
			return false;
		}

		const int32 Round = Step <= 3 ? 1 : 2;
		if (Step == 3 || Step == 6)
		{
			bool bSynced = true;
			for (uint32 Viewer : {1u, 2u, 6u})
			{
				auto* World = Clients[Viewer];
				bSynced &= Agrees(World, Round);
				const auto& Lines = World->GetGameState<ASearchDestroyGameState>()->Kills;
				bSynced &= Lines.Num() == Round && Lines.Last().KillerSlot == 1 && Lines.Last().VictimSlot == 6 &&
					FieldTuning::IsWeapon(Lines.Last().Cause) && !Lines.Last().Killer.IsEmpty() && !Lines.Last().Victim.IsEmpty();
				for (uint32 Slot : {1u, 2u, 6u})
				{
					const auto* Other = Find(World, Slot);
					if (!Other) continue;
					float Alpha = 0.f;
					if (Slot != Viewer)
					{
						const auto* Property = FindFProperty<FStructProperty>(PS::StaticClass(), TEXT("Popup"));
						if (!Test.TestNotNull(TEXT("Private score feedback field"), Property)) return true;
						const auto* Received = Property->ContainerPtrToValuePtr<FFieldScorePopup>(Other);
						if (!Test.TestEqual(TEXT("No observer received private score data"), Received->Read(0., Alpha), 0)) return true;
					}
					const int32 Points = Other->ScorePopup(Alpha);
					if (Slot != Viewer || Slot == 6 || (Slot == 2 && Round == 2))
					{
						if (!Test.TestTrue(TEXT("No other player's feedback or stale assist"), Points == 0 && Alpha == 0.f)) return true;
					}
					else if (Points)
					{
						if (!Test.TestTrue(TEXT("Correct private award"), Points == (Slot == 1 ? 5 : 3) && Alpha > 0.f)) return true;
						if (Slot == 1) bSawKill = true;
						else bSawAssist = true;
					}
				}
			}
			if (!bSynced || !bSawKill || !bSawAssist) return false;
			if (Round == 2)
			{
				Test.AddInfo(TEXT("Three clients agree on 2-0, 10/3/0 personal points after recovery and the kill list"));
				return true;
			}
			bSawKill = false;
			++Step;
			return false;
		}

		const auto View = Server->GetGameState<ASearchDestroyGameState>()->Snapshot();
		if (View.Round != uint32(Round) || View.Phase != EMatchPhase::Live) return false;
		auto* From = Killer->GetPawn<ACharacter>();
		auto* Prior = Helper->GetPawn<ACharacter>();
		auto* Target = Victim->GetPawn<ACharacter>();
		if (!From || !Prior || !Target) return false;
		auto* Health = Target->FindComponentByClass<UFieldHealthComponent>();
		if (!Health) return false;
		if (Step != 5)
		{
			// Isolate traces from map geometry. Use the actual authority damage receiver.
			for (auto* Pawn : {From, Prior, Target}) Pawn->GetCharacterMovement()->DisableMovement();
			From->SetActorLocation(FVector(-180, 0, 3000));
			Prior->SetActorLocation(FVector(Round == 1 ? 110 : 265, 0, 3000));
			Target->SetActorLocation(FVector(Round == 1 ? 265 : 110, 0, 3000));
			Test.TestTrue(TEXT("Blast path is independent of player order"),
				FieldGrenadeTuning::HasBlastPath(*Server, FVector(0,0,3000), FVector(265,0,3000)));
			From->SetActorLocation(FVector(0, -180, 3000));
			Prior->SetActorLocation(FVector(0, 180, 3000));
			Target->SetActorLocation(FVector(500, 0, 3000));
			Hit(Test, Prior, Target, 15.f);
			Hit(Test, Prior, Target, 15.f);
			if (!Test.TestEqual(TEXT("Two valid wounds"), Health->GetHealth(), 70.f)) return true;
			if (Round == 2)
			{
				++Step;
				return false;
			}
		}
		else if (Health->GetHealth() != FieldTuning::MaxHealth) return false;
		Hit(Test, From, Target, 25.f);
		Hit(Test, From, Target);
		if (!Test.TestFalse(TEXT("Headshot eliminated the victim before a repeated callback"), Health->IsAlive())) return true;
		Server->GetAuthGameMode<ASearchDestroyGameMode>()->Eliminate(Target, From);
		Test.TestTrue(TEXT("Server scores the kill once, excluding killer and recovered damage from assists"), Agrees(Server, Round));
		++Step;
		return Test.HasAnyErrors();
	}
};

// The host and a guest each wound one bot and kill another in the same moment.
class FBotSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	const double Deadline = FPlatformTime::Seconds() + 300.;
	double NextRequest = 0.;
	bool bHit = false;
	bool bSeen[2] = {};

	static void Join(PS& Player)
	{
		if (Player.bPickTeam) Player.RequestTeam(1);
		if (!Player.Slot || Player.SelectedClass != 255) return;
		for (uint8 Id = 0; Id < FieldTuning::ClassCount; ++Id)
		{
			if (!Player.CanSelectClass(Id)) continue;
			Player.RequestClass(Id);
			return;
		}
	}

public:
	explicit FBotSession(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		const double Now = FPlatformTime::Seconds();
		if (Now > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Bot scoring timeout, shots %d, host popup %d, guest popup %d"),
				int32(bHit), int32(bSeen[0]), int32(bSeen[1])));
			return true;
		}
		UWorld* Worlds[2] = {};
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			auto* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
			if (World->GetNetMode() == NM_ListenServer) Worlds[0] = World;
			if (World->GetNetMode() == NM_Client) Worlds[1] = World;
		}
		PS* Own[2] = {};
		for (int32 I = 0; I < 2; ++I)
		{
			auto* PC = Worlds[I] && Worlds[I]->GetGameState<ASearchDestroyGameState>() ? Worlds[I]->GetFirstPlayerController() : nullptr;
			Own[I] = PC ? PC->GetPlayerState<PS>() : nullptr;
			if (!Own[I]) return false;
			Worlds[I]->GetWorldSettings()->MaxUndilatedFrameTime = .05f;
		}
		if (bHit)
		{
			for (int32 I = 0; I < 2; ++I)
			{
				float Alpha = 0.f;
				const int32 Points = Own[I]->ScorePopup(Alpha);
				if (!Points) continue;
				if (!Test.TestEqual(I ? TEXT("Guest sees a kill and an assist on bots") : TEXT("Host sees a kill and an assist on bots"),
					Points, 8)) return true;
				bSeen[I] = Own[I]->GetScore() == 8 && Own[I]->Kills == 1 && Own[I]->Assists == 1;
			}
			return bSeen[0] && bSeen[1];
		}

		auto* Server = Worlds[0];
		auto* Mode = Server->GetAuthGameMode<ASearchDestroyGameMode>();
		const auto View = Server->GetGameState<ASearchDestroyGameState>()->Snapshot();
		PS* Players[2] = {Own[0], Own[1]->Slot ? Find(Server, Own[1]->Slot) : nullptr};
		if (Now > NextRequest)
		{
			NextRequest = Now + .5;
			for (auto* Player : Own) Join(*Player);
			for (auto* Player : Players)
			{
				if (View.Phase != EMatchPhase::WarmUp || !Player || !Player->bReadyForSpawn || Player->bReadyUp) continue;
				Mode->Objective(Player->GetOwningController(), View.Round, true, false);
			}
		}
		if (View.Phase != EMatchPhase::Live || !Players[1]) return false;
		if (!Test.TestTrue(TEXT("Both players are on Blue"), Players[0]->IsBlue() && Players[1]->IsBlue())) return true;

		ACharacter* Pawns[4] = {Players[0]->GetPawn<ACharacter>(), Players[1]->GetPawn<ACharacter>()};
		int32 Count = 2;
		for (uint32 Slot = PlayersPerTeam + 1; Slot <= 2 * PlayersPerTeam && Count < 4; ++Slot)
		{
			const auto* Bot = Find(Server, Slot);
			if (Bot && Bot->IsABot() && View.Players[Slot - 1].bAlive && Bot->GetPawn()) Pawns[Count++] = Bot->GetPawn<ACharacter>();
		}
		if (!Test.TestTrue(TEXT("Two players and two bots stand when the round goes live"), Pawns[0] && Pawns[1] && Count == 4)) return true;
		const FVector Places[4] = {{0, -180, 3000}, {0, 180, 3000}, {500, -300, 3000}, {500, 300, 3000}};
		for (int32 I = 0; I < 4; ++I)
		{
			Pawns[I]->GetCharacterMovement()->DisableMovement();
			Pawns[I]->SetActorLocation(Places[I]);
		}
		Hit(Test, Pawns[0], Pawns[2], 15.f);
		Hit(Test, Pawns[1], Pawns[3], 15.f);
		Hit(Test, Pawns[1], Pawns[2], 100.f);
		Hit(Test, Pawns[0], Pawns[3], 100.f);
		for (const auto* Player : Players)
		{
			Test.TestTrue(TEXT("The server counts a bot as a kill and an assist"),
				Player->GetScore() == 8 && Player->Kills == 1 && Player->Assists == 1);
		}
		bHit = true;
		return Test.HasAnyErrors();
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldScorePIETest, "CallOfProMod.Match.FieldScorePIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldScorePIETest::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(3);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17958);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 640;
	P.EditorPlaySettings->NewWindowHeight = 360;
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	P.AdditionalUrlOptions = TEXT("?ProModMode=SD?ProModRules=1?Practice=1");
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(FieldScoreTests::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FBotScorePIETest, "CallOfProMod.Match.BotScorePIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FBotScorePIETest::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_ListenServer);
	P.EditorPlaySettings->SetPlayNumberOfClients(2);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17975);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 640;
	P.EditorPlaySettings->NewWindowHeight = 360;
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	P.AdditionalUrlOptions = TEXT("?ProModMode=SD?MaxPlayers=10?ProModRules=1?ProModBots=1");
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(FieldScoreTests::FBotSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
