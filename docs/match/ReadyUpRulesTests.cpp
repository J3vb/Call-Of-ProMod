// Standalone portable test executable, deliberately outside Unreal's source tree.
#include "Match/MatchRules.h"
#include "Match/ReadyUpRules.h"

#include <cstdlib>
#include <iostream>

using namespace ProMod;

#define REQUIRE(Condition) do { if (!(Condition)) { \
	std::cerr << __FILE__ << ':' << __LINE__ << " failed: " #Condition << '\n'; \
	std::exit(EXIT_FAILURE); \
} } while (false)

static FMatchRules Competitive()
{
	FMatchRules Rules;
	REQUIRE(!Rules.Configure({0, 0, false, false}));
	REQUIRE(Rules.Configure(CompetitiveFormat));
	for (unsigned Id = 1; Id <= 10; ++Id) REQUIRE(Rules.AddPlayer(Id, Id <= 5 ? ETeam::Blue : ETeam::Orange));
	return Rules;
}

static void ReadyUp()
{
	FReadyUpRules Pause;
	REQUIRE(!Pause.Toggle(0) && !Pause.Advance(3, true, 0));
	Pause.Open(1'000, false);
	REQUIRE(Pause.IsOpen() && !Pause.IsTimeout() && !Pause.EndsAt());
	REQUIRE(!Pause.Toggle(-1) && !Pause.Toggle(10));
	constexpr FReadyUpRules::Seats Three = 0b100011;
	REQUIRE(!Pause.Advance(0, true, 1'000) && !Pause.StartsAt());
	REQUIRE(Pause.Toggle(0) && Pause.Toggle(1));
	// One absent-minded player holds up the match. Without a time limit it never starts alone.
	REQUIRE(!Pause.Advance(Three, true, 10'000'000) && !Pause.StartsAt());
	REQUIRE(Pause.Toggle(5) && Pause.Ready() == Three);
	REQUIRE(!Pause.Advance(Three, false, 10'000'000) && !Pause.StartsAt());
	REQUIRE(!Pause.Advance(Three, true, 10'000'000) && *Pause.StartsAt() == 10'005'000);
	// A second press or a new arrival cancels the countdown.
	REQUIRE(Pause.Toggle(1) && !Pause.Advance(Three, true, 10'004'000) && !Pause.StartsAt());
	REQUIRE(Pause.Toggle(1) && !Pause.Advance(Three, true, 10'004'000));
	REQUIRE(!Pause.Advance(Three | 4, true, 10'008'999) && !Pause.StartsAt());
	// The same arrival leaves again.
	REQUIRE(!Pause.Advance(Three, true, 10'009'000));
	REQUIRE(!Pause.Advance(Three, true, 10'013'999) && Pause.Advance(Three, true, 10'014'000));
	REQUIRE(!Pause.IsOpen() && !Pause.Ready() && !Pause.StartsAt() && !Pause.Advance(Three, true, 10'020'000));
	// A departed player's mark does not count for the next one in that seat.
	Pause.Open(0, false);
	REQUIRE(Pause.Toggle(0) && Pause.Toggle(5));
	Pause.Leave(5);
	REQUIRE(!Pause.Advance(0b100001, true, 1) && !Pause.StartsAt());
}

static void Timeouts()
{
	FReadyUpRules Pause;
	REQUIRE(!Pause.HasTimeout(ETeam::Unassigned) && !Pause.CallTimeout(ETeam::Unassigned));
	REQUIRE(Pause.TakeTimeout() == ETeam::Unassigned);
	REQUIRE(Pause.CallTimeout(ETeam::Blue));
	// One at a time. The other team keeps its own.
	REQUIRE(!Pause.CallTimeout(ETeam::Blue) && !Pause.CallTimeout(ETeam::Orange) && Pause.HasTimeout(ETeam::Orange));
	REQUIRE(Pause.TakeTimeout() == ETeam::Blue && Pause.TakeTimeout() == ETeam::Unassigned);
	Pause.Open(50'000, true);
	REQUIRE(Pause.IsTimeout() && *Pause.EndsAt() == 350'000 && !Pause.CallTimeout(ETeam::Orange));
	// Nobody returns before the limit. Play resumes after the usual countdown.
	REQUIRE(!Pause.Advance(0b100001, true, 349'999) && !Pause.StartsAt());
	REQUIRE(!Pause.Advance(0b100001, true, 350'000) && *Pause.StartsAt() == 355'000);
	REQUIRE(Pause.Advance(0b100001, true, 355'000));
	REQUIRE(!Pause.HasTimeout(ETeam::Blue) && Pause.CallTimeout(ETeam::Orange));
	// Half time clears a timeout that never began and restores both.
	Pause.NewHalf();
	REQUIRE(Pause.HasTimeout(ETeam::Blue) && Pause.HasTimeout(ETeam::Orange) && Pause.TakeTimeout() == ETeam::Unassigned);
	// An early return ends the timeout for both teams.
	REQUIRE(Pause.CallTimeout(ETeam::Orange) && Pause.TakeTimeout() == ETeam::Orange);
	Pause.Open(0, true);
	REQUIRE(Pause.Toggle(0) && Pause.Toggle(5) && !Pause.Advance(0b100001, true, 1'000) && Pause.Advance(0b100001, true, 6'000));
}

static void Strategy()
{
	auto Rules = Competitive();
	REQUIRE(Rules.StartRound(1, 1'000) && !Rules.Configure({}));
	auto View = Rules.Snapshot();
	REQUIRE(View.Phase == EMatchPhase::Strategy && View.RemainingMs == 6'000 && !View.CarrierId && View.Players[0].bAlive);
	REQUIRE(!Rules.Pickup(1, 1, 2'000) && !Rules.Hold(1, 1, ESite::A, 2'000) && !Rules.Drop(1, 1, 2'000));
	auto Empty = Rules;
	for (unsigned Id = 6; Id <= 10; ++Id) REQUIRE(Empty.Eliminate(1, Id, 3'000));
	REQUIRE(Empty.Snapshot().Phase == EMatchPhase::RoundOver && Empty.Snapshot().Winner == ETeam::Blue);
	REQUIRE(Rules.AdvanceTo(6'999) && Rules.Snapshot().Phase == EMatchPhase::Strategy && Rules.Snapshot().RemainingMs == 1);
	auto Late = Rules;
	REQUIRE(Rules.AdvanceTo(7'000) && Rules.Snapshot().Phase == EMatchPhase::Live && Rules.Snapshot().RemainingMs == 105'000);
	REQUIRE(Late.AdvanceTo(7'250) && Late.Snapshot().RemainingMs == 104'750);
	// Only an attacker can take the case off the ground.
	REQUIRE(!Rules.Pickup(1, 6, 7'000) && Rules.Pickup(1, 3, 7'000) && Rules.Snapshot().CarrierId == 3);
	REQUIRE(Rules.AdvanceTo(112'000) && Rules.Snapshot().Result == ERoundResult::Timeout);
	REQUIRE(Rules.StartRound(2, 120'000) && !Rules.Snapshot().CarrierId);
}

static void Explosion()
{
	auto Rules = Competitive();
	REQUIRE(Rules.StartRound(1, 0) && Rules.AdvanceTo(6'000) && Rules.Pickup(1, 1, 6'000));
	REQUIRE(Rules.Hold(1, 1, ESite::B, 6'000) && Rules.Hold(1, 1, ESite::B, 11'000));
	REQUIRE(!Rules.Blast(1, 1));
	REQUIRE(Rules.AdvanceTo(56'000) && Rules.Snapshot().Result == ERoundResult::Detonation);
	for (unsigned Id = 1; Id <= 10; ++Id) REQUIRE(Rules.Blast(1, Id) && !Rules.Blast(1, Id));
	REQUIRE(!Rules.Blast(1, 0) && !Rules.Blast(2, 1));
	const auto View = Rules.Snapshot();
	REQUIRE(View.BlueScore == 1 && !View.OrangeScore && View.Phase == EMatchPhase::RoundOver && View.Result == ERoundResult::Detonation);
	REQUIRE(Rules.StartRound(2, 61'000) && Rules.Snapshot().Players[0].bAlive && !Rules.Blast(2, 1));
}

static void Knife()
{
	auto Rules = Competitive();
	REQUIRE(!Rules.PickSide(ETeam::Blue, true) && !Rules.StartKnife(0, 1));
	REQUIRE(Rules.StartKnife(1'000) && !Rules.StartKnife(1'000) && !Rules.StartRound(1, 1'000));
	auto View = Rules.Snapshot();
	REQUIRE(View.Phase == EMatchPhase::Knife && !View.Round && View.RemainingMs == 105'000 && !View.CarrierId && IsFighting(View.Phase));
	REQUIRE(!Rules.Pickup(0, 1, 2'000) && !Rules.Hold(0, 1, ESite::A, 2'000) && !Rules.Hold(0, 6, ESite::A, 2'000));

	// Equal numbers at expiry go to the defenders, otherwise the larger team wins.
	auto Equal = Rules, More = Rules;
	REQUIRE(Equal.AdvanceTo(106'000) && IsSideChoice(Equal.Snapshot()) && Equal.Snapshot().Winner == ETeam::Orange);
	REQUIRE(More.Eliminate(0, 6, 3'000) && More.AdvanceTo(106'000) && More.Snapshot().Winner == ETeam::Blue);

	for (unsigned Id = 1; Id <= 5; ++Id) REQUIRE(Rules.Eliminate(0, Id, 3'000));
	View = Rules.Snapshot();
	REQUIRE(IsSideChoice(View) && View.Winner == ETeam::Orange && View.Result == ERoundResult::Elimination);
	REQUIRE(!View.BlueScore && !View.OrangeScore && !Rules.IsHalfTime());
	REQUIRE(!Rules.PickSide(ETeam::Blue, true) && !Rules.PickSide(ETeam::Unassigned, true));

	// Without a choice Blue attacks first. The sides still change at half time.
	for (int Choice = 0; Choice < 3; ++Choice)
	{
		auto Match = Rules;
		if (Choice) REQUIRE(Match.PickSide(ETeam::Orange, Choice == 1));
		const ETeam First = Choice == 1 ? ETeam::Orange : ETeam::Blue;
		std::uint64_t Now = 10'000;
		for (unsigned Round = 1; Round <= 20; ++Round, Now += 20'000)
		{
			REQUIRE(Match.StartRound(Round, Now) && !Match.PickSide(ETeam::Orange, true));
			REQUIRE((Match.Snapshot().Attackers == First) == (Round <= 10));
			for (unsigned Id = 1; Id <= 5; ++Id) REQUIRE(Match.Eliminate(Round, Id, Now));
			REQUIRE(!IsSideChoice(Match.Snapshot()));
		}
		REQUIRE(Match.Snapshot().OrangeScore == 20 && Match.Snapshot().Phase == EMatchPhase::MatchOver);
	}
}

// Orange wins the first Count rounds, Blue wins the others.
static FMatchSnapshot Play(unsigned Count)
{
	auto Rules = Competitive();
	std::uint64_t Now = 0;
	for (unsigned Round = 1; Round <= 20; ++Round)
	{
		REQUIRE(Rules.Snapshot().Phase == (Round == 1 ? EMatchPhase::Waiting : EMatchPhase::RoundOver));
		REQUIRE(Rules.IsHalfTime() == (Round == 11));
		REQUIRE(Rules.StartRound(Round, Now));
		REQUIRE(Rules.Snapshot().Attackers == (Round <= 10 ? ETeam::Blue : ETeam::Orange));
		const unsigned Loser = Round <= Count ? 1 : 6;
		for (unsigned Id = Loser; Id < Loser + 5; ++Id) REQUIRE(Rules.Eliminate(Round, Id, Now + 6'001));
		Now += 20'000;
	}
	REQUIRE(!Rules.StartRound(21, Now) && !Rules.IsHalfTime());
	return Rules.Snapshot();
}

static void FullLength()
{
	for (unsigned Count = 0; Count <= 20; ++Count)
	{
		const auto View = Play(Count);
		REQUIRE(View.Phase == EMatchPhase::MatchOver && View.OrangeScore == Count && View.BlueScore == 20 - Count);
		REQUIRE(View.Winner == (Count == 10 ? ETeam::Unassigned : Count > 10 ? ETeam::Orange : ETeam::Blue));
	}
}

int main()
{
	ReadyUp();
	Timeouts();
	Strategy();
	Explosion();
	Knife();
	FullLength();
	std::cout << "Competitive match flow passed: ready-up, timeouts, strategy time, explosion, knife round, all 21 final scores.\n";
}
