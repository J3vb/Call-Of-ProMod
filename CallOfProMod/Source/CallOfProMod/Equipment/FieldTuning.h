#pragma once

#include "CoreMinimal.h"

struct FHitResult;

/** Stable loadout IDs shared by practice, match authority, saved presets and presentation. */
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

	inline constexpr FWeaponSpec Harrier{12, .155f, .14f, .16f, 1.35f, 1.65f, .83f, 1.05f, false};
	inline constexpr FWeaponSpec Shrike{32, .068f, .17f, .2f, 1.85f, 2.35f, .76f, .64f, true};
	inline constexpr FWeaponSpec Osprey{6, .82f, .23f, .24f, 3.2f, 3.2f, .8f, 2.65f, false};
	inline constexpr FWeaponSpec Scoped{5, AlderAction, .34f, .28f, AlderAction, AlderAction, .22f, 2.8f, false};
	inline constexpr int32 WeaponCount = 6;
	inline constexpr int32 Unarmed = WeaponCount;
	inline constexpr FWeaponSpec Specs[] = { Kestrel, Alder, Harrier, Shrike, Osprey, Scoped };
	inline constexpr int32 Reserves[] = { 120, 30, 48, 128, 24, 30 };
	inline constexpr const char* Labels[] = { "KESTREL", "ALDER", "HARRIER", "SHRIKE", "OSPREY", "ALDER S" };
	inline constexpr int32 ClassWeapons[] = { 0, 3, 4, 5 };
	static_assert(UE_ARRAY_COUNT(Specs) == WeaponCount && UE_ARRAY_COUNT(Reserves) == WeaponCount &&
		UE_ARRAY_COUNT(Labels) == WeaponCount);
	constexpr bool IsWeapon(int32 Slot) { return Slot >= 0 && Slot < WeaponCount; }
	constexpr const FWeaponSpec& Spec(int32 Slot) { return Specs[IsWeapon(Slot) ? Slot : 0]; }
	constexpr int32 Reserve(int32 Slot) { return IsWeapon(Slot) ? Reserves[Slot] : 0; }
	constexpr const char* Label(int32 Slot) { return IsWeapon(Slot) ? Labels[Slot] : "UNARMED"; }
	constexpr bool Cycles(int32 Slot) { return Slot == 1 || Slot == 4 || Slot == 5; }
	constexpr float CycleSeconds(int32 Slot) { return Slot == 4 ? .72f : Cycles(Slot) ? AlderAction : 0.f; }
	constexpr int32 ClassWeapon(int32 Id)
	{
		return Id >= 0 && Id < int32(UE_ARRAY_COUNT(ClassWeapons)) ? ClassWeapons[Id] : INDEX_NONE;
	}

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
		else if (Slot == 1 || Slot == 5) Base = 70. * (Zone == EZone::Limb ? 1. : 4.5);
		else if (Slot == 2 || Slot == 3)
		{
			const double Falloff = FMath::Clamp((DistanceCm - 1000.) / 1800., 0., 1.);
			Base = (Slot == 2 ? 26. - 10. * Falloff : 24. - 11. * Falloff) * (Zone == EZone::Head ? 1.4 : 1.);
		}
		else if (Slot == 4)
		{
			// Per pellet. Full damage at close range and no damage beyond 24 metres.
			Base = 12. * FMath::Clamp((2400. - DistanceCm) / 1700., 0., 1.);
		}
		else return 0;
		return FMath::TruncToInt(Base * 1.4);
	}

	/** Match hits carry the zone of the body shape they touched. */
	CALLOFPROMOD_API FName ZoneName(EZone Zone);

	/** The named zone, or approximate anatomical bands on an upright query capsule adjusted for its scale. */
	CALLOFPROMOD_API EZone HitZone(const FHitResult& Hit);
}
