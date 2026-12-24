#pragma once

#include "UI/HudModel.h"
#include "UI/WeaponMarks.h"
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
inline constexpr unsigned EnemyDot = 0xFF2A2A; // Deeper than the red text, to stand apart from Orange.
inline constexpr unsigned Accent = 0xFFB662;
inline constexpr unsigned Warning = 0xFF9280;
inline constexpr unsigned Friend = 0x7BE58E;
inline constexpr unsigned Enemy = 0xFF6257;
// Text and marks drawn straight on the world.
inline constexpr unsigned Signal = 0xF4F07A;
inline constexpr unsigned Soon = 0xFFC24A;
inline constexpr unsigned Final = 0xFF9A4D;
inline constexpr unsigned Shade = 0xB8060A0D;

constexpr unsigned WithAlpha(unsigned Color, float Alpha)
{
	const float Clamped = Alpha < 0.f ? 0.f : Alpha > 1.f ? 1.f : Alpha;
	const auto Opacity = static_cast<unsigned>(Clamped * 255.f + .5f);
	return ((Opacity ? Opacity : 1u) << 24) | (Color & 0xFFFFFF);
}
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

// HUD text sits on the world without a panel, so every label carries a shadow.
// Positions are 720p units from the top left. Each call returns the drawn width.
template<class TPainter>
struct THudInk
{
	TPainter& Painter;
	float Scale;

	void Box(float X, float Y, float W, float H, unsigned Color) const
	{
		const float Drop = 1.f * Scale;
		Painter.Rect(X * Scale + Drop, Y * Scale + Drop, W * Scale, H * Scale, Shadow(Color));
		Painter.Rect(X * Scale, Y * Scale, W * Scale, H * Scale, Color);
	}
	float Left(float X, float Y, float MaxWidth, float Size, unsigned Color, std::string_view Text) const
	{
		return Draw(X, Y, MaxWidth, Size, Color, Text, false);
	}
	float Center(float X, float Y, float MaxWidth, float Size, unsigned Color, std::string_view Text) const
	{
		return Draw(X, Y, MaxWidth, Size, Color, Text, true);
	}
	// Centered text over the open world, with a dark edge all around for a bright sky.
	float Outline(float X, float Y, float MaxWidth, float Size, unsigned Color, std::string_view Text) const
	{
		constexpr float Edge[][2] = {{-1, 0}, {1, 0}, {0, -1}, {0, 1}, {-.7f, -.7f}, {.7f, -.7f}, {-.7f, .7f}, {.7f, .7f}};
		for (const auto& Way : Edge)
		{
			Painter.Label((X + Way[0] * 1.75f) * Scale, (Y + Way[1] * 1.75f) * Scale, MaxWidth * Scale, Size * Scale,
				Shadow(Color), Text, true, true);
		}
		return Painter.Label(X * Scale, Y * Scale, MaxWidth * Scale, Size * Scale, Color, Text, true, true) / Scale;
	}
	float Right(float X, float Y, float MaxWidth, float Size, unsigned Color, std::string_view Text) const
	{
		const float Drop = 1.5f * Scale;
		Painter.LabelRight(X * Scale + Drop, Y * Scale + Drop, MaxWidth * Scale, Size * Scale, Shadow(Color), Text);
		return Painter.LabelRight(X * Scale, Y * Scale, MaxWidth * Scale, Size * Scale, Color, Text) / Scale;
	}

private:
	static constexpr unsigned Shadow(unsigned Color)
	{
		const unsigned Opacity = Color >> 24 ? Color >> 24 : 255u;
		return ((Opacity * 3 / 4 + 1) << 24) | 0x05080A;
	}
	float Draw(float X, float Y, float MaxWidth, float Size, unsigned Color, std::string_view Text, bool bCenter) const
	{
		const float Drop = 1.5f * Scale;
		Painter.Label(X * Scale + Drop, Y * Scale + Drop, MaxWidth * Scale, Size * Scale, Shadow(Color), Text, bCenter, true);
		return Painter.Label(X * Scale, Y * Scale, MaxWidth * Scale, Size * Scale, Color, Text, bCenter, true) / Scale;
	}
};

