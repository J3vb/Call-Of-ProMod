#pragma once

#include "UI/HudLayout.h"

#include <algorithm>
#include <cmath>

namespace ProMod
{
/** The player's own crosshair. Purely visual: no value here changes a shot. Sizes count in quarters of a 720p pixel. */
struct FCrosshair
{
	enum ERow { Style, Spread, Color, Length, Thickness, Gap, Dot, Outline, Opacity, Count };
	enum EStyle { Off, DotOnly, Cross, CrossDot };

	struct FRow
	{
		const char* Key; // In the player's settings file.
		const char* Label;
		int Min, Max, Step, Default;
	};
	static constexpr FRow Rows[Count] = {
		{"Crosshair", "Style", 0, 3, 1, Cross},
		{"CrosshairSpread", "Follow spread", 0, 1, 1, 1},
		{"CrosshairColor", "Color", 0, 7, 1, 0},
		{"CrosshairLength", "Line length", 4, 60, 2, 20},
		{"CrosshairThickness", "Line thickness", 2, 24, 1, 6},
		{"CrosshairGap", "Gap", 0, 60, 2, 12},
		{"CrosshairDot", "Dot size", 4, 32, 1, 8},
		{"CrosshairOutline", "Outline", 0, 8, 1, 3},
		{"CrosshairOpacity", "Opacity", 10, 100, 5, 100},
	};

	struct FTint
	{
		const char* Name;
		unsigned Color;
	};
	static constexpr FTint Tints[] = {
		{"WHITE", HudColor::Ink}, {"GREEN", 0x4DFF5E}, {"CYAN", 0x4DF3FF}, {"BLUE", 0x5AA0FF},
		{"YELLOW", 0xFFF04D}, {"ORANGE", 0xFF9A2E}, {"RED", 0xFF4040}, {"MAGENTA", 0xFF5CF0},
	};

	int Values[Count];

	FCrosshair() { Reset(); }
	void Reset() { for (int I = 0; I < Count; ++I) Values[I] = Rows[I].Default; }

	/** A value outside its range comes from an edited file and returns to the default. */
	void Set(int Row, int Value)
	{
		Values[Row] = Value < Rows[Row].Min || Value > Rows[Row].Max ? Rows[Row].Default : Value;
	}
	/** Choices wrap around. Sizes stop at their limits. */
	void Change(int Row, int Direction)
	{
		const FRow& R = Rows[Row];
		const int Span = R.Max - R.Min + 1;
		Values[Row] = IsSize(Row) ? std::clamp(Values[Row] + Direction * R.Step, R.Min, R.Max) :
			R.Min + (Values[Row] - R.Min + Direction + Span) % Span;
	}
	void Slide(int Row, float Share)
	{
		const FRow& R = Rows[Row];
		const int Steps = (R.Max - R.Min) / R.Step;
		Values[Row] = R.Min + R.Step * static_cast<int>(std::lround(std::clamp(Share, 0.f, 1.f) * static_cast<float>(Steps)));
	}
	float Fraction(int Row) const
	{
		return static_cast<float>(Values[Row] - Rows[Row].Min) / static_cast<float>(Rows[Row].Max - Rows[Row].Min);
	}

