#pragma once

#include "CoreMinimal.h"

struct FHitResult;

/** Shared weapon slots (0 Kestrel, 1 Alder). Times are seconds, distances are centimetres. */
namespace FieldTuning
{
	inline constexpr float MaxHealth = 100.f;
	inline constexpr float RecoveryDelay = 5.f;
	inline constexpr float CriticalHealth = 55.f;
	inline constexpr float RecoveryStep = 10.f;
	inline constexpr float RecoveryInterval = .05f;

	enum class EZone : uint8 { Head, Neck, Torso, Limb };

	struct FWeaponSpec
	{
		int32 Capacity;
		float Interval;
		float AimIn;
		float AimOut;
		float Reload;
		float EmptyReload;
		float Zoom;
		float Rise;
		bool bAutomatic;
	};

	// The bolt and the full Alder reload both use the original 31-frame action.
	inline constexpr float AlderAction = 31.f / 30.f;
	inline constexpr FWeaponSpec Kestrel{30, .085f, .25f, .25f, 2.5f, 3.25f, .69f, .80f, true};
	inline constexpr FWeaponSpec Alder{5, AlderAction, .25f, .40f, AlderAction, AlderAction, .53f, 2.2f, false};

	/** Final damage for ApplyPointDamage, including the bullet bonus exactly once. */
	inline int32 BulletDamage(int32 Slot, float DistanceCm, EZone Zone)
	{
		if (!FMath::IsFinite(DistanceCm) || DistanceCm < 0.f) return 0;
		double Base;
		if (Slot == 0)
		{
			const double Falloff = FMath::Clamp((DistanceCm - 3810.) / 1270., 0., 1.);
			Base = (40. - 10. * Falloff) * (Zone == EZone::Head ? 1.4 : 1.);
		}
		else if (Slot == 1) Base = 70. * (Zone == EZone::Limb ? 1. : 4.5);
		else return 0;
		return FMath::TruncToInt(Base * 1.4);
	}

	/** Approximate anatomical bands on an upright query capsule, adjusted for its scale. */
	CALLOFPROMOD_API EZone HitZone(const FHitResult& Hit);
}