constexpr unsigned SideColor(EHudSide Side)
{
	return Side == EHudSide::Blue ? HudColor::Blue : Side == EHudSide::Orange ? HudColor::Orange : HudColor::Ink;
}

constexpr unsigned HurryColor(EHudHurry Hurry)
{
	return Hurry == EHudHurry::Final ? HudColor::Final : Hurry == EHudHurry::Soon ? HudColor::Soon : HudColor::Ink;
}

template<class TPainter>
void DrawGrenadeIcon(TPainter& Painter, float X, float Y, float Scale, EHudGrenade Kind, unsigned Color)
{
	const auto Bar = [&](float A, float B, float W, float H)
	{
		Painter.Rect(X + A * Scale, Y + B * Scale, W * Scale, H * Scale, Color);
	};
	// Fuse and lever are shared. A round body is a frag, a banded can a flash,
	// and a plain can with one stripe a smoke.
	Bar(-3, -10, 6, 3);
	Bar(3, -10, 5, 2);
	Bar(6, -8, 2, 6);
	if (Kind == EHudGrenade::Frag)
	{
		Bar(-4, -6, 8, 2);
		Bar(-6, -4, 12, 11);
		Bar(-7, -2, 14, 7);
		Bar(-4, 7, 8, 2);
	}
	else if (Kind == EHudGrenade::Smoke)
	{
		Bar(-5, -6, 10, 3);
		Bar(-5, -1, 10, 10);
	}
	else
	{
		Bar(-4, -6, 8, 5);
		Bar(-4, 0, 8, 3);
		Bar(-4, 4, 8, 5);
	}
}

// Weapon, magazine and grenades in the bottom right corner.
template<class TPainter>
void RenderGear(TPainter& Painter, float Width, float Height, float Scale, const FHudGear& Gear)
{
	namespace C = HudColor;
	if (Width <= 0 || Height <= 0) return;
	const float W = Width / Scale;
	const float Y = Height / Scale - 720;
	const THudInk<TPainter> Ink{Painter, Scale};
	Painter.Shade(Width, Height, -470 * Scale, -190 * Scale, C::Shade);
	float X = W - 184;
	for (const auto& Item : Gear.Grenades)
	{
		if (Item.Count <= 0) continue;
		DrawGrenadeIcon(Painter, (X + 1.5f) * Scale, (Y + 687.5f) * Scale, Scale, Item.Kind, 0xB805080A);
		DrawGrenadeIcon(Painter, X * Scale, (Y + 686) * Scale, Scale, Item.Kind, C::Ink);
		X -= 16 + Ink.Right(X - 12, Y + 687, 60, 14, C::Muted, Item.Key) + 14;
	}
	if (Gear.Weapon.empty()) return;

	// One mark per round. Large magazines use narrower marks in the same span.
	const float Step = (std::min)(9.f, 270.f / (std::max)(1, Gear.Capacity));
	for (int I = 0; I < Gear.Capacity; ++I)
	{
		const bool bLoaded = I < Gear.Ammo;
		const float Tall = bLoaded ? 20.f : 7.f;
		Painter.Rect((W - 28 - Step * I - Step * .56f) * Scale, (Y + 636 - Tall) * Scale, Step * .56f * Scale, Tall * Scale,
			bLoaded ? C::Ink : 0x70F6F5EE);
	}
	Ink.Right(W - 96, Y + 668, 74, 58, Gear.Ammo ? C::Ink : C::Warning, std::to_string(Gear.Ammo));
	Ink.Left(W - 86, Y + 674, 62, 28, C::Muted, std::to_string(Gear.Reserve));
	Ink.Right(W - 172, Y + 657, 190, 22, C::Ink, Gear.Weapon);
	if (!Gear.Note.empty()) Ink.Right(W - 28, Y + 601, 260, 17, Gear.bWarning ? C::Warning : C::Muted, Gear.Note);
}

