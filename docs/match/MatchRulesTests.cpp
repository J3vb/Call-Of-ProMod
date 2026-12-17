// Standalone portable test executable, deliberately outside Unreal's source tree.
#include "Match/MatchRules.h"

#include <cstdlib>
#include <iostream>
#include <limits>

using namespace ProMod;

#define REQUIRE(Condition) do { if (!(Condition)) { \
	std::cerr << __FILE__ << ':' << __LINE__ << " failed: " #Condition << '\n'; \
	std::exit(EXIT_FAILURE); \
} } while (false)

static FMatchRules FullRoster()
{
	FMatchRules Rules;
	for (unsigned Id = 1; Id <= 10; ++Id)
	{
		REQUIRE(Rules.AddPlayer(Id, Id <= 5 ? ETeam::Blue : ETeam::Orange));
	}
	return Rules;
}

static FMatchRules LiveRound()
{
	auto Rules = FullRoster();
	REQUIRE(Rules.StartRound(1, 0));
	return Rules;
}

static void Roster()
{
	FMatchRules Rules;
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Waiting);
	REQUIRE(!Rules.StartRound(1, 0));
	REQUIRE(!Rules.AddPlayer(0, ETeam::Blue));
	REQUIRE(!Rules.AddPlayer(1, ETeam::Unassigned));
	REQUIRE(!Rules.AddPlayer(1, static_cast<ETeam>(255)));
	for (unsigned Id = 1; Id <= 5; ++Id)
	{
		REQUIRE(Rules.AddPlayer(Id, ETeam::Blue));
	}
	REQUIRE(!Rules.AddPlayer(6, ETeam::Blue));
	REQUIRE(!Rules.AddPlayer(1, ETeam::Orange));
	for (unsigned Id = 6; Id <= 9; ++Id)
	{
		REQUIRE(Rules.AddPlayer(Id, ETeam::Orange));
	}
	REQUIRE(!Rules.StartRound(1, 0));
	REQUIRE(Rules.AddPlayer(10, ETeam::Orange));
	REQUIRE(!Rules.StartRound(2, 0));
	REQUIRE(Rules.StartRound(1, 5));
	REQUIRE(!Rules.StartRound(2, 6));
	REQUIRE(!Rules.AddPlayer(11, ETeam::Orange));
	auto Copy = Rules.Snapshot();
	Copy.Players[0].bAlive = false;
	REQUIRE(Rules.Snapshot().Players[0].bAlive);
}

static void InvalidActionsAndReplay()
{
	auto Rules = LiveRound();
	REQUIRE(!Rules.Plant(1, 1, ESite::Inactive, 1));
	REQUIRE(!Rules.Plant(1, 1, static_cast<ESite>(255), 1));
	REQUIRE(!Rules.Plant(1, 6, ESite::A, 1));
	REQUIRE(!Rules.Defuse(1, 6, ESite::A, 1));
	REQUIRE(!Rules.Eliminate(1, 0, 1));
	REQUIRE(!Rules.Eliminate(1, 500, 1));
	REQUIRE(Rules.Eliminate(1, 1, 2));
	REQUIRE(!Rules.Eliminate(1, 1, 2));
	REQUIRE(!Rules.Plant(1, 1, ESite::B, 3));
	REQUIRE(!Rules.Plant(1, 2, ESite::A, 2));
	REQUIRE(Rules.Plant(1, 2, ESite::B, 3));
	REQUIRE(!Rules.Plant(1, 2, ESite::B, 4));
	REQUIRE(!Rules.Plant(1, 3, ESite::A, 5));
	REQUIRE(Rules.Snapshot().RemainingMs == 39'998);
	REQUIRE(Rules.Snapshot().ActiveSite == ESite::B);
	REQUIRE(!Rules.Defuse(1, 2, ESite::B, 6));
	REQUIRE(!Rules.Defuse(1, 6, ESite::A, 6));
	REQUIRE(Rules.Eliminate(1, 6, 6));
	REQUIRE(!Rules.Defuse(1, 6, ESite::B, 6));
	REQUIRE(Rules.Defuse(1, 7, ESite::B, 7));
	REQUIRE(!Rules.Defuse(1, 7, ESite::B, 7));
	REQUIRE(!Rules.Eliminate(1, 7, 7));
	REQUIRE(!Rules.AdvanceTo(100'000));
	REQUIRE(Rules.Snapshot().OrangeScore == 1);
	REQUIRE(Rules.Snapshot().ActiveSite == ESite::Inactive);
	REQUIRE(!Rules.StartRound(1, 8));
	REQUIRE(!Rules.StartRound(2, 6));
	REQUIRE(Rules.StartRound(2, 8));
	REQUIRE(!Rules.Eliminate(1, 1, 9));
	REQUIRE(!Rules.Plant(1, 1, ESite::A, 9));
	REQUIRE(Rules.Snapshot().Players[0].bAlive);
	REQUIRE(Rules.Snapshot().Players[5].bAlive);
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Live);
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Pending);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Unassigned);
}

