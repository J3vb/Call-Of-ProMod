#pragma once

#include "CoreMinimal.h"
#include "Match/MatchSnapshot.h"

namespace ProMod::FieldAudio
{
enum class EMode { Search, Team, Solo };

// Reduced listener view. Never pass another player's private state, a carrier
// position or an unconfirmed interaction to the audio system.
struct FRoundView
{
	uint32 Round = 0;
	EMode Mode = EMode::Search;
	EMatchPhase Phase = EMatchPhase::Waiting;
	ERoundResult Result = ERoundResult::Pending;
	uint32 RemainingMs = 0;
	TOptional<FVector> PublicCase;
	TOptional<bool> LocalWin;
	float LocalHold = -1.f;
	bool bDropped = false; // Public: the case lies on the ground.
	// The listener's own state. Unset without a seat.
	bool bCarrier = false;
	TOptional<bool> Alive;
	TOptional<int32> Kills;
};

struct FRoundAudio
{
	using FEmit = TFunctionRef<void(const FString&, TOptional<FVector>)>;
	void Update(const FRoundView& View, double Now, FEmit Emit);

private:
	void UpdateSelf(const FRoundView& View, bool bChanged, FEmit Emit);

	TOptional<FRoundView> Last;
	bool bCaseFell = false;
	bool bLostCase = false;
	bool bOut = false;
	uint32 LowestSecond = MAX_uint32;
	int32 LastKey = -1;
	double EndAt = -1;
};
}
