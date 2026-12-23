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
	bool bProMod = false; // Short tones only, no music and no call for the last player.
	int32 StartSeconds = INDEX_NONE; // Public countdown to a match or round.
	// The listener's own state. Unset without a seat.
	bool bCarrier = false;
	TOptional<bool> Alive;
	TOptional<int32> Kills;
	bool bReady = false;
	int32 LivingMates = 0; // The HUD already shows how many teammates are alive.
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
	uint32 LowestBeat = MAX_uint32;
	int32 LowestCount = MAX_int32;
	int32 LastKey = -1;
	double EndAt = -1;
};
}
