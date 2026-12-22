#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Match/RespawnRules.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRespawnSlotsTest, "CallOfProMod.SearchDestroy.RespawnSlots",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FRespawnSlotsTest::RunTest(const FString& Parameters)
{
	using namespace ProMod;
	FRespawnRules Rules;
	TestFalse(TEXT("Waiting lobby cannot score"), Rules.Eliminate(1, 6, 0));
	TestTrue(TEXT("Team match starts"), Rules.Start(false, 10));
	TestFalse(TEXT("Start cannot reset a live match"), Rules.Start(true, 10));
	const auto Opening = Rules.Snapshot();
	TestTrue(TEXT("Ten minute clock, no case or attacking side"), Opening.RemainingMs == 600'000 &&
		Opening.Attackers == ETeam::Unassigned && !Opening.CarrierId);
	for (uint32 I = 0; I < 10; ++I)
	{
		const auto& Player = Opening.Players[I];
		TestTrue(TEXT("Full five-a-side roster"), Player.Id == I + 1 && Player.bAlive &&
			Player.Team == (I < 5 ? ETeam::Blue : ETeam::Orange));
	}

	TestFalse(TEXT("No friendly fire"), Rules.Eliminate(1, 5, 10));
	TestFalse(TEXT("Invalid victim"), Rules.Eliminate(0, 6, 10));
	TestFalse(TEXT("Invalid shooter"), Rules.Eliminate(1, 11, 10));
	TestTrue(TEXT("Orange kills Blue"), Rules.Eliminate(1, 10, 100));
	TestFalse(TEXT("Duplicate death"), Rules.Eliminate(1, 10, 100));
	TestFalse(TEXT("Dead shooter"), Rules.Eliminate(10, 1, 100));
	FRespawnRules Blast = Rules;
	TestTrue(TEXT("A grenade scores for its fallen thrower"), Blast.Eliminate(10, 1, 100, true) && Blast.Snapshot().BlueScore == 1);
	TestFalse(TEXT("A blast on a teammate needs a death without a scorer"), Blast.Eliminate(2, 1, 100, true));
	TestFalse(TEXT("Stale server time"), Rules.Eliminate(2, 10, 99));
	TestTrue(TEXT("Still down after 2999 ms"), Rules.AdvanceTo(3099) && !Rules.Snapshot().Players[0].bAlive);
	TestTrue(TEXT("Respawn at 3000 ms"), Rules.AdvanceTo(3100) && Rules.Snapshot().Players[0].bAlive);
	TestTrue(TEXT("Self kill"), Rules.Eliminate(1, 1, 3100));
	TestTrue(TEXT("Environment death"), Rules.Eliminate(10, 0, 3100));

	TestTrue(TEXT("Disconnect while down"), Rules.SetConnected(1, false, 3101));
	TestTrue(TEXT("Disconnect while alive"), Rules.SetConnected(2, false, 3101));
	TestTrue(TEXT("Vacant slots stay dead"), Rules.AdvanceTo(6200) &&
		!Rules.Snapshot().Players[0].bAlive && !Rules.Snapshot().Players[1].bAlive);
	TestFalse(TEXT("Disconnected player cannot score"), Rules.Eliminate(10, 1, 6200));
	TestTrue(TEXT("Rejoin"), Rules.SetConnected(1, true, 6200));
	TestFalse(TEXT("Duplicate join cannot extend delay"), Rules.SetConnected(1, true, 7000));
	TestTrue(TEXT("Rejoin delay, then restored team"), Rules.AdvanceTo(9199) && !Rules.Snapshot().Players[0].bAlive &&
		Rules.AdvanceTo(9200) && Rules.Snapshot().Players[0].bAlive && Rules.Snapshot().Players[0].Team == ETeam::Blue);
	TestTrue(TEXT("Only one scoring death"), Rules.Snapshot().OrangeScore == 1 && Rules.Snapshot().BlueScore == 0);
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRespawnResultsTest, "CallOfProMod.SearchDestroy.RespawnResults",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FRespawnResultsTest::RunTest(const FString& Parameters)
{
	using namespace ProMod;
	for (bool bDuel : {false, true})
	{
		FRespawnRules Rules;
		Rules.Start(bDuel, 0);
		if (bDuel)
		{
			TestTrue(TEXT("Duel has just one player per side"), Rules.Snapshot().Players[0].bAlive &&
				Rules.Snapshot().Players[5].bAlive && !Rules.Snapshot().Players[1].Id && !Rules.Snapshot().Players[6].Id);
			TestFalse(TEXT("No third slot in duel"), Rules.SetConnected(2, true, 0));
		}
		const uint32 Limit = bDuel ? 10 : 50;
		for (uint32 I = 0; I < Limit; ++I)
		{
			TestTrue(TEXT("Match live below score limit"), Rules.Snapshot().Phase == EMatchPhase::Live);
			TestTrue(TEXT("One point per enemy kill"), Rules.Eliminate(6, 1, I * 3000));
		}
		TestTrue(TEXT("Score limit ends match"), Rules.Snapshot().BlueScore == Limit &&
			Rules.Snapshot().Phase == EMatchPhase::MatchOver && Rules.Snapshot().Winner == ETeam::Blue);
		TestFalse(TEXT("Match over blocks further respawns"), Rules.AdvanceTo(600'000));
		TestFalse(TEXT("Match over blocks new arrivals"), Rules.SetConnected(6, true, 600'000));
	}

	FRespawnRules Timed;
	Timed.Start(true, 100);
	TestTrue(TEXT("One-point lead"), Timed.Eliminate(1, 6, 100));
	TestTrue(TEXT("One millisecond left"), Timed.AdvanceTo(600'099) && Timed.Snapshot().RemainingMs == 1);
	TestFalse(TEXT("Clock expires before equalizer"), Timed.Eliminate(6, 1, 600'100));
	TestTrue(TEXT("Orange wins on time"), Timed.Snapshot().Result == ERoundResult::Timeout &&
		Timed.Snapshot().Winner == ETeam::Orange && Timed.Snapshot().BlueScore == 0);

	FRespawnRules Tied;
	Tied.Start(true, 0);
	TestTrue(TEXT("Tied expiry keeps game live at zero"), Tied.AdvanceTo(600'000) &&
		Tied.Snapshot().Phase == EMatchPhase::Live && Tied.Snapshot().RemainingMs == 0);
	TestTrue(TEXT("Disconnect cannot settle tie"), Tied.SetConnected(6, false, 600'000) &&
		Tied.SetConnected(6, true, 600'000) && Tied.Snapshot().Phase == EMatchPhase::Live);
	TestTrue(TEXT("Suicide cannot settle tie"), Tied.Eliminate(1, 1, 600'000) &&
		Tied.Snapshot().Phase == EMatchPhase::Live);
	TestTrue(TEXT("Next point decides"), Tied.Eliminate(1, 6, 603'000) &&
		Tied.Snapshot().Phase == EMatchPhase::MatchOver && Tied.Snapshot().Winner == ETeam::Orange);
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRespawnFreeForAllTest, "CallOfProMod.SearchDestroy.FreeForAll",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FRespawnFreeForAllTest::RunTest(const FString& Parameters)
{
	using namespace ProMod;
	FRespawnRules Rules;
	TestFalse(TEXT("Duel and free-for-all are exclusive"), Rules.Start(true, 0, true));
	TestTrue(TEXT("Free-for-all starts"), Rules.Start(false, 0, true));
	const auto Opening = Rules.Snapshot();
	for (const auto& Player : Opening.Players)
	{
		TestTrue(TEXT("Ten independent competitors"), Player.bAlive && Player.Team == ETeam::Unassigned);
	}
	TestTrue(TEXT("Slots on the same roster half are opponents"), Rules.Eliminate(2, 1, 0));
	TestTrue(TEXT("Individual scores only"), Rules.Snapshot().Kills[0] == 1 &&
		Rules.Snapshot().BlueScore == 0 && Rules.Snapshot().OrangeScore == 0);

	auto Timed = Rules;
	TestTrue(TEXT("Single leader on timeout"), Timed.AdvanceTo(600'000) &&
		Timed.Snapshot().WinnerId == 1 && Timed.Snapshot().Result == ERoundResult::Timeout);
	auto Rejoin = Rules;
	TestTrue(TEXT("New arrival cannot inherit kills"), Rejoin.SetConnected(1, false, 1) &&
		Rejoin.SetConnected(1, true, 2) && Rejoin.Snapshot().Kills[0] == 0);

	auto Tied = Rules;
	TestTrue(TEXT("Three leaders at one point"), Tied.Eliminate(4, 3, 0) && Tied.Eliminate(9, 10, 0));
	TestTrue(TEXT("Tied expiry keeps free-for-all live"), Tied.AdvanceTo(600'000) &&
		Tied.Snapshot().Phase == EMatchPhase::Live && Tied.Snapshot().WinnerId == 0);
	TestTrue(TEXT("Fourth tied player cannot settle match"), Tied.Eliminate(8, 7, 600'001) &&
		Tied.Snapshot().Phase == EMatchPhase::Live);
	TestTrue(TEXT("Single new leader wins"), Tied.Eliminate(7, 10, 600'002) &&
		Tied.Snapshot().WinnerId == 10 && Tied.Snapshot().Winner == ETeam::Unassigned &&
		Tied.Snapshot().Phase == EMatchPhase::MatchOver);

	for (uint32 I = 1; I < 20; ++I)
	{
		TestTrue(TEXT("First to twenty"), Rules.Eliminate(2, 1, I * 3000));
	}
	TestTrue(TEXT("Individual score limit wins"), Rules.Snapshot().WinnerId == 1 &&
		Rules.Snapshot().Kills[0] == 20 && Rules.Snapshot().Phase == EMatchPhase::MatchOver);
	return !HasAnyErrors();
}

#endif
