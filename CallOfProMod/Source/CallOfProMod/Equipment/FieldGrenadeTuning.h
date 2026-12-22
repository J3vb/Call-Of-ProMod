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

	/** What a throw needs from the rules of the match. */
	struct FRules
	{
		float Speed, Loft;
		float FragFuse, FlashFuse;
		float FragWait, FlashWait;
		float FragRange, FlashRange;
	};
	inline constexpr FRules StandardRules{ Speed, Loft, FragFuse, FlashFuse, ThrowInterval, ThrowInterval, FragRange, FlashRange };
	// ProMod 2.20 grenade values, converted from inches.
	inline constexpr FRules MatchRules{ 2387.6f, 304.8f, 3.5f, 1.5f, .36f, .7f, 650.24f, 2032.f };
	// Smoke exists in ProMod only and has no range of its own. See FieldSmoke for the cloud.
	inline constexpr float SmokeSpeed = 2438.4f;
	inline constexpr float SmokeLoft = 304.8f;
	inline constexpr float SmokeFuse = 1.f;
	inline constexpr float SmokeWait = .36f;
	/** The cloud opens where the canister comes to rest, or here at the latest. */
	inline constexpr float SmokeLimit = 4.f;
	inline constexpr float MatchFlashCore = 508.f;
	inline constexpr float MatchFlashSeconds = 6.f;
	constexpr const FRules& Rules(bool bProMod) { return bProMod ? MatchRules : StandardRules; }

	/** Draws an even flight on a client, which only gets a position 45 times a second. */
	struct FGlide
	{
		// Longer than the wait for the next position, so the drawing never stops in the air.
		static constexpr double Catch = .04;
		static constexpr double Jump = 400.;

		void Reset(FVector Location)
		{
			At = Goal = Location;
			Left = 0.;
		}

		FVector Step(FVector Location, double DeltaSeconds)
		{
			if (Location != Goal)
			{
				Goal = Location;
				Left = Catch;
			}
			if (Left <= DeltaSeconds || FVector::DistSquared(At, Goal) > FMath::Square(Jump))
			{
				Reset(Goal);
				return At;
			}
			At += (Goal - At) * (DeltaSeconds / Left);
			Left -= DeltaSeconds;
			return At;
		}

	private:
		FVector At = FVector::ZeroVector;
		FVector Goal = FVector::ZeroVector;
		double Left = 0.;
	};

	inline float Damage(float Distance, bool bProMod = false)
	{
		if (!FMath::IsFinite(Distance) || Distance < 0.f) return 0.f;
		if (bProMod)
		{
			return Distance < MatchRules.FragRange ? FMath::RoundToFloat(270.f - 202.5f * Distance / MatchRules.FragRange) : 0.f;
		}
		return FMath::RoundToFloat(130.f * (1.f - FMath::SmoothStep(135.f, FragRange, Distance)));
	}

	/** Strength from 0 to 1. Facing is 1 when the eye looks straight at the burst and -1 when it looks away. */
	inline float Exposure(float Distance, float Facing, bool bProMod = false)
	{
		if (!FMath::IsFinite(Distance) || Distance < 0.f || !FMath::IsFinite(Facing)) return 0.f;
		if (bProMod)
		{
			const float Near = 1.f - FMath::Clamp((Distance - MatchFlashCore) / (MatchRules.FlashRange - MatchFlashCore), 0.f, 1.f);
			const float Angle = .5f + .5f * Facing;
			const float Strength = Near * (Angle > .8f ? 1.f : FMath::Max(.5f, Angle));
			return Strength * MatchFlashSeconds < .25f ? 0.f : Strength;
		}
		const float Proximity = 1.f - FMath::SmoothStep(210.f, FlashRange, Distance);
		// Looking away leaves a brief peripheral wash at close range.
		return Proximity * FMath::Lerp(.12f, 1.f, FMath::SmoothStep(-.65f, .8f, Facing));
	}

	inline float FlashSeconds(float Strength, bool bProMod)
	{
		return bProMod ? MatchFlashSeconds * Strength : .28f + 1.92f * Strength;
	}

	inline float Fade(float Strength, float Age, bool bProMod = false)
	{
		if (Strength <= 0.f || Age < 0.f) return 0.f;
		const float Duration = FlashSeconds(Strength, bProMod);
		// A weak ProMod flash is shorter, not paler.
		if (bProMod) return .96f * (1.f - FMath::SmoothStep(.35f * Duration, Duration, Age));
		return .96f * Strength * (1.f - FMath::SmoothStep(.2f * Duration, Duration, Age));
	}
}
