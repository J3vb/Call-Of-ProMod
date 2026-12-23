#pragma once

#include <array>
#include <cstdint>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

namespace ProMod
{
// Team order remains stable when teams switch roles.
inline constexpr int HudSlotsPerSide = 5;
enum class EHudSide { Unassigned, Blue, Orange };
enum class EHudPhase { Waiting, Live, Planted, RoundOver, MatchOver };
enum class EHudSite { Inactive, A, B };
enum class EHudMode { SearchDestroy, TeamDeathmatch, Duel, FreeForAll };

struct FHudSlot
{
	std::uint32_t Id = 0; // Zero reserves an empty row.
	bool bAlive = false;
	std::string Name{};
	std::optional<int> Score{};
	std::optional<int> Kills{};
	std::optional<int> Assists{};
	std::optional<int> Deaths{};
	std::optional<int> Ping{}; // Round-trip time in milliseconds.
	bool bReady = true;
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
	bool bPractice = false;
};

// Only used by automation and the offline renderer.
inline FHudInput ExampleScoreboard()
{
	FHudInput Match;
	Match.Phase = EHudPhase::Planted;
	Match.Round = 8;
	Match.Blue.Score = 4;
	Match.Orange.Score = 3;
	Match.bBlueAttacking = false;
	Match.ActiveSite = EHudSite::B;
	Match.RemainingMs = 23750;
	Match.Blue.Slots = {{
		{101, true,  "[VLT] Finch", 1350, 11, 3, 3, 24},
		{102, true,  "Kestrel",     1080,  8, 4, 5, 18},
		{103, false, "deWinter",     825,  6, 3, 8, 42},
		{104, true,  "Northbank",    620,  4, 2, 5, 57},
		{105, true,  "rune.BE",      475,  3, 1, 7, 36}
	}};
	Match.Orange.Slots = {{
		{201, false, "Foxglove",    1140,  9, 2, 7, 28},
		{202, true,  "Gridlock",     950,  7, 3, 6, 33},
		{203, true,  "[NX] Anvil",   760,  5, 4, 5, 86},
		{204, false, "Calibre",      580,  4, 1, 8, 48},
		{205, true,  "lowlight",     410,  3, 1, 6, 21}
	}};
	return Match;
}

struct FHudPlayer
{
	std::uint32_t Id = 0;
	bool bAlive = false;
	bool bLocal = false;
	std::string Label = "Open slot";
	std::string Status = "--";
	std::array<std::string, 5> Stats{}; // Score, kills, assists, deaths and ping.
	int Signal = 0;
};

struct FHudTeam
{
	std::string Score;
	std::uint32_t Rounds = 0;
	bool bAttacking = false;
	int Alive = 0;
	int Occupied = 0;
	std::array<FHudPlayer, HudSlotsPerSide> Players{};
};

// One line of the kill list. Unassigned sides are drawn without a team color.
struct FHudKill
{
	std::string Killer; // Empty after a fall or an own grenade.
	std::string Victim;
	EHudSide KillerSide = EHudSide::Unassigned;
	EHudSide VictimSide = EHudSide::Unassigned;
	bool bLocalKiller = false;
	bool bLocalVictim = false;
	int Drawing = -1; // A weapon ID with a mark in WeaponMarks.h. Below zero shows the cause as text.
	std::string Cause;
	float Alpha = 1.f;
};

enum class EHudGrenade { Frag, Flash, Smoke };

struct FHudGrenade
{
	EHudGrenade Kind = EHudGrenade::Frag;
	std::string Key;
	int Count = 0;
};

// The weapon corner, for a match and for practice.
struct FHudGear
{
	std::string Weapon; // Empty hides everything except the grenades.
	int Ammo = 0;
	int Capacity = 0;
	int Reserve = 0;
	std::string Note;
	bool bWarning = false;
	std::vector<FHudGrenade> Grenades{};
};

enum class EHudHurry { Calm, Soon, Final };

struct FHudModel
{
	FHudTeam Blue;
	FHudTeam Orange;
	EHudPhase Phase = EHudPhase::Waiting;
	std::string Round;
	std::string Clock = "--:--";
	std::string PlayClock; // Shows tenths in the last 30 seconds. Empty while no clock runs.
	EHudHurry Hurry = EHudHurry::Calm;
	int Target = 0; // Rounds that win the match, drawn as one square each.
	std::vector<FHudKill> Kills{}; // Oldest first.
	std::string Objective;
	std::string LocalLabel = "Spectating";
	std::string LocalStatus = "OBSERVER";
	EHudSide LocalTeam = EHudSide::Unassigned;
	bool bUrgent = false;
	bool bPractice = false;
	bool bKnife = false; // The knife round and the choice after it have no number and no roles.
	EHudMode Mode = EHudMode::SearchDestroy;
	std::string Announcement;

	const char* Title() const
	{
		if (bPractice) return "PRACTICE";
		if (Mode == EHudMode::TeamDeathmatch) return "TEAM DEATHMATCH";
		if (Mode == EHudMode::Duel) return "DEATHMATCH  /  1v1";
		if (Mode == EHudMode::FreeForAll) return "DEATHMATCH  /  FFA";
		return "SEARCH & DESTROY";
	}

