#pragma once

#include "CoreMinimal.h"

namespace FieldGrenadeTuning
{
	bool HasBlastPath(UWorld& World, FVector Origin, FVector Point);
	constexpr float Radius = 6.f;
	constexpr float Speed = 1120.f;
	constexpr float Loft = 180.f;
	constexpr float FragFuse = 2.15f;
	constexpr float FlashFuse = 1.45f;
	constexpr float ThrowInterval = .6f;
	constexpr float RangeRefill = 5.f;
	constexpr float PulseTime = .32f;
	constexpr float FlashRange = 1450.f;
	constexpr float FragRange = 545.f;

	inline float Damage(float Distance)
	{
		if (!FMath::IsFinite(Distance) || Distance < 0.f) return 0.f;
		return FMath::RoundToFloat(130.f * (1.f - FMath::SmoothStep(135.f, FragRange, Distance)));
	}

	inline float Exposure(float Distance, float Facing)
	{
		if (!FMath::IsFinite(Distance) || Distance < 0.f || !FMath::IsFinite(Facing)) return 0.f;
		const float Proximity = 1.f - FMath::SmoothStep(210.f, FlashRange, Distance);
		// Looking away leaves a brief peripheral wash at close range.
		return Proximity * FMath::Lerp(.12f, 1.f, FMath::SmoothStep(-.65f, .8f, Facing));
	}

	inline float Fade(float Strength, float Age)
	{
		if (Strength <= 0.f || Age < 0.f) return 0.f;
		const float Duration = .28f + 1.92f * Strength;
		return .96f * Strength * (1.f - FMath::SmoothStep(.2f * Duration, Duration, Age));
	}
}
