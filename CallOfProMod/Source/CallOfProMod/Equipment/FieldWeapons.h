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
	inline constexpr int32 Egret = 17;
	inline constexpr int32 Ibis = 18;
	inline constexpr int32 Petrel = 19;
	inline constexpr int32 Martin = 20;
	inline constexpr int32 Dove = 21;
	inline constexpr int32 Jay = 22;
	inline constexpr int32 Siskin = 23;
	inline constexpr int32 Buzzard = 24;
	inline constexpr int32 Linnet = 25;
	inline constexpr int32 Condor = 26;
	inline constexpr int32 Twite = 27;
	inline constexpr int32 Dipper = 28;
	inline constexpr int32 Nightjar = 29;
	inline constexpr int32 Grouse = 30;
	inline constexpr int32 Ptarmigan = 31;
	inline constexpr int32 Cormorant = 32;
	inline constexpr int32 Bustard = 33;
	inline constexpr int32 Crane = 34;
	inline constexpr int32 Curlew = 35;
	inline constexpr int32 Goshawk = 36;
	inline constexpr int32 Lark = 37;
	inline constexpr int32 Plover = 38;
	inline constexpr int32 Starling = 39;
	inline constexpr int32 Tern = 40;
	inline constexpr int32 Lapwing = 41;
	inline constexpr int32 Pipit = 42;
	inline constexpr int32 Gannet = 43;
	inline constexpr int32 Dunlin = 44;
	inline constexpr int32 Puffin = 45;
	inline constexpr int32 Stint = 46;
	inline constexpr int32 LarkScoped = 47;
	inline constexpr int32 PloverScoped = 48;
	inline constexpr int32 GoshawkScoped = 49;
}

/** One row per weapon. docs/match/Weapons.md explains how to add one and where the values come from. */
namespace FieldTuning
{
	// Most valuable first. Only ProMod treats the stomach differently from the chest.
	enum class EZone : uint8 { Head, Neck, Torso, Stomach, Limb };

	/** How the hands work the weapon. It decides the reload and which part moves. */
	enum class EAction : uint8 { Magazine, Bolt, Pump, Pistol };

	/** The side on which the magazine sits and comes out. Fixed is the cylinder of a revolver. */
	enum class EFeed : uint8 { Below, Above, Left, Fixed };

	/** A weapon loaded round by round: an opening with the first round, a turn for each next round and a closing part. */
	struct FRounds
	{
		float Open = 0.f;
		float OpenLoad = 0.f;
		float Each = 0.f;
		float EachLoad = 0.f;
		float Close = 0.f;

		constexpr float Seconds(int32 Count) const { return Open + (Count - 1) * Each + Close; }
		/** The moment a round is in, counted from zero. */
		constexpr float LoadedAt(int32 Index) const { return Index ? Open + (Index - 1) * Each + EachLoad : OpenLoad; }
		/** How many rounds go in when the loading stops after the one in hand. */
		constexpr int32 InHand(float Age) const { return Age < Open ? 1 : 2 + int32((Age - Open) / Each); }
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
		float Rise; // How far a shot knocks the weapon in the hands. FKick turns the view.
		bool bAutomatic;
		// The magazine counts from this moment in the reload. At zero it counts at the end.
		float Load = 0.f;
		FRounds Rounds = {};
		// Rounds per pull of a burst weapon and the wait after the last one.
		int32 Burst = 0;
		float Pause = 0.f;
		// The same moment when the reload began empty. At zero it equals Load.
		float EmptyLoad = 0.f;

		constexpr bool LoadsRounds() const { return Rounds.Each > 0.f; }
		/** Count is the number of single rounds. A magazine ignores it. */
		constexpr float ReloadSeconds(bool bEmpty, int32 Count = 1) const
		{
			return LoadsRounds() ? Rounds.Seconds(Count) : bEmpty ? EmptyReload : Reload;
		}
		constexpr float LoadSeconds(bool bEmpty, int32 Index = 0) const
		{
			return LoadsRounds() ? Rounds.LoadedAt(Index) : bEmpty && EmptyLoad > 0.f ? EmptyLoad : Load;
		}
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
		// ProMod only: the share of the walking speed behind raised sights.
		float AimPace = 1.f;
		// Left out in the standard rules when the ProMod kick fits both. A slower gun needs a softer brake, or the sights
		// are back in place before its next shot.
		FKick Kick = {};
		FKick AimedKick = {}; // Without a brake it is the same as Kick.
	};

	struct FWeapon
	{
		int32 Slot;
		const char* Label;
		const char* Type;
		const TCHAR* Model; // /Game/ProMod/Weapons/Field/SKM_<Model>
		// Share of FieldTuning::Closer. Below one for a weapon with large parts near the eye or an arm that crosses the
		// view in its reload. Such a weapon moves back to the place in the clips while it is reloaded.
		float Close = 1.f;
		// One of the first six. It lends its sounds, and its model until the own one is imported.
		int32 StandIn;
		EAction Action = EAction::Magazine;
		EFeed Feed = EFeed::Below;
		bool bScope = false;
		// /Game/ProMod/Weapons/Field/SM_<ScopePart>, placed at the grip, and the height of its axis. Left out when the
		// scope belongs to the model. Then the sight bone lies on the axis.
		const TCHAR* ScopePart = nullptr;
		float ScopeAxis = 0.f;
		int32 Pellets = 1;
		float Cycle = 0.f; // Seconds for the bolt or pump in the standard rules.
		// Where the hand takes the magazine: its underside, or its left side when it sits above. Centimetres from the
		// grip, forward, right and up.
		float MagazineX = 10.6f;
		float MagazineY = 0.f;
		float MagazineZ = -15.7f;
		// Centimetres that the owner holds the weapon further to the right and lower until it is aimed or reloaded.
		// For a magazine or sight that stands in the view.
		float CarryRight = 0.f;
		float CarryDown = 0.f;
		// Centimetres lower while sprinting, half of it while walking. For a part that would stand in the middle of the
		// view. Below zero for a weapon that hangs too low.
		float RunDown = 0.f;
		FRules Standard = {};
		FRules Match = {}; // Left out for weapons that no ProMod class carries.
	};

