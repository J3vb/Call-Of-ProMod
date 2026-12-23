// Standalone portable test executable, deliberately outside Unreal's source tree.
#include "Match/LobbyRules.h"
#include "Match/MatchRules.h"
#include "Match/RespawnRules.h"

#include <cstdlib>
#include <iostream>

using namespace ProMod;
using Seats = FLobbyRules::Seats;

#define REQUIRE(Condition) do { if (!(Condition)) { \
	std::cerr << __FILE__ << ':' << __LINE__ << " failed: " #Condition << '\n'; \
	std::exit(EXIT_FAILURE); \
} } while (false)

static constexpr Seats Slot(unsigned Id) { return static_cast<Seats>(1u << (Id - 1)); }
static constexpr Seats Blue = Slot(1) | Slot(2) | Slot(3) | Slot(4) | Slot(5);

static FLobbyRules Lobby(bool bTeams = true, int PerTeam = 5)
{
	FLobbyRules Rules;
	Rules.Configure(bTeams, PerTeam);
	return Rules;
}

static void SeatOrder()
{
	auto Rules = Lobby();
	Seats Taken = 0;
	for (const int Expected : {1, 6, 2, 7, 3, 8, 4, 9, 5, 10})
	{
		const int Index = Rules.FreeSeat(Taken);
		REQUIRE(Index == Expected - 1);
		Taken |= Slot(Index + 1);
	}
	REQUIRE(Rules.FreeSeat(Taken) == -1);
	// The smaller side comes first, also after somebody leaves.
	REQUIRE(Rules.FreeSeat(Slot(1) | Slot(2) | Slot(6)) == 6);
	REQUIRE(Rules.FreeSeat(Slot(6) | Slot(7)) == 0);
	// A chosen side accepts uneven teams until it is full.
	REQUIRE(Rules.FreeSeat(Slot(1) | Slot(2), true) == 2);
	REQUIRE(Rules.FreeSeat(Blue, true) == -1);
	REQUIRE(Rules.FreeSeat(Blue, false) == 5);
	REQUIRE(Rules.FreeSeat(Blue) == 5);
	const auto Duel = Lobby(true, 1);
	REQUIRE(Duel.FreeSeat(0) == 0);
	REQUIRE(Duel.FreeSeat(Slot(1)) == 5);
	REQUIRE(Duel.FreeSeat(Slot(1) | Slot(6)) == -1);
}

static void Opponents()
{
	const auto Teams = Lobby();
	REQUIRE(!Teams.HasOpponents(0));
	REQUIRE(!Teams.HasOpponents(Blue));
	REQUIRE(!Teams.HasOpponents(Slot(6) | Slot(7)));
	REQUIRE(Teams.HasOpponents(Slot(5) | Slot(6)));
	REQUIRE(Teams.HasOpponents(Blue | Slot(10)));
	const auto Free = Lobby(false, 5);
	REQUIRE(!Free.HasOpponents(Slot(4)));
	REQUIRE(Free.HasOpponents(Slot(1) | Slot(2)));
}

