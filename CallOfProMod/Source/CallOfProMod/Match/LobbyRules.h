#pragma once

#include "MatchSnapshot.h"

#include <optional>

namespace ProMod
{
// Owned by the authority. Assigns seats and decides whether a match can be played or ends early.
// The ready-up rules decide when a team match starts.
// The match and respawn rules decide everything about the match itself.
class FLobbyRules
{
public:
	using Seats = std::uint16_t; // Bit zero is slot 1. Blue uses the low five bits.
	static constexpr std::uint32_t PickMs = 30'000;
	static constexpr std::uint32_t AbandonMs = 60'000;
	static constexpr std::uint32_t ResultMs = 15'000;

	void Configure(bool bInTeams, int InPerTeam);
	// Discard the previous match.
	void Open();

	// Zero-based seat index, or -1 without space. New arrivals join the smaller side.
	int FreeSeat(Seats Taken) const;
	int FreeSeat(Seats Taken, bool bBlue) const;
	bool HasOpponents(Seats Players) const;

	// True once missing class choices alone have blocked play for the full pick time.
	bool MustPick(Seats Taken, Seats Ready, std::uint64_t NowMs);
	// Call once per server tick during a match. True means nobody returned to play against.
	bool IsAbandoned(Seats Ready, std::uint64_t NowMs);

private:
	bool bTeams = true;
	int PerTeam = PlayersPerTeam;
	Seats Undecided = 0;
	std::uint64_t PickSinceMs = 0;
	std::optional<std::uint64_t> AloneSinceMs;
};
}
