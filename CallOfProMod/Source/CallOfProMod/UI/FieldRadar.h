#pragma once

#include "CoreMinimal.h"

namespace ProMod
{
// Match the north-up plates in ArtSource/Environments/radar.py.
// Blender X is mirrored when the environment is imported into Unreal.
struct FFieldRadar
{
	const TCHAR* File;
	FVector2D Center;
	FVector2D Span;

	FVector2D UV(const FVector& Location) const
	{
		return FVector2D(.5, .5) - (FVector2D(Location.X, Location.Y) - Center) / Span;
	}

	static FVector2D Heading(double Yaw)
	{
		const double Angle = FMath::DegreesToRadians(Yaw);
		return FVector2D(-FMath::Cos(Angle), -FMath::Sin(Angle));
	}

	/** Degrees clockwise from north, the top of the plate. */
	static double Bearing(double Yaw)
	{
		const FVector2D Way = Heading(Yaw);
		return FMath::RadiansToDegrees(FMath::Atan2(Way.X, -Way.Y));
	}
};

// An enemy's shot stays on the radar for a moment, at the place it was fired from.
inline float ShotDotAlpha(double Age)
{
	constexpr double Hold = .5, Fade = 2.;
	return Age < 0. ? 0.f : float(FMath::Clamp((Hold + Fade - Age) / Fade, 0., 1.));
}

// A north-up window around the player. Positions are pixels from its top left corner.
struct FRadarWindow
{
	const FFieldRadar& Radar;
	FVector2D Size;
	FVector2D Plate; // The whole plate at the size it has on screen.
	FVector2D Origin; // Its top left corner, often outside the window.

	FRadarWindow(const FFieldRadar& InRadar, const FVector& Viewer, FVector2D InSize, double Scale)
		: Radar(InRadar), Size(InSize * Scale)
	{
		// Large maps show the same range. Small maps are enlarged until they fill the window.
		const double Width = FMath::Max(640. * Radar.Span.X / 14400., 300.) * Scale;
		Plate = FVector2D(Width, Width * Radar.Span.Y / Radar.Span.X);
		Origin = Size * .5 - Radar.UV(Viewer) * Plate;
	}

	FVector2D At(const FVector& World) const { return Origin + Radar.UV(World) * Plate; }
	bool Contains(FVector2D Point, double Margin = 0.) const
	{
		return Point.X >= Margin && Point.Y >= Margin && Point.X <= Size.X - Margin && Point.Y <= Size.Y - Margin;
	}
	FVector2D Clamp(FVector2D Point, double Margin) const
	{
		return FVector2D(FMath::Clamp(Point.X, Margin, Size.X - Margin), FMath::Clamp(Point.Y, Margin, Size.Y - Margin));
	}
	/** The part of the plate inside the window. Not valid when the player stands far off the map. */
	FBox2D Visible() const
	{
		const FVector2D Min(FMath::Max(Origin.X, 0.), FMath::Max(Origin.Y, 0.));
		const FVector2D Max(FMath::Min(Origin.X + Plate.X, Size.X), FMath::Min(Origin.Y + Plate.Y, Size.Y));
		return Max.X > Min.X && Max.Y > Min.Y ? FBox2D(Min, Max) : FBox2D(ForceInit);
	}
};

inline const FFieldRadar* RadarFor(int32 Level)
{
	static const FFieldRadar Crash{TEXT("RadarCrash.png"), {-900, -400}, {14400, 8100}};
	static const FFieldRadar Wawa{TEXT("RadarWawa.png"), {0, 0}, {3200, 3200}};
	static const FFieldRadar Training{TEXT("RadarTraining.png"), {0, 0}, {4200, 4200}};
	return Level == 0 ? &Training : Level == 1 ? &Crash : Level == 2 ? &Wawa : nullptr;
}
}
