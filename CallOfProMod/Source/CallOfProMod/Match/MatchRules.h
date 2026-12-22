#pragma once

#include "MatchSnapshot.h"

namespace ProMod
{
// The default ends with the first team to win more rounds than one half holds.
struct FMatchFormat
{
	std::uint32_t RoundsPerHalf = 6;
	std::uint32_t StrategyMs = 0;
	bool bAllRounds = false; // Play both halves in full. Equal scores are a draw.
	bool bLooseCase = false; // The case starts on the ground, without a carrier.
};
inline constexpr FMatchFormat CompetitiveFormat{10, 6'000, true, true};

// Owned by the authority. Supply monotonic server milliseconds, never a client timestamp.
class FMatchRules
{
public:
	static constexpr std::uint32_t RoundMs = 105'000;
	static constexpr std::uint32_t PlantedMs = 45'000;
	static constexpr std::uint32_t PlantMs = 5'000;
	static constexpr std::uint32_t DefuseMs = 7'000;
	static constexpr std::uint16_t AllSlots = (1 << (PlayersPerTeam * 2)) - 1;
	static constexpr std::uint32_t RoundsPerHalf = FMatchFormat{}.RoundsPerHalf;
	static constexpr std::uint32_t WinsRequired = RoundsPerHalf + 1;

	FMatchSnapshot Snapshot() const { return State; }
	bool Configure(const FMatchFormat& InFormat);
	// The settled round was the last one before the sides change.
	bool IsHalfTime() const;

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
	// A casualty of the explosion that settled this round. Scores stay as they are.
	bool Blast(std::uint32_t Round, std::uint32_t Id);

private:
	ETeam Defenders() const;
	FPlayerSnapshot* FindPlayer(std::uint32_t Id);
	FPlayerSnapshot* LivingPlayerAt(std::uint32_t Round, std::uint32_t Id, std::uint64_t NowMs);
	void FinishRound(ETeam Winner, ERoundResult Result);
	void ClearHold();

	FMatchFormat Format{};
	FMatchSnapshot State{};
	std::uint64_t LastTimeMs = 0;
};
}
