#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Components/CapsuleComponent.h"
#include "Engine/HitResult.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyState.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyCombatTest, "CallOfProMod.SearchDestroy.Weapons",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyCombatTest::RunTest(const FString& Parameters)
{
	using PS = ASearchDestroyPlayerState;
	TestTrue(TEXT("Assault can fill every team seat"), PS::ClassAvailable(0) && PS::TeamLimit(0) == 5);
	TestTrue(TEXT("Specialist limits"), PS::TeamLimit(1) == 2 && PS::TeamLimit(2) == 1 && PS::TeamLimit(3) == 1);
	TestTrue(TEXT("Specialists have distinct primaries including a scoped sniper"),
		PS::ClassAvailable(1) && PS::ClassAvailable(2) && PS::ClassAvailable(3) &&
		FieldTuning::ClassWeapon(0) == FieldWeapon::Falcon && FieldTuning::ClassWeapon(1) == FieldWeapon::Shrike &&
		FieldTuning::ClassWeapon(2) == FieldWeapon::Osprey && FieldTuning::ClassWeapon(3) == FieldWeapon::Merlin);
	TestTrue(TEXT("Unrecognized classes cannot spawn"), !PS::ClassAvailable(4) && !PS::ClassAvailable(255));
	FSearchDestroyRifle Rifle;
	FSearchDestroyGunPose Pose;
	TestTrue(TEXT("Kestrel uses the shared magazine and handling"), &Pose.Spec() == &FieldTuning::Spec(0) &&
		Pose.Spec().bAutomatic && Rifle.Ammo[0] == 30 && Pose.Spec().AimIn == .25f);
	Rifle.StartReload(Pose, 0.);
	TestEqual(TEXT("No reload at capacity"), Pose.ActionEnd, 0.);
	TestTrue(TEXT("First shot"), Rifle.TryShot(Pose, 0.));
	TestFalse(TEXT("Reject a duplicate"), Rifle.TryShot(Pose, 0.));
	TestFalse(TEXT("Reject before cooldown"), Rifle.TryShot(Pose, .0849));
	TestTrue(TEXT("85 ms cadence"), Rifle.TryShot(Pose, .085));
	Rifle.StartReload(Pose, 1.);
	TestEqual(TEXT("Partial Kestrel reload duration"), Pose.ActionEnd, 3.5);
	Rifle.StartReload(Pose, 2.);
	Rifle.Update(Pose, 3.499);
	TestFalse(TEXT("Reload blocks firing"), Rifle.TryShot(Pose, 3.499));
	TestEqual(TEXT("No early transfer"), Rifle.Ammo[0], 28);
	Rifle.Update(Pose, 3.5);
	Rifle.Update(Pose, 4.);
	TestEqual(TEXT("Full magazine"), Rifle.Ammo[0], 30);
	TestEqual(TEXT("Reserve debited once"), Rifle.Reserve[0], 118);
	for (int32 I = 0; I < 30; ++I) TestTrue(TEXT("Spend Kestrel round"), Rifle.TryShot(Pose, 4. + I * .1));
	TestFalse(TEXT("Empty weapon"), Rifle.TryShot(Pose, 7.));
	Rifle.StartReload(Pose, 7.);
	TestEqual(TEXT("Empty Kestrel reload duration"), Pose.ActionEnd, 10.25);
	Rifle.Select(Pose, 1, 10.);
	TestTrue(TEXT("Alder uses the shared magazine and handling"), &Pose.Spec() == &FieldTuning::Spec(1) &&
		!Pose.Spec().bAutomatic && Rifle.Ammo[1] == 5 && Pose.Spec().AimIn == .25f && Pose.Spec().AimOut == .4f);
	TestFalse(TEXT("Cannot fire during switch"), Rifle.TryShot(Pose, 10.1));
	TestTrue(TEXT("Alder ready"), Rifle.TryShot(Pose, 10.5));
	TestTrue(TEXT("Alder cycles"), Pose.bCycling);
	Rifle.StartReload(Pose, 10.6);
	Rifle.Interrupt(Pose);
	TestFalse(TEXT("Cancel does not skip bolt"), Rifle.TryShot(Pose, 11.));
	Rifle.Update(Pose, 11.);
	Rifle.Update(Pose, 12.);
	TestTrue(TEXT("Bolt still cycling"), Pose.bCycling);
	Rifle.StartReload(Pose, 12.);
	Rifle.Update(Pose, 12.1);
	TestTrue(TEXT("Queued reload after bolt"), !Pose.bCycling && Pose.ActionEnd > 0.);
	TestEqual(TEXT("Cycling never grants ammo"), Rifle.Ammo[1], 4);
	Rifle.Update(Pose, 13.3);
	TestEqual(TEXT("Alder rounds not in yet"), Rifle.Ammo[1], 4);
	Rifle.Update(Pose, 13.5);
	TestTrue(TEXT("Alder rounds count before the bolt closes"), Pose.ActionEnd > 0.);
	TestEqual(TEXT("Alder replenished"), Rifle.Ammo[1], 5);
	TestEqual(TEXT("Alder reserve debited"), Rifle.Reserve[1], 29);
	Rifle.Select(Pose, 0, 14.);
	TestEqual(TEXT("Interrupted Kestrel reload stays empty"), Rifle.Ammo[0], 0);
	Rifle.Reserve[0] = 3;
	Rifle.StartReload(Pose, 15.);
	Rifle.Update(Pose, 18.25);
	TestEqual(TEXT("Last partial magazine"), Rifle.Ammo[0], 3);
	Rifle.StartReload(Pose, 19.);
	TestEqual(TEXT("No reserve"), Pose.ActionEnd, 0.);
	Rifle.Select(Pose, -1, 20.);
	Rifle.Select(Pose, FieldTuning::WeaponCount, 20.);
	TestEqual(TEXT("Unknown switches rejected"), Pose.Slot, 0);

	FSearchDestroyRifle Rack;
	FSearchDestroyGunPose Draw;
	constexpr int32 Capacities[] = {30, 5, 12, 32, 6, 5, 5, 30, 30, 30, 15, 30, 32, 8, 30, 71, 8,
		20, 30, 50, 12, 7, 20, 10, 10, 4, 10, 20, 32, 4, 100, 100, 100, 20, 30, 10, 10, 10, 5, 32, 15,
		5, 30, 6, 35, 6, 8, 10, 5, 10};
	static_assert(UE_ARRAY_COUNT(Capacities) == FieldTuning::WeaponCount);
	const TArray<int32> Automatic = { FieldWeapon::Kestrel, FieldWeapon::Shrike, FieldWeapon::Falcon, FieldWeapon::Swift,
		FieldWeapon::Raven, FieldWeapon::Sparrow, FieldWeapon::Rook, FieldWeapon::Bittern, FieldWeapon::Ibis,
		FieldWeapon::Petrel, FieldWeapon::Twite, FieldWeapon::Dipper, FieldWeapon::Grouse, FieldWeapon::Ptarmigan,
		FieldWeapon::Cormorant, FieldWeapon::Bustard, FieldWeapon::Crane, FieldWeapon::Starling,
		FieldWeapon::Pipit, FieldWeapon::Dunlin };
	const TArray<int32> Cycling = { FieldWeapon::Alder, FieldWeapon::Osprey, FieldWeapon::AlderScoped, FieldWeapon::Merlin,
		FieldWeapon::Linnet, FieldWeapon::Lark, FieldWeapon::Plover, FieldWeapon::Lapwing, FieldWeapon::Gannet,
		FieldWeapon::LarkScoped, FieldWeapon::PloverScoped };
	for (int32 Slot = 0; Slot < FieldTuning::WeaponCount; ++Slot)
	{
		const double Now = 1. + Slot;
		Rack.Select(Draw, Slot, Now - .5);
		TestEqual(TEXT("Each slot can be equipped"), Draw.Slot, Slot);
		TestEqual(TEXT("Independent full magazine"), Rack.Ammo[Slot], Capacities[Slot]);
		TestEqual(TEXT("Fire mode"), Draw.Spec().bAutomatic, Automatic.Contains(Slot));
		TestTrue(TEXT("Each weapon can shoot after the draw"), Rack.TryShot(Draw, Now));
		TestFalse(TEXT("No duplicate shots"), Rack.TryShot(Draw, Now));
		TestEqual(TEXT("One round even with multiple pellets"), Rack.Ammo[Slot], Capacities[Slot] - 1);
		TestEqual(TEXT("Bolts and pump begin cycling"), Draw.bCycling, Cycling.Contains(Slot));
	}
	// Every mechanism was interrupted. Finishing one must never prime the others.
	Rack.Interrupt(Draw);
	for (const int32 Slot : Cycling)
	{
		const double Now = 100. + Slot * 10.;
		Rack.Select(Draw, Slot, Now - .5);
		TestTrue(TEXT("Interrupted action survives switch"), Rack.NeedsCycle(Slot));
		TestFalse(TEXT("Waiting with another weapon does not chamber a round"), Rack.TryShot(Draw, Now));
		Rack.Update(Draw, Now);
		TestTrue(TEXT("Correct action duration"), Draw.bCycling &&
			FMath::IsNearlyEqual(Draw.ActionEnd - Now, double(FieldTuning::CycleSeconds(Slot))));
		Rack.StartReload(Draw, Now);
		Rack.Update(Draw, Draw.ActionEnd);
		TestTrue(TEXT("Chamber before reload"), !Rack.NeedsCycle(Slot) && !Draw.bCycling && Draw.ActionEnd > Now);
		Rack.Update(Draw, Draw.ActionEnd);
		TestEqual(TEXT("Reload restores only the active magazine"), Rack.Ammo[Slot], Capacities[Slot]);
		TestEqual(TEXT("Independent reserve"), Rack.Reserve[Slot], FieldTuning::Reserve(Slot) - 1);
	}
	TestTrue(TEXT("No free reload of sidearm or SMG"), Rack.Ammo[2] == 11 && Rack.Ammo[3] == 31);

	// The Magpie loads faster and earlier from empty, because no clip has to come out.
	FSearchDestroyRifle Clip;
	FSearchDestroyGunPose Holder;
	Clip.Select(Holder, FieldWeapon::Magpie, 0.);
	TestTrue(TEXT("Magpie shot"), Clip.TryShot(Holder, 1.));
	Clip.StartReload(Holder, 2.);
	TestTrue(TEXT("Magpie reload with rounds left"), !Holder.bEmptyReload && FMath::IsNearlyEqual(Holder.ActionEnd, 5.1, .001));
	Clip.Update(Holder, 3.7);
	TestEqual(TEXT("Old clip still coming out"), Clip.Ammo[FieldWeapon::Magpie], 7);
	Clip.Update(Holder, 3.9);
	TestEqual(TEXT("New clip in"), Clip.Ammo[FieldWeapon::Magpie], 8);
	Clip.Update(Holder, 5.2);
	Clip.Ammo[FieldWeapon::Magpie] = 0;
	Clip.StartReload(Holder, 6.);
	TestTrue(TEXT("Magpie reload from empty"), Holder.bEmptyReload && FMath::IsNearlyEqual(Holder.ActionEnd, 8.4, .001));
	Clip.Update(Holder, 7.1);
	TestEqual(TEXT("Clip not in yet"), Clip.Ammo[FieldWeapon::Magpie], 0);
	Clip.Update(Holder, 7.2);
	TestEqual(TEXT("Clip in"), Clip.Ammo[FieldWeapon::Magpie], 8);
	Clip.Update(Holder, 7.3);
	TestTrue(TEXT("Loaded rounds do not shorten the reload"), Holder.bEmptyReload && Holder.ActionEnd > 8.);
	Clip.Interrupt(Holder);
	TestTrue(TEXT("Cutting the end short keeps the rounds"), Clip.Ammo[FieldWeapon::Magpie] == 8 && Holder.ActionEnd == 0.);
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyMatchReloadTest, "CallOfProMod.SearchDestroy.MatchReload",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyMatchReloadTest::RunTest(const FString& Parameters)
{
	FSearchDestroyRifle Rifle;
	FSearchDestroyGunPose Pose;
	Pose.bProMod = true;
	Rifle.Fill(true);
	constexpr int32 Capacities[] = {30, 5, 7, 30, 7, 5, 5, 30, 30, 30, 15, 30, 32, 8, 30, 71, 8,
		20, 30, 50, 12, 8, 20, 10, 10, 4, 10, 20, 32, 4, 100, 100, 100, 20, 30, 10, 10, 10, 5, 32, 15,
		5, 30, 6, 35, 6, 8, 10, 5, 10};
	constexpr int32 Reserves[] = {180, 30, 42, 180, 56, 30, 40, 180, 180, 180, 90, 180, 128, 64, 120, 284, 48,
		120, 180, 150, 72, 64, 120, 40, 40, 32, 30, 120, 192, 40, 200, 200, 200, 100, 120, 60, 60, 40, 30, 128, 90,
		30, 120, 24, 140, 36, 48, 40, 30, 40};
	static_assert(UE_ARRAY_COUNT(Capacities) == FieldTuning::WeaponCount && UE_ARRAY_COUNT(Reserves) == FieldTuning::WeaponCount);
	for (int32 Slot = 0; Slot < FieldTuning::WeaponCount; ++Slot)
	{
		TestTrue(TEXT("A ProMod life starts with full ammunition"),
			Rifle.Ammo[Slot] == Capacities[Slot] && Rifle.Reserve[Slot] == Reserves[Slot]);
	}

	// A magazine counts once it is in. The rest of the reload can then be cut short for free.
	constexpr int32 Falcon = FieldWeapon::Falcon;
	Rifle.Select(Pose, Falcon, 0.);
	TestTrue(TEXT("Falcon shot"), Rifle.TryShot(Pose, .5));
	Rifle.StartReload(Pose, 1.);
	TestEqual(TEXT("Falcon reload"), Pose.ActionEnd, 3.5);
	Rifle.Update(Pose, 2.4);
	TestEqual(TEXT("Magazine still out"), Rifle.Ammo[Falcon], 29);
	Rifle.Update(Pose, 2.51);
	Rifle.Update(Pose, 2.6);
	TestTrue(TEXT("Magazine in, once"), Rifle.Ammo[Falcon] == 30 && Rifle.Reserve[Falcon] == 179);
	TestFalse(TEXT("The bolt still blocks firing"), Rifle.TryShot(Pose, 2.6));
	Rifle.Interrupt(Pose);
	TestTrue(TEXT("Cut short after the magazine"), Rifle.TryShot(Pose, 2.7) && Rifle.Ammo[Falcon] == 29);
	Rifle.StartReload(Pose, 3.);
	Rifle.Interrupt(Pose);
	Rifle.Update(Pose, 9.);
	TestTrue(TEXT("Cut short before the magazine"), Rifle.Ammo[Falcon] == 29 && Rifle.Reserve[Falcon] == 179);

	// The shotguns and the sniper rifles load one round at a time.
	for (const int32 Slot : {FieldWeapon::Osprey, FieldWeapon::Merlin, FieldWeapon::Linnet, FieldWeapon::Nightjar})
	{
		const auto& Rounds = FieldTuning::Spec(Slot, true).Rounds;
		const double Base = Slot * 20.;
		Rifle.Select(Pose, Slot, Base - 1.);
		for (int32 I = 0; I < 3; ++I)
		{
			TestTrue(TEXT("Shot"), Rifle.TryShot(Pose, Base + I * 2.));
			Rifle.Update(Pose, Base + I * 2. + 1.9);
		}
		const int32 Left = Capacities[Slot] - 3;
		const double Begin = Base + 7.;
		Rifle.StartReload(Pose, Begin);
		TestEqual(TEXT("Three rounds"), Pose.ActionEnd, Begin + Rounds.Open + 2. * Rounds.Each + Rounds.Close, 1.e-4);
		Rifle.Update(Pose, Begin + Rounds.OpenLoad - .01);
		TestEqual(TEXT("Nothing in yet"), Rifle.Ammo[Slot], Left);
		Rifle.Update(Pose, Begin + Rounds.OpenLoad + .01);
		TestEqual(TEXT("First round in"), Rifle.Ammo[Slot], Left + 1);
		Rifle.Update(Pose, Begin + Rounds.Open + Rounds.EachLoad + .01);
		TestEqual(TEXT("Second round in"), Rifle.Ammo[Slot], Left + 2);
		// Fire asks for the gun back. The round in hand still goes in.
		Rifle.EndReload(Pose, Begin + Rounds.Open + Rounds.EachLoad + .02);
		TestEqual(TEXT("Shortened reload"), Pose.ActionEnd, Begin + Rounds.Open + Rounds.Each + Rounds.Close, 1.e-4);
		TestFalse(TEXT("Not ready before the closing part"), Rifle.TryShot(Pose, Pose.ActionEnd - .01));
		const double Ready = Pose.ActionEnd;
		Rifle.Update(Pose, Ready);
		TestTrue(TEXT("Two of three rounds"), Rifle.Ammo[Slot] == Left + 2 && Rifle.Reserve[Slot] == Reserves[Slot] - 2);
		TestTrue(TEXT("Ready to fire"), Rifle.TryShot(Pose, Ready));
	}

	Rifle.Select(Pose, FieldWeapon::Harrier, 700.);
	TestTrue(TEXT("Harrier shot"), Rifle.TryShot(Pose, 701.));
	Rifle.Reserve[FieldWeapon::Harrier] = 0;
	Rifle.StartReload(Pose, 702.);
	TestEqual(TEXT("No reserve"), Pose.ActionEnd, 0.);
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyDamageTest, "CallOfProMod.SearchDestroy.Damage",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyDamageTest::RunTest(const FString& Parameters)
{
	using namespace FieldTuning;
	TestEqual(TEXT("Close Kestrel"), BulletDamage(0, 3810.f, EZone::Torso), 56);
	TestEqual(TEXT("Midpoint falloff"), BulletDamage(0, 4445.f, EZone::Torso), 49);
	TestEqual(TEXT("Far Kestrel"), BulletDamage(0, 5080.f, EZone::Limb), 42);
	TestEqual(TEXT("Far plateau"), BulletDamage(0, 7000.f, EZone::Neck), 42);
	TestEqual(TEXT("Single player multiplier and head bonus"), BulletDamage(0, 0.f, EZone::Head), 78);
	for (const EZone Zone : {EZone::Head, EZone::Neck, EZone::Torso})
	{
		TestEqual(TEXT("Alder lethal zone"), BulletDamage(1, 7000.f, Zone), 441);
	}
	TestEqual(TEXT("Alder limb"), BulletDamage(1, 0.f, EZone::Limb), 98);
	TestEqual(TEXT("Reject unknown slot"), BulletDamage(WeaponCount, 0.f, EZone::Torso), 0);
	TestEqual(TEXT("Reject negative distance"), BulletDamage(0, -1.f, EZone::Torso), 0);
	for (int32 Slot = 0; Slot < WeaponCount; ++Slot)
	{
		TestTrue(TEXT("Every weapon can damage a target"), BulletDamage(Slot, 100.f, EZone::Torso) > 0);
		TestEqual(TEXT("Standard rules treat the stomach like the chest"),
			BulletDamage(Slot, 500.f, EZone::Stomach), BulletDamage(Slot, 500.f, EZone::Torso));
	}

	// ProMod 2.20 values, including the bullet bonus.
	struct FCase { int32 Slot; float Distance; EZone Zone; int32 Damage; };
	constexpr FCase Cases[] = {
		{ FieldWeapon::Falcon, 3810.f, EZone::Torso, 56 }, { FieldWeapon::Falcon, 6000.f, EZone::Limb, 42 },
		{ FieldWeapon::Falcon, 0.f, EZone::Head, 78 },
		{ FieldWeapon::Heron, 3810.f, EZone::Torso, 56 }, { FieldWeapon::Raven, 6000.f, EZone::Head, 58 },
		{ FieldWeapon::Kestrel, 3810.f, EZone::Torso, 42 }, { FieldWeapon::Kestrel, 6000.f, EZone::Limb, 28 },
		{ FieldWeapon::Kestrel, 0.f, EZone::Head, 58 },
		{ FieldWeapon::Harrier, 500.f, EZone::Torso, 70 }, { FieldWeapon::Harrier, 4000.f, EZone::Torso, 42 },
		{ FieldWeapon::Harrier, 500.f, EZone::Head, 98 },
		{ FieldWeapon::Wren, 600.f, EZone::Torso, 56 }, { FieldWeapon::Wren, 1300.f, EZone::Limb, 28 },
		{ FieldWeapon::Shrike, 0.f, EZone::Neck, 98 }, { FieldWeapon::Shrike, 0.f, EZone::Torso, 98 },
		{ FieldWeapon::Shrike, 0.f, EZone::Stomach, 84 }, { FieldWeapon::Shrike, 0.f, EZone::Limb, 70 },
		{ FieldWeapon::Shrike, 3810.f, EZone::Limb, 7 }, { FieldWeapon::Swift, 0.f, EZone::Torso, 98 },
		{ FieldWeapon::Osprey, 700.f, EZone::Head, 56 }, { FieldWeapon::Osprey, 1269.f, EZone::Torso, 14 },
		{ FieldWeapon::Osprey, 1271.f, EZone::Torso, 0 },
		{ FieldWeapon::Merlin, 9000.f, EZone::Stomach, 441 }, { FieldWeapon::Merlin, 9000.f, EZone::Limb, 98 },
		{ FieldWeapon::Egret, 3810.f, EZone::Torso, 56 }, { FieldWeapon::Ibis, 6000.f, EZone::Torso, 28 },
		{ FieldWeapon::Jay, 0.f, EZone::Neck, 105 }, { FieldWeapon::Jay, 6000.f, EZone::Torso, 56 },
		{ FieldWeapon::Dipper, 1905.f, EZone::Torso, 42 }, { FieldWeapon::Dipper, 2540.f, EZone::Head, 39 },
		{ FieldWeapon::Nightjar, 700.f, EZone::Torso, 42 }, { FieldWeapon::Nightjar, 1525.f, EZone::Torso, 0 },
		{ FieldWeapon::Linnet, 9000.f, EZone::Torso, 441 }, { FieldWeapon::Linnet, 0.f, EZone::Limb, 98 },
		{ FieldWeapon::Martin, 1143.f, EZone::Torso, 56 }, { FieldWeapon::Martin, 2540.f, EZone::Torso, 28 },
		{ FieldWeapon::Dove, 889.f, EZone::Head, 78 }, { FieldWeapon::Dove, 2286.f, EZone::Torso, 28 }
	};
	for (const FCase& Case : Cases)
	{
		TestEqual(FString::Printf(TEXT("ProMod slot %d at %.0f cm in zone %d"), Case.Slot, Case.Distance, int32(Case.Zone)),
			BulletDamage(Case.Slot, Case.Distance, Case.Zone, true), Case.Damage);
	}
	TestTrue(TEXT("Falls hurt from 140 inches and kill from 350"), FallDamage(355.) == 0.f && FallDamage(622.3) == 50.f &&
		FallDamage(889.) == 100.f && FallDamage(2000.) == 100.f && FallDamage(-10.) == 0.f);

	// Horizontal shots on a Field query capsule. The pawn's eye overrides
	// the default anatomical bands during play, including for crouch and lean.
	auto* Capsule = NewObject<UCapsuleComponent>();
	Capsule->InitCapsuleSize(32.f, 89.f);
	auto ZoneAt = [Capsule](double Side, double Height)
	{
		FHitResult Hit(FVector(-500., Side, Height), FVector(500., Side, Height));
		Hit.Component = Capsule;
		Hit.ImpactPoint = FVector(-32., Side, Height);
		return HitZone(Hit);
	};
	TestTrue(TEXT("Head at eye level"), ZoneAt(0., 75.) == EZone::Head);
	TestTrue(TEXT("Neck below head"), ZoneAt(0., 60.) == EZone::Neck);
	TestTrue(TEXT("Center chest"), ZoneAt(0., 25.) == EZone::Torso);
	TestTrue(TEXT("Outer arm"), ZoneAt(24., 25.) == EZone::Limb);
	TestTrue(TEXT("Leg below center"), ZoneAt(0., -25.) == EZone::Limb);
	TestEqual(TEXT("Limb hit leaves two health"), int32(MaxHealth) - BulletDamage(1, 0.f, ZoneAt(24., 25.)), 2);
	return !HasAnyErrors();
}

#endif