	namespace Table
	{
		// The bolt of the Alder keeps its original 31 frames.
		inline constexpr float AlderCycle = 31.f / 30.f;
		// Rifles with a scope over the bolt have no room for a clip.
		inline constexpr FRounds SingleRounds{ 1.1333f, .96f, .4667f, .3f, .7667f };

		// Rifle, Compact, Sidearm and Scoped are the hip cones of ProMod 2.20. The others are estimates around them.
		inline constexpr FSpread Rifle{ {3.f, 2.5f, 2.f}, {7.f, 6.f, 5.f}, .6f, 5.f, 4.f, 0.f };
		inline constexpr FSpread Compact{ {2.f, 1.75f, 1.5f}, {5.f, 4.5f, 4.f}, .6f, 5.f, 4.f, 0.f };
		inline constexpr FSpread Loose{ {2.8f, 2.5f, 2.2f}, {6.f, 5.3f, 4.7f}, .5f, 5.f, 4.f, 0.f };
		inline constexpr FSpread Sidearm{ {3.f, 2.5f, 2.f}, {6.f, 5.f, 4.f}, 1.f, 4.5f, 4.f, 0.f };
		inline constexpr FSpread LongRifle{ {3.6f, 3.2f, 2.8f}, {7.f, 6.2f, 5.6f}, 1.f, 4.5f, 4.f, 0.f };
		inline constexpr FSpread Heavy{ {4.f, 3.5f, 3.f}, {8.f, 7.f, 6.f}, .5f, 5.f, 4.f, 0.f };
		inline constexpr FSpread Scoped{ {3.8f, 3.4f, 3.f}, {8.f, 7.f, 6.5f}, 1.f, 5.f, 4.f, 0.f };
		inline constexpr FKick BoltKick{ 60.f, 90.f, -50.f, 50.f, 600.f };
		inline constexpr FKick BoltAimedKick{ 25.f, 70.f, -50.f, 50.f, 600.f };
		// The Osprey keeps its fixed ring of pellets.
		inline constexpr FSpread Ring{ {0.f, 0.f, 0.f}, {0.f, 0.f, 0.f}, 0.f, 0.f, 4.f, 0.f };
		inline constexpr FBullet LongBullet{ 70., 70., 10160., 12700., { 4.5, 4.5, 4.5, 4.5, 1. } };
		// Scoped self-loaders: lethal to the head and neck, two shots to the chest.
		inline constexpr FBullet MarksmanBullet{ 62., 56., 6350., 10160., { 1.8, 1.3, 1., 1., .8 } };

		// ProMod 2.20.
		inline constexpr FSpread MatchScoped{ {3.8f, 3.4f, 3.f}, {8.f, 7.f, 6.5f}, 1.f, 5.f, 5.f, 0.f };
		inline constexpr FBullet MatchHeavy{ 40., 30., 3810., 5080., { 1.4, 1., 1., 1., 1. } };
		inline constexpr FBullet MatchLight{ 30., 20., 3810., 5080., { 1.4, 1., 1., 1., 1. } };
		inline constexpr FBullet MatchCompact{ 50., 5., 2.54, 3810., { 1.4, 1.4, 1.4, 1.2, 1. } };
	}