static void MissingClasses()
{
	auto Rules = Lobby();
	const Seats Pair = Slot(1) | Slot(6);
	REQUIRE(!Rules.MustPick(Slot(1), 0, 0)); // No opponent, so nobody waits.
	REQUIRE(!Rules.MustPick(Pair, Slot(1), 1'000));
	REQUIRE(!Rules.MustPick(Pair, Slot(1), 30'999));
	REQUIRE(Rules.MustPick(Pair, Slot(1), 31'000));
	REQUIRE(!Rules.MustPick(Pair, Pair, 31'100));
	// A new arrival restarts the full pick time.
	REQUIRE(!Rules.MustPick(Pair, 0, 40'000));
	REQUIRE(!Rules.MustPick(Pair | Slot(2), 0, 60'000));
	REQUIRE(!Rules.MustPick(Pair | Slot(2), 0, 89'999));
	REQUIRE(Rules.MustPick(Pair | Slot(2), 0, 90'000));
	// An undecided extra player never delays teams that can already play.
	REQUIRE(!Rules.MustPick(Pair | Slot(3), Pair, 200'000));
}

static void Abandoned()
{
	auto Rules = Lobby();
	const Seats Pair = Slot(1) | Slot(6);
	REQUIRE(!Rules.IsAbandoned(Pair, 0));
	REQUIRE(!Rules.IsAbandoned(Slot(1), 10'000));
	REQUIRE(!Rules.IsAbandoned(Slot(1), 69'999));
	REQUIRE(Rules.IsAbandoned(Slot(1), 70'000));
	REQUIRE(!Rules.IsAbandoned(Pair, 70'001));
	REQUIRE(!Rules.IsAbandoned(Slot(6), 80'000));
	Rules.Open();
	REQUIRE(!Rules.IsAbandoned(Slot(6), 200'000));
}

static void UnevenMatch()
{
	// Three against one plays a complete objective match through the real rules.
	auto Rules = Lobby();
	FMatchRules Match;
	for (unsigned Id = 1; Id <= 10; ++Id) REQUIRE(Match.AddPlayer(Id, Id <= 5 ? ETeam::Blue : ETeam::Orange));
	const Seats Present = Slot(1) | Slot(2) | Slot(3) | Slot(6);
	std::uint64_t Now = 0;
	unsigned Round = 0;
	while (Match.Snapshot().Phase != EMatchPhase::MatchOver)
	{
		REQUIRE(Round < 13);
		REQUIRE(Rules.HasOpponents(Present));
		REQUIRE(Match.StartRound(++Round, Now, Present));
		REQUIRE(Match.Eliminate(Round, 6, Now + 1'000));
		Now += 10'000;
	}
	REQUIRE(Match.Snapshot().Winner == ETeam::Blue);
	REQUIRE(Match.Snapshot().BlueScore == Round);
}

static void WarmUp()
{
	FRespawnRules Rules;
	REQUIRE(Rules.StartWarmUp(1'000) && !Rules.StartWarmUp(1'000) && Rules.IsWarmUp());
	REQUIRE(!Rules.Snapshot().Round && !Rules.Snapshot().Players[0].bAlive);
	REQUIRE(!Rules.Start(false, 1'000));
	// An arrival lives at once, also after a team change.
	REQUIRE(Rules.SetConnected(1, true, 1'100) && Rules.SetConnected(6, true, 1'100));
	REQUIRE(Rules.Snapshot().Players[0].bAlive && Rules.Snapshot().Players[5].bAlive && !Rules.Snapshot().Players[1].bAlive);
	REQUIRE(Rules.SetConnected(6, false, 1'200) && !Rules.Snapshot().Players[5].bAlive);
	REQUIRE(Rules.SetConnected(7, true, 1'200) && Rules.Snapshot().Players[6].bAlive);
	// Far more kills than a match allows, without a score or an end.
	std::uint64_t Now = 2'000;
	for (int I = 0; I < 60; ++I, Now += 3'000)
	{
		REQUIRE(Rules.Eliminate(7, 1, Now) && !Rules.Snapshot().Players[6].bAlive);
		REQUIRE(Rules.AdvanceTo(Now + 2'999) && !Rules.Snapshot().Players[6].bAlive);
		REQUIRE(Rules.AdvanceTo(Now + 3'000) && Rules.Snapshot().Players[6].bAlive);
	}
	REQUIRE(!Rules.Snapshot().BlueScore && !Rules.Snapshot().Kills[0]);
	REQUIRE(Rules.Eliminate(1, 0, Now) && Rules.AdvanceTo(Now + 86'400'000) && Rules.IsWarmUp());

	// In a match the same arrival waits for its respawn.
	FRespawnRules Match;
	REQUIRE(!Match.IsWarmUp() && Match.Start(false, 0) && !Match.StartWarmUp(0));
	REQUIRE(Match.SetConnected(6, false, 0) && Match.SetConnected(6, true, 0) && !Match.Snapshot().Players[5].bAlive);
	REQUIRE(Match.Eliminate(7, 1, 0) && Match.Snapshot().BlueScore == 1);
}

int main()
{
	SeatOrder();
	Opponents();
	MissingClasses();
	Abandoned();
	UnevenMatch();
	WarmUp();
	std::cout << "Lobby rule tests passed\n";
}