	std::string Caption() const
	{
		if (Mode == EHudMode::TeamDeathmatch) return "TDM";
		if (Mode == EHudMode::Duel) return "DUEL";
		if (Mode == EHudMode::FreeForAll) return "FFA";
		return bKnife ? "KNIFE ROUND" : "ROUND " + Round;
	}
};

// Names share a single line with numeric columns. Keep at most 20 complete
// UTF-8 code points and drop controls, line separators and directional overrides.
inline std::string HudName(std::string_view Name, std::uint32_t Id)
{
	std::string Label;
	int Count = 0;
	Name = Name.substr(0, 128);
	while (!Name.empty() && Count < 20)
	{
		const auto First = static_cast<unsigned char>(Name.front());
		const int Length = First < 0x80 ? 1 : First < 0xE0 ? 2 : First < 0xF0 ? 3 : 4;
		if ((First >= 0x80 && First < 0xC2) || First > 0xF4 || Name.size() < static_cast<std::size_t>(Length))
		{
			break;
		}
		unsigned Code = Length == 1 ? First : First & (0x7Fu >> Length);
		for (int I = 1; I < Length; ++I)
		{
			const auto Byte = static_cast<unsigned char>(Name[I]);
			if ((Byte & 0xC0) != 0x80)
			{
				Code = 0x110000;
				break;
			}
			Code = (Code << 6) | (Byte & 0x3F);
		}
		if ((Length == 3 && Code < 0x800) || (Length == 4 && Code < 0x10000) || Code > 0x10FFFF ||
			(Code >= 0xD800 && Code <= 0xDFFF))
		{
			break;
		}
		if (Code >= 0x20 && !(Code >= 0x7F && Code < 0xA0) && !(Code >= 0x200B && Code <= 0x200F) &&
			!(Code >= 0x2028 && Code <= 0x202E) && !(Code >= 0x2066 && Code <= 0x2069) &&
			Code != 0xFEFF && Code != 0xFFFE && Code != 0xFFFF && (Code != ' ' || !Label.empty()))
		{
			Label.append(Name.data(), Length);
			++Count;
		}
		Name.remove_prefix(Length);
	}
	return Label.empty() ? "Player " + std::to_string(Id) : Label;
}

inline std::string TwoDigits(std::uint32_t Value)
{
	return (Value < 10 ? "0" : "") + std::to_string(Value);
}

// Only the server snapshot can advance the clock or change the outcome.
inline FHudModel BuildHudModel(const FHudInput& Match, std::uint32_t LocalPlayerId = 0)
{
	FHudModel Hud;
	Hud.bPractice = Match.bPractice;
	Hud.Phase = Match.Phase;
	Hud.Round = std::to_string(Match.Round);
	const bool bRunning = !Match.bPractice && (Match.Phase == EHudPhase::Live || Match.Phase == EHudPhase::Planted);
	if (bRunning)
	{
		// Ceiling without overflowing if the server sends UINT32_MAX.
		const auto Seconds = Match.RemainingMs / 1000 + (Match.RemainingMs % 1000 != 0);
		Hud.Clock = TwoDigits(Seconds / 60) + ":" + TwoDigits(Seconds % 60);
		Hud.bUrgent = Match.RemainingMs <= 10000;
		Hud.PlayClock = std::to_string(Seconds / 60) + ":" + TwoDigits(Seconds % 60);
		if (Match.RemainingMs <= 30000)
		{
			const auto Tenths = (Match.RemainingMs + 99) / 100;
			Hud.PlayClock = "0:" + TwoDigits(Tenths / 10) + "." + std::to_string(Tenths % 10);
			Hud.Hurry = EHudHurry::Final;
		}
		else if (Match.RemainingMs <= 60000) Hud.Hurry = EHudHurry::Soon;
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
			Match.Winner == EHudSide::Orange ? "ORANGE WINS" :
			Match.Phase == EHudPhase::MatchOver ? "DRAWN" : "RESULT PENDING";
		Hud.Objective += Match.Phase == EHudPhase::MatchOver ? " MATCH" : " ROUND";
		break;
	}

	const auto FillTeam = [&](const FHudColumn& Column, FHudTeam& Team, EHudSide Side, bool bAttacking)
	{
		Team.Score = Match.bPractice ? "-" : std::to_string(Column.Score);
		Team.Rounds = Match.bPractice ? 0 : Column.Score;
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
			Row.Label = HudName(Player.Name, Row.Id);
			Row.Status = !Match.bPractice && Match.Phase == EHudPhase::Waiting ?
				(Player.bReady ? "READY" : "WAIT") : Player.bAlive ? "ALIVE" : "OUT";
			const auto Stat = [](std::optional<int> Value) { return Value ? std::to_string(*Value) : "-"; };
			const auto Ping = Player.Ping && *Player.Ping >= 0 ? Player.Ping : std::nullopt;
			Row.Stats = {Stat(Player.Score), Stat(Player.Kills), Stat(Player.Assists), Stat(Player.Deaths), Stat(Ping)};
			Row.Signal = !Ping ? 0 : *Ping < 40 ? 4 : *Ping < 75 ? 3 : *Ping < 120 ? 2 : 1;
			++Team.Occupied;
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
	unsigned Highlight = 0xFFB662;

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
