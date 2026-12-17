#include "MatchRules.h"

#include <algorithm>

namespace ProMod
{
ETeam FMatchRules::Defenders() const
{
	return State.Attackers == ETeam::Blue ? ETeam::Orange : ETeam::Blue;
}

FPlayerSnapshot* FMatchRules::FindPlayer(std::uint32_t Id)
{
	for (auto& Player : State.Players)
	{
		if (Player.Id == Id)
		{
			return &Player;
		}
	}
	return nullptr;
}

bool FMatchRules::AddPlayer(std::uint32_t Id, ETeam Team)
{
	if (State.Phase != EMatchPhase::Waiting || Id == 0 || FindPlayer(Id)
		|| (Team != ETeam::Blue && Team != ETeam::Orange))
	{
		return false;
	}
	const auto Count = std::count_if(State.Players.begin(), State.Players.end(),
		[Team](const FPlayerSnapshot& Player) { return Player.Team == Team; });
	auto* Slot = FindPlayer(0);
	if (!Slot || Count >= PlayersPerTeam)
	{
		return false;
	}
	*Slot = {Id, Team, false};
	return true;
}

bool FMatchRules::StartRound(std::uint32_t NextRound, std::uint64_t NowMs)
{
	if ((State.Phase != EMatchPhase::Waiting && State.Phase != EMatchPhase::RoundOver)
		|| NextRound != State.Round + 1 || NowMs < LastTimeMs || FindPlayer(0))
	{
		return false;
	}

	LastTimeMs = NowMs;
	State.Phase = EMatchPhase::Live;
	State.Round = NextRound;
	State.RemainingMs = RoundMs;
	State.Attackers = NextRound <= RoundsPerHalf ? ETeam::Blue : ETeam::Orange;
	State.Winner = ETeam::Unassigned;
	State.Result = ERoundResult::Pending;
	for (auto& Player : State.Players)
	{
		Player.bAlive = true;
	}
	return true;
}

bool FMatchRules::AdvanceTo(std::uint64_t NowMs)
{
	if (NowMs < LastTimeMs || (State.Phase != EMatchPhase::Live && State.Phase != EMatchPhase::Planted))
	{
		return false;
	}

	const auto ElapsedMs = NowMs - LastTimeMs;
	LastTimeMs = NowMs;
	if (ElapsedMs < State.RemainingMs)
	{
		State.RemainingMs -= static_cast<std::uint32_t>(ElapsedMs);
	}
	else if (State.Phase == EMatchPhase::Planted)
	{
		FinishRound(State.Attackers, ERoundResult::Detonation);
	}
	else
	{
		FinishRound(Defenders(), ERoundResult::Timeout);
	}
	return true;
}

FPlayerSnapshot* FMatchRules::LivingPlayerAt(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs)
{
	// Deadlines win ties. Resolve the timer before checking eligibility.
	if (Round != State.Round || !AdvanceTo(NowMs) || State.RemainingMs == 0)
	{
		return nullptr;
	}
	auto* Player = FindPlayer(Id);
	return Player && Player->bAlive ? Player : nullptr;
}

bool FMatchRules::Plant(std::uint32_t Round, std::uint32_t Id, ESite Site, std::uint64_t NowMs)
{
	const auto* Player = LivingPlayerAt(Round, Id, NowMs);
	if (!Player || Player->Team != State.Attackers || State.Phase != EMatchPhase::Live
		|| (Site != ESite::A && Site != ESite::B))
	{
		return false;
	}
	State.Phase = EMatchPhase::Planted;
	State.ActiveSite = Site;
	State.RemainingMs = PlantedMs;
	return true;
}

bool FMatchRules::Defuse(std::uint32_t Round, std::uint32_t Id, ESite Site, std::uint64_t NowMs)
{
	const auto* Player = LivingPlayerAt(Round, Id, NowMs);
	if (!Player || Player->Team != Defenders() || State.Phase != EMatchPhase::Planted || Site != State.ActiveSite)
	{
		return false;
	}
	FinishRound(Defenders(), ERoundResult::Defused);
	return true;
}

bool FMatchRules::Eliminate(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs)
{
	auto* Player = LivingPlayerAt(Round, Id, NowMs);
	if (!Player)
	{
		return false;
	}
	Player->bAlive = false;

	// An armed objective survives the last attacker.
	if (State.Phase == EMatchPhase::Planted && Player->Team == State.Attackers)
	{
		return true;
	}

	const bool bTeamAlive = std::any_of(State.Players.begin(), State.Players.end(),
		[Player](const FPlayerSnapshot& Other) { return Other.Team == Player->Team && Other.bAlive; });
	if (!bTeamAlive)
	{
		FinishRound(Player->Team == State.Attackers ? Defenders() : State.Attackers, ERoundResult::Elimination);
	}
	return true;
}

void FMatchRules::FinishRound(ETeam Winner, ERoundResult Result)
{
	auto& Score = Winner == ETeam::Blue ? State.BlueScore : State.OrangeScore;
	++Score;
	State.Phase = Score == WinsRequired ? EMatchPhase::MatchOver : EMatchPhase::RoundOver;
	State.Winner = Winner;
	State.Result = Result;
	State.RemainingMs = 0;
	State.ActiveSite = ESite::Inactive;
}
}
