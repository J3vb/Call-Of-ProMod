#include "LobbyRules.h"

#include <algorithm>
#include <bitset>

namespace ProMod
{
namespace
{
constexpr FLobbyRules::Seats BlueSeats = (1u << PlayersPerTeam) - 1;

int CountSeats(unsigned Mask)
{
	return static_cast<int>(std::bitset<2 * PlayersPerTeam>(Mask).count());
}
}

void FLobbyRules::Configure(bool bInTeams, int InPerTeam, bool bInCountdown)
{
	bTeams = bInTeams;
	PerTeam = std::clamp(InPerTeam, 1, PlayersPerTeam);
	bCountdown = bInCountdown;
}

void FLobbyRules::Open(bool bInRematch)
{
	bRematch = bInRematch;
	Undecided = 0;
	StartMs.reset();
	AloneSinceMs.reset();
}

int FLobbyRules::FreeSeat(Seats Taken, bool bBlue) const
{
	const int First = bBlue ? 0 : PlayersPerTeam;
	for (int Index = First; Index < First + PerTeam; ++Index)
	{
		if (!(Taken & (1u << Index))) return Index;
	}
	return -1;
}

int FLobbyRules::FreeSeat(Seats Taken) const
{
	const bool bBlue = CountSeats(Taken & BlueSeats) <= CountSeats(Taken & ~BlueSeats);
	const int Index = FreeSeat(Taken, bBlue);
	return Index >= 0 ? Index : FreeSeat(Taken, !bBlue);
}

bool FLobbyRules::HasOpponents(Seats Players) const
{
	return bTeams ? (Players & BlueSeats) && (Players & ~BlueSeats) : CountSeats(Players) >= 2;
}

bool FLobbyRules::CanStart(Seats Taken, Seats Ready, std::uint64_t NowMs)
{
	const bool bArrival = (Taken & ~Known) != 0;
	Known = Taken;
	if (!HasOpponents(Ready))
	{
		StartMs.reset();
		return false;
	}
	if (!StartMs) StartMs = NowMs + (bCountdown ? CountdownMs : 0);
	else if (bArrival) StartMs = (std::max)(*StartMs, NowMs + ArrivalMs);
	if (Ready == Taken && (bRematch || CountSeats(Ready) == 2 * PerTeam)) return true;
	return NowMs >= *StartMs;
}

bool FLobbyRules::MustPick(Seats Taken, Seats Ready, std::uint64_t NowMs)
{
	// Every arrival gets the full time. Seats that don't hold up play can take as long as they like.
	if (HasOpponents(Ready) || !HasOpponents(Taken))
	{
		Undecided = 0;
		return false;
	}
	if (Undecided != Taken)
	{
		Undecided = Taken;
		PickSinceMs = NowMs;
	}
	return NowMs - PickSinceMs >= PickMs;
}

bool FLobbyRules::IsAbandoned(Seats Ready, std::uint64_t NowMs)
{
	if (HasOpponents(Ready))
	{
		AloneSinceMs.reset();
		return false;
	}
	if (!AloneSinceMs) AloneSinceMs = NowMs;
	return NowMs - *AloneSinceMs >= AbandonMs;
}
}
