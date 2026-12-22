#pragma once

#include "CoreMinimal.h"

/** Stable weapon IDs, shared by the network, saved loadouts and the table below. New weapons go at the end. */
namespace FieldWeapon
{
	inline constexpr int32 Kestrel = 0;
	inline constexpr int32 Alder = 1;
	inline constexpr int32 Harrier = 2;
	inline constexpr int32 Shrike = 3;
	inline constexpr int32 Osprey = 4;
	inline constexpr int32 AlderScoped = 5;
	inline constexpr int32 Merlin = 6;
	inline constexpr int32 Falcon = 7;
	inline constexpr int32 Heron = 8;
	inline constexpr int32 Swift = 9;
	inline constexpr int32 Wren = 10;
	inline constexpr int32 Raven = 11;
	inline constexpr int32 Sparrow = 12;
	inline constexpr int32 Magpie = 13;
	inline constexpr int32 Rook = 14;
	inline constexpr int32 Bittern = 15;
	inline constexpr int32 Finch = 16;
}

/** One row per weapon. docs/match/Weapons.md explains how to add one and where the values come from. */
namespace FieldTuning
{
	// Most valuable first. Only ProMod treats the stomach differently from the chest.
	enum class EZone : uint8 { Head, Neck, Torso, Stomach, Limb };

	/** How the hands work the weapon. It decides the reload and which part moves. */
	enum class EAction : uint8 { Magazine, Bolt, Pump, Pistol };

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
		// Rounds per pull of a burst weapon and the wait after the last one.
		int32 Burst = 0;
		float Pause = 0.f;

