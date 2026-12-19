#include "Audio/RoundAudio.h"

namespace ProMod::FieldAudio
{
void FRoundAudio::Update(const FRoundView& View, double Now, FEmit Emit)
{
	const bool bFirst = !Last.IsSet();
	const bool bNewRound = bFirst || Last->Round != View.Round || Last->Mode != View.Mode;
	const bool bChanged = bNewRound || Last->Phase != View.Phase;
	const bool bSearch = View.Mode == EMode::Search;
	const bool bPlanted = bSearch && View.Phase == EMatchPhase::Planted;
	const bool bSettled = View.Phase == EMatchPhase::MatchOver || View.Phase == EMatchPhase::RoundOver;
	const uint32 Second = (View.RemainingMs + 999u) / 1000u;

	if (bChanged)
	{
		LastKey = -1;
		LowestSecond = Second;
		EndAt = -1;
		// Baseline late joins silently. Do not replay announcements on possession.
		if (!bFirst && View.Phase == EMatchPhase::Live)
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
				EndAt += .75;
			}
		}
	}
	if (bSettled && EndAt >= 0 && Now >= EndAt)
	{
		const bool bPersonal = View.Phase == EMatchPhase::MatchOver && View.LocalWin.IsSet();
		Emit(bPersonal ? (*View.LocalWin ? TEXT("Match.Result.Win") : TEXT("Match.Result.Loss")) :
			TEXT("Match.Round.End"), {});
		EndAt = -1;
	}
	if (bPlanted && Second < LowestSecond)
	{
		LowestSecond = Second;
		if (View.PublicCase && Second && (Second <= 10 || Second % 5 == 0))
		{
			Emit(Second <= 5 ? TEXT("Match.Case.Urgent") : TEXT("Match.Case.Tick"), View.PublicCase);
		}
	}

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
}