// The server confirmed a hit. Feedback runs from 1 to 0. A kill differs in shape as well as color.
// X and Y are screen pixels, so the marker stays on the crosshair at every HUD scale.
template<class TPainter>
void RenderHitMarker(TPainter& Painter, float X, float Y, float Scale, float Feedback, bool bKill)
{
	namespace C = HudColor;
	if (!(Feedback > 0.f)) return;
	const float Alpha = (std::min)(1.f, Feedback / .6f);
	const float Inner = 6 * Scale;
	const float Outer = (bKill ? 18 : 13) * Scale;
	const float Wide = (bKill ? 3.f : 2.f) * Scale;
	const auto Cross = [&](float From, float To, float Thickness, unsigned Color)
	{
		for (float DX : {-1.f, 1.f})
		{
			for (float DY : {-1.f, 1.f}) Painter.Line(X + DX * From, Y + DY * From, X + DX * To, Y + DY * To, Thickness, Color);
		}
	};
	// The dark edge keeps it visible against a bright sky.
	Cross(Inner - .8f * Scale, Outer + .8f * Scale, Wide + 2 * Scale, C::WithAlpha(0x05080A, Alpha * .7f));
	Cross(Inner, Outer, Wide, C::WithAlpha(bKill ? C::Enemy : C::Ink, Alpha));
}

// Whose eyes a dead player looks through, and the weapon in those hands. Below the banner.
template<class TPainter>
void RenderWatched(TPainter& Painter, float Width, float Height, float Scale, std::string_view Name, std::string_view Weapon)
{
	namespace C = HudColor;
	const THudInk<TPainter> Ink{Painter, Scale};
	const float X = Width / Scale * .5f, Y = Height / Scale;
	Ink.Outline(X, Y - 116, 340, 25, C::Friend, Name);
	Ink.Outline(X, Y - 91, 300, 17, C::Ink, Weapon);
}

template<class TPainter>
void RenderKills(TPainter& Painter, float Height, float Scale, const FHudModel& Model)
{
	namespace C = HudColor;
	const THudInk<TPainter> Ink{Painter, Scale};
	const float Bottom = Height / Scale - 720 + 596;
	const int Count = static_cast<int>(Model.Kills.size());
	for (int I = 0; I < Count; ++I)
	{
		const auto& Kill = Model.Kills[I];
		const float Y = Bottom - 26 * (Count - 1 - I);
		float X = 28;
		const auto Name = [&](const std::string& Label, EHudSide Side, bool bLocal)
		{
			const unsigned Color = C::WithAlpha(SideColor(Side), Kill.Alpha);
			const float Span = Ink.Left(X, Y, 190, 20, Color, Label);
			if (bLocal) Painter.Rect(X * Scale, (Y + 11) * Scale, Span * Scale, 1.5f * Scale, Color);
			X += Span + 10;
		};
		if (!Kill.Killer.empty()) Name(Kill.Killer, Kill.KillerSide, Kill.bLocalKiller);
		const unsigned White = C::WithAlpha(C::Ink, Kill.Alpha);
		if (Kill.Drawing >= 0)
		{
			const float Top = Y - FWeaponSheet::MarkHeight / 2;
			Painter.WeaponMark((X + 1) * Scale, (Top + 1) * Scale, Scale, Kill.Drawing, C::WithAlpha(0x05080A, Kill.Alpha));
			Painter.WeaponMark(X * Scale, Top * Scale, Scale, Kill.Drawing, White);
			X += WeaponMarkSpan(Kill.Drawing) + 10;
		}
		else if (!Kill.Killer.empty()) X += Ink.Left(X, Y + 1, 120, 15, White, Kill.Cause) + 10;
		Name(Kill.Victim, Kill.VictimSide, Kill.bLocalVictim);
		if (Kill.Killer.empty()) Ink.Left(X, Y + 1, 120, 15, White, Kill.Cause);
	}
}

