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

bool FMatchRules::Configure(const FMatchFormat& InFormat)
{
	if (State.Phase != EMatchPhase::Waiting || !InFormat.RoundsPerHalf) return false;
	Format = InFormat;
	return true;
}

bool FMatchRules::IsHalfTime() const
{
	return State.Phase == EMatchPhase::RoundOver && State.Round == Format.RoundsPerHalf;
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

bool FMatchRules::Muster(std::uint64_t NowMs, std::uint16_t ActiveSlots)
{
	if (NowMs < LastTimeMs || FindPlayer(0)) return false;

	bool Blue = false, Orange = false;
	for (unsigned Index = 0; Index < State.Players.size(); ++Index)
	{
		if (ActiveSlots & (1u << Index))
		{
			(State.Players[Index].Team == ETeam::Blue ? Blue : Orange) = true;
		}
	}
	if (!Blue || !Orange || (ActiveSlots & ~AllSlots)) return false;

	LastTimeMs = NowMs;
	State.Winner = ETeam::Unassigned;
	State.Result = ERoundResult::Pending;
	for (unsigned Index = 0; Index < State.Players.size(); ++Index)
	{
		State.Players[Index].bAlive = (ActiveSlots & (1u << Index)) != 0;
	}
	return true;
}

bool FMatchRules::StartKnife(std::uint64_t NowMs, std::uint16_t ActiveSlots)
{
	if (State.Phase != EMatchPhase::Waiting || !Muster(NowMs, ActiveSlots)) return false;
	State.Phase = EMatchPhase::Knife;
	State.RemainingMs = RoundMs;
	return true;
}

bool FMatchRules::PickSide(ETeam Team, bool bAttack)
{
	if (!IsSideChoice(State) || Team == ETeam::Unassigned || Team != State.Winner) return false;
	FirstAttackers = (Team == ETeam::Blue) == bAttack ? ETeam::Blue : ETeam::Orange;
	return true;
}

bool FMatchRules::StartRound(std::uint32_t NextRound, std::uint64_t NowMs, std::uint16_t ActiveSlots)
{
	if ((State.Phase != EMatchPhase::Waiting && State.Phase != EMatchPhase::RoundOver)
		|| NextRound != State.Round + 1 || !Muster(NowMs, ActiveSlots))
	{
		return false;
	}
	State.Phase = Format.StrategyMs ? EMatchPhase::Strategy : EMatchPhase::Live;
	State.Round = NextRound;
	State.RemainingMs = Format.StrategyMs ? Format.StrategyMs : RoundMs;
	State.Attackers = FirstAttackers;
	if (NextRound > Format.RoundsPerHalf) State.Attackers = Defenders();
	for (const auto& Player : State.Players)
	{
		if (Format.bLooseCase || State.CarrierId) continue;
		if (Player.bAlive && Player.Team == State.Attackers) State.CarrierId = Player.Id;
	}
	return true;
}

bool FMatchRules::AdvanceTo(std::uint64_t NowMs)
{
	const bool bRunning = State.Phase == EMatchPhase::Strategy || State.Phase == EMatchPhase::Live
		|| State.Phase == EMatchPhase::Planted || State.Phase == EMatchPhase::Knife;
	if (NowMs < LastTimeMs || !bRunning)
	{
		return false;
	}

	auto ElapsedMs = NowMs - LastTimeMs;
	LastTimeMs = NowMs;
	if (State.Phase == EMatchPhase::Strategy && ElapsedMs >= State.RemainingMs)
	{
		// A late tick never lengthens the round.
		ElapsedMs -= State.RemainingMs;
		State.Phase = EMatchPhase::Live;
		State.RemainingMs = RoundMs;
	}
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
		const bool bMoreAttackers = State.Phase == EMatchPhase::Knife && CountAlive(State.Attackers) > CountAlive(Defenders());
		FinishRound(bMoreAttackers ? State.Attackers : Defenders(), ERoundResult::Timeout);
	}
	return true;
}

