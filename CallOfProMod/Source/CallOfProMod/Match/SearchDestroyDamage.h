#pragma once

#include "CoreMinimal.h"
#if __has_include("Equipment/FieldTuning.h")
#include "Equipment/FieldTuning.h"
#endif

// Prefer shared Field tuning when built with the equipment changes.
namespace SearchDestroyDamage
{
#if __has_include("Equipment/FieldTuning.h")
	using FieldTuning::EZone;
	using FieldTuning::Kestrel;
	using FieldTuning::Alder;

	inline int32 PlayerDamage(int32 Slot, EZone Zone, double RangeCm)
	{
		return FieldTuning::BulletDamage(Slot, float(RangeCm), Zone);
	}
#else
	enum class EZone { Head, Neck, Torso, Limb };
	struct FWeaponSpec
	{
		int32 Capacity;
		float Interval, AimIn, AimOut, Reload, EmptyReload, Zoom, Rise;
		bool bAutomatic;
	};
	inline constexpr FWeaponSpec Kestrel{30, .085f, .25f, .25f, 2.5f, 3.25f, .69f, .8f, true};
	inline constexpr FWeaponSpec Alder{5, 31.f / 30.f, .25f, .4f, 31.f / 30.f, 31.f / 30.f, .53f, 2.2f, false};

	inline int32 PlayerDamage(int32 Slot, EZone Zone, double RangeCm)
	{
		const double Falloff = FMath::Clamp((RangeCm - 3810.) / 1270., 0., 1.);
		const double Base = Slot == 0 ? 40. - 10. * Falloff : 70.;
		const double Multiplier = Slot == 0 ? (Zone == EZone::Head ? 1.4 : 1.) : (Zone == EZone::Limb ? 1. : 4.5);
		// Apply the player bullet bonus once, after range and hit location.
		return FMath::TruncToInt32(Base * Multiplier * 1.4 + 1.e-9);
	}
#endif

	inline const auto& Spec(int32 Slot) { return Slot == 0 ? Kestrel : Alder; }

	// Field has no server physics asset. Use the same oriented hit volumes on
	// listen and dedicated servers. Coordinates are local centimetres above feet.
	inline bool TraceBody(const FVector& Start, const FVector& End, bool bProne, bool bCrouched, double Lean,
		float& Closest, EZone& Zone)
	{
		bool bHit = false;
		auto Test = [&](EZone Part, FVector Center, FVector Extent)
		{
			FVector Point, Normal;
			float Time;
			if (FMath::LineExtentBoxIntersection(FBox(Center - Extent, Center + Extent), Start, End,
				FVector::ZeroVector, Point, Normal, Time) && Time < Closest)
			{
				Closest = Time;
				Zone = Part;
				bHit = true;
			}
		};
		if (bProne)
		{
			Test(EZone::Head, {24, 0, 47}, {13, 12, 14});
			Test(EZone::Neck, {8, 0, 39}, {4, 9, 7});
			Test(EZone::Torso, {-20, 0, 30}, {27, 18, 19});
			Test(EZone::Limb, {-85, 0, 14}, {39, 24, 14});
			for (int32 Side : {-1, 1}) Test(EZone::Limb, {15, 22. * Side, 22}, {31, 6, 12});
		}
		else
		{
			const double Lower = bCrouched ? 60. : 0.;
			if (bCrouched) Lean = 0.; // The Field crouch clip takes precedence over lean.
			Test(EZone::Head, {10, Lean, 166 - Lower}, {14, 12, 13});
			Test(EZone::Neck, {9, .8 * Lean, 150 - Lower}, {9, 9, 4});
			Test(EZone::Torso, {4, .55 * Lean, 128 - Lower}, {16, 18, 19});
			Test(EZone::Torso, {-3, .15 * Lean, 96 - Lower}, {17, 18, 14});
			for (int32 Side : {-1, 1})
			{
				Test(EZone::Limb, {9, 23. * Side + .5 * Lean, 125 - Lower}, {19, 6, 17});
				const double Height = bCrouched ? 17. : 42.;
				Test(EZone::Limb, {0, 11. * Side, Height}, {bCrouched ? 30. : 16., 9, Height});
			}
		}
		return bHit;
	}
}
