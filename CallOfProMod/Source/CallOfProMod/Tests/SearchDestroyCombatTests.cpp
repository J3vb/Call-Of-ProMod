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
	TestTrue(TEXT("No placeholder classes or unscoped sniper"),
		!PS::ClassAvailable(1) && !PS::ClassAvailable(2) && !PS::ClassAvailable(3) && !PS::ClassAvailable(255));
	FSearchDestroyRifle Rifle;
	FSearchDestroyGunPose Pose;
	TestTrue(TEXT("Kestrel uses the shared magazine and handling"), &Pose.Spec() == &FieldTuning::Kestrel &&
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
	TestTrue(TEXT("Alder uses the shared magazine and handling"), &Pose.Spec() == &FieldTuning::Alder &&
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
	Rifle.Update(Pose, 13.2);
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
	return true;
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
	TestEqual(TEXT("Reject unknown slot"), BulletDamage(2, 0.f, EZone::Torso), 0);
	TestEqual(TEXT("Reject negative distance"), BulletDamage(0, -1.f, EZone::Torso), 0);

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
