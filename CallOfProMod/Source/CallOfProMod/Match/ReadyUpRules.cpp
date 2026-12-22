#include "ReadyUpRules.h"

#include <utility>

namespace ProMod
{
void FReadyUpRules::Open(std::uint64_t NowMs, bool bInTimeout)
{
	bOpen = true;
	ReadySeats = 0;
	StartMs.reset();
	EndMs.reset();
	if (bInTimeout) EndMs = NowMs + TimeoutMs;
}

bool FReadyUpRules::Toggle(int Index)
{
	if (!bOpen || Index < 0 || Index >= 2 * PlayersPerTeam) return false;
	ReadySeats = static_cast<Seats>(ReadySeats ^ (1u << Index));
	return true;
}

void FReadyUpRules::Leave(int Index)
{
	if (Index >= 0 && Index < 2 * PlayersPerTeam) ReadySeats = static_cast<Seats>(ReadySeats & ~(1u << Index));
}

bool FReadyUpRules::Advance(Seats Taken, bool bCanPlay, std::uint64_t NowMs)
{
	if (!bOpen) return false;
	const bool bReady = Taken && (ReadySeats & Taken) == Taken;
	const bool bExpired = EndMs && NowMs >= *EndMs;
	if (!bCanPlay || (!bReady && !bExpired))
	{
		StartMs.reset();
		return false;
	}
	if (!StartMs) StartMs = NowMs + CountdownMs;
	if (NowMs < *StartMs) return false;
	bOpen = false;
	ReadySeats = 0;
	StartMs.reset();
	EndMs.reset();
	return true;
}

void FReadyUpRules::NewHalf()
{
	bBlueUsed = bOrangeUsed = false;
	Caller = ETeam::Unassigned;
}

bool FReadyUpRules::HasTimeout(ETeam Team) const
{
	return Team == ETeam::Blue ? !bBlueUsed : Team == ETeam::Orange && !bOrangeUsed;
}

bool FReadyUpRules::CallTimeout(ETeam Team)
{
	if (bOpen || Caller != ETeam::Unassigned || !HasTimeout(Team)) return false;
	(Team == ETeam::Blue ? bBlueUsed : bOrangeUsed) = true;
	Caller = Team;
	return true;
}

ETeam FReadyUpRules::TakeTimeout()
{
	return std::exchange(Caller, ETeam::Unassigned);
}
}
