#pragma once

#include "MatchSnapshot.h"

#include <optional>

namespace ProMod
{
// Owned by the authority. Play waits until everybody present is ready: during the warm-up
// of a team match, and in competitive play also at half time and during a timeout. One bit per seat, bit zero is slot 1.
class FReadyUpRules
{
public:
	using Seats = std::uint16_t;
	static constexpr std::uint32_t CountdownMs = 5'000;
	static constexpr std::uint32_t TimeoutMs = 300'000;

	// Nobody is ready when a pause opens. Only a timeout ends without them.
	void Open(std::uint64_t NowMs, bool bInTimeout);
	bool IsOpen() const { return bOpen; }
	bool IsTimeout() const { return bOpen && EndMs.has_value(); }
	bool Toggle(int Index);
	void Leave(int Index);
	Seats Ready() const { return ReadySeats; }

	// Call once per server tick during a pause. True closes it, so play starts now.
	bool Advance(Seats Taken, bool bCanPlay, std::uint64_t NowMs);
	std::optional<std::uint64_t> StartsAt() const { return StartMs; }
	std::optional<std::uint64_t> EndsAt() const { return EndMs; }

	// Each team has one timeout per half. It begins before the next round.
	void NewHalf();
	bool HasTimeout(ETeam Team) const;
	bool CallTimeout(ETeam Team);
	ETeam Called() const { return Caller; }
	// The team whose timeout begins now, or Unassigned.
	ETeam TakeTimeout();

private:
	bool bOpen = false;
	Seats ReadySeats = 0;
	std::optional<std::uint64_t> StartMs;
	std::optional<std::uint64_t> EndMs;
	bool bBlueUsed = false;
	bool bOrangeUsed = false;
	ETeam Caller = ETeam::Unassigned;
};
}
