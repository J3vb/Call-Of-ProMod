#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldWeapons.h"

struct FHitResult;

/** Health and damage, shared by practice, match authority and presentation. */
namespace FieldTuning
{
	inline constexpr float MaxHealth = 100.f;
	inline constexpr float RecoveryDelay = 5.f;
	inline constexpr float CriticalHealth = 55.f;
	inline constexpr float RecoveryStep = 10.f;
	inline constexpr float RecoveryInterval = .05f;

	/** Final damage of one bullet or pellet for ApplyPointDamage, including the bullet bonus exactly once. */
	inline int32 BulletDamage(int32 Slot, float DistanceCm, EZone Zone, bool bProMod = false)
	{
		if (!IsWeapon(Slot) || !FMath::IsFinite(DistanceCm) || DistanceCm < 0.f) return 0;
		constexpr double Bonus = 1.4;
		const FBullet& Bullet = Rules(Slot, bProMod).Bullet;
		// Pellets stop where their falloff ends.
		if (Weapon(Slot).Pellets > 1 && DistanceCm > Bullet.FarStart) return 0;
		const double Falloff = FMath::Clamp((DistanceCm - Bullet.NearEnd) / (Bullet.FarStart - Bullet.NearEnd), 0., 1.);
		const double Base = (Bullet.Near + (Bullet.Far - Bullet.Near) * Falloff) * Bullet.Zones[int32(Zone)];
		if (!bProMod) return FMath::TruncToInt(Base * Bonus);
		// ProMod uses whole points before and after the bonus. The margin keeps 98 from becoming 97.
		constexpr double Margin = 1.e-6;
		return FMath::TruncToInt(FMath::TruncToInt(Base + Margin) * Bonus + Margin);
	}

	/** Share of the walking speed that is left behind raised sights. */
	constexpr float AimPace(int32 Slot, bool bProMod) { return bProMod ? Rules(Slot, true).AimPace : 1.f; }

	/** ProMod only. Nothing below 140 inches, lethal from 350 inches. */
	inline float FallDamage(double DropCm)
	{
		if (!FMath::IsFinite(DropCm)) return 0.f;
		return FMath::RoundToFloat(MaxHealth * float(FMath::Clamp((DropCm - 355.6) / (889. - 355.6), 0., 1.)));
	}

	/** Match hits carry the zone of the body shape they touched. */
	CALLOFPROMOD_API FName ZoneName(EZone Zone);

	/** The named zone, or approximate anatomical bands on an upright query capsule adjusted for its scale. */
	CALLOFPROMOD_API EZone HitZone(const FHitResult& Hit);
}
