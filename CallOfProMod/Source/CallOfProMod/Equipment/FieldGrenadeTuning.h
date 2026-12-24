#pragma once

#include "CoreMinimal.h"

namespace FieldGrenadeTuning
{
	bool HasBlastPath(UWorld& World, FVector Origin, FVector Point);
	/** Light also passes over low things beside a flash on the ground. */
	bool HasFlashPath(UWorld& World, FVector Origin, FVector Eye);
	constexpr float Radius = 6.f;
	// The CoD4 throw, in both modes.
	constexpr float Speed = 2387.6f;
	constexpr float Loft = 304.8f;
	constexpr float FragFuse = 2.15f;
	constexpr float FlashFuse = 1.45f;
	constexpr float ThrowInterval = .6f;
	constexpr float RangeRefill = 5.f;
	/** How long a grenade stays after its burst, so that every client hears about it. */
	constexpr float BurstLinger = .44f;
	constexpr float FlashRange = 2032.f;
	/** Full strength up to here. */
	constexpr float FlashCore = 508.f;
	constexpr float FlashLongest = 6.f;
	/** The part of a flash in which the view is completely white. */
	constexpr float FlashHold = .5f;
	constexpr float FragRange = 545.f;

	/** What a throw needs from the rules of the match. */
	struct FRules
	{
		float Speed, Loft;
		float FragFuse, FlashFuse;
		float FragWait, FlashWait;
		float FragRange;
	};
	inline constexpr FRules StandardRules{ Speed, Loft, FragFuse, FlashFuse, ThrowInterval, ThrowInterval, FragRange };
	// ProMod 2.20 grenade values, converted from inches.
	inline constexpr FRules MatchRules{ Speed, Loft, 3.5f, 1.5f, .36f, .7f, 650.24f };
	// The ProMod throw of a smoke. A standard smoke flies like a flash. See FieldSmoke for the cloud.
	inline constexpr float SmokeSpeed = 2438.4f;
	inline constexpr float SmokeLoft = 304.8f;
	inline constexpr float SmokeFuse = 1.f;
	inline constexpr float SmokeWait = .36f;
	/** The cloud opens where the canister comes to rest, or here at the latest. */
	inline constexpr float SmokeLimit = 4.f;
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

	/**
	 * Strength from 0 to 1, equal in both modes: the ProMod range and duration. Facing is 1 when the eye
	 * looks straight at the burst and -1 when it looks away, which still leaves half.
	 */
	inline float Exposure(float Distance, float Facing)
	{
		if (!FMath::IsFinite(Distance) || Distance < 0.f || !FMath::IsFinite(Facing)) return 0.f;
		const float Near = 1.f - FMath::Clamp((Distance - FlashCore) / (FlashRange - FlashCore), 0.f, 1.f);
		const float Angle = .5f + .5f * Facing;
		const float Strength = Near * (Angle > .8f ? 1.f : FMath::Max(.5f, Angle));
		return Strength * FlashLongest < .25f ? 0.f : Strength;
	}

	inline float FlashSeconds(float Strength) { return FlashLongest * Strength; }

	/** How much of the view is white. A weak flash is shorter, never paler: at first nothing is left to see. */
	inline float Fade(float Strength, float Age)
	{
		if (Strength <= 0.f || Age < 0.f) return 0.f;
		const float Duration = FlashSeconds(Strength);
		return 1.f - FMath::SmoothStep(FlashHold * Duration, Duration, Age);
	}
}
