#pragma once

#include <array>
#include <cstdint>

namespace ProMod
{
inline constexpr int PlayersPerTeam = 5;

enum class ETeam : std::uint8_t { Unassigned, Blue, Orange };
enum class ESite : std::uint8_t { Inactive, A, B };
// Strategy is the frozen time before a competitive round goes live. WarmUp and Knife are
// round zero: play without a score. The winners of the knife round pick their side for round one.
enum class EMatchPhase : std::uint8_t { Waiting, Live, Planted, RoundOver, MatchOver, Strategy, WarmUp, Knife };

// Weapons, grenades and damage work.
constexpr bool IsFighting(EMatchPhase Phase)
{
	return Phase == EMatchPhase::Live || Phase == EMatchPhase::Planted || Phase == EMatchPhase::WarmUp ||
		Phase == EMatchPhase::Knife;
}

enum class ERoundResult : std::uint8_t { Pending, Elimination, Timeout, Detonation, Defused };

struct FPlayerSnapshot
{
	std::uint32_t Id = 0; // Zero marks an empty slot.
	ETeam Team = ETeam::Unassigned;
	bool bAlive = false;
};

// A copy for presentation. Stable team identities survive side swaps.
struct FMatchSnapshot
{
	EMatchPhase Phase = EMatchPhase::Waiting;
	std::uint32_t Round = 0;
	std::uint32_t RemainingMs = 0;
	std::uint32_t BlueScore = 0;
	std::uint32_t OrangeScore = 0;
	ETeam Attackers = ETeam::Blue;
	ESite ActiveSite = ESite::Inactive;
	std::uint32_t CarrierId = 0;
	std::uint32_t HolderId = 0;
	ESite HoldSite = ESite::Inactive;
	std::uint64_t HoldStartMs = 0;
	ETeam Winner = ETeam::Unassigned; // Settled round or match. Unassigned after a drawn match.
	std::uint32_t WinnerId = 0; // Free-for-all winner, independent of team scores.
	std::array<std::uint32_t, 2 * PlayersPerTeam> Kills{}; // Indexed by slot minus one.
	ERoundResult Result = ERoundResult::Pending;
	std::array<FPlayerSnapshot, 2 * PlayersPerTeam> Players{};
};

// The knife round is over and its winners pick their side.
constexpr bool IsSideChoice(const FMatchSnapshot& View)
{
	return View.Phase == EMatchPhase::RoundOver && !View.Round;
}
}
