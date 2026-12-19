// Exercise the presentation boundary with the real rules, without an Unreal process.
#include "Match/MatchRules.h"
#include "UI/MatchHudAdapter.h"

#include <cstdlib>
#include <iostream>

namespace
{
void Require(bool Condition, const char* Message)
{
	if (!Condition)
	{
		std::cerr << "FAIL " << Message << '\n';
		std::exit(EXIT_FAILURE);
	}
}
}

int main()
{
	using namespace ProMod;
	FMatchRules Rules;
	for (std::uint32_t Id = 1; Id <= 5; ++Id)
	{
		Require(Rules.AddPlayer(Id, ETeam::Blue), "register Blue");
		Require(Rules.AddPlayer(Id + 5, ETeam::Orange), "register Orange");
	}

	const auto View = [&Rules]() { return BuildHudModel(MakeHudInput(Rules.Snapshot()), 1); };
	Require(View().Phase == EHudPhase::Waiting, "lobby before kickoff");
	Require(Rules.StartRound(1, 0), "round one");
	const auto Opening = View();
	Require(Opening.Phase == EHudPhase::Live && Opening.Clock == "01:45" &&
		Opening.Objective == "SITES A / B" && Opening.Blue.bAttacking &&
		!Opening.Orange.bAttacking, "opening roles, sites and round clock");

	Require(Rules.Hold(1, 1, ESite::B, 500) && View().Phase == EHudPhase::Live, "begin plant");
	Require(Rules.Hold(1, 1, ESite::B, 5500), "activate B");
	Require(Rules.Eliminate(1, 1, 6200), "eliminate the activating player");
	const auto Planted = View();
	Require(Planted.Phase == EHudPhase::Planted && Planted.Objective == "SITE B ACTIVE" &&
		Planted.Clock == "00:45", "objective clock rounds up");
	Require(Planted.Blue.Alive == 4 && Planted.Orange.Alive == 5, "team counts");
	bool bLocalDown = false;
	for (const auto& Player : Planted.Blue.Players)
	{
		bLocalDown = bLocalDown || (Player.bLocal && Player.Id == 1 && !Player.bAlive);
	}
	Require(bLocalDown && Opening.Blue.Alive == 5, "local status and prior snapshot isolation");
	const auto Defender = BuildHudModel(MakeHudInput(Rules.Snapshot()), 6);
	Require(Defender.LocalTeam == EHudSide::Orange && Defender.LocalStatus == "ALIVE" &&
		Planted.LocalTeam == EHudSide::Blue && Planted.LocalStatus == "OUT" &&
		Defender.Clock == Planted.Clock && Defender.Objective == Planted.Objective,
		"shared clock and site, independent local player status");
	Require(Rules.Hold(1, 6, ESite::B, 43499), "begin defuse");
	Require(Rules.AdvanceTo(50499) && View().Clock == "00:01", "last millisecond");
	Require(Rules.Hold(1, 6, ESite::B, 50499), "defuse before expiry");
	Require(!Rules.Hold(1, 6, ESite::B, 50499), "reject duplicate defuse");
	const auto Settled = View();
	Require(Settled.Phase == EHudPhase::RoundOver && Settled.Orange.Score == "1" &&
		Settled.Blue.Score == "0" && Settled.Clock == "--:--" &&
		Settled.Objective == "ORANGE WINS ROUND", "single settlement");

	// Five timeouts take Orange to 6-0. The score stays with the team at halftime.
	std::uint64_t Now = 50500;
	for (std::uint32_t Round = 2; Round <= 6; ++Round)
	{
		Require(Rules.StartRound(Round, Now), "start next round");
		Require(View().Blue.Alive == 5, "roster restored between rounds");
		Now += 105000;
		Require(Rules.AdvanceTo(Now), "round timeout");
	}
	Require(Rules.StartRound(7, Now), "first round after halftime");
	const auto Swapped = View();
	Require(Swapped.Round == "7" && Swapped.Orange.Score == "6" &&
		!Swapped.Blue.bAttacking && Swapped.Orange.bAttacking, "side swap preserves score");
	Require(Rules.Hold(7, 6, ESite::A, Now) && Rules.Hold(7, 6, ESite::A, Now + 5000) &&
		View().Objective == "SITE A ACTIVE",
		"new attacker activates A");
	Require(Rules.AdvanceTo(Now + 50000), "objective expiry");
	const auto Final = View();
	Require(Final.Phase == EHudPhase::MatchOver && Final.Orange.Score == "7" &&
		Final.Blue.Score == "0" && Final.Clock == "--:--" &&
		Final.Objective == "ORANGE WINS MATCH", "final scoreboard");
	std::cout << "PASS match to HUD: two player views, 7 rounds, both sites and side swap\n";
}