		constexpr bool LoadsRounds() const { return Rounds.Each > 0.f; }
	};

	/** One bullet or pellet. Damage runs from Near to Far between two distances in centimetres. */
	struct FBullet
	{
		double Near, Far;
		double NearEnd, FarStart;
		double Zones[5]; // In the order of EZone.
	};

	/**
	 * Hip spread as half angles in degrees, for standing, crouched and prone. A hot weapon spreads
	 * from Rest towards Full. Shots and walking add heat, waiting takes it away.
	 */
	struct FSpread
	{
		float Rest[3];
		float Full[3];
		float Shot;
		float Move;
		float Cool;
		float Aimed;
	};

	/** View kick in degrees per second, slowed down by Brake. Right is positive. */
	struct FKick
	{
		float UpMin, UpMax;
		float RightMin, RightMax;
		float Brake;
	};

	/** Everything that differs between the standard rules and ProMod. */
	struct FRules
	{
		FWeaponSpec Spec = {};
		int32 Reserve = 0;
		FBullet Bullet = {};
		FSpread Spread = {};
		// ProMod only: the share of the walking speed behind raised sights and the view kick.
		float AimPace = 1.f;
		FKick Kick = {};
		FKick AimedKick = {}; // Without a brake it is the same as Kick.
	};

	struct FWeapon
	{
		int32 Slot;
		const char* Label;
		const char* Type;
		const TCHAR* Model; // /Game/ProMod/Weapons/Field/SKM_<Model>
		// One of the first six. It lends its sounds and menu drawing, and its model until the own one is imported.
		int32 StandIn;
		EAction Action = EAction::Magazine;
		bool bScope = false;
		// /Game/ProMod/Weapons/Field/SM_<ScopePart>, placed at the grip, and the height of its axis. Left out when the
		// scope belongs to the model. Then the sight bone lies on the axis.
		const TCHAR* ScopePart = nullptr;
		float ScopeAxis = 0.f;
		int32 Pellets = 1;
		float Cycle = 0.f; // Seconds for the bolt or pump in the standard rules.
		// Underside of the magazine from the grip, forward and up in centimetres. The hand takes it there.
		float MagazineX = 10.6f;
		float MagazineZ = -15.7f;
		FRules Standard = {};
		FRules Match = {}; // Left out for weapons that no ProMod class carries.
	};

	namespace Table
	{
		// The bolt and the full Alder reload both use the original 31-frame action.
		inline constexpr float AlderAction = 31.f / 30.f;

		inline constexpr FSpread Rifle{ {2.6f, 2.2f, 1.8f}, {5.5f, 4.8f, 4.2f}, .35f, 4.5f, 4.f, 0.f };
		inline constexpr FSpread Compact{ {2.3f, 2.f, 1.7f}, {5.f, 4.4f, 3.9f}, .35f, 4.5f, 4.f, 0.f };
		inline constexpr FSpread Loose{ {2.8f, 2.5f, 2.2f}, {6.f, 5.3f, 4.7f}, .3f, 4.5f, 4.f, 0.f };
		inline constexpr FSpread Sidearm{ {1.9f, 1.5f, 1.1f}, {5.f, 4.f, 3.f}, .35f, 4.5f, 4.f, 0.f };
		inline constexpr FSpread LongRifle{ {3.6f, 3.2f, 2.8f}, {7.f, 6.2f, 5.6f}, 1.f, 4.5f, 4.f, 0.f };
		inline constexpr FSpread Scoped{ {5.f, 4.6f, 4.2f}, {8.f, 7.2f, 6.6f}, 1.f, 4.5f, 4.f, 0.f };
		// The Osprey keeps its fixed ring of pellets.
		inline constexpr FSpread Ring{ {0.f, 0.f, 0.f}, {0.f, 0.f, 0.f}, 0.f, 0.f, 4.f, 0.f };
		inline constexpr FBullet LongBullet{ 70., 70., 10160., 12700., { 4.5, 4.5, 4.5, 4.5, 1. } };

		// ProMod 2.20.
		inline constexpr FSpread MatchRifle{ {3.f, 2.5f, 2.f}, {7.f, 6.f, 5.f}, .6f, 5.f, 4.f, 0.f };
		inline constexpr FSpread MatchScoped{ {3.8f, 3.4f, 3.f}, {8.f, 7.f, 6.5f}, 1.f, 5.f, 5.f, 0.f };
		inline constexpr FBullet MatchHeavy{ 40., 30., 3810., 5080., { 1.4, 1., 1., 1., 1. } };
		inline constexpr FBullet MatchCompact{ 50., 5., 2.54, 3810., { 1.4, 1.4, 1.4, 1.2, 1. } };
	}

	inline constexpr FWeapon Weapons[] = {
		{
			.Slot = FieldWeapon::Kestrel, .Label = "KESTREL", .Type = "AUTOMATIC", .Model = TEXT("Kestrel"),
			.StandIn = FieldWeapon::Kestrel,
			.Standard = {
				.Spec = { 30, .085f, .25f, .25f, 2.5f, 3.25f, .69f, .80f, true }, .Reserve = 120,
				.Bullet = { 40., 30., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Rifle
			},
			.Match = {
				.Spec = { 30, .07f, .25f, .25f, 2.03f, 2.36f, .66f, .70f, true, 1.5f }, .Reserve = 180,
				.Bullet = { 30., 20., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::MatchRifle,
				.AimPace = .4f, .Kick = { -30.f, 50.f, -40.f, 40.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Alder, .Label = "ALDER", .Type = "IRON SIGHTS", .Model = TEXT("Alder"),
			.StandIn = FieldWeapon::Alder, .Action = EAction::Bolt, .Cycle = Table::AlderAction,
			.Standard = {
				.Spec = { 5, Table::AlderAction, .25f, .40f, Table::AlderAction, Table::AlderAction, .53f, 2.2f, false },
				.Reserve = 30, .Bullet = Table::LongBullet, .Spread = Table::LongRifle
			}
		},
		{
			.Slot = FieldWeapon::Harrier, .Label = "HARRIER", .Type = "PISTOL", .Model = TEXT("Harrier"),
			.StandIn = FieldWeapon::Harrier, .Action = EAction::Pistol,
			.Standard = {
				.Spec = { 12, .155f, .14f, .16f, 1.35f, 1.65f, .83f, 1.05f, false }, .Reserve = 48,
				.Bullet = { 26., 16., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Sidearm
			},
			.Match = {
				.Spec = { 7, .1f, .15f, .15f, 1.96f, 2.1f, .84f, 1.05f, false, 1.43f }, .Reserve = 42,
				.Bullet = { 50., 30., 889., 3048., { 1.4, 1., 1., 1., 1. } },
				.Spread = { {2.f, 1.5f, 1.f}, {4.f, 3.f, 2.f}, 1.f, 4.5f, 4.f, 0.f },
				.AimPace = .8f, .Kick = { 60.f, 80.f, 40.f, 50.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Shrike, .Label = "SHRIKE", .Type = "SMG", .Model = TEXT("Shrike"),
			.StandIn = FieldWeapon::Shrike, .MagazineX = 13.f, .MagazineZ = -16.f,
			.Standard = {
				.Spec = { 32, .068f, .17f, .2f, 1.85f, 2.35f, .76f, .64f, true }, .Reserve = 128,
				.Bullet = { 24., 13., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact
			},
			.Match = {
				.Spec = { 30, .078f, .25f, .25f, 2.5f, 3.25f, .72f, .64f, true, 1.5f }, .Reserve = 180,
				.Bullet = Table::MatchCompact, .Spread = { {2.f, 1.75f, 1.5f}, {5.f, 4.5f, 4.f}, .6f, 5.f, 4.f, 0.f },
				.AimPace = .8f, .Kick = { -20.f, 65.f, -65.f, 65.f, 1600.f }
			}
		},
		{
			.Slot = FieldWeapon::Osprey, .Label = "OSPREY", .Type = "PUMP ACTION", .Model = TEXT("Osprey"),
			.StandIn = FieldWeapon::Osprey, .Action = EAction::Pump, .Pellets = 8, .Cycle = .72f,
			.Standard = {
				.Spec = { 6, .82f, .23f, .24f, 3.2f, 3.2f, .8f, 2.65f, false }, .Reserve = 24,
				.Bullet = { 12., 0., 700., 2400., { 1., 1., 1., 1., 1. } }, .Spread = Table::Ring
			},
			.Match = {
				.Spec = { 7, .75f, .2f, .2f, 0.f, 0.f, .72f, 2.65f, false, 0.f, { 1.f, .6f, .567f, .25f, .767f } }, .Reserve = 56,
				.Bullet = { 40., 10., 762., 1270., { 1., 1., 1., 1., 1. } },
				.Spread = { {4.f, 4.f, 4.f}, {4.f, 4.f, 4.f}, 0.f, .1f, 5.f, 5.5f },
				.AimPace = .8f, .Kick = { 95.f, 100.f, 75.f, 85.f, 500.f }
			}
		},
		{
			.Slot = FieldWeapon::AlderScoped, .Label = "ALDER S", .Type = "SCOPED BOLT", .Model = TEXT("Alder"),
			.StandIn = FieldWeapon::AlderScoped, .Action = EAction::Bolt,
			.bScope = true, .ScopePart = TEXT("AlderScope"), .ScopeAxis = 15.2f, .Cycle = Table::AlderAction,
			.Standard = {
				.Spec = { 5, Table::AlderAction, .34f, .28f, Table::AlderAction, Table::AlderAction, .22f, 2.8f, false },
				.Reserve = 30, .Bullet = Table::LongBullet, .Spread = Table::Scoped
			}
		},
		{
			.Slot = FieldWeapon::Merlin, .Label = "MERLIN", .Type = "SCOPED BOLT", .Model = TEXT("Merlin"),
			.StandIn = FieldWeapon::AlderScoped, .Action = EAction::Bolt,
			.bScope = true, .ScopePart = TEXT("MerlinScope"), .ScopeAxis = 12.7f, .Cycle = 1.05f,
			.Standard = {
				.Spec = { 5, 1.05f, .32f, .28f, 2.8f, 2.8f, .22f, 2.6f, false }, .Reserve = 30,
				.Bullet = Table::LongBullet, .Spread = Table::Scoped
			},
			.Match = {
				.Spec = { 5, 1.05f, .25f, .4f, 0.f, 0.f, .21f, 2.8f, false, 0.f, { 1.13f, .96f, .433f, .26f, .767f } }, .Reserve = 40,
				.Bullet = Table::LongBullet, .Spread = Table::MatchScoped,
				.AimPace = .4f, .Kick = { 80.f, 100.f, -50.f, 55.f, 500.f }, .AimedKick = { 10.f, 65.f, -50.f, 55.f, 500.f }
			}
		},
		{
			.Slot = FieldWeapon::Falcon, .Label = "FALCON", .Type = "AUTOMATIC", .Model = TEXT("Falcon"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 19.f, .MagazineZ = -13.1f,
			.Standard = {
				.Spec = { 30, .092f, .26f, .26f, 2.5f, 3.25f, .69f, .95f, true }, .Reserve = 120,
				.Bullet = { 42., 34., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Rifle
			},
			.Match = {
				.Spec = { 30, .085f, .25f, .25f, 2.5f, 3.25f, .66f, .80f, true, 1.5f }, .Reserve = 180,
				.Bullet = Table::MatchHeavy, .Spread = Table::MatchRifle,
				.AimPace = .4f, .Kick = { -30.f, 60.f, -60.f, 60.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Heron, .Label = "HERON", .Type = "BURST", .Model = TEXT("Heron"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 11.1f, .MagazineZ = -9.7f,
			.Standard = {
				.Spec = { .Capacity = 30, .Interval = .065f, .AimIn = .25f, .AimOut = .25f, .Reload = 2.f, .EmptyReload = 2.4f,
					.Zoom = .69f, .Rise = .62f, .bAutomatic = false, .Burst = 3, .Pause = .2f }, .Reserve = 120,
				.Bullet = { 40., 32., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Rifle
			},
			.Match = {
				.Spec = { .Capacity = 30, .Interval = .065f, .AimIn = .25f, .AimOut = .25f, .Reload = 2.f, .EmptyReload = 2.365f,
					.Zoom = .66f, .Rise = .65f, .bAutomatic = false, .Load = 1.5f, .Burst = 3, .Pause = .2f }, .Reserve = 180,
				.Bullet = Table::MatchHeavy, .Spread = Table::MatchRifle,
				.AimPace = .4f, .Kick = { -30.f, 60.f, -45.f, 45.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Swift, .Label = "SWIFT", .Type = "SMG", .Model = TEXT("Swift"),
			.StandIn = FieldWeapon::Shrike, .MagazineX = 17.1f, .MagazineZ = -10.1f,
			.Standard = {
				.Spec = { 30, .075f, .18f, .2f, 2.1f, 2.7f, .76f, .58f, true }, .Reserve = 120,
				.Bullet = { 28., 16., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact
			},
			.Match = {
				.Spec = { 30, .075f, .2f, .2f, 2.33f, 3.3f, .72f, .60f, true, 1.77f }, .Reserve = 180,
				.Bullet = Table::MatchCompact, .Spread = { {2.f, 1.75f, 1.5f}, {5.f, 4.5f, 4.f}, .52f, 4.f, 4.f, 0.f },
				.AimPace = .8f, .Kick = { -30.f, 70.f, -70.f, 80.f, 1700.f }
			}
		},
		{
			.Slot = FieldWeapon::Wren, .Label = "WREN", .Type = "PISTOL", .Model = TEXT("Wren"),
			.StandIn = FieldWeapon::Harrier, .Action = EAction::Pistol,
			.Standard = {
				.Spec = { 15, .13f, .13f, .15f, 1.4f, 1.7f, .83f, .80f, false }, .Reserve = 60,
				.Bullet = { 22., 13., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Sidearm
			},
			.Match = {
				.Spec = { 15, .1f, .1f, .1f, 1.63f, 1.917f, .84f, .80f, false, 1.2f }, .Reserve = 90,
				.Bullet = { 40., 20., 635., 1270., { 1.4, 1., 1., 1., 1. } },
				.Spread = { {3.f, 2.5f, 2.f}, {6.f, 5.f, 4.f}, 1.f, 4.5f, 4.f, 0.f },
				.AimPace = .8f, .Kick = { 15.f, 35.f, -25.f, 25.f, 750.f }
			}
		},
		{
			.Slot = FieldWeapon::Raven, .Label = "RAVEN", .Type = "AUTOMATIC", .Model = TEXT("Raven"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 18.f, .MagazineZ = -14.f,
			.Standard = {
				.Spec = { 30, .115f, .28f, .28f, 2.75f, 3.5f, .69f, 1.05f, true }, .Reserve = 120,
				.Bullet = { 46., 35., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Rifle
			},
			.Match = {
				.Spec = { 30, .1f, .25f, .25f, 2.75f, 3.5f, .66f, .95f, true, 1.5f }, .Reserve = 180,
				.Bullet = Table::MatchHeavy, .Spread = Table::MatchRifle,
				.AimPace = .4f, .Kick = { -40.f, 80.f, -70.f, 70.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Sparrow, .Label = "SPARROW", .Type = "SMG", .Model = TEXT("Sparrow"),
			.StandIn = FieldWeapon::Shrike, .MagazineX = 28.4f, .MagazineZ = -16.5f,
			.Standard = {
				.Spec = { 32, .12f, .19f, .2f, 2.2f, 2.8f, .76f, .72f, true }, .Reserve = 128,
				.Bullet = { 32., 20., 1200., 3200., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact
			}
		},
		{
			.Slot = FieldWeapon::Magpie, .Label = "MAGPIE", .Type = "SEMI-AUTO", .Model = TEXT("Magpie"),
			.StandIn = FieldWeapon::Alder, .Action = EAction::Bolt,
			.Standard = {
				.Spec = { 8, .17f, .25f, .26f, 2.f, 2.f, .60f, 1.6f, false }, .Reserve = 64,
				.Bullet = { 55., 50., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::LongRifle
			}
		},
		{
			.Slot = FieldWeapon::Rook, .Label = "ROOK", .Type = "SMG", .Model = TEXT("Rook"),
			.StandIn = FieldWeapon::Shrike, .MagazineX = 10.3f, .MagazineZ = -14.8f,
			.Standard = {
				.Spec = { 20, .086f, .19f, .21f, 2.1f, 2.7f, .76f, .80f, true }, .Reserve = 120,
				.Bullet = { 30., 17., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact
			}
		},
		{
			.Slot = FieldWeapon::Bittern, .Label = "BITTERN", .Type = "SMG", .Model = TEXT("Bittern"),
			.StandIn = FieldWeapon::Shrike, .MagazineX = 22.9f, .MagazineZ = -9.3f,
			.Standard = {
				.Spec = { 71, .067f, .24f, .24f, 3.2f, 3.7f, .76f, .60f, true }, .Reserve = 284,
				.Bullet = { 20., 12., 900., 2500., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Loose
			}
		},
		{
			.Slot = FieldWeapon::Finch, .Label = "FINCH", .Type = "PISTOL", .Model = TEXT("Finch"),
			.StandIn = FieldWeapon::Harrier, .Action = EAction::Pistol,
			.Standard = {
				.Spec = { 8, .14f, .14f, .16f, 1.4f, 1.7f, .83f, .90f, false }, .Reserve = 48,
				.Bullet = { 28., 15., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Sidearm
			}
		}
	};

	inline constexpr int32 WeaponCount = UE_ARRAY_COUNT(Weapons);
	inline constexpr int32 Unarmed = WeaponCount;
	constexpr bool IsWeapon(int32 Slot) { return Slot >= 0 && Slot < WeaponCount; }

	constexpr bool IsTableSorted()
	{
		for (int32 Slot = 0; Slot < WeaponCount; ++Slot)
		{
			const int32 StandIn = Weapons[Slot].StandIn;
			if (Weapons[Slot].Slot != Slot || StandIn < 0 || StandIn > FieldWeapon::AlderScoped ||
				Weapons[StandIn].StandIn != StandIn || Weapons[StandIn].bScope != Weapons[Slot].bScope ||
				(Weapons[Slot].ScopePart != nullptr) != (Weapons[Slot].ScopeAxis > 0.f) ||
				(Weapons[Slot].ScopePart && !Weapons[Slot].bScope)) return false;
		}
		return true;
	}
	static_assert(IsTableSorted(), "Each row stands at its own slot and borrows from one of the first six weapons.");

	constexpr const FWeapon& Weapon(int32 Slot) { return Weapons[IsWeapon(Slot) ? Slot : 0]; }
	constexpr const FRules& Rules(int32 Slot, bool bProMod = false)
	{
		return bProMod && Weapon(Slot).Match.Spec.Capacity > 0 ? Weapon(Slot).Match : Weapon(Slot).Standard;
	}
	constexpr const FWeaponSpec& Spec(int32 Slot, bool bProMod = false) { return Rules(Slot, bProMod).Spec; }
	constexpr const FSpread& Spread(int32 Slot, bool bProMod) { return Rules(Slot, bProMod).Spread; }
	/** ProMod only. */
	constexpr const FKick& Kick(int32 Slot, bool bAimed)
	{
		const FRules& Match = Rules(Slot, true);
		return bAimed && Match.AimedKick.Brake > 0.f ? Match.AimedKick : Match.Kick;
	}
	constexpr int32 Reserve(int32 Slot, bool bProMod = false) { return IsWeapon(Slot) ? Rules(Slot, bProMod).Reserve : 0; }
	constexpr const char* Label(int32 Slot) { return IsWeapon(Slot) ? Weapon(Slot).Label : "UNARMED"; }
	constexpr bool HasScope(int32 Slot) { return IsWeapon(Slot) && Weapon(Slot).bScope; }
	constexpr bool IsSidearm(int32 Slot) { return IsWeapon(Slot) && Weapon(Slot).Action == EAction::Pistol; }
	constexpr bool Cycles(int32 Slot) { return IsWeapon(Slot) && Weapon(Slot).Cycle > 0.f; }
	constexpr float CycleSeconds(int32 Slot, bool bProMod = false)
	{
		if (!Cycles(Slot)) return 0.f;
		return bProMod ? Spec(Slot, true).Interval : Weapon(Slot).Cycle;
	}

	/** The ProMod classes in the order of the menu: Assault, Spec Ops, Demolitions and Sniper. The first weapon is the default. */
	inline constexpr int32 ClassWeapons[][4] = {
		{ FieldWeapon::Falcon, FieldWeapon::Kestrel, FieldWeapon::Heron, FieldWeapon::Raven },
		{ FieldWeapon::Shrike, FieldWeapon::Swift, INDEX_NONE, INDEX_NONE },
		{ FieldWeapon::Osprey, INDEX_NONE, INDEX_NONE, INDEX_NONE },
		{ FieldWeapon::Merlin, INDEX_NONE, INDEX_NONE, INDEX_NONE }
	};
	inline constexpr int32 ClassSidearms[] = { FieldWeapon::Harrier, FieldWeapon::Wren };
	inline constexpr int32 ClassCount = UE_ARRAY_COUNT(ClassWeapons);
	constexpr int32 ClassWeapon(int32 Id) { return Id >= 0 && Id < ClassCount ? ClassWeapons[Id][0] : INDEX_NONE; }
	constexpr bool IsClassWeapon(int32 Id, int32 Slot)
	{
		if (Id < 0 || Id >= ClassCount || !IsWeapon(Slot)) return false;
		for (const int32 Choice : ClassWeapons[Id])
		{
			if (Choice == Slot) return true;
		}
		return false;
	}
	constexpr bool IsClassSidearm(int32 Slot)
	{
		for (const int32 Choice : ClassSidearms)
		{
			if (Choice == Slot) return true;
		}
		return false;
	}
}