// The runtime and offline preview share rectangles, lines, corner shades and
// vertically centered, width-limited UTF-8 labels that return their width.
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
	const THudInk<TPainter> Ink{Painter, Scale};

	// Scores, clock and round stand in the bottom left corner. Blue keeps the
	// upper row through a side swap.
	Painter.Shade(0, Height, 520 * Scale, -270 * Scale, C::Shade);
	RenderKills(Painter, Height, Scale, Model);
	const float Y = H - 720;
	const bool bFree = Model.Mode == EHudMode::FreeForAll;
	const bool bSearch = Model.Mode == EHudMode::SearchDestroy;
	for (int Side = 0; Side < 2; ++Side)
	{
		const auto& Team = Side == 0 ? Model.Blue : Model.Orange;
		const EHudSide Id = Side == 0 ? EHudSide::Blue : EHudSide::Orange;
		const unsigned Color = bFree ? C::Signal : SideColor(Id);
		const float Row = Y + 638 + 42 * Side;
		if (!bFree && Model.LocalTeam == Id) Ink.Box(16, Row - 14, 4, 28, Color);
		const float Score = Ink.Left(28, Row, 90, 40, bSearch ? C::Ink : Color, Team.Score);
		if (bFree) Ink.Left(28 + Score + 14, Row + 3, 130, 17, C::Ink, Side == 0 ? "YOUR KILLS" : "BEST");
		for (int I = 0; bSearch && I < Model.Target; ++I)
		{
			const bool bWon = I < static_cast<int>(Team.Rounds);
			Painter.Rect((80 + 13 * I) * Scale, (Row - 5) * Scale, 10 * Scale, 10 * Scale, bWon ? Color : 0x60C6D0D6);
		}
	}
	float X = bSearch ? 80 + 13 * Model.Target + 18 : 244;
	if (!Model.PlayClock.empty())
	{
		X += Ink.Left(X, Y + 657, 200, 62, HurryColor(Model.Hurry), Model.PlayClock) + 16;
	}
	Ink.Left(X, Y + 646, 190, 18, C::Ink, Model.Caption());
	const bool bRole = bSearch && !Model.bKnife && Model.Phase == EHudPhase::Live && Model.LocalTeam != EHudSide::Unassigned;
	const bool bAttacking = Model.LocalTeam == EHudSide::Blue ? Model.Blue.bAttacking : Model.Orange.bAttacking;
	Ink.Left(X, Y + 670, 210, 18, Model.Phase == EHudPhase::Planted ? C::Signal : C::Muted,
		bRole ? std::string_view(bAttacking ? "ATTACK" : "DEFEND") : std::string_view(Model.Objective));

	if (bSearch && Model.Phase != EHudPhase::Waiting)
	{
		Ink.Right(W - 122, Y + 567, 60, 46, C::Blue, std::to_string(Model.Blue.Alive));
		Ink.Center(W - 99, Y + 572, 24, 20, C::Ink, "v");
		Ink.Left(W - 76, Y + 567, 60, 46, C::Orange, std::to_string(Model.Orange.Alive));
	}
	if (Overlay != EHudOverlay::Menu) return;

	const float Top = H * 0.5f - 136;
	const auto Box = [&](float Left, float BoxTop, float SizeX, float SizeY, unsigned Color)
	{
		Painter.Rect(Left * Scale, BoxTop * Scale, SizeX * Scale, SizeY * Scale, Color);
	};
	const auto Label = [&](float Left, float Middle, float MaxWidth, float Size, unsigned Color,
		std::string_view Text, bool bCenter = false)
	{
		Painter.Label(Left * Scale, Middle * Scale, MaxWidth * Scale, Size * Scale, Color, Text, bCenter);
	};
	Box(Mid - 222, Top, 444, 296, C::Panel);
	Box(Mid - 222, Top, 444, 4, C::Accent);
	Label(Mid - 198, Top + 36, 208, 26, C::Ink, "Match menu");
	Label(Mid + 62, Top + 36, 142, 14, C::Muted, "MATCH CONTINUES");
	const char* Items[] = { "Resume", "Team rosters", "Interface scale" };
	for (int I = 0; I < 3; ++I)
	{
		const bool bSelected = I == Controls.Selection;
		const unsigned Color = bSelected ? C::Panel : C::Ink;
		const float Row = Top + 70 + I * 60;
		Box(Mid - 198, Row, 396, 54, bSelected ? C::Accent : C::Tile);
		Label(Mid - 178, Row + 27, 24, 19, Color, bSelected ? ">" : " ");
		Label(Mid - 146, Row + 27, 212, 20, Color, Items[I]);
		if (I == 2)
		{
			Label(Mid + 114, Row + 27, 72, 19, Color, std::to_string(100 + Controls.ScaleIndex * 15) + "%");
		}
	}
	Label(Mid, Top + 268, 398, 15, C::Muted, "Up / Down  |  Enter or D-pad Right to select", true);
}
}
