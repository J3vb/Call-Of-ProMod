#pragma once

#include "UI/HudModel.h"
#include <algorithm>
#include <string_view>

namespace ProMod
{
// sRGB colors with optional opacity in the high byte (zero means opaque).
namespace HudColor
{
inline constexpr unsigned Panel = 0x0C1218;
inline constexpr unsigned Tile = 0x192630;
inline constexpr unsigned Line = 0x445460;
inline constexpr unsigned Ink = 0xF6F5EE;
inline constexpr unsigned Muted = 0xBDC9D1;
inline constexpr unsigned Blue = 0x91D8FF;
inline constexpr unsigned Orange = 0xFFA566;
inline constexpr unsigned Accent = 0xFFB662;
inline constexpr unsigned Warning = 0xFF9280;
inline constexpr unsigned Friend = 0x7BE58E;
inline constexpr unsigned Enemy = 0xFF6257;
}

// Layout in 720p units. The entire board fits at 130% without scrolling.
template<class TPainter>
void RenderScoreboard(TPainter& Painter, float Width, float Height, float Scale, const FHudModel& Model,
	bool bPinned, unsigned Highlight)
{
	namespace C = HudColor;
	constexpr float Span = 924;
	constexpr float RowHeight = 34;
	const bool bFree = Model.Mode == EHudMode::FreeForAll;
	const int Rows = bFree ? 2 * HudSlotsPerSide : Model.Mode == EHudMode::Duel ? 1 : HudSlotsPerSide;
	const float TeamHeight = 46 + Rows * RowHeight;
	const float BoardHeight = 72 + (bFree ? TeamHeight : 2 * TeamHeight + 12);
	const float Left = (Width - Span * Scale) * 0.5f;
	const float Top = (Height - (BoardHeight + (bPinned ? 26 : 0)) * Scale) * 0.5f;
	const auto Box = [&](float X, float Y, float W, float H, unsigned Color)
	{
		Painter.Rect(Left + X * Scale, Top + Y * Scale, W * Scale, H * Scale, Color);
	};
	const auto Text = [&](float X, float Y, float W, float Size, unsigned Color,
		std::string_view Label, bool bCenter = true, bool bBold = false)
	{
		Painter.Label(Left + X * Scale, Top + Y * Scale, W * Scale, Size * Scale, Color, Label, bCenter, bBold);
	};
	const auto Stroke = [&](float X1, float Y1, float X2, float Y2, float Thickness, unsigned Color)
	{
		Painter.Line(Left + X1 * Scale, Top + Y1 * Scale, Left + X2 * Scale, Top + Y2 * Scale, Thickness * Scale, Color);
	};

	Painter.Rect(0, 0, Width, Height, 0x7805080B);
	Box(0, 0, Span, 60, 0xF5090F15);
	for (int I = 0; I < 3; ++I)
	{
		Stroke(20 + 7 * I, 39, 26 + 7 * I, 21, 3, C::Accent);
	}
	Text(55, 30, 278, 24, C::Ink, Model.Title(), false, true);
	if (Model.bPractice)
	{
		const int Total = Model.Blue.Occupied + Model.Orange.Occupied;
		Text(847, 30, 126, 16, C::Muted, std::to_string(Total) + (Total == 1 ? " PLAYER" : " PLAYERS"));
	}
	else
	{
		const unsigned ObjectiveColor = Model.Phase == EHudPhase::Planted ? C::Accent : C::Muted;
		Text(Span / 2, 30, 238, 17, ObjectiveColor, Model.Objective, true, true);
		Text(704, 30, 136, 16, C::Muted, Model.Caption());
		Box(784, 18, 1, 24, C::Line);
		Text(854, 30, 110, 30, Model.bUrgent ? C::Warning : C::Ink, Model.Clock, true, true);
	}

	// Both teams share numeric baselines. Only the name column is left-aligned.
	constexpr float StatX[] = {487, 575, 662, 751, 846};
	constexpr const char* Headings[] = {"SCORE", "KILLS", "ASSISTS", "DEATHS", "PING (ms)"};
	for (int Side = 0; Side < (bFree ? 1 : 2); ++Side)
	{
		const auto& Team = Side == 0 ? Model.Blue : Model.Orange;
		const unsigned Color = bFree ? C::Accent : Side == 0 ? C::Blue : C::Orange;
		const float Y = 72 + Side * (TeamHeight + 12);
		const float Center = Y + 23;
		Box(0, Y, Span, 46, Side == 0 ? 0xF5173143 : 0xF53C281E);
		Box(0, Y, 4, 46, Color);
		Box(64, Y + 10, 1, 26, 0x50FFFFFF);
		Text(34, Center, 50, bFree ? 17 : 31, Color, bFree ? "#" : Team.Score, true, true);
		// Split pennant and twin spires remain distinct even without team colors.
		for (int Sign : {-1, 1})
		{
			if (bFree) break;
			const float Tip = 96 + Sign * 12;
			if (Side == 0)
			{
				Stroke(Tip, Center - 8, 96, Center - 1, 4, Color);
				Stroke(Tip, Center, 96, Center + 8, 4, Color);
			}
			else
			{
				Stroke(Tip, Center + 9, 96, Center - 10, 4, Color);
				Stroke(96 + Sign * 5, Center + 9, 96, Center + 1, 3, Color);
			}
		}
		if (bFree) Text(78, Center, 225, 21, Color, "FREE FOR ALL", false, true);
		else Text(122, Center, 95, 21, Color, Side == 0 ? "BLUE" : "ORANGE", false, true);
		if (!Model.bPractice && !bFree)
		{
			if (Model.Mode == EHudMode::SearchDestroy)
				Text(269, Center, 90, 15, C::Ink, Team.bAttacking ? "ATTACK" : "DEFEND", true, true);
			Text(382, Center, 110, 15, Color, std::to_string(Team.Alive) + " / " + std::to_string(Rows) + " ALIVE", true, true);
		}
		for (int J = 0; J < 5; ++J)
		{
			Text(StatX[J], Center, 80, 14, C::Muted, Headings[J], true, true);
		}
		for (int I = 0; I < Rows; ++I)
		{
			const auto& Row = I < HudSlotsPerSide ? Team.Players[I] : Model.Orange.Players[I - HudSlotsPerSide];
			const float R = Y + 46 + RowHeight * I;
			const float Baseline = R + RowHeight / 2;
			const unsigned Tint = Side == 0 ? (I % 2 ? 0xDF172634 : 0xDF0E1923) :
				(I % 2 ? 0xDF2B2521 : 0xDF1D1816);
			Box(0, R, Span, RowHeight - 1, Row.bLocal ? (Highlight == C::Accent ? 0xEC412F1B : 0xEE142C36) : Tint);
			if (Row.bLocal)
			{
				Box(0, R, Span, 1, Highlight);
				Box(0, R + RowHeight - 2, Span, 1, Highlight);
				Box(0, R, 4, RowHeight - 1, Highlight);
				Box(Span - 1, R, 1, RowHeight - 1, Highlight);
				Text(302, Baseline, 42, 14, Highlight, "YOU", true, true);
			}
			const unsigned Ink = Row.bLocal ? Highlight : Row.Status == "OUT" || !Row.Id ? C::Muted : C::Ink;
			Text(34, Baseline, 32, 15, Row.bLocal ? Highlight : C::Muted, TwoDigits(I + 1));
			Text(78, Baseline, Row.bLocal ? 195 : 245, 19, Ink, Row.Label, false, Row.bLocal);
			if (!Row.Id)
			{
				continue;
			}
			Text(382, Baseline, 88, 14, Row.bAlive ? Color : C::Muted, Row.Status, true, true);
			for (int J = 0; J < 5; ++J)
			{
				Text(StatX[J], Baseline, J == 4 ? 55 : 78, 18, Ink, Row.Stats[J], true, J == 0 || Row.bLocal);
			}
			const unsigned SignalColor = Row.Signal >= 3 ? 0x9FE5C3 : Row.Signal == 2 ? C::Accent : C::Warning;
			for (int Bar = 0; Bar < 4; ++Bar)
			{
				const float H = 4 + 3 * Bar;
				Box(883 + Bar * 5, Baseline + 6 - H, 3, H, Bar < Row.Signal ? SignalColor : C::Line);
			}
		}
	}
	if (bPinned)
	{
		Box(Span - 246, BoardHeight + 2, 246, 24, 0xED090F15);
		Text(Span - 123, BoardHeight + 14, 225, 14, C::Muted, "Backspace or D-pad Left  |  Back");
	}
}

// The runtime and offline preview share rectangles, lines and vertically
// centered, width-limited UTF-8 labels.
template<class TPainter>
void RenderHud(TPainter& Painter, float Width, float Height, const FHudModel& Model,
	const FHudControls& Controls, bool bHoldBoard, std::string_view BoardKey = "TAB", std::string_view MenuKey = "M")
{
	if (Width <= 0 || Height <= 0)
	{
		return;
	}
	namespace C = HudColor;
	const float Scale = (std::min)(Width / 1280.0f, Height / 720.0f) * Controls.Scale();
	const auto Overlay = Controls.Visible(bHoldBoard);
	if (Overlay == EHudOverlay::Board)
	{
		RenderScoreboard(Painter, Width, Height, Scale, Model, Controls.Overlay == EHudOverlay::Board, Controls.Highlight);
		return;
	}
	if (Model.bPractice && Overlay == EHudOverlay::Play)
	{
		return;
	}
	const float W = Width / Scale;
	const float H = Height / Scale;
	const float Mid = W * 0.5f;
	const float Top = H * 0.5f - 136;
	const auto Box = [&](float X, float Y, float SizeX, float SizeY, unsigned Color)
	{
		Painter.Rect(X * Scale, Y * Scale, SizeX * Scale, SizeY * Scale, Color);
	};
	const auto Label = [&](float X, float Y, float MaxWidth, float Size, unsigned Color,
		std::string_view Text, bool bCenter = false)
	{
		Painter.Label(X * Scale, Y * Scale, MaxWidth * Scale, Size * Scale, Color, Text, bCenter);
	};
	const bool bMenu = Overlay == EHudOverlay::Menu;

	// Round strip. Stable left/right slots follow teams through a side swap.
	Box(Mid - 330, 16, 660, 66, C::Panel);
	Box(Mid - 63, 16, 126, 66, C::Tile);
	Label(Mid, 35, 108, 14, C::Muted, Model.Caption(), true);
	Label(Mid, 60, 110, 30, Model.bUrgent ? C::Warning : C::Ink, Model.Clock, true);
	Box(Mid - 120, 84, 240, 32, C::Panel);
	Label(Mid, 100, 220, 16, Model.Phase == EHudPhase::Planted ? C::Accent : C::Ink, Model.Objective, true);

	const bool bFree = Model.Mode == EHudMode::FreeForAll;
	for (int Side = 0; Side < 2; ++Side)
	{
		const auto& Team = Side == 0 ? Model.Blue : Model.Orange;
		const auto Color = bFree ? C::Accent : Side == 0 ? C::Blue : C::Orange;
		const char* Name = Side == 0 ? "BLUE" : "ORANGE";
		const float X = Mid + (Side == 0 ? -310 : 147);
		Box(Mid + (Side == 0 ? -330 : 63), 16, 267, 4, Color);
		Label(Mid + (Side == 0 ? -105 : 105), 51, 72, 39, Color, Team.Score, true);
		if (bFree)
		{
			Label(X, 51, 158, 18, C::Ink, Side == 0 ? "YOUR KILLS" : "TOP SCORE");
			continue;
		}
		Label(X, 40, 86, 17, C::Ink, Name);
		if (Model.Mode == EHudMode::SearchDestroy)
			Label(X + 95, 40, 63, 14, Color, Team.bAttacking ? "ATTACK" : "DEFEND");
		for (int I = 0; I < (Model.Mode == EHudMode::Duel ? 1 : HudSlotsPerSide); ++I)
		{
			Box(X + I * 31, 60, Model.Mode == EHudMode::Duel ? 150 : 26, 6, I < Team.Alive ? Color : C::Line);
		}
	}

	if (bMenu)
	{
		Box(Mid - 222, Top, 444, 296, C::Panel);
		Box(Mid - 222, Top, 444, 4, C::Accent);
		Label(Mid - 198, Top + 36, 208, 26, C::Ink, "Match menu");
		Label(Mid + 62, Top + 36, 142, 14, C::Muted, "MATCH CONTINUES");
		const char* Items[] = { "Resume", "Team rosters", "Interface scale" };
		for (int I = 0; I < 3; ++I)
		{
			const bool bSelected = I == Controls.Selection;
			const unsigned Color = bSelected ? C::Panel : C::Ink;
			const float Y = Top + 70 + I * 60;
			Box(Mid - 198, Y, 396, 54, bSelected ? C::Accent : C::Tile);
			Label(Mid - 178, Y + 27, 24, 19, Color, bSelected ? ">" : " ");
			Label(Mid - 146, Y + 27, 212, 20, Color, Items[I]);
			if (I == 2)
			{
				Label(Mid + 114, Y + 27, 72, 19, Color, std::to_string(100 + Controls.ScaleIndex * 15) + "%");
			}
		}
		Label(Mid, Top + 268, 398, 15, C::Muted, "Up / Down  |  Enter or D-pad Right to select", true);
	}

	const auto LocalColor = bFree ? C::Accent : Model.LocalTeam == EHudSide::Blue ? C::Blue :
		Model.LocalTeam == EHudSide::Orange ? C::Orange : C::Muted;
	Box(22, H - 64, 314, 46, C::Panel);
	Box(22, H - 64, 5, 46, LocalColor);
	Label(40, H - 41, 174, 18, C::Ink, Model.LocalLabel);
	Label(224, H - 41, 104, 16, LocalColor, Model.LocalStatus);
	const bool bPinned = Controls.Overlay != EHudOverlay::Play;
	Box(W - 388, H - 64, 366, 46, C::Panel);
	if (bPinned)
	{
		Label(W - 205, H - 41, 340, 16, C::Ink, "Backspace or D-pad Left  |  Back", true);
	}
	else
	{
		Box(W - 370, H - 54, 48, 26, C::Tile);
		Label(W - 346, H - 41, 42, 15, C::Accent, BoardKey, true);
		Label(W - 310, H - 41, 136, 16, C::Ink, bFree ? "Standings" : "Team rosters");
		Box(W - 158, H - 54, 50, 26, C::Tile);
		Label(W - 133, H - 41, 46, 15, C::Accent, MenuKey, true);
		Label(W - 98, H - 41, 71, 16, C::Ink, "Menu");
	}
}
}
