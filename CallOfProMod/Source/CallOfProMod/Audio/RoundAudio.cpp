#include "Audio/RoundAudio.h"

namespace ProMod::FieldAudio
{
namespace
{
	// The fuse beats once per second, twice in the last ten and four times in the last five.
	// Returns the time left at the latest beat, so a correction of the clock cannot repeat one.
	uint32 FuseBeat(uint32 RemainingMs)
	{
		const uint32 Step = RemainingMs > 10000 ? 1000 : RemainingMs > 5000 ? 500 : 250;
		return (RemainingMs + Step - 1) / Step * Step;
	}
}

void FRoundAudio::Update(const FRoundView& View, double Now, FEmit Emit)
{
	const bool bFirst = !Last.IsSet();
	const bool bNewRound = bFirst || Last->Round != View.Round || Last->Mode != View.Mode;
	const bool bChanged = bNewRound || Last->Phase != View.Phase;
	const bool bSearch = View.Mode == EMode::Search;
	const bool bPlanted = bSearch && View.Phase == EMatchPhase::Planted;
	const bool bSettled = View.Phase == EMatchPhase::MatchOver || View.Phase == EMatchPhase::RoundOver;
	const uint32 Beat = FuseBeat(View.RemainingMs);

	if (bNewRound) bCaseFell = bOut = false;
	if (Last.IsSet() && !bNewRound) UpdateSelf(View, bChanged, Emit);
	if (bChanged)
	{
		bLostCase = false;
		LastKey = -1;
		LowestBeat = Beat;
		LowestCount = MAX_int32;
		EndAt = -1;
		// Baseline late joins silently. Do not replay announcements on possession.
		if (!bFirst && (View.Phase == EMatchPhase::Live || View.Phase == EMatchPhase::Knife))
		{
			Emit(bSearch ? TEXT("Match.Round.Start") : View.Mode == EMode::Team ?
				TEXT("Match.TeamDeathmatch.Start") : TEXT("Match.Deathmatch.Start"), {});
		}
		if (!bFirst && bPlanted) Emit(TEXT("Match.Case.Armed"), {});
		if (!bFirst && bSettled)
		{
			EndAt = Now;
			if (bSearch && (View.Result == ERoundResult::Defused || View.Result == ERoundResult::Detonation))
			{
				Emit(View.Result == ERoundResult::Defused ? TEXT("Match.Case.Defused") : TEXT("Match.Case.Expired"), {});
				// Let the result of the case speak before the result of the round.
				EndAt += View.Result == ERoundResult::Defused ? .9 : 1.4;
			}
		}
	}
	if (bSettled && EndAt >= 0 && Now >= EndAt)
	{
		const bool bWon = View.LocalWin.Get(false);
		if (!View.LocalWin) Emit(TEXT("Match.Round.End"), {});
		else if (View.Phase == EMatchPhase::MatchOver && !View.bProMod)
		{
			Emit(bWon ? TEXT("Match.Result.Win") : TEXT("Match.Result.Loss"), {});
		}
		else Emit(bWon ? TEXT("Match.Round.Won") : TEXT("Match.Round.Lost"), {});
		EndAt = -1;
	}
	if (bPlanted && Beat < LowestBeat)
	{
		LowestBeat = Beat;
		if (View.PublicCase && Beat)
		{
			Emit(Beat <= 5000 ? TEXT("Match.Case.Critical") : Beat <= 10000 ? TEXT("Match.Case.Urgent") :
				TEXT("Match.Case.Tick"), View.PublicCase);
		}
	}

	// Count down the last three seconds before a match or a frozen round goes live.
	const int32 Count = View.Phase == EMatchPhase::Strategy ? int32((View.RemainingMs + 999u) / 1000u) :
		View.Phase == EMatchPhase::Live || bPlanted ? INDEX_NONE : View.StartSeconds;
	if (Count < 0) LowestCount = MAX_int32;
	else if (Count < LowestCount)
	{
		LowestCount = Count;
		if (!bFirst && Count >= 1 && Count <= 3) Emit(TEXT("Match.Round.Countdown"), {});
	}
	if (!bFirst && !bChanged && View.Phase == EMatchPhase::Live && Last->RemainingMs > 30000 &&
		View.RemainingMs <= 30000 && View.RemainingMs) Emit(TEXT("Match.Round.Warning"), {});

	if (bSearch && (View.Phase == EMatchPhase::Live || bPlanted) && View.LocalHold >= 0.f)
	{
		// One fixed take per KITE key. Skip missed contacts and clock corrections.
		constexpr int32 Pads[] = {6, 1, 5, 3, 7, 2, 4};
		const int32 Key = FMath::Clamp(FMath::FloorToInt((View.LocalHold - .12f) * 6.f / .82f + .0001f), -1, 6);
		if (Key > LastKey)
		{
			if (!bFirst) Emit(FString::Printf(TEXT("Match.Case.Key%02d"), Pads[bPlanted ? 6-Key : Key]), {});
			LastKey = Key;
		}
	}
	else LastKey = -1;
	Last = View;
}

// Private cues for the listener's own actions. Properties of the match and the
// player can arrive in either order, so each cue waits for both.
void FRoundAudio::UpdateSelf(const FRoundView& View, bool bChanged, FEmit Emit)
{
	if (View.Kills && Last->Kills && *View.Kills > *Last->Kills) Emit(TEXT("Match.Combat.Elimination"), {});
	if (View.bReady && !Last->bReady) Emit(TEXT("Match.Round.Ready"), {});
	if (bChanged) return;
	const bool bAlive = View.Alive.Get(false);
	const bool bLive = View.Phase == EMatchPhase::Live;
	if (View.Mode != EMode::Search)
	{
		if (bLive && Last->Alive.Get(false) && !bAlive) bOut = true;
		if (bLive && bOut && bAlive)
		{
			bOut = false;
			Emit(TEXT("Match.Respawn.Ready"), {});
		}
		return;
	}
	if (!View.bProMod && (bLive || View.Phase == EMatchPhase::Planted) && bAlive && Last->Alive.Get(false) &&
		Last->LivingMates > 0 && !View.LivingMates)
	{
		Emit(TEXT("Match.Round.LastAlive"), {});
	}
	if (bLive)
	{
		bCaseFell |= View.bDropped;
		if (Last->bCarrier && !View.bCarrier) bLostCase = true;
		if (View.bCarrier) bLostCase = false;
		if (bLostCase && View.bDropped)
		{
			bLostCase = false;
			Emit(TEXT("Match.Case.Drop"), {});
		}
		// The first carrier of a round is assigned, not picked up.
		if (!Last->bCarrier && View.bCarrier && bCaseFell) Emit(TEXT("Match.Case.Pickup"), {});
	}
	// Near completion the hold can end just before the new phase arrives.
	if (bAlive && Last->LocalHold >= 0.f && Last->LocalHold < .9f && View.LocalHold < 0.f && Last->bCarrier == View.bCarrier)
	{
		Emit(TEXT("Match.Case.Cancel"), {});
	}
}
}