	inline constexpr FWeapon Weapons[] = {
		{
			.Slot = FieldWeapon::Kestrel, .Label = "KESTREL", .Type = "AUTOMATIC", .Model = TEXT("Kestrel"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 13.2f, .MagazineZ = -11.f,
			.Standard = {
				.Spec = { 30, .085f, .25f, .25f, 2.5f, 3.25f, .69f, .80f, true }, .Reserve = 120,
				.Bullet = { 40., 30., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Rifle,
				.Kick = { -30.f, 50.f, -40.f, 40.f, 1230.f }
			},
			.Match = {
				.Spec = { 30, .07f, .25f, .25f, 2.03f, 2.36f, .66f, .70f, true, 1.5f }, .Reserve = 180,
				.Bullet = Table::MatchLight, .Spread = Table::Rifle,
				.AimPace = .4f, .Kick = { -30.f, 50.f, -40.f, 40.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Alder, .Label = "ALDER", .Type = "IRON SIGHTS", .Model = TEXT("Alder"),
			.StandIn = FieldWeapon::Alder, .Action = EAction::Bolt, .Cycle = Table::AlderCycle,
			.Standard = {
				.Spec = { 5, Table::AlderCycle, .25f, .40f, 2.4f, 2.4f, .53f, 2.2f, false, 1.3f },
				.Reserve = 30, .Bullet = Table::LongBullet, .Spread = Table::LongRifle,
				.Kick = Table::BoltKick, .AimedKick = Table::BoltAimedKick
			}
		},
		{
			.Slot = FieldWeapon::Harrier, .Label = "HARRIER", .Type = "PISTOL", .Model = TEXT("Harrier"),
			.StandIn = FieldWeapon::Harrier, .Action = EAction::Pistol,
			.Standard = {
				.Spec = { 12, .155f, .14f, .16f, 1.35f, 1.65f, .83f, 1.05f, false }, .Reserve = 48,
				.Bullet = { 26., 16., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = { {2.f, 1.5f, 1.f}, {4.f, 3.f, 2.f}, 1.f, 4.5f, 4.f, 0.f }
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
			.StandIn = FieldWeapon::Shrike, .MagazineX = 15.1f, .MagazineZ = -12.f,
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
			.bScope = true, .ScopePart = TEXT("AlderScope"), .ScopeAxis = 15.2f, .Cycle = Table::AlderCycle,
			.Standard = {
				.Spec = { 5, Table::AlderCycle, .34f, .28f, 0.f, 0.f, .22f, 2.8f, false, 0.f, Table::SingleRounds },
				.Reserve = 30, .Bullet = Table::LongBullet, .Spread = Table::Scoped,
				.Kick = Table::BoltKick, .AimedKick = Table::BoltAimedKick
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
				.Bullet = { 42., 34., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Rifle,
				.Kick = { -30.f, 60.f, -60.f, 60.f, 1380.f }
			},
			.Match = {
				.Spec = { 30, .085f, .25f, .25f, 2.5f, 3.25f, .66f, .80f, true, 1.5f }, .Reserve = 180,
				.Bullet = Table::MatchHeavy, .Spread = Table::Rifle,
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
				.Bullet = Table::MatchHeavy, .Spread = Table::Rifle,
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
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 19.2f, .MagazineZ = -19.6f,
			.Standard = {
				.Spec = { .Capacity = 30, .Interval = .115f, .AimIn = .28f, .AimOut = .28f, .Reload = 2.75f, .EmptyReload = 3.5f,
					.Zoom = .69f, .Rise = 1.05f, .bAutomatic = true, .Load = 1.95f, .EmptyLoad = 2.f }, .Reserve = 120,
				.Bullet = { 46., 35., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Rifle
			},
			.Match = {
				.Spec = { 30, .1f, .25f, .25f, 2.75f, 3.5f, .66f, .95f, true, 1.5f }, .Reserve = 180,
				.Bullet = Table::MatchHeavy, .Spread = Table::Rifle,
				.AimPace = .4f, .Kick = { -40.f, 80.f, -70.f, 70.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Sparrow, .Label = "SPARROW", .Type = "SMG", .Model = TEXT("Sparrow"),
			.StandIn = FieldWeapon::Shrike, .MagazineX = 29.6f, .MagazineZ = -16.f,
			.Standard = {
				.Spec = { 32, .12f, .19f, .2f, 2.3f, 3.f, .76f, .72f, true, 1.5f }, .Reserve = 128,
				.Bullet = { 32., 20., 1200., 3200., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact,
				.Kick = { -10.f, 60.f, -45.f, 45.f, 1100.f }
			}
		},
		{
			.Slot = FieldWeapon::Magpie, .Label = "MAGPIE", .Type = "SEMI-AUTO", .Model = TEXT("Magpie"),
			.StandIn = FieldWeapon::Alder, .Action = EAction::Bolt,
			.Standard = {
				// A clip with rounds left has to come out first.
				.Spec = { .Capacity = 8, .Interval = .17f, .AimIn = .25f, .AimOut = .26f, .Reload = 3.1f, .EmptyReload = 2.4f,
					.Zoom = .60f, .Rise = 1.6f, .bAutomatic = false, .Load = 1.8f, .EmptyLoad = 1.15f }, .Reserve = 64,
				.Bullet = { 55., 50., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::LongRifle,
				.Kick = { 45.f, 80.f, -40.f, 40.f, 1100.f }
			}
		},
		{
			.Slot = FieldWeapon::Rook, .Label = "ROOK", .Type = "SMG", .Model = TEXT("Rook"), .Close = .3f,
			.StandIn = FieldWeapon::Shrike, .MagazineX = 10.3f, .MagazineZ = -14.8f,
			.Standard = {
				.Spec = { 30, .086f, .19f, .21f, 2.3f, 3.f, .76f, .80f, true, 1.5f }, .Reserve = 120,
				.Bullet = { 30., 17., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact,
				.Kick = { -20.f, 65.f, -50.f, 50.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Bittern, .Label = "BITTERN", .Type = "SMG", .Model = TEXT("Bittern"),
			.StandIn = FieldWeapon::Shrike, .MagazineX = 22.9f, .MagazineZ = -9.3f,
			.Standard = {
				.Spec = { .Capacity = 71, .Interval = .067f, .AimIn = .24f, .AimOut = .24f, .Reload = 3.2f, .EmptyReload = 3.8f,
					.Zoom = .76f, .Rise = .60f, .bAutomatic = true, .Load = 2.4f, .EmptyLoad = 2.3f }, .Reserve = 284,
				.Bullet = { 20., 12., 900., 2500., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Loose,
				.Kick = { -20.f, 55.f, -60.f, 60.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Finch, .Label = "FINCH", .Type = "PISTOL", .Model = TEXT("Finch"),
			.StandIn = FieldWeapon::Harrier, .Action = EAction::Pistol,
			.Standard = {
				.Spec = { 8, .14f, .14f, .16f, 1.8f, 2.45f, .83f, .90f, false, 1.15f }, .Reserve = 48,
				.Bullet = { 28., 15., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Sidearm,
				.Kick = { 20.f, 40.f, -30.f, 30.f, 1000.f }
			}
		},
		{
			.Slot = FieldWeapon::Egret, .Label = "EGRET", .Type = "SEMI-AUTO", .Model = TEXT("Egret"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 16.f, .MagazineZ = -6.7f,
			.Standard = {
				.Spec = { 20, .12f, .27f, .27f, 2.7f, 3.4f, .66f, 1.25f, false }, .Reserve = 100,
				.Bullet = { 48., 40., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Rifle
			},
			.Match = {
				.Spec = { 20, .1f, .25f, .25f, 2.75f, 3.75f, .66f, 1.1f, false, 1.5f }, .Reserve = 120,
				.Bullet = Table::MatchHeavy, .Spread = Table::Rifle,
				.AimPace = .4f, .Kick = { -30.f, 60.f, -50.f, 50.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Ibis, .Label = "IBIS", .Type = "AUTOMATIC", .Model = TEXT("Ibis"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 14.2f, .MagazineZ = -10.3f,
			.Standard = {
				.Spec = { 30, .08f, .22f, .23f, 2.2f, 3.f, .69f, .74f, true }, .Reserve = 120,
				.Bullet = { 37., 27., 3500., 4800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Rifle
			},
			.Match = {
				.Spec = { 30, .08f, .25f, .25f, 2.1f, 2.967f, .66f, .74f, true, 1.5f }, .Reserve = 180,
				.Bullet = Table::MatchLight, .Spread = Table::Rifle,
				.AimPace = .4f, .Kick = { -30.f, 60.f, -50.f, 50.f, 1500.f }
			}
		},
		{
			.Slot = FieldWeapon::Petrel, .Label = "PETREL", .Type = "SMG", .Model = TEXT("Petrel"), .Close = .5f,
			.StandIn = FieldWeapon::Shrike, .Feed = EFeed::Above, .MagazineX = 4.f, .MagazineY = -3.6f, .MagazineZ = 8.6f,
			.Standard = {
				.Spec = { 50, .067f, .19f, .2f, 2.4f, 3.f, .76f, .55f, true }, .Reserve = 150,
				.Bullet = { 22., 12., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact,
				.Kick = { -30.f, 60.f, -50.f, 50.f, 1600.f }
			}
		},
		{
			.Slot = FieldWeapon::Martin, .Label = "MARTIN", .Type = "PISTOL", .Model = TEXT("Martin"),
			.StandIn = FieldWeapon::Harrier, .Action = EAction::Pistol,
			.Standard = {
				.Spec = { 12, .14f, .14f, .16f, 1.4f, 1.7f, .83f, .92f, false }, .Reserve = 48,
				.Bullet = { 28., 16., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Sidearm
			},
			.Match = {
				.Spec = { 12, .1f, .2f, .2f, 1.625f, 1.917f, .84f, .92f, false, 1.2f }, .Reserve = 72,
				.Bullet = { 40., 20., 1143., 2540., { 1.4, 1., 1., 1., 1. } }, .Spread = { {3.f, 2.5f, 2.f}, {8.f, 8.f, 8.f}, 1.f, 4.5f, 4.f, 0.f },
				.AimPace = .8f, .Kick = { 25.f, 45.f, -35.f, 35.f, 1000.f }
			}
		},
		{
			.Slot = FieldWeapon::Dove, .Label = "DOVE", .Type = "PISTOL", .Model = TEXT("Dove"),
			.StandIn = FieldWeapon::Harrier, .Action = EAction::Pistol,
			.Standard = {
				.Spec = { 7, .15f, .13f, .15f, 1.4f, 1.7f, .83f, 1.f, false }, .Reserve = 42,
				.Bullet = { 32., 17., 900., 2400., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Sidearm
			},
			.Match = {
				.Spec = { 8, .1f, .15f, .15f, 1.63f, 1.917f, .84f, 1.f, false, 1.2f }, .Reserve = 64,
				.Bullet = { 40., 20., 889., 2286., { 1.4, 1., 1., 1., 1. } }, .Spread = { {3.f, 2.5f, 2.f}, {6.f, 5.f, 4.f}, 1.f, 4.5f, 4.f, 0.f },
				.AimPace = .8f, .Kick = { 25.f, 45.f, -35.f, 35.f, 1100.f }
			}
		},
		{
			.Slot = FieldWeapon::Jay, .Label = "JAY", .Type = "SEMI-AUTO", .Model = TEXT("Jay"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 17.2f, .MagazineZ = -7.9f,
			.Standard = {
				.Spec = { 20, .15f, .27f, .27f, 2.5f, 3.1f, .66f, 1.45f, false }, .Reserve = 100,
				.Bullet = { 54., 46., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::LongRifle
			},
			.Match = {
				.Spec = { 20, .1f, .25f, .25f, 2.5f, 3.06f, .66f, 1.4f, false, 1.5f }, .Reserve = 120,
				.Bullet = { 50., 40., 3810., 5080., { 1.5, 1.5, 1., 1., 1. } }, .Spread = { {3.f, 2.5f, 2.f}, {7.f, 6.f, 5.f}, 1.f, 5.f, 5.f, 0.f },
				.AimPace = .4f, .Kick = { 40.f, 80.f, -40.f, 40.f, 1200.f }
			}
		},
		{
			.Slot = FieldWeapon::Siskin, .Label = "SISKIN", .Type = "SCOPED SEMI", .Model = TEXT("Siskin"),
			.StandIn = FieldWeapon::AlderScoped, .bScope = true, .MagazineX = 16.8f, .MagazineZ = -1.9f,
			.Standard = {
				.Spec = { 10, .28f, .32f, .28f, 2.6f, 3.2f, .22f, 1.9f, false }, .Reserve = 40,
				.Bullet = Table::MarksmanBullet, .Spread = Table::Scoped,
				.Kick = { 30.f, 80.f, -50.f, 55.f, 700.f }
			}
		},
		{
			.Slot = FieldWeapon::Buzzard, .Label = "BUZZARD", .Type = "SCOPED SEMI", .Model = TEXT("Buzzard"),
			.StandIn = FieldWeapon::AlderScoped, .bScope = true, .MagazineX = 16.1f, .MagazineZ = -3.7f,
			.Standard = {
				.Spec = { 10, .26f, .33f, .28f, 2.7f, 3.3f, .22f, 2.1f, false }, .Reserve = 40,
				.Bullet = Table::MarksmanBullet, .Spread = Table::Scoped,
				.Kick = { 40.f, 85.f, -60.f, 60.f, 700.f }
			}
		},
		{
			.Slot = FieldWeapon::Linnet, .Label = "LINNET", .Type = "SCOPED BOLT", .Model = TEXT("Linnet"),
			.StandIn = FieldWeapon::AlderScoped, .Action = EAction::Bolt, .bScope = true, .Cycle = 1.1f,
			.Standard = {
				.Spec = { 4, 1.1f, .34f, .28f, 2.6f, 2.6f, .22f, 2.7f, false }, .Reserve = 28,
				.Bullet = Table::LongBullet, .Spread = Table::Scoped
			},
			.Match = {
				.Spec = { 4, 1.05f, .25f, .4f, 0.f, 0.f, .21f, 2.8f, false, 0.f, { 1.13f, .96f, .433f, .26f, .767f } }, .Reserve = 32,
				.Bullet = Table::LongBullet, .Spread = { {3.8f, 3.4f, 3.f}, {8.f, 7.f, 6.5f}, .6f, 5.f, 4.f, 0.f },
				.AimPace = .4f, .Kick = { 80.f, 100.f, 50.f, 55.f, 500.f }, .AimedKick = { 30.f, 85.f, -70.f, 75.f, 500.f }
			}
		},
		{
			.Slot = FieldWeapon::Condor, .Label = "CONDOR", .Type = "SCOPED SEMI", .Model = TEXT("Condor"),
			.StandIn = FieldWeapon::AlderScoped, .bScope = true, .MagazineX = 10.f, .MagazineZ = -6.4f,
			.Standard = {
				.Spec = { 10, .7f, .42f, .34f, 3.4f, 4.f, .22f, 3.6f, false }, .Reserve = 30,
				.Bullet = Table::LongBullet, .Spread = Table::Scoped,
				.Kick = { 55.f, 90.f, -60.f, 60.f, 500.f }
			}
		},
		{
			.Slot = FieldWeapon::Twite, .Label = "TWITE", .Type = "SMG", .Model = TEXT("Twite"),
			.StandIn = FieldWeapon::Shrike, .MagazineX = 13.1f, .MagazineZ = -4.3f,
			.Standard = {
				.Spec = { 20, .07f, .15f, .17f, 1.8f, 2.2f, .8f, .5f, true }, .Reserve = 120,
				.Bullet = { 26., 13., 800., 2200., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact,
				.Kick = { -30.f, 65.f, -65.f, 65.f, 1600.f }
			}
		},
		{
			.Slot = FieldWeapon::Dipper, .Label = "DIPPER", .Type = "SMG", .Model = TEXT("Dipper"), .Close = .55f,
			.StandIn = FieldWeapon::Shrike, .MagazineX = .3f, .MagazineZ = -9.f,
			.Standard = {
				.Spec = { 32, .063f, .16f, .18f, 1.9f, 2.4f, .78f, .66f, true }, .Reserve = 128,
				.Bullet = { 22., 12., 800., 2200., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact
			},
			.Match = {
				.Spec = { 32, .063f, .2f, .2f, 2.4f, 3.5f, .72f, .66f, true, 2.2f }, .Reserve = 192,
				.Bullet = { 30., 20., 1905., 2540., { 1.4, 1., 1., 1., 1. } }, .Spread = { {2.f, 1.75f, 1.5f}, {5.f, 4.5f, 4.f}, .52f, 4.f, 4.f, 0.f },
				.AimPace = .8f, .Kick = { -50.f, 80.f, -75.f, 75.f, 1600.f }
			}
		},
		{
			.Slot = FieldWeapon::Nightjar, .Label = "NIGHTJAR", .Type = "SHOTGUN", .Model = TEXT("Nightjar"),
			.StandIn = FieldWeapon::Osprey, .Action = EAction::Pump, .Pellets = 8,
			.Standard = {
				.Spec = { 4, .26f, .23f, .24f, 2.6f, 2.6f, .8f, 2.2f, false }, .Reserve = 24,
				.Bullet = { 9., 0., 700., 2200., { 1., 1., 1., 1., 1. } }, .Spread = Table::Ring
			},
			.Match = {
				.Spec = { 4, .2f, .2f, .2f, 0.f, 0.f, .72f, 2.2f, false, 0.f, { 1.f, .6f, .567f, .25f, .36f } }, .Reserve = 40,
				.Bullet = { 30., 10., 762., 1524., { 1., 1., 1., 1., 1. } }, .Spread = { {5.f, 5.f, 5.f}, {5.f, 5.f, 5.f}, 0.f, .1f, 5.f, 5.5f },
				.AimPace = .4f, .Kick = { 85.f, 95.f, -45.f, 45.f, 1000.f }
			}
		},
		{
			.Slot = FieldWeapon::Grouse, .Label = "GROUSE", .Type = "MACHINE GUN", .Model = TEXT("Grouse"), .Close = .5f,
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 13.1f, .MagazineZ = -12.2f, .RunDown = 3.f,
			.Standard = {
				.Spec = { 100, .07f, .4f, .36f, 6.f, 6.6f, .72f, .78f, true }, .Reserve = 200,
				.Bullet = { 36., 28., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Heavy,
				.Kick = { -30.f, 60.f, -60.f, 60.f, 1400.f }
			}
		},
		{
			.Slot = FieldWeapon::Ptarmigan, .Label = "PTARMIGAN", .Type = "MACHINE GUN", .Model = TEXT("Ptarmigan"), .Close = .5f,
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 20.1f, .MagazineZ = -11.f,
			.Standard = {
				.Spec = { 100, .085f, .38f, .35f, 5.6f, 6.2f, .72f, .88f, true }, .Reserve = 200,
				.Bullet = { 40., 32., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Heavy,
				.Kick = { -30.f, 65.f, -60.f, 60.f, 1400.f }
			}
		},
		{
			.Slot = FieldWeapon::Cormorant, .Label = "CORMORANT", .Type = "MACHINE GUN", .Model = TEXT("Cormorant"), .Close = .6f,
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 3.7f, .MagazineY = -8.8f, .MagazineZ = .2f,
			.Standard = {
				.Spec = { 100, .108f, .42f, .38f, 6.4f, 7.f, .72f, 1.f, true }, .Reserve = 200,
				.Bullet = { 46., 38., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Heavy,
				.Kick = { -40.f, 80.f, -70.f, 70.f, 1400.f }
			}
		},
		{
			.Slot = FieldWeapon::Bustard, .Label = "BUSTARD", .Type = "AUTOMATIC", .Model = TEXT("Bustard"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 17.1f, .MagazineZ = -8.7f,
			.Standard = {
				.Spec = { 20, .11f, .33f, .32f, 2.6f, 3.3f, .69f, 1.15f, true, 1.8f }, .Reserve = 100,
				.Bullet = { 50., 42., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Heavy,
				.Kick = { -10.f, 80.f, -60.f, 60.f, 1400.f }
			}
		},
		{
			.Slot = FieldWeapon::Crane, .Label = "CRANE", .Type = "MACHINE GUN", .Model = TEXT("Crane"), .Close = .5f,
			.StandIn = FieldWeapon::Kestrel, .Feed = EFeed::Above, .MagazineX = 15.7f, .MagazineY = -3.3f, .MagazineZ = 17.f,
			.CarryRight = 7.f, .CarryDown = 9.f, .RunDown = 5.f,
			.Standard = {
				.Spec = { 30, .12f, .38f, .35f, 2.8f, 3.5f, .72f, 1.f, true, 2.f }, .Reserve = 120,
				.Bullet = { 50., 42., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Heavy,
				.Kick = { -20.f, 75.f, -50.f, 50.f, 1400.f }
			}
		},
		{
			.Slot = FieldWeapon::Curlew, .Label = "CURLEW", .Type = "SEMI-AUTO", .Model = TEXT("Curlew"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 19.4f, .MagazineZ = -4.3f,
			.Standard = {
				.Spec = { 10, .17f, .27f, .27f, 2.3f, 3.f, .6f, 1.55f, false, 1.5f }, .Reserve = 60,
				.Bullet = { 54., 47., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::LongRifle,
				.Kick = { 40.f, 80.f, -40.f, 40.f, 1100.f }
			}
		},
		{
			.Slot = FieldWeapon::Goshawk, .Label = "GOSHAWK", .Type = "SEMI-AUTO", .Model = TEXT("Goshawk"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 21.f, .MagazineZ = -2.6f,
			.Standard = {
				.Spec = { 10, .18f, .27f, .27f, 2.3f, 3.f, .6f, 1.6f, false, 1.5f }, .Reserve = 60,
				.Bullet = { 56., 49., 3810., 5080., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::LongRifle,
				.Kick = { 45.f, 85.f, -40.f, 40.f, 1100.f }
			}
		},
		{
			.Slot = FieldWeapon::Lark, .Label = "LARK", .Type = "IRON SIGHTS", .Model = TEXT("Lark"),
			.StandIn = FieldWeapon::Alder, .Action = EAction::Bolt, .Cycle = .9f,
			.Standard = {
				.Spec = { 10, .9f, .26f, .4f, 3.4f, 3.4f, .53f, 2.1f, false, 2.3f }, .Reserve = 40,
				.Bullet = Table::LongBullet, .Spread = Table::LongRifle,
				.Kick = Table::BoltKick, .AimedKick = Table::BoltAimedKick
			}
		},
		{
			.Slot = FieldWeapon::Plover, .Label = "PLOVER", .Type = "IRON SIGHTS", .Model = TEXT("Plover"),
			.StandIn = FieldWeapon::Alder, .Action = EAction::Bolt, .Cycle = 1.08f,
			.Standard = {
				.Spec = { 5, 1.08f, .22f, .36f, 2.4f, 2.4f, .55f, 2.4f, false, 1.3f }, .Reserve = 30,
				.Bullet = Table::LongBullet, .Spread = Table::LongRifle,
				.Kick = Table::BoltKick, .AimedKick = Table::BoltAimedKick
			}
		},
		{
			.Slot = FieldWeapon::Starling, .Label = "STARLING", .Type = "SMG", .Model = TEXT("Starling"),
			.StandIn = FieldWeapon::Shrike, .Feed = EFeed::Left, .MagazineX = 26.5f, .MagazineY = -14.f, .MagazineZ = 5.8f,
			.CarryRight = 5.f, .CarryDown = 6.f, .RunDown = -4.f,
			.Standard = {
				.Spec = { 32, .11f, .18f, .2f, 2.3f, 3.f, .76f, .66f, true, 1.5f }, .Reserve = 128,
				.Bullet = { 30., 18., 1100., 3000., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact,
				.Kick = { -10.f, 60.f, -50.f, 50.f, 1150.f }
			}
		},
		{
			.Slot = FieldWeapon::Tern, .Label = "TERN", .Type = "SEMI-AUTO", .Model = TEXT("Tern"),
			.StandIn = FieldWeapon::Kestrel, .MagazineX = 13.2f, .MagazineZ = -3.5f,
			.Standard = {
				.Spec = { 15, .14f, .2f, .22f, 2.2f, 2.9f, .66f, 1.f, false, 1.4f }, .Reserve = 90,
				.Bullet = { 38., 28., 3000., 4500., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Rifle,
				.Kick = { 25.f, 50.f, -30.f, 30.f, 1100.f }
			}
		},
		{
			.Slot = FieldWeapon::Lapwing, .Label = "LAPWING", .Type = "SCOPED BOLT", .Model = TEXT("Lapwing"),
			.StandIn = FieldWeapon::AlderScoped, .Action = EAction::Bolt,
			.bScope = true, .ScopePart = TEXT("LapwingScope"), .ScopeAxis = 11.1f, .Cycle = 1.04f,
			.Standard = {
				.Spec = { 5, 1.04f, .33f, .28f, 0.f, 0.f, .22f, 2.7f, false, 0.f, Table::SingleRounds }, .Reserve = 30,
				.Bullet = Table::LongBullet, .Spread = Table::Scoped,
				.Kick = Table::BoltKick, .AimedKick = Table::BoltAimedKick
			}
		},
		{
			.Slot = FieldWeapon::Pipit, .Label = "PIPIT", .Type = "SMG", .Model = TEXT("Pipit"),
			.StandIn = FieldWeapon::Shrike, .MagazineX = 23.8f, .MagazineZ = -18.9f,
			.Standard = {
				.Spec = { 30, .13f, .2f, .21f, 2.3f, 3.f, .76f, .7f, true, 1.5f }, .Reserve = 120,
				.Bullet = { 34., 21., 1200., 3200., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact,
				.Kick = { 0.f, 60.f, -40.f, 40.f, 1000.f }
			}
		},
		{
			.Slot = FieldWeapon::Gannet, .Label = "GANNET", .Type = "PUMP ACTION", .Model = TEXT("Gannet"),
			.StandIn = FieldWeapon::Osprey, .Action = EAction::Pump, .Pellets = 8, .Cycle = .75f,
			.Standard = {
				.Spec = { 6, .86f, .24f, .25f, 0.f, 0.f, .8f, 2.75f, false, 0.f, { 1.f, .6f, .5667f, .25f, .7667f } }, .Reserve = 24,
				.Bullet = { 13., 0., 650., 2200., { 1., 1., 1., 1., 1. } }, .Spread = Table::Ring,
				.Kick = { 90.f, 100.f, -70.f, 70.f, 500.f }
			}
		},
		{
			.Slot = FieldWeapon::Dunlin, .Label = "DUNLIN", .Type = "SMG", .Model = TEXT("Dunlin"),
			.StandIn = FieldWeapon::Shrike, .MagazineX = 31.1f, .MagazineZ = -16.5f,
			.Standard = {
				.Spec = { 35, .092f, .18f, .2f, 2.3f, 3.f, .76f, .64f, true, 1.5f }, .Reserve = 140,
				.Bullet = { 27., 16., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Compact,
				.Kick = { -20.f, 60.f, -50.f, 50.f, 1350.f }
			}
		},
		{
			.Slot = FieldWeapon::Puffin, .Label = "PUFFIN", .Type = "REVOLVER", .Model = TEXT("Puffin"),
			.StandIn = FieldWeapon::Harrier, .Action = EAction::Pistol, .Feed = EFeed::Fixed,
			.Standard = {
				.Spec = { 6, .22f, .15f, .17f, 2.8f, 2.8f, .83f, 1.4f, false, 1.82f }, .Reserve = 36,
				.Bullet = { 42., 25., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Sidearm,
				.Kick = { 55.f, 80.f, -35.f, 35.f, 1100.f }
			}
		},
		{
			.Slot = FieldWeapon::Stint, .Label = "STINT", .Type = "PISTOL", .Model = TEXT("Stint"),
			.StandIn = FieldWeapon::Harrier, .Action = EAction::Pistol,
			.Standard = {
				.Spec = { 8, .135f, .13f, .15f, 1.8f, 2.05f, .83f, .88f, false, 1.15f }, .Reserve = 48,
				.Bullet = { 27., 15., 1000., 2800., { 1.4, 1., 1., 1., 1. } }, .Spread = Table::Sidearm,
				.Kick = { 25.f, 50.f, -30.f, 30.f, 1000.f }
			}
		},
		{
			.Slot = FieldWeapon::LarkScoped, .Label = "LARK S", .Type = "SCOPED BOLT", .Model = TEXT("Lark"),
			.StandIn = FieldWeapon::AlderScoped, .Action = EAction::Bolt,
			.bScope = true, .ScopePart = TEXT("LarkScope"), .ScopeAxis = 11.7f, .Cycle = .95f,
			.Standard = {
				.Spec = { 10, .95f, .34f, .28f, 0.f, 0.f, .22f, 2.5f, false, 0.f, Table::SingleRounds }, .Reserve = 40,
				.Bullet = Table::LongBullet, .Spread = Table::Scoped,
				.Kick = Table::BoltKick, .AimedKick = Table::BoltAimedKick
			}
		},
		{
			.Slot = FieldWeapon::PloverScoped, .Label = "PLOVER S", .Type = "SCOPED BOLT", .Model = TEXT("Plover"),
			.StandIn = FieldWeapon::AlderScoped, .Action = EAction::Bolt,
			.bScope = true, .ScopePart = TEXT("PloverScope"), .ScopeAxis = 12.1f, .Cycle = 1.1f,
			.Standard = {
				.Spec = { 5, 1.1f, .32f, .28f, 0.f, 0.f, .22f, 2.7f, false, 0.f, Table::SingleRounds }, .Reserve = 30,
				.Bullet = Table::LongBullet, .Spread = Table::Scoped,
				.Kick = Table::BoltKick, .AimedKick = Table::BoltAimedKick
			}
		},
		{
			.Slot = FieldWeapon::GoshawkScoped, .Label = "GOSHAWK S", .Type = "SCOPED SEMI", .Model = TEXT("Goshawk"),
			.StandIn = FieldWeapon::AlderScoped,
			.bScope = true, .ScopePart = TEXT("GoshawkScope"), .ScopeAxis = 13.05f, .MagazineX = 21.f, .MagazineZ = -2.6f,
			.Standard = {
				.Spec = { 10, .28f, .33f, .28f, 2.3f, 3.f, .22f, 1.9f, false, 1.5f }, .Reserve = 40,
				.Bullet = Table::MarksmanBullet, .Spread = Table::Scoped,
				.Kick = { 40.f, 85.f, -50.f, 50.f, 700.f }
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
	constexpr const FKick& Kick(int32 Slot, bool bAimed, bool bProMod)
	{
		const FRules& Own = Rules(Slot, bProMod);
		const FRules& Source = Own.Kick.Brake > 0.f ? Own : Weapon(Slot).Match;
		return bAimed && Source.AimedKick.Brake > 0.f ? Source.AimedKick : Source.Kick;
	}
	constexpr int32 Reserve(int32 Slot, bool bProMod = false) { return IsWeapon(Slot) ? Rules(Slot, bProMod).Reserve : 0; }
	constexpr const char* Label(int32 Slot) { return IsWeapon(Slot) ? Weapon(Slot).Label : "UNARMED"; }
	constexpr bool HasScope(int32 Slot) { return IsWeapon(Slot) && Weapon(Slot).bScope; }
	constexpr bool IsSidearm(int32 Slot) { return IsWeapon(Slot) && Weapon(Slot).Action == EAction::Pistol; }

	// The lens for the owner's hands and weapon, apart from that for the world. Degrees across the screen.
	inline constexpr float HipLens = 65.f;
	/** With raised sights the weapon grows along with the world. Both lenses share their middle, so the aim stays exact. */
	constexpr float AimLens(int32 Slot, float Zoom)
	{
		return IsSidearm(Slot) ? 55.f : FMath::Clamp(90.f * Zoom, 45.f, 62.f);
	}
	/** Centimetres from the place in the clips towards the eye of the owner: forward, right and up. Rest is zero during a reload. */
	inline FVector Closer(int32 Slot, double Aim, double Rest)
	{
		const bool bSidearm = IsSidearm(Slot);
		const double Share = HasScope(Slot) ? .45 : Weapon(Slot).Close;
		const FVector Hip = (bSidearm ? FVector(-9., -3., 1.5) : FVector(-13., -3., 2.)) * (Share < 1. ? Rest : 1.);
		return FMath::Lerp(Hip, FVector(bSidearm ? -5. : -14., 0., 0.), Aim) * Share;
	}

	/** Centimetres that a weapon hangs lower than others in a sprint. A scope would fill the middle of the view. */
	constexpr float RunDown(int32 Slot) { return HasScope(Slot) ? 3.f : Weapon(Slot).RunDown; }

	constexpr bool Cycles(int32 Slot) { return IsWeapon(Slot) && Weapon(Slot).Cycle > 0.f; }
	constexpr float CycleSeconds(int32 Slot, bool bProMod = false)
	{
		if (!Cycles(Slot)) return 0.f;
		return bProMod ? Spec(Slot, true).Interval : Weapon(Slot).Cycle;
	}

	/** The ProMod classes in the order of the menu: Assault, Spec Ops, Demolitions and Sniper. The first weapon is the default. */
	inline constexpr int32 ClassWeapons[][7] = {
		{ FieldWeapon::Falcon, FieldWeapon::Kestrel, FieldWeapon::Heron, FieldWeapon::Raven,
			FieldWeapon::Egret, FieldWeapon::Ibis, FieldWeapon::Jay },
		{ FieldWeapon::Shrike, FieldWeapon::Swift, FieldWeapon::Dipper, INDEX_NONE, INDEX_NONE, INDEX_NONE, INDEX_NONE },
		{ FieldWeapon::Osprey, FieldWeapon::Nightjar, INDEX_NONE, INDEX_NONE, INDEX_NONE, INDEX_NONE, INDEX_NONE },
		{ FieldWeapon::Merlin, FieldWeapon::Linnet, INDEX_NONE, INDEX_NONE, INDEX_NONE, INDEX_NONE, INDEX_NONE }
	};
	inline constexpr int32 ClassSidearms[] = { FieldWeapon::Harrier, FieldWeapon::Wren, FieldWeapon::Martin, FieldWeapon::Dove };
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
