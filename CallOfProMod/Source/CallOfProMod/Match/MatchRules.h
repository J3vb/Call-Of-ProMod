#pragma once

#include "MatchSnapshot.h"

namespace ProMod
{
// Owned by the authority. Supply monotonic server milliseconds, never a client timestamp.
class FMatchRules
{
public:
	static constexpr std::uint32_t RoundMs = 90'000;
	static constexpr std::uint32_t PlantedMs = 40'000;
	static constexpr std::uint32_t RoundsPerHalf = 6;
	static constexpr std::uint32_t WinsRequired = RoundsPerHalf + 1;

	FMatchSnapshot Snapshot() const { return State; }

	bool AddPlayer(std::uint32_t Id, ETeam Team);
	bool StartRound(std::uint32_t NextRound, std::uint64_t NowMs);
	bool AdvanceTo(std::uint64_t NowMs);

	// True if the requested action succeeded. The clock may expire even on rejection.
	bool Plant(std::uint32_t Round, std::uint32_t Id, ESite Site, std::uint64_t NowMs);
	bool Defuse(std::uint32_t Round, std::uint32_t Id, ESite Site, std::uint64_t NowMs);
	bool Eliminate(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs);

private:
	ETeam Defenders() const;
	FPlayerSnapshot* FindPlayer(std::uint32_t Id);
	FPlayerSnapshot* LivingPlayerAt(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs);
	void FinishRound(ETeam Winner, ERoundResult Result);

	FMatchSnapshot State{};
	std::uint64_t LastTimeMs = 0;
};
}
