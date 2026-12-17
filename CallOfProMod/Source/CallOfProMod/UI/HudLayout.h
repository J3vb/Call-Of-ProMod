#pragma once

#include "UI/HudModel.h"
#include <algorithm>
#include <string_view>

namespace ProMod
{
// Opaque sRGB panels keep contrast independent of scene lighting.
namespace HudColor
{
inline constexpr unsigned Panel = 0x0B1522;
inline constexpr unsigned Tile = 0x152436;
inline constexpr unsigned Line = 0x34495C;
inline constexpr unsigned Ink = 0xF5FAFF;
inline constexpr unsigned Muted = 0xAEC2D2;
inline constexpr unsigned Blue = 0x61D6FF;
inline constexpr unsigned Orange = 0xFFAB67;
inline constexpr unsigned Accent = 0xD6FA72;
inline constexpr unsigned Warning = 0xFF857E;
}

// The UE canvas and the offline preview consume the same geometry. The painter
// receives rectangles and vertically centered, width-limited, ASCII labels.
template<class TPainter>
void RenderHud(TPainter& Painter, float Width, float Height, const FHudModel& Model,
	const FHudControls& Controls, bool bHoldBoard)
{
	if (Width <= 0 || Height <= 0)
	{
		return;
	}
	namespace C = HudColor;
	const float Scale = (std::min)(Width / 1280.0f, Height / 720.0f) * Controls.Scale();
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
	const auto Overlay = Controls.Visible(bHoldBoard);
	const bool bMenu = Overlay == EHudOverlay::Menu;
	const bool bBoard = Overlay == EHudOverlay::Board;

	// Round strip. Stable left/right slots follow teams through a side swap.
	Box(Mid - 330, 16, 660, 66, C::Panel);
	Box(Mid - 63, 16, 126, 66, C::Tile);
	Label(Mid, 35, 108, 14, C::Muted, "ROUND " + Model.Round, true);
	Label(Mid, 60, 110, 30, Model.bUrgent ? C::Warning : C::Ink, Model.Clock, true);
	Box(Mid - 120, 84, 240, 32, C::Panel);
	Label(Mid, 100, 220, 16, Model.Phase == EHudPhase::Planted ? C::Accent : C::Ink, Model.Objective, true);

	if (bBoard)
	{
		Box(Mid - 422, Top, 844, 296, C::Panel);
		Box(Mid - 422, Top, 6, 40, C::Accent);
		Label(Mid - 402, Top + 20, 346, 21, C::Ink, "SEARCH & DESTROY");
		Label(Mid + 264, Top + 20, 142, 15, C::Muted, "ROSTERS  /  5V5");
	}
	for (int Side = 0; Side < 2; ++Side)
	{
		const auto& Team = Side == 0 ? Model.Blue : Model.Orange;
		const auto Color = Side == 0 ? C::Blue : C::Orange;
		const char* Name = Side == 0 ? "BLUE" : "ORANGE";
		const float X = Mid + (Side == 0 ? -310 : 147);
		Box(Mid + (Side == 0 ? -330 : 63), 16, 267, 4, Color);
		Label(Mid + (Side == 0 ? -105 : 105), 51, 72, 39, Color, Team.Score, true);
		Label(X, 40, 86, 17, C::Ink, Name);
		Label(X + 95, 40, 63, 14, Color, Team.bAttacking ? "ATTACK" : "DEFEND");
		for (int I = 0; I < HudSlotsPerSide; ++I)
		{
			Box(X + I * 31, 60, 26, 6, I < Team.Alive ? Color : C::Line);
		}
		if (!bBoard)
		{
			continue;
		}
		const float Col = Mid - 406 + Side * 410;
		Box(Col, Top + 44, 402, 36, Color);
		Label(Col + 14, Top + 62, 160, 17, C::Panel, Name);
		Label(Col + 286, Top + 62, 108, 16, C::Panel, std::to_string(Team.Alive) + " / 5 ALIVE");
		for (int I = 0; I < HudSlotsPerSide; ++I)
		{
			const auto& Row = Team.Players[I];
			const float Y = Top + 84 + I * 40;
			Box(Col, Y, 402, 38, C::Tile);
			if (Row.bLocal)
			{
				Box(Col, Y, 4, 38, Color);
				Label(Col + 228, Y + 19, 47, 14, Color, "YOU");
			}
			Label(Col + 14, Y + 19, 26, 15, C::Muted, TwoDigits(I + 1));
			Label(Col + 50, Y + 19, 172, 18, Row.Id ? C::Ink : C::Muted, Row.Label);
			Box(Col + 286, Y + 15, 8, 8, Row.bAlive ? Color : C::Line);
			Label(Col + 304, Y + 19, 86, 16, Row.bAlive ? Color : C::Muted, Row.Status);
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

	const auto LocalColor = Model.LocalTeam == EHudSide::Blue ? C::Blue :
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
		Label(W - 346, H - 41, 42, 15, C::Accent, "TAB", true);
		Label(W - 310, H - 41, 136, 16, C::Ink, "Team rosters");
		Box(W - 152, H - 54, 30, 26, C::Tile);
		Label(W - 137, H - 41, 28, 15, C::Accent, "M", true);
		Label(W - 110, H - 41, 76, 16, C::Ink, "Menu");
	}
}
}