	static constexpr bool IsSize(int Row) { return Row >= Length; }
	bool HasCross() const { return Values[Style] == Cross || Values[Style] == CrossDot; }
	bool HasDot() const { return Values[Style] == DotOnly || Values[Style] == CrossDot; }
	bool FollowsSpread() const { return HasCross() && Values[Spread] != 0; }
	/** Whether a row changes anything with the chosen style. */
	bool Uses(int Row) const
	{
		if (Row == Style) return true;
		if (Row == Dot) return HasDot();
		if (Row == Spread || Row == Length || Row == Thickness || Row == Gap) return HasCross();
		return Values[Style] != Off;
	}
	unsigned Tint() const { return Tints[Values[Color]].Color; }
};

/** Draws around X, Y. Cone is the distance in screen pixels from there to the edge of the shot spread. */
template<class TPainter>
void RenderCrosshair(TPainter& P, const FCrosshair& Look, float X, float Y, float Scale, float Cone = 0.f)
{
	using C = FCrosshair;
	struct FArea { float Left, Top, Right, Bottom; };
	const auto Pixels = [&](int Row) { return std::round(static_cast<float>(Look.Values[Row]) * .25f * Scale); };
	const bool bCross = Look.HasCross(), bDot = Look.HasDot();
	if (!bCross && !bDot) return;

	// Whole pixels keep every line equally thick and sharp. An odd width centres on a pixel instead of on an edge.
	const float Thick = (std::max)(1.f, Pixels(C::Thickness));
	float Dot = (std::max)(1.f, Pixels(C::Dot));
	const float Odd = std::fmod(bCross ? Thick : Dot, 2.f) * .5f;
	if (bCross && std::fmod(Dot, 2.f) * .5f != Odd) Dot += 1.f;
	X = std::floor(X) + Odd;
	Y = std::floor(Y) + Odd;

	FArea Ink[5];
	int Shapes = 0;
	if (bCross)
	{
		const float Gap = (std::max)(Pixels(C::Gap), Look.FollowsSpread() ? std::round(Cone) : 0.f);
		const float Near = Gap > 0.f ? Gap + Odd : -Thick * .5f; // Without a gap the lines meet.
		const float Far = Gap + Odd + (std::max)(1.f, Pixels(C::Length));
		const float Half = Thick * .5f;
		Ink[Shapes++] = {X - Far, Y - Half, X - Near, Y + Half};
		Ink[Shapes++] = {X + Near, Y - Half, X + Far, Y + Half};
		Ink[Shapes++] = {X - Half, Y - Far, X + Half, Y - Near};
		Ink[Shapes++] = {X - Half, Y + Near, X + Half, Y + Far};
	}
	if (bDot) Ink[Shapes++] = {X - Dot * .5f, Y - Dot * .5f, X + Dot * .5f, Y + Dot * .5f};

	const float Edge = Look.Values[C::Outline] ? (std::max)(1.f, Pixels(C::Outline)) : 0.f;
	const float Alpha = static_cast<float>(Look.Values[C::Opacity]) * .01f;
	const unsigned Front = HudColor::WithAlpha(Look.Tint(), Alpha);
	const unsigned Back = HudColor::WithAlpha(0x05080A, .63f * Alpha);

	// Split the shapes along all their edges, so nothing is painted twice when they touch and are see-through.
	float Xs[20], Ys[20];
	int Cuts = 0;
	for (int I = 0; I < Shapes; ++I)
	{
		for (const float Grow : {0.f, Edge})
		{
			Xs[Cuts] = Ink[I].Left - Grow;
			Ys[Cuts++] = Ink[I].Top - Grow;
			Xs[Cuts] = Ink[I].Right + Grow;
			Ys[Cuts++] = Ink[I].Bottom + Grow;
		}
	}
	std::sort(Xs, Xs + Cuts);
	std::sort(Ys, Ys + Cuts);
	const auto Covered = [&](float Px, float Py, float Grow)
	{
		for (int I = 0; I < Shapes; ++I)
		{
			if (Px > Ink[I].Left - Grow && Px < Ink[I].Right + Grow && Py > Ink[I].Top - Grow && Py < Ink[I].Bottom + Grow) return true;
		}
		return false;
	};
	for (int Row = 0; Row + 1 < Cuts; ++Row)
	{
		if (Ys[Row + 1] <= Ys[Row]) continue;
		const float Middle = (Ys[Row] + Ys[Row + 1]) * .5f;
		unsigned Run = 0;
		float Start = 0.f;
		for (int Column = 0; Column < Cuts; ++Column)
		{
			unsigned Next = 0;
			if (Column + 1 < Cuts)
			{
				if (Xs[Column + 1] <= Xs[Column]) continue;
				const float Px = (Xs[Column] + Xs[Column + 1]) * .5f;
				Next = Covered(Px, Middle, 0.f) ? Front : Covered(Px, Middle, Edge) ? Back : 0u;
			}
			if (Next == Run) continue;
			if (Run) P.Rect(Start, Ys[Row], Xs[Column] - Start, Ys[Row + 1] - Ys[Row], Run);
			Run = Next;
			Start = Xs[Column];
		}
	}
}
}
