// Standalone portable test executable, deliberately outside Unreal's source tree.
#include "Match/LobbyRules.h"
#include "Match/MatchRules.h"

#include <cstdlib>
#include <iostream>

using namespace ProMod;
using Seats = FLobbyRules::Seats;

#define REQUIRE(Condition) do { if (!(Condition)) { \
	std::cerr << __FILE__ << ':' << __LINE__ << " failed: " #Condition << '\n'; \
	std::exit(EXIT_FAILURE); \
} } while (false)

static constexpr Seats Slot(unsigned Id) { return static_cast<Seats>(1u << (Id - 1)); }
static constexpr Seats Full = FMatchRules::AllSlots;
static constexpr Seats Blue = Slot(1) | Slot(2) | Slot(3) | Slot(4) | Slot(5);

static FLobbyRules Lobby(bool bTeams = true, int PerTeam = 5, bool bCountdown = true)
{
	FLobbyRules Rules;
	Rules.Configure(bTeams, PerTeam, bCountdown);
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
	const auto Duel = Lobby(true, 1, false);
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
	const auto Free = Lobby(false, 5, false);
	REQUIRE(!Free.HasOpponents(Slot(4)));
	REQUIRE(Free.HasOpponents(Slot(1) | Slot(2)));
}

static void Countdown()
{
	auto Rules = Lobby();
	REQUIRE(!Rules.CanStart(Slot(1), Slot(1), 1'000));
	REQUIRE(!Rules.StartsAt());
	const Seats Pair = Slot(1) | Slot(6);
	// The clock starts once both sides have a ready player, not when the second one connects.
	REQUIRE(!Rules.CanStart(Pair, Slot(1), 2'000));
	REQUIRE(!Rules.StartsAt());
	REQUIRE(!Rules.CanStart(Pair, Pair, 3'000));
	REQUIRE(Rules.StartsAt() == 23'000u);
	REQUIRE(!Rules.CanStart(Pair, Pair, 22'999));
	// An early arrival changes nothing. A late arrival gets time to pick.
	REQUIRE(!Rules.CanStart(Pair | Slot(2), Pair, 5'000));
	REQUIRE(Rules.StartsAt() == 23'000u);
	REQUIRE(!Rules.CanStart(Pair | Slot(2) | Slot(7), Pair, 20'000));
	REQUIRE(Rules.StartsAt() == 30'000u);
	REQUIRE(!Rules.CanStart(Pair | Slot(2) | Slot(7), Pair, 29'999));
	REQUIRE(Rules.CanStart(Pair | Slot(2) | Slot(7), Pair, 30'000));

	// Losing one side cancels the countdown. The next opponent gets a fresh one.
	Rules = Lobby();
	REQUIRE(!Rules.CanStart(Pair, Pair, 0));
	REQUIRE(!Rules.CanStart(Slot(1), Slot(1), 5'000));
	REQUIRE(!Rules.StartsAt());
	REQUIRE(!Rules.CanStart(Pair, Pair, 9'000));
	REQUIRE(Rules.StartsAt() == 29'000u);
}

static void ImmediateStart()
{
	auto Rules = Lobby();
	REQUIRE(!Rules.CanStart(Full, Full & ~Slot(4), 100));
	REQUIRE(Rules.CanStart(Full, Full, 101));

	// Modes without a countdown start with the first pair.
	auto Duel = Lobby(true, 1, false);
	REQUIRE(!Duel.CanStart(Slot(1), Slot(1), 0));
	REQUIRE(Duel.CanStart(Slot(1) | Slot(6), Slot(1) | Slot(6), 1));
	auto Free = Lobby(false, 5, false);
	REQUIRE(Free.CanStart(Slot(1) | Slot(6), Slot(1) | Slot(6), 1));

	// A rematch needs everyone present, or the normal countdown for whoever is away.
	const Seats Four = Slot(1) | Slot(2) | Slot(6) | Slot(7);
	Rules = Lobby();
	Rules.Open(true);
	REQUIRE(Rules.CanStart(Four, Four, 500));
	Rules = Lobby();
	Rules.Open(true);
	REQUIRE(!Rules.CanStart(Four, Four & ~Slot(7), 500));
	REQUIRE(!Rules.CanStart(Four, Four & ~Slot(7), 20'499));
	REQUIRE(Rules.CanStart(Four, Four & ~Slot(7), 20'500));
	Rules.Open(false);
	REQUIRE(!Rules.StartsAt());
	REQUIRE(!Rules.CanStart(Four, Four, 21'000));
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
	Rules.Open(false);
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
	REQUIRE(!Rules.CanStart(Present, Present, Now));
	Now = *Rules.StartsAt();
	REQUIRE(Rules.CanStart(Present, Present, Now));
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

int main()
{
	SeatOrder();
	Opponents();
	Countdown();
	ImmediateStart();
	MissingClasses();
	Abandoned();
	UnevenMatch();
	std::cout << "Lobby rule tests passed\n";
}
