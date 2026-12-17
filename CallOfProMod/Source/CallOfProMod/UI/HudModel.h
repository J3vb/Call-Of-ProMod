#pragma once

#include <array>
#include <cstdint>
#include <string>

namespace ProMod
{
// Display columns remain stable when teams switch roles.
inline constexpr int HudSlotsPerSide = 5;
enum class EHudSide { Unassigned, Blue, Orange };
enum class EHudPhase { Waiting, Live, Planted, RoundOver, MatchOver };
enum class EHudSite { Inactive, A, B };

struct FHudSlot
{
	std::uint32_t Id = 0; // Zero reserves an empty row.
	bool bAlive = false;
};

struct FHudColumn
{
	std::uint32_t Score = 0;
	std::array<FHudSlot, HudSlotsPerSide> Slots{};
};

struct FHudInput
{
	FHudColumn Blue;
	FHudColumn Orange;
	bool bBlueAttacking = true;
	EHudPhase Phase = EHudPhase::Waiting;
	EHudSite ActiveSite = EHudSite::Inactive;
	EHudSide Winner = EHudSide::Unassigned;
	std::uint32_t Round = 0;
	std::uint32_t RemainingMs = 0;
};

struct FHudPlayer
{
	std::uint32_t Id = 0;
	bool bAlive = false;
	bool bLocal = false;
	std::string Label = "Open slot";
	std::string Status = "--";
};

struct FHudTeam
{
	std::string Score;
	bool bAttacking = false;
	int Alive = 0;
	std::array<FHudPlayer, HudSlotsPerSide> Players{};
};

struct FHudModel
{
	FHudTeam Blue;
	FHudTeam Orange;
	EHudPhase Phase = EHudPhase::Waiting;
	std::string Round;
	std::string Clock = "--:--";
	std::string Objective;
	std::string LocalLabel = "Spectating";
	std::string LocalStatus = "OBSERVER";
	EHudSide LocalTeam = EHudSide::Unassigned;
	bool bUrgent = false;
};

inline std::string TwoDigits(std::uint32_t Value)
{
	return (Value < 10 ? "0" : "") + std::to_string(Value);
}

// Only the server snapshot can advance the clock or change the outcome.
inline FHudModel BuildHudModel(const FHudInput& Match, std::uint32_t LocalPlayerId = 0)
{
	FHudModel Hud;
	Hud.Phase = Match.Phase;
	Hud.Round = std::to_string(Match.Round);
	const bool bRunning = Match.Phase == EHudPhase::Live || Match.Phase == EHudPhase::Planted;
	if (bRunning)
	{
		// Ceiling without overflowing if the server sends UINT32_MAX.
		const auto Seconds = Match.RemainingMs / 1000 + (Match.RemainingMs % 1000 != 0);
		Hud.Clock = TwoDigits(Seconds / 60) + ":" + TwoDigits(Seconds % 60);
		Hud.bUrgent = Match.RemainingMs <= 10000;
	}

	switch (Match.Phase)
	{
	case EHudPhase::Waiting:
		Hud.Objective = "WAITING FOR PLAYERS";
		break;
	case EHudPhase::Live:
		Hud.Objective = "SITES A / B";
		break;
	case EHudPhase::Planted:
		Hud.Objective = Match.ActiveSite == EHudSite::A ? "SITE A ACTIVE" :
			Match.ActiveSite == EHudSite::B ? "SITE B ACTIVE" : "OBJECTIVE ACTIVE";
		break;
	case EHudPhase::RoundOver:
	case EHudPhase::MatchOver:
		Hud.Objective = Match.Winner == EHudSide::Blue ? "BLUE WINS" :
			Match.Winner == EHudSide::Orange ? "ORANGE WINS" : "RESULT PENDING";
		Hud.Objective += Match.Phase == EHudPhase::MatchOver ? " MATCH" : " ROUND";
		break;
	}

	const auto FillTeam = [&](const FHudColumn& Column, FHudTeam& Team, EHudSide Side, bool bAttacking)
	{
		Team.Score = std::to_string(Column.Score);
		Team.bAttacking = bAttacking;
		for (int I = 0; I < HudSlotsPerSide; ++I)
		{
			const auto& Player = Column.Slots[I];
			if (!Player.Id)
			{
				continue;
			}
			auto& Row = Team.Players[I];
			Row.Id = Player.Id;
			Row.bAlive = Player.bAlive;
			Row.bLocal = Player.Id == LocalPlayerId;
			Row.Label = "Player " + std::to_string(Row.Id);
			Row.Status = Match.Phase == EHudPhase::Waiting ? "READY" : Player.bAlive ? "ALIVE" : "OUT";
			Team.Alive += Player.bAlive ? 1 : 0;
			if (Row.bLocal)
			{
				Hud.LocalLabel = Row.Label;
				Hud.LocalStatus = Row.Status;
				Hud.LocalTeam = Side;
			}
		}
	};
	FillTeam(Match.Blue, Hud.Blue, EHudSide::Blue, Match.bBlueAttacking);
	FillTeam(Match.Orange, Hud.Orange, EHudSide::Orange, !Match.bBlueAttacking);
	return Hud;
}

enum class EHudOverlay { Play, Board, Menu };
enum class EHudCommand { ToggleMenu, Back, Previous, Next, Select };

struct FHudControls
{
	EHudOverlay Overlay = EHudOverlay::Play;
	int Selection = 0;
	int ScaleIndex = 0;

	float Scale() const { return 1.0f + 0.15f * ScaleIndex; }
	EHudOverlay Visible(bool bHoldBoard) const
	{
		return Overlay == EHudOverlay::Play && bHoldBoard ? EHudOverlay::Board : Overlay;
	}

	void Handle(EHudCommand Command)
	{
		if (Command == EHudCommand::ToggleMenu)
		{
			Overlay = Overlay == EHudOverlay::Menu ? EHudOverlay::Play : EHudOverlay::Menu;
			Selection = 0;
		}
		else if (Command == EHudCommand::Back)
		{
			Overlay = EHudOverlay::Play;
		}
		else if (Overlay == EHudOverlay::Menu)
		{
			switch (Command)
			{
			case EHudCommand::Previous: Selection = (Selection + 2) % 3; break;
			case EHudCommand::Next: Selection = (Selection + 1) % 3; break;
			case EHudCommand::Select:
				if (Selection == 2)
				{
					ScaleIndex = (ScaleIndex + 1) % 3;
				}
				else
				{
					Overlay = Selection == 0 ? EHudOverlay::Play : EHudOverlay::Board;
				}
				break;
			default: break;
			}
		}
	}
};
}
