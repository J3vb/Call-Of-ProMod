#pragma once

#include "MatchSnapshot.h"

namespace ProMod
{
// Owned by the authority. Supply monotonic server milliseconds, never a client timestamp.
class FMatchRules
{
public:
	static constexpr std::uint32_t RoundMs = 105'000;
	static constexpr std::uint32_t PlantedMs = 45'000;
	static constexpr std::uint32_t PlantMs = 5'000;
	static constexpr std::uint32_t DefuseMs = 7'000;
	static constexpr std::uint16_t AllSlots = (1 << (PlayersPerTeam * 2)) - 1;
	static constexpr std::uint32_t RoundsPerHalf = 6;
	static constexpr std::uint32_t WinsRequired = RoundsPerHalf + 1;

	FMatchSnapshot Snapshot() const { return State; }

	bool AddPlayer(std::uint32_t Id, ETeam Team);
	// Bits follow insertion order. Only explicit practice games deactivate test slots.
	bool StartRound(std::uint32_t NextRound, std::uint64_t NowMs, std::uint16_t ActiveSlots = AllSlots);
	bool AdvanceTo(std::uint64_t NowMs);

	// True if the requested action succeeded. The clock may expire even on rejection.
	bool Pickup(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs);
	bool Drop(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs);
	// Recheck reach and sight before each Hold. Cancel immediately on loss or release.
	bool Hold(std::uint32_t Round, std::uint32_t Id, ESite Site, std::uint64_t NowMs);
	bool Cancel(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs);
	bool Eliminate(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs);

private:
	ETeam Defenders() const;
	FPlayerSnapshot* FindPlayer(std::uint32_t Id);
	FPlayerSnapshot* LivingPlayerAt(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs);
	void FinishRound(ETeam Winner, ERoundResult Result);
	void ClearHold();

	FMatchSnapshot State{};
	std::uint64_t LastTimeMs = 0;
};
}
