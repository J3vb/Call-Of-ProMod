#include "RespawnRules.h"

namespace ProMod
{
bool FRespawnRules::Start(bool bDuel, std::uint64_t NowMs, bool bFreeForAll)
{
	if (State.Phase != EMatchPhase::Waiting || (bDuel && bFreeForAll)) return false;

	LastTimeMs = NowMs;
	bIndividual = bFreeForAll;
	ScoreLimit = bIndividual ? FreeForAllLimit : bDuel ? DuelLimit : TeamLimit;
	State.Phase = EMatchPhase::Live;
	State.Round = 1;
	State.RemainingMs = DurationMs;
	State.Attackers = ETeam::Unassigned;
	for (std::uint32_t I = 0; I < State.Players.size(); ++I)
	{
		if (bDuel && I != 0 && I != PlayersPerTeam) continue;
		const ETeam Side = I < PlayersPerTeam ? ETeam::Blue : ETeam::Orange;
		State.Players[I] = {I + 1, bIndividual ? ETeam::Unassigned : Side, true};
	}
	return true;
}

bool FRespawnRules::StartWarmUp(std::uint64_t NowMs)
{
	if (State.Phase != EMatchPhase::Waiting) return false;

	LastTimeMs = NowMs;
	State.Phase = EMatchPhase::WarmUp;
	for (std::uint32_t I = 0; I < State.Players.size(); ++I)
	{
		State.Players[I].Team = I < PlayersPerTeam ? ETeam::Blue : ETeam::Orange;
	}
	return true;
}

bool FRespawnRules::AdvanceTo(std::uint64_t NowMs)
{
	if (NowMs < LastTimeMs || !IsRunning()) return false;

	const auto Elapsed = NowMs - LastTimeMs;
	LastTimeMs = NowMs;
	// Check expiry once. A tie stays live until a scoring kill establishes a sole leader.
	if (State.RemainingMs)
	{
		State.RemainingMs = Elapsed >= State.RemainingMs ? 0 : State.RemainingMs - static_cast<std::uint32_t>(Elapsed);
		if (!State.RemainingMs && TryFinish(ERoundResult::Timeout)) return true;
	}
	for (auto& Player : State.Players)
	{
		if (Player.Id && !Player.bAlive && NowMs - DownSinceMs[Player.Id - 1] >= RespawnMs)
		{
			Player.bAlive = true;
		}
	}
	return true;
}

bool FRespawnRules::SetConnected(std::uint32_t Slot, bool bConnected, std::uint64_t NowMs)
{
	if (!AdvanceTo(NowMs) || !IsRunning() || !Slot || Slot > State.Players.size()) return false;
	auto& Player = State.Players[Slot - 1];
	if ((!bIndividual && Player.Team == ETeam::Unassigned) || (Player.Id != 0) == bConnected) return false;

	// Keep the team assignment. Reconnecting cannot shorten an existing respawn delay in a match.
	Player.Id = bConnected ? Slot : 0;
	Player.bAlive = bConnected && IsWarmUp();
	State.Kills[Slot - 1] = 0;
	DownSinceMs[Slot - 1] = NowMs;
	return true;
}

bool FRespawnRules::Eliminate(std::uint32_t Victim, std::uint32_t Killer, std::uint64_t NowMs, bool bBlast)
{
	if (!AdvanceTo(NowMs) || !IsRunning() || !Victim || Victim > State.Players.size()
		|| Killer > State.Players.size()) return false;
	auto& Player = State.Players[Victim - 1];
	if (!Player.bAlive) return false;

	const bool bScoring = Killer && Killer != Victim;
	if (bScoring)
	{
		const auto& Shooter = State.Players[Killer - 1];
		if ((!Shooter.bAlive && !(bBlast && Shooter.Id)) || (!bIndividual && Shooter.Team == Player.Team)) return false;
		if (!IsWarmUp())
		{
			auto Score = ++State.Kills[Killer - 1];
			if (!bIndividual)
			{
				Score = Shooter.Team == ETeam::Blue ? ++State.BlueScore : ++State.OrangeScore;
			}
			if (Score == ScoreLimit || !State.RemainingMs) TryFinish(ERoundResult::Elimination, Killer);
		}
	}
	Player.bAlive = false;
	DownSinceMs[Victim - 1] = NowMs;
	return true;
}

bool FRespawnRules::TryFinish(ERoundResult Result, std::uint32_t Scorer)
{
	if (bIndividual)
	{
		std::uint32_t Best = 0;
		std::uint32_t Leader = 0;
		for (const auto& Player : State.Players)
		{
			if (!Player.Id) continue;
			const auto Score = State.Kills[Player.Id - 1];
			if (Score == Best) Leader = 0;
			if (Score > Best)
			{
				Leader = Player.Id;
				Best = Score;
			}
		}
		if (!Leader || (Scorer && Leader != Scorer)) return false;
		State.WinnerId = Leader;
	}
	else
	{
		if (State.BlueScore == State.OrangeScore) return false;
		State.Winner = State.BlueScore > State.OrangeScore ? ETeam::Blue : ETeam::Orange;
	}
	State.Phase = EMatchPhase::MatchOver;
	State.Result = Result;
	State.RemainingMs = 0;
	return true;
}
}
