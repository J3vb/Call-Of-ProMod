#pragma once

#include "MatchSnapshot.h"

namespace ProMod
{
// One server-owned match. Teams use 1..5 and 6..10, a duel uses 1 and 6.
class FRespawnRules
{
public:
	static constexpr std::uint32_t DurationMs = 600'000;
	static constexpr std::uint32_t RespawnMs = 3'000;
	static constexpr std::uint32_t DuelLimit = 10;
	static constexpr std::uint32_t FreeForAllLimit = 20;
	static constexpr std::uint32_t TeamLimit = 50;

	FMatchSnapshot Snapshot() const { return State; }

	// The server starts a full lobby and supplies monotonic milliseconds.
	bool Start(bool bDuel, std::uint64_t NowMs, bool bFreeForAll = false);
	// Team play before any match, without a clock, a score or an end. Every arrival lives at once.
	bool StartWarmUp(std::uint64_t NowMs);
	bool IsWarmUp() const { return State.Phase == EMatchPhase::WarmUp; }
	bool AdvanceTo(std::uint64_t NowMs);
	bool SetConnected(std::uint32_t Slot, bool bConnected, std::uint64_t NowMs);
	// Zero or self means a death without a score. The caller validates pawn ownership.
	// Only a blast can score for a player who is already down.
	bool Eliminate(std::uint32_t Victim, std::uint32_t Killer, std::uint64_t NowMs, bool bBlast = false);

private:
	bool IsRunning() const { return State.Phase == EMatchPhase::Live || IsWarmUp(); }
	bool TryFinish(ERoundResult Result, std::uint32_t Scorer = 0);

	FMatchSnapshot State{};
	std::array<std::uint64_t, 2 * PlayersPerTeam> DownSinceMs{};
	std::uint64_t LastTimeMs = 0;
	std::uint32_t ScoreLimit = 0;
	bool bIndividual = false;
};
}