static void Deadlines()
{
	auto Rules = LiveRound();
	REQUIRE(Rules.AdvanceTo(89'999));
	REQUIRE(Rules.AdvanceTo(89'999));
	REQUIRE(!Rules.AdvanceTo(89'998));
	REQUIRE(Rules.Snapshot().RemainingMs == 1);
	REQUIRE(!Rules.Plant(1, 1, ESite::A, 90'000));
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Timeout);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Orange);

	Rules = LiveRound();
	REQUIRE(Rules.Plant(1, 1, ESite::A, 89'999));
	REQUIRE(Rules.AdvanceTo(90'000));
	REQUIRE(Rules.Snapshot().RemainingMs == 39'999);
	REQUIRE(Rules.Defuse(1, 6, ESite::A, 129'998));
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Defused);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Orange);

	Rules = LiveRound();
	REQUIRE(Rules.Plant(1, 1, ESite::A, 89'999));
	REQUIRE(!Rules.Defuse(1, 6, ESite::A, 129'999));
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Detonation);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Blue);
	REQUIRE(Rules.Snapshot().RemainingMs == 0);

	Rules = LiveRound();
	REQUIRE(!Rules.Eliminate(1, 6, std::numeric_limits<std::uint64_t>::max()));
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Timeout);
	REQUIRE(Rules.Snapshot().Players[5].bAlive);
}

static void Wipe(FMatchRules& Rules, unsigned FirstId)
{
	for (unsigned Id = FirstId; Id < FirstId + 5; ++Id)
	{
		REQUIRE(Rules.Eliminate(1, Id, 1));
	}
}

static void TeamLoss()
{
	auto Rules = LiveRound();
	Wipe(Rules, 1);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Orange);
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Elimination);

	Rules = LiveRound();
	Wipe(Rules, 6);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Blue);
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Elimination);

	Rules = LiveRound();
	REQUIRE(Rules.Plant(1, 1, ESite::B, 0));
	Wipe(Rules, 6);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Blue);
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Elimination);

	Rules = LiveRound();
	REQUIRE(Rules.Plant(1, 1, ESite::B, 0));
	Wipe(Rules, 1);
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Planted);
	auto Defused = Rules;
	REQUIRE(Defused.Defuse(1, 7, ESite::B, 2));
	REQUIRE(Defused.Snapshot().Winner == ETeam::Orange);
	REQUIRE(Rules.AdvanceTo(40'000));
	REQUIRE(Rules.Snapshot().Winner == ETeam::Blue);
}

// Explore both winners from each legal score, including sweeps and the 6-6 decider.
static unsigned CountMatches(FMatchRules Rules, unsigned Blue, unsigned Orange, std::uint64_t NowMs)
{
	const auto Round = Blue + Orange + 1;
	const auto Before = Rules.Snapshot();
	REQUIRE(Before.BlueScore == Blue && Before.OrangeScore == Orange);
	if (Blue == 7 || Orange == 7)
	{
		REQUIRE(Before.Phase == EMatchPhase::MatchOver);
		REQUIRE(Before.Winner == (Blue == 7 ? ETeam::Blue : ETeam::Orange));
		REQUIRE(!Rules.StartRound(Round, NowMs));
		REQUIRE(!Rules.AdvanceTo(NowMs));
		return 1;
	}

	REQUIRE(Before.Phase == (Round == 1 ? EMatchPhase::Waiting : EMatchPhase::RoundOver));
	REQUIRE(Rules.StartRound(Round, NowMs));
	const bool bBlueAttacks = Round <= 6;
	REQUIRE(Rules.Snapshot().Attackers == (bBlueAttacks ? ETeam::Blue : ETeam::Orange));
	auto AttackWin = Rules;
	REQUIRE(AttackWin.Plant(Round, bBlueAttacks ? 1 : 6, ESite::A, NowMs));
	REQUIRE(AttackWin.AdvanceTo(NowMs + 40'000));
	REQUIRE(Rules.AdvanceTo(NowMs + 90'000));
	return CountMatches(AttackWin, Blue + bBlueAttacks, Orange + !bBlueAttacks, NowMs + 40'000)
		+ CountMatches(Rules, Blue + !bBlueAttacks, Orange + bBlueAttacks, NowMs + 90'000);
}

int main()
{
	Roster();
	InvalidActionsAndReplay();
	Deadlines();
	TeamLoss();
	REQUIRE(CountMatches(FullRoster(), 0, 0, 0) == 3432);
	std::cout << "Match rules passed: roster, actions/replay, deadlines, team loss, 3432 score paths.\n";
}
