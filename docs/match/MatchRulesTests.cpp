// Standalone portable test executable, deliberately outside Unreal's source tree.
#include "Match/MatchRules.h"

#include <cstdlib>
#include <iostream>
#include <limits>

using namespace ProMod;

static_assert(FMatchRules::RoundMs == 105'000);
static_assert(FMatchRules::PlantedMs == 45'000);
static_assert(FMatchRules::PlantMs == 5'000);
static_assert(FMatchRules::DefuseMs == 7'000);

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
	REQUIRE(Rules.Snapshot().CarrierId == 1);
	REQUIRE(Rules.Snapshot().RemainingMs == 105'000);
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

static void PracticeSlots()
{
	auto Rules = FullRoster();
	REQUIRE(!Rules.StartRound(1, 0, 0));
	REQUIRE(!Rules.StartRound(1, 0, 1));
	REQUIRE(!Rules.StartRound(1, 0, 1 << 5));
	REQUIRE(!Rules.StartRound(1, 0, FMatchRules::AllSlots | (1 << 10)));
	// Reserve every slot except Blue #3 and Orange #9.
	constexpr auto Slots = (1 << 2) | (1 << 8);
	REQUIRE(Rules.StartRound(1, 0, Slots));
	const auto View = Rules.Snapshot();
	REQUIRE(View.CarrierId == 3);
	for (const auto& Player : View.Players)
	{
		REQUIRE(Player.bAlive == (Player.Id == 3 || Player.Id == 9));
	}
	REQUIRE(!Rules.Eliminate(1, 1, 0));
	REQUIRE(!Rules.Hold(1, 1, ESite::A, 0));
	REQUIRE(Rules.Eliminate(1, 3, 0));
	REQUIRE(Rules.Snapshot().Winner == ETeam::Orange);
	REQUIRE(Rules.StartRound(2, 1, Slots));
	REQUIRE(Rules.Hold(2, 3, ESite::A, 1));
	REQUIRE(Rules.Hold(2, 3, ESite::A, 5'001));
	REQUIRE(!Rules.Hold(2, 6, ESite::A, 5'001));
	REQUIRE(Rules.Hold(2, 9, ESite::A, 5'001));
	REQUIRE(Rules.Hold(2, 9, ESite::A, 12'001));
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Defused);
	REQUIRE(Rules.StartRound(3, 12'001, Slots));
	REQUIRE(Rules.Eliminate(3, 9, 12'001));
	REQUIRE(Rules.Snapshot().Winner == ETeam::Blue);
}

static void CarrierAndInterruption()
{
	auto Rules = LiveRound();
	REQUIRE(!Rules.Hold(1, 2, ESite::A, 0));
	REQUIRE(!Rules.Drop(1, 2, 0));
	REQUIRE(!Rules.Drop(1, 6, 0));
	REQUIRE(!Rules.Pickup(1, 2, 0));
	REQUIRE(Rules.Hold(1, 1, ESite::A, 0));
	REQUIRE(Rules.Hold(1, 1, ESite::A, 4'999));
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Live);
	REQUIRE(Rules.Snapshot().HoldStartMs == 0);
	REQUIRE(Rules.Snapshot().HolderId == 1);
	REQUIRE(Rules.Snapshot().HoldSite == ESite::A);
	REQUIRE(!Rules.Cancel(1, 2, 4'999));
	REQUIRE(!Rules.Cancel(2, 1, 4'999));
	REQUIRE(Rules.Cancel(1, 1, 4'999));
	REQUIRE(Rules.Snapshot().HolderId == 0);
	REQUIRE(Rules.Snapshot().HoldSite == ESite::Inactive);
	REQUIRE(Rules.Hold(1, 1, ESite::B, 5'000));
	REQUIRE(Rules.Snapshot().HoldStartMs == 5'000);
	REQUIRE(Rules.Drop(1, 1, 9'999));
	REQUIRE(!Rules.Drop(1, 1, 9'999));
	REQUIRE(Rules.Snapshot().CarrierId == 0);
	REQUIRE(Rules.Snapshot().HolderId == 0);
	REQUIRE(!Rules.Pickup(1, 6, 10'000));
	REQUIRE(!Rules.Hold(1, 1, ESite::B, 10'000));
	REQUIRE(Rules.Pickup(1, 2, 10'000));
	REQUIRE(!Rules.Pickup(1, 1, 10'000));
	REQUIRE(Rules.Hold(1, 2, ESite::B, 10'000));
	REQUIRE(Rules.Hold(1, 2, ESite::B, 14'999));
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Live);
	REQUIRE(Rules.Hold(1, 2, ESite::B, 15'000));
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Planted);
	REQUIRE(Rules.Snapshot().RemainingMs == 45'000);
	REQUIRE(Rules.Snapshot().HolderId == 0);
	REQUIRE(Rules.Snapshot().CarrierId == 0);
	REQUIRE(!Rules.Pickup(1, 2, 15'000));
	REQUIRE(Rules.Hold(1, 6, ESite::B, 15'000));
	REQUIRE(!Rules.Hold(1, 7, ESite::B, 15'001));
	REQUIRE(Rules.Snapshot().HolderId == 6);
	REQUIRE(Rules.Hold(1, 6, ESite::B, 21'999));
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Planted);
	REQUIRE(Rules.Cancel(1, 6, 21'999));
	REQUIRE(Rules.Hold(1, 7, ESite::B, 22'000));
	REQUIRE(Rules.Hold(1, 7, ESite::B, 28'999));
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Planted);
	REQUIRE(Rules.Hold(1, 7, ESite::B, 29'000));
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Defused);
	REQUIRE(Rules.Snapshot().HolderId == 0);
}

static void InvalidActionsAndReplay()
{
	auto Rules = LiveRound();
	REQUIRE(!Rules.Hold(1, 1, ESite::Inactive, 1));
	REQUIRE(!Rules.Hold(1, 1, static_cast<ESite>(255), 1));
	REQUIRE(!Rules.Hold(1, 6, ESite::A, 1));
	REQUIRE(!Rules.Eliminate(1, 0, 1));
	REQUIRE(!Rules.Eliminate(1, 500, 1));
	REQUIRE(Rules.Hold(1, 1, ESite::B, 1));
	REQUIRE(Rules.Eliminate(1, 1, 2));
	REQUIRE(Rules.Snapshot().HolderId == 0);
	REQUIRE(Rules.Snapshot().CarrierId == 0);
	REQUIRE(!Rules.Eliminate(1, 1, 2));
	REQUIRE(!Rules.Hold(1, 1, ESite::B, 3));
	REQUIRE(!Rules.Pickup(1, 1, 3));
	REQUIRE(!Rules.Pickup(1, 2, 2));
	REQUIRE(Rules.Pickup(1, 2, 3));
	REQUIRE(!Rules.Hold(1, 2, ESite::A, 2));
	REQUIRE(Rules.Hold(1, 2, ESite::B, 3));
	REQUIRE(!Rules.Hold(1, 2, ESite::A, 5'003));
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Live);
	REQUIRE(Rules.Hold(1, 2, ESite::B, 5'003));
	REQUIRE(!Rules.Hold(1, 2, ESite::B, 5'004));
	REQUIRE(!Rules.Hold(1, 3, ESite::A, 5'005));
	REQUIRE(Rules.Snapshot().RemainingMs == 44'998);
	REQUIRE(Rules.Snapshot().ActiveSite == ESite::B);
	REQUIRE(!Rules.Hold(1, 6, ESite::A, 5'006));
	REQUIRE(Rules.Hold(1, 6, ESite::B, 5'006));
	REQUIRE(Rules.Eliminate(1, 6, 5'006));
	REQUIRE(Rules.Snapshot().HolderId == 0);
	REQUIRE(!Rules.Hold(1, 6, ESite::B, 5'006));
	REQUIRE(Rules.Hold(1, 7, ESite::B, 5'007));
	REQUIRE(Rules.Hold(1, 7, ESite::B, 12'007));
	REQUIRE(!Rules.Hold(1, 7, ESite::B, 12'007));
	REQUIRE(!Rules.Eliminate(1, 7, 12'007));
	REQUIRE(!Rules.AdvanceTo(100'000));
	REQUIRE(Rules.Snapshot().OrangeScore == 1);
	REQUIRE(Rules.Snapshot().ActiveSite == ESite::Inactive);
	REQUIRE(!Rules.StartRound(1, 12'008));
	REQUIRE(!Rules.StartRound(2, 12'006));
	REQUIRE(Rules.StartRound(2, 12'008));
	REQUIRE(!Rules.Eliminate(1, 1, 12'009));
	REQUIRE(!Rules.Drop(1, 1, 12'009));
	REQUIRE(!Rules.Hold(1, 1, ESite::A, 12'009));
	REQUIRE(Rules.Snapshot().CarrierId == 1);
	REQUIRE(Rules.Snapshot().HolderId == 0);
	REQUIRE(Rules.Snapshot().Players[0].bAlive);
	REQUIRE(Rules.Snapshot().Players[5].bAlive);
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Live);
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Pending);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Unassigned);
}

static void Deadlines()
{
	auto Rules = LiveRound();
	REQUIRE(Rules.Hold(1, 1, ESite::A, 100'000));
	REQUIRE(Rules.AdvanceTo(104'999));
	REQUIRE(Rules.AdvanceTo(104'999));
	REQUIRE(!Rules.AdvanceTo(104'998));
	REQUIRE(Rules.Snapshot().RemainingMs == 1);
	REQUIRE(!Rules.Hold(1, 1, ESite::A, 105'000));
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Timeout);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Orange);
	REQUIRE(Rules.Snapshot().HolderId == 0);

	Rules = LiveRound();
	REQUIRE(Rules.Hold(1, 1, ESite::A, 99'999));
	REQUIRE(Rules.Hold(1, 1, ESite::A, 104'999));
	REQUIRE(Rules.AdvanceTo(105'000));
	REQUIRE(Rules.Snapshot().RemainingMs == 44'999);
	auto Tie = Rules;
	REQUIRE(Rules.Hold(1, 6, ESite::A, 142'998));
	REQUIRE(Rules.Hold(1, 6, ESite::A, 149'998));
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Defused);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Orange);

	REQUIRE(Tie.Hold(1, 6, ESite::A, 142'999));
	REQUIRE(Tie.AdvanceTo(149'998));
	REQUIRE(Tie.Snapshot().RemainingMs == 1);
	REQUIRE(!Tie.Hold(1, 6, ESite::A, 149'999));
	REQUIRE(Tie.Snapshot().Result == ERoundResult::Detonation);
	REQUIRE(Tie.Snapshot().Winner == ETeam::Blue);
	REQUIRE(Tie.Snapshot().RemainingMs == 0);
	REQUIRE(Tie.Snapshot().HolderId == 0);

	Rules = LiveRound();
	REQUIRE(!Rules.Eliminate(1, 6, std::numeric_limits<std::uint64_t>::max()));
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Timeout);
	REQUIRE(Rules.Snapshot().Players[5].bAlive);
}

static void Wipe(FMatchRules& Rules, unsigned FirstId, std::uint64_t NowMs)
{
	for (unsigned Id = FirstId; Id < FirstId + 5; ++Id)
	{
		REQUIRE(Rules.Eliminate(1, Id, NowMs));
	}
}

static void TeamLoss()
{
	auto Rules = LiveRound();
	Wipe(Rules, 1, 1);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Orange);
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Elimination);

	Rules = LiveRound();
	Wipe(Rules, 6, 1);
	REQUIRE(Rules.Snapshot().Winner == ETeam::Blue);
	REQUIRE(Rules.Snapshot().Result == ERoundResult::Elimination);

	Rules = LiveRound();
	REQUIRE(Rules.Hold(1, 1, ESite::B, 0));
	REQUIRE(Rules.Hold(1, 1, ESite::B, 5'000));
	auto NoDefenders = Rules;
	Wipe(NoDefenders, 6, 5'001);
	REQUIRE(NoDefenders.Snapshot().Winner == ETeam::Blue);
	REQUIRE(NoDefenders.Snapshot().Result == ERoundResult::Elimination);

	Wipe(Rules, 1, 5'001);
	REQUIRE(Rules.Snapshot().Phase == EMatchPhase::Planted);
	auto Defused = Rules;
	REQUIRE(Defused.Hold(1, 7, ESite::B, 5'002));
	REQUIRE(Defused.Hold(1, 7, ESite::B, 12'002));
	REQUIRE(Defused.Snapshot().Winner == ETeam::Orange);
	REQUIRE(Rules.AdvanceTo(50'000));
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
	const unsigned Carrier = bBlueAttacks ? 1 : 6;
	REQUIRE(Rules.Snapshot().CarrierId == Carrier);
	auto AttackWin = Rules;
	REQUIRE(AttackWin.Hold(Round, Carrier, ESite::A, NowMs));
	REQUIRE(AttackWin.Hold(Round, Carrier, ESite::A, NowMs + FMatchRules::PlantMs));
	const auto Detonation = NowMs + FMatchRules::PlantMs + FMatchRules::PlantedMs;
	const auto Timeout = NowMs + FMatchRules::RoundMs;
	REQUIRE(AttackWin.AdvanceTo(Detonation));
	REQUIRE(Rules.AdvanceTo(Timeout));
	return CountMatches(AttackWin, Blue + bBlueAttacks, Orange + !bBlueAttacks, Detonation)
		+ CountMatches(Rules, Blue + !bBlueAttacks, Orange + bBlueAttacks, Timeout);
}

int main()
{
	Roster();
	PracticeSlots();
	CarrierAndInterruption();
	InvalidActionsAndReplay();
	Deadlines();
	TeamLoss();
	REQUIRE(CountMatches(FullRoster(), 0, 0, 0) == 3432);
	std::cout << "Match rules passed: roster, practice, carrier, holds, replay, deadlines, team loss, 3432 score paths.\n";
}