int FMatchRules::CountAlive(ETeam Team) const
{
	return static_cast<int>(std::count_if(State.Players.begin(), State.Players.end(),
		[Team](const FPlayerSnapshot& Player) { return Player.Team == Team && Player.bAlive; }));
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

bool FMatchRules::Pickup(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs)
{
	const auto* Player = LivingPlayerAt(Round, Id, NowMs);
	if (!Player || Player->Team != State.Attackers || State.Phase != EMatchPhase::Live || State.CarrierId)
	{
		return false;
	}
	State.CarrierId = Id;
	return true;
}

bool FMatchRules::Drop(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs)
{
	if (!LivingPlayerAt(Round, Id, NowMs) || State.CarrierId != Id || State.Phase != EMatchPhase::Live) return false;
	ClearHold();
	State.CarrierId = 0;
	return true;
}

void FMatchRules::ClearHold()
{
	State.HolderId = 0;
	State.HoldStartMs = 0;
	State.HoldSite = ESite::Inactive;
}

bool FMatchRules::Cancel(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs)
{
	if (!LivingPlayerAt(Round, Id, NowMs) || State.HolderId != Id) return false;
	ClearHold();
	return true;
}

bool FMatchRules::Hold(std::uint32_t Round, std::uint32_t Id, ESite Site, std::uint64_t NowMs)
{
	const auto* Player = LivingPlayerAt(Round, Id, NowMs);
	const bool Planting = State.Phase == EMatchPhase::Live;
	if (!Player || (Site != ESite::A && Site != ESite::B)
		|| (Planting ? Id != State.CarrierId : Player->Team != Defenders() || Site != State.ActiveSite))
	{
		return false;
	}
	if (!State.HolderId)
	{
		State.HolderId = Id;
		State.HoldSite = Site;
		State.HoldStartMs = NowMs;
	}
	if (State.HolderId != Id || State.HoldSite != Site) return false;
	if (NowMs - State.HoldStartMs < (Planting ? PlantMs : DefuseMs)) return true;
	ClearHold();
	if (Planting)
	{
		State.CarrierId = 0;
		State.Phase = EMatchPhase::Planted;
		State.ActiveSite = Site;
		State.RemainingMs = PlantedMs;
	}
	else
	{
		FinishRound(Defenders(), ERoundResult::Defused);
	}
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
	if (State.CarrierId == Id) State.CarrierId = 0;
	if (State.HolderId == Id) ClearHold();

	// An armed objective survives the last attacker.
	if (State.Phase == EMatchPhase::Planted && Player->Team == State.Attackers)
	{
		return true;
	}

	if (!CountAlive(Player->Team))
	{
		FinishRound(Player->Team == State.Attackers ? Defenders() : State.Attackers, ERoundResult::Elimination);
	}
	return true;
}

bool FMatchRules::Blast(std::uint32_t Round, std::uint32_t Id)
{
	auto* Player = Id ? FindPlayer(Id) : nullptr;
	if (Round != State.Round || State.Result != ERoundResult::Detonation || !Player || !Player->bAlive) return false;
	Player->bAlive = false;
	return true;
}

void FMatchRules::FinishRound(ETeam Winner, ERoundResult Result)
{
	const auto Score = State.Phase == EMatchPhase::Knife ? 0 : ++(Winner == ETeam::Blue ? State.BlueScore : State.OrangeScore);
	const bool bLast = Format.bAllRounds ? State.Round >= 2 * Format.RoundsPerHalf : Score > Format.RoundsPerHalf;
	State.Phase = bLast ? EMatchPhase::MatchOver : EMatchPhase::RoundOver;
	State.Winner = Winner;
	if (bLast && State.BlueScore == State.OrangeScore) State.Winner = ETeam::Unassigned;
	else if (bLast) State.Winner = State.BlueScore > State.OrangeScore ? ETeam::Blue : ETeam::Orange;
	State.Result = Result;
	State.RemainingMs = 0;
	State.ActiveSite = ESite::Inactive;
	State.CarrierId = 0;
	ClearHold();
}
}
