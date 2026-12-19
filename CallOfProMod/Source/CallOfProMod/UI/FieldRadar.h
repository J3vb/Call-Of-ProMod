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
};

inline const FFieldRadar* RadarFor(int32 Level)
{
	static const FFieldRadar Crash{TEXT("RadarCrash.png"), {-900, -400}, {14400, 8100}};
	static const FFieldRadar Wawa{TEXT("RadarWawa.png"), {0, 0}, {3200, 3200}};
	static const FFieldRadar Training{TEXT("RadarTraining.png"), {0, 0}, {4200, 4200}};
	return Level == 0 ? &Training : Level == 1 ? &Crash : Level == 2 ? &Wawa : nullptr;
}
}
