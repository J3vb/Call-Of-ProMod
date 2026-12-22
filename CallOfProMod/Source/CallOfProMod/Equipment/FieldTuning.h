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

	// Most valuable first. Only ProMod treats the stomach differently from the chest.
	enum class EZone : uint8 { Head, Neck, Torso, Stomach, Limb };

	/** A weapon loaded round by round: an opening with the first round, a turn for each next round and a closing part. */
	struct FRounds
	{
		float Open = 0.f;
		float OpenLoad = 0.f;
		float Each = 0.f;
		float EachLoad = 0.f;
		float Close = 0.f;
	};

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
		// The magazine counts from this moment in the reload. At zero it counts at the end.
		float Load = 0.f;
		FRounds Rounds = {};

		constexpr bool LoadsRounds() const { return Rounds.Each > 0.f; }
	};

	// The bolt and the full Alder reload both use the original 31-frame action.
	inline constexpr float AlderAction = 31.f / 30.f;
	inline constexpr FWeaponSpec Kestrel{30, .085f, .25f, .25f, 2.5f, 3.25f, .69f, .80f, true};
	inline constexpr FWeaponSpec Alder{5, AlderAction, .25f, .40f, AlderAction, AlderAction, .53f, 2.2f, false};

	inline constexpr FWeaponSpec Harrier{12, .155f, .14f, .16f, 1.35f, 1.65f, .83f, 1.05f, false};
	inline constexpr FWeaponSpec Shrike{32, .068f, .17f, .2f, 1.85f, 2.35f, .76f, .64f, true};
	inline constexpr FWeaponSpec Osprey{6, .82f, .23f, .24f, 3.2f, 3.2f, .8f, 2.65f, false};
	inline constexpr FWeaponSpec Scoped{5, AlderAction, .34f, .28f, AlderAction, AlderAction, .22f, 2.8f, false};
	// Used by matches with the ProMod rules. They follow the ProMod 2.20 weapon values.
	inline constexpr FWeaponSpec MatchKestrel{30, .085f, .25f, .25f, 2.5f, 3.25f, .66f, .80f, true, 1.5f};
	inline constexpr FWeaponSpec MatchHarrier{7, .1f, .15f, .15f, 1.96f, 2.1f, .84f, 1.05f, false, 1.43f};
	inline constexpr FWeaponSpec MatchShrike{30, .078f, .25f, .25f, 2.5f, 3.25f, .72f, .64f, true, 1.5f};
	inline constexpr FWeaponSpec MatchOsprey{7, .75f, .2f, .2f, 0.f, 0.f, .72f, 2.65f, false, 0.f, {1.f, .6f, .567f, .25f, .767f}};
	inline constexpr FWeaponSpec MatchScoped{5, 1.05f, .25f, .4f, 0.f, 0.f, .21f, 2.8f, false, 0.f, {1.13f, .96f, .433f, .26f, .767f}};

	inline constexpr int32 WeaponCount = 6;
	inline constexpr int32 Unarmed = WeaponCount;
	inline constexpr FWeaponSpec Specs[] = { Kestrel, Alder, Harrier, Shrike, Osprey, Scoped };
	inline constexpr int32 Reserves[] = { 120, 30, 48, 128, 24, 30 };
	// No ProMod class carries the plain Alder.
	inline constexpr FWeaponSpec MatchSpecs[] = { MatchKestrel, Alder, MatchHarrier, MatchShrike, MatchOsprey, MatchScoped };
	inline constexpr int32 MatchReserves[] = { 180, 30, 42, 180, 56, 40 };
	inline constexpr const char* Labels[] = { "KESTREL", "ALDER", "HARRIER", "SHRIKE", "OSPREY", "ALDER S" };
	inline constexpr int32 ClassWeapons[] = { 0, 3, 4, 5 };
	static_assert(UE_ARRAY_COUNT(Specs) == WeaponCount && UE_ARRAY_COUNT(Reserves) == WeaponCount &&
		UE_ARRAY_COUNT(MatchSpecs) == WeaponCount && UE_ARRAY_COUNT(MatchReserves) == WeaponCount &&
		UE_ARRAY_COUNT(Labels) == WeaponCount);
	constexpr bool IsWeapon(int32 Slot) { return Slot >= 0 && Slot < WeaponCount; }
	constexpr const FWeaponSpec& Spec(int32 Slot, bool bProMod = false)
	{
		return (bProMod ? MatchSpecs : Specs)[IsWeapon(Slot) ? Slot : 0];
	}
	constexpr int32 Reserve(int32 Slot, bool bProMod = false)
	{
		return IsWeapon(Slot) ? (bProMod ? MatchReserves : Reserves)[Slot] : 0;
	}
	constexpr const char* Label(int32 Slot) { return IsWeapon(Slot) ? Labels[Slot] : "UNARMED"; }
	constexpr bool Cycles(int32 Slot) { return Slot == 1 || Slot == 4 || Slot == 5; }
	constexpr float CycleSeconds(int32 Slot, bool bProMod = false)
	{
		if (!Cycles(Slot)) return 0.f;
		return bProMod ? Spec(Slot, true).Interval : Slot == 4 ? .72f : AlderAction;
	}
	constexpr int32 ClassWeapon(int32 Id)
	{
		return Id >= 0 && Id < int32(UE_ARRAY_COUNT(ClassWeapons)) ? ClassWeapons[Id] : INDEX_NONE;
	}

	/** One ProMod bullet or pellet. Damage runs from Near to Far between two distances in centimetres. */
	struct FBullet
	{
		double Near, Far;
		double NearEnd, FarStart;
		double Zones[5]; // In the order of EZone.
	};
	inline constexpr FBullet Bullets[] = {
		{ 40., 30., 3810., 5080., { 1.4, 1., 1., 1., 1. } },
		{ 70., 70., 10160., 12700., { 4.5, 4.5, 4.5, 4.5, 1. } },
		{ 50., 30., 889., 3048., { 1.4, 1., 1., 1., 1. } },
		{ 50., 5., 2.54, 3810., { 1.4, 1.4, 1.4, 1.2, 1. } },
		{ 40., 10., 762., 1270., { 1., 1., 1., 1., 1. } },
		{ 70., 70., 10160., 12700., { 4.5, 4.5, 4.5, 4.5, 1. } }
	};
	static_assert(UE_ARRAY_COUNT(Bullets) == WeaponCount);

	inline int32 MatchDamage(int32 Slot, double DistanceCm, EZone Zone)
	{
		if (!IsWeapon(Slot)) return 0;
		const FBullet& Bullet = Bullets[Slot];
		// Pellets stop where their falloff ends.
		if (Slot == 4 && DistanceCm > Bullet.FarStart) return 0;
		const double Falloff = FMath::Clamp((DistanceCm - Bullet.NearEnd) / (Bullet.FarStart - Bullet.NearEnd), 0., 1.);
		// Whole points before and after the bullet bonus. The margin keeps 98 from becoming 97.
		constexpr double Margin = 1.e-6;
		const int32 Base = FMath::TruncToInt((Bullet.Near + (Bullet.Far - Bullet.Near) * Falloff) * Bullet.Zones[int32(Zone)] + Margin);
		return FMath::TruncToInt(Base * 1.4 + Margin);
	}

	/** Final damage for ApplyPointDamage, including the bullet bonus exactly once. */
	inline int32 BulletDamage(int32 Slot, float DistanceCm, EZone Zone, bool bProMod = false)
	{
		if (!FMath::IsFinite(DistanceCm) || DistanceCm < 0.f) return 0;
		if (bProMod) return MatchDamage(Slot, DistanceCm, Zone);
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

	/** Share of the walking speed that is left behind raised sights. */
	constexpr float AimPace(int32 Slot, bool bProMod)
	{
		return !bProMod ? 1.f : Slot == 2 || Slot == 3 || Slot == 4 ? .8f : .4f;
	}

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
