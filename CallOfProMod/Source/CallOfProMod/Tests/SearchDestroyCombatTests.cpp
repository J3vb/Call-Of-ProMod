#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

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
	using namespace SearchDestroyDamage;
	TestEqual(TEXT("Close Kestrel"), PlayerDamage(0, EZone::Torso, 3810.), 56);
	TestEqual(TEXT("Midpoint falloff"), PlayerDamage(0, EZone::Torso, 4445.), 49);
	TestEqual(TEXT("Far Kestrel"), PlayerDamage(0, EZone::Limb, 5080.), 42);
	TestEqual(TEXT("Far plateau"), PlayerDamage(0, EZone::Neck, 7000.), 42);
	TestEqual(TEXT("Single player multiplier and head bonus"), PlayerDamage(0, EZone::Head, 0.), 78);
	for (const EZone Zone : {EZone::Head, EZone::Neck, EZone::Torso})
	{
		TestEqual(TEXT("Alder lethal zone"), PlayerDamage(1, Zone, 7000.), 441);
	}
	TestEqual(TEXT("Alder limb"), PlayerDamage(1, EZone::Limb, 0.), 98);

	float Nearest = 1.f;
	EZone Part = EZone::Limb;
	TestTrue(TEXT("Standing chest"), TraceBody({500, 0, 120}, {-500, 0, 120}, false, false, 0, Nearest, Part)
		&& Part == EZone::Torso);
	Nearest = .2f;
	TestFalse(TEXT("Cover closer than target"), TraceBody({500, 0, 120}, {-500, 0, 120}, false, false, 0, Nearest, Part));
	Nearest = 1.f;
	TestTrue(TEXT("Lean head"), TraceBody({500, 32, 164}, {-500, 32, 164}, false, false, 32, Nearest, Part)
		&& Part == EZone::Head);
	Nearest = 1.f;
	TestFalse(TEXT("Over crouched head"), TraceBody({500, 0, 164}, {-500, 0, 164}, false, true, 0, Nearest, Part));
	TestTrue(TEXT("Prone legs"), TraceBody({-80, -500, 14}, {-80, 500, 14}, true, true, 0, Nearest, Part)
		&& Part == EZone::Limb);

	FSearchDestroyLife Life;
	Life.Apply(42, 0.);
	Life.Apply(1, 4.);
	Life.Recover(8.999);
	TestEqual(TEXT("Damage resets recovery delay"), Life.Health, 57);
	Life.Recover(9.);
	TestEqual(TEXT("Full recovery at 5 s"), Life.Health, 100);
	Life.Apply(98, 10.);
	Life.Recover(15.);
	TestEqual(TEXT("Critical recovery first step"), Life.Health, 12);
	Life.Recover(15.05);
	TestEqual(TEXT("Critical recovery every 50 ms"), Life.Health, 22);
	Life.Recover(17.);
	TestEqual(TEXT("Critical recovery capped"), Life.Health, 100);
	Life.Apply(45, 18.);
	Life.Recover(23.);
	TestEqual(TEXT("55 HP is critical"), Life.Health, 65);
	Life.Apply(441, 24.);
	Life.Recover(60.);
	TestEqual(TEXT("Elimination is final"), Life.Health, 0);
	return true;
}

#endif
