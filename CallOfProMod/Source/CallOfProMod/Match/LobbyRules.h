#pragma once

#include "MatchSnapshot.h"

#include <optional>

namespace ProMod
{
// Owned by the authority. Assigns seats and decides when a match may start, stall or end early.
// The match and respawn rules decide everything about the match itself.
class FLobbyRules
{
public:
	using Seats = std::uint16_t; // Bit zero is slot 1. Blue uses the low five bits.
	static constexpr std::uint32_t CountdownMs = 20'000;
	static constexpr std::uint32_t ArrivalMs = 10'000;
	static constexpr std::uint32_t PickMs = 30'000;
	static constexpr std::uint32_t AbandonMs = 60'000;
	static constexpr std::uint32_t ResultMs = 15'000;

	void Configure(bool bInTeams, int InPerTeam, bool bInCountdown);
	// Discard the previous match. A rematch starts as soon as everyone present is ready.
	void Open(bool bInRematch);

	// Zero-based seat index, or -1 without space. New arrivals join the smaller side.
	int FreeSeat(Seats Taken) const;
	int FreeSeat(Seats Taken, bool bBlue) const;
	bool HasOpponents(Seats Players) const;

	// Call once per server tick while waiting. True means start now with the ready seats.
	bool CanStart(Seats Taken, Seats Ready, std::uint64_t NowMs);
	std::optional<std::uint64_t> StartsAt() const { return StartMs; }

	// True once missing class choices alone have blocked play for the full pick time.
	bool MustPick(Seats Taken, Seats Ready, std::uint64_t NowMs);
	// Call once per server tick during a match. True means nobody returned to play against.
	bool IsAbandoned(Seats Ready, std::uint64_t NowMs);

private:
	bool bTeams = true;
	bool bCountdown = true;
	bool bRematch = false;
	int PerTeam = PlayersPerTeam;
	Seats Known = 0;
	Seats Undecided = 0;
	std::uint64_t PickSinceMs = 0;
	std::optional<std::uint64_t> StartMs;
	std::optional<std::uint64_t> AloneSinceMs;
};
}
