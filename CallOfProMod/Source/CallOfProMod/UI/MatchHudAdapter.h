#pragma once

#include "UI/HudModel.h"

#if __has_include("Match/MatchSnapshot.h")
#include "Match/MatchSnapshot.h"

namespace ProMod
{
// Optional boundary for the competitive rules. Do not rely on enum ordinals or
// network slot ordering when converting the authoritative roster to display rows.
inline FHudInput MakeHudInput(const FMatchSnapshot& Source)
{
	static_assert(PlayersPerTeam == HudSlotsPerSide, "Review the HUD layout for the new team size");
	FHudInput Input;
	Input.Round = Source.Round;
	Input.RemainingMs = Source.RemainingMs;
	Input.Blue.Score = Source.BlueScore;
	Input.Orange.Score = Source.OrangeScore;
	Input.bBlueAttacking = Source.Attackers == ETeam::Blue;
	Input.Winner = Source.Winner == ETeam::Blue ? EHudSide::Blue :
		Source.Winner == ETeam::Orange ? EHudSide::Orange : EHudSide::Unassigned;
	Input.ActiveSite = Source.ActiveSite == ESite::A ? EHudSite::A :
		Source.ActiveSite == ESite::B ? EHudSite::B : EHudSite::Inactive;
	switch (Source.Phase)
	{
	case EMatchPhase::WarmUp:
	case EMatchPhase::Waiting: Input.Phase = EHudPhase::Waiting; break;
	case EMatchPhase::Strategy:
	case EMatchPhase::Knife:
	case EMatchPhase::Live: Input.Phase = EHudPhase::Live; break;
	case EMatchPhase::Planted: Input.Phase = EHudPhase::Planted; break;
	case EMatchPhase::RoundOver: Input.Phase = EHudPhase::RoundOver; break;
	case EMatchPhase::MatchOver: Input.Phase = EHudPhase::MatchOver; break;
	}

	int BlueCount = 0;
	int OrangeCount = 0;
	for (const auto& Player : Source.Players)
	{
		if (!Player.Id)
		{
			continue;
		}
		if (Player.Team == ETeam::Blue && BlueCount < HudSlotsPerSide)
		{
			Input.Blue.Slots[BlueCount++] = {Player.Id, Player.bAlive};
		}
		else if (Player.Team == ETeam::Orange && OrangeCount < HudSlotsPerSide)
		{
			Input.Orange.Slots[OrangeCount++] = {Player.Id, Player.bAlive};
		}
	}
	return Input;
}
}
#endif
