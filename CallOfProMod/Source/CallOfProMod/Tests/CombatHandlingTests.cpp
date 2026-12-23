#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Equipment/FieldHandling.h"
#include "Equipment/FieldHitbox.h"
#include "Match/SearchDestroyCombat.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldHandlingTest, "CallOfProMod.Equipment.FieldHandling",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldHandlingTest::RunTest(const FString& Parameters)
{
	// The host frame rate must not change the length of a magazine.
	for (const int32 Slot : {FieldWeapon::Kestrel, FieldWeapon::Shrike, FieldWeapon::Bittern})
	{
		for (const double Rate : {30., 60., 144.})
		{
			FSearchDestroyRifle Rifle;
			FSearchDestroyGunPose Pose;
			Rifle.Select(Pose, Slot, 0.);
			const double Frame = 1. / Rate;
			const double First = 10.;
			double Last = First;
			TestTrue(TEXT("First round"), Rifle.TryShot(Pose, First));
			for (int32 I = 1; I < 900 && Rifle.Ammo[Slot]; ++I)
			{
				if (Rifle.TryShot(Pose, First + I * Frame, Frame)) Last = First + I * Frame;
			}
			const double Expected = (Pose.Spec().Capacity - 1) * double(Pose.Spec().Interval);
			TestEqual(TEXT("Empty magazine"), Rifle.Ammo[Slot], 0);
			TestTrue(FString::Printf(TEXT("Slot %d at %.0f fps empties in %.3f s, expected %.3f"), Slot, Rate, Last - First, Expected),
				Last - First > Expected - 1.e-4 && Last - First < Expected + Frame + 1.e-4);
		}
	}
	FSearchDestroyRifle Hitch;
	FSearchDestroyGunPose Pose;
	TestTrue(TEXT("Shot before a hitch"), Hitch.TryShot(Pose, 1.));
	TestTrue(TEXT("Shot after a hitch"), Hitch.TryShot(Pose, 1.6, .6));
	TestFalse(TEXT("A hitch never fires the missed rounds"), Hitch.TryShot(Pose, 1.68, .08));

	const auto& Single = FieldTuning::Spec(FieldWeapon::Harrier);
	const auto& Automatic = FieldTuning::Spec(FieldWeapon::Kestrel);
	FSearchDestroyTrigger Trigger;
	TestTrue(TEXT("Pull"), Trigger.Press(1.));
	TestFalse(TEXT("A held trigger is no second pull"), Trigger.Press(1.01));
	TestTrue(TEXT("Early click waits a moment"), Trigger.Wants(1.09, Single));
	TestFalse(TEXT("Old click is forgotten"), Trigger.Wants(1.11, Single));
	TestTrue(TEXT("Automatic fire continues"), Trigger.Wants(5., Automatic));
	Trigger.Fired(Single);
	TestFalse(TEXT("One semi-automatic round per pull"), Trigger.Wants(1.05, Single) || Trigger.Wants(1.05, Automatic));
	Trigger.Release();
	TestTrue(TEXT("Next pull"), Trigger.Press(2.));
	for (double Now = 2.; Now < 3.; Now += .05) Trigger.Delay(Now);
	TestTrue(TEXT("Trigger held through a sprint fires afterwards"), Trigger.Wants(3., Single));
	Trigger.Release();
	Trigger.Drop();
	TestFalse(TEXT("Dropped pull"), Trigger.Wants(3., Single) || Trigger.Wants(3., Automatic));

	// The owner shows every round once and on time, also when the server report of one shot gets lost.
	for (const int32 Lost : {0, 1, 3, 5})
	{
		constexpr int32 Rounds = 5;
		constexpr double Interval = .08, Trip = .15;
		FSearchDestroyPrediction Predicted;
		Predicted.Reset(Rounds);
		TArray<double> Shots;
		int32 Reports = 0, Repeated = 0;
		for (double Now = 0.; Now < 1.; Now += .01)
		{
			int32 Ammo = Rounds;
			for (const double At : Shots)
			{
				if (Now >= At + Trip) --Ammo;
			}
			Predicted.Update(Now, Ammo);
			while (Reports < Shots.Num() && Now >= Shots[Reports] + Trip)
			{
				if (++Reports != Lost && !Predicted.Report()) ++Repeated;
			}
			if (Predicted.Left() > 0 && (!Shots.Num() || Now >= Shots.Last() + Interval))
			{
				Predicted.Shot(Now);
				Shots.Add(Now);
			}
		}
		TestTrue(FString::Printf(TEXT("Lost report %d: %d of %d rounds shown, %d twice, last at %.2f s"),
			Lost, Shots.Num(), Rounds, Repeated, Shots.Last()),
			Shots.Num() == Rounds && !Repeated && Shots.Last() < (Rounds - 1) * (Interval + .02));
	}
	FSearchDestroyPrediction Refused;
	Refused.Reset(1);
	Refused.Shot(1.);
	Refused.Update(1.4, 1);
	TestEqual(TEXT("Wait for an open shot"), Refused.Left(), 0);
	Refused.Update(1.6, 1);
	TestEqual(TEXT("A refused shot gives its round back"), Refused.Left(), 1);
	TestFalse(TEXT("Show a later report of the server"), Refused.Report());
	Refused.Update(1.7, 30);
	TestEqual(TEXT("Full magazine after a reload"), Refused.Left(), 30);

	for (const bool bProMod : {false, true})
	{
		for (int32 Slot = 0; Slot < FieldTuning::WeaponCount; ++Slot)
		{
			const auto& Spec = FieldTuning::Spread(Slot, bProMod);
			FFieldSpread Spread;
			for (int32 Stance = 0; Stance < 3; ++Stance)
			{
				TestEqual(TEXT("Cold hip spread"), Spread.Cone(Spec, Stance, 0.f), Spec.Rest[Stance]);
				// Only the shotguns of the ProMod classes spread behind raised sights.
				const auto& Row = FieldTuning::Weapon(Slot);
				const bool bWide = bProMod && Row.Pellets > 1 && Row.Match.Spec.Capacity > 0;
				TestEqual(TEXT("Sights"), Spread.Cone(Spec, Stance, 1.f), bWide ? 5.5f : 0.f);
				TestTrue(TEXT("Lower stances are at least as steady"), !Stance || Spec.Rest[Stance] <= Spec.Rest[Stance - 1]);
			}
			for (int32 I = 0; I < 20; ++I) Spread.Shot(Spec);
			TestTrue(TEXT("Spread stops at its limit"), Spread.Cone(Spec, 0, 0.f) <= Spec.Full[0] + 1.e-3f);
			for (int32 I = 0; I < 120; ++I) Spread.Tick(Spec, 0., 1. / 60.);
			TestEqual(TEXT("Standing still cools down"), Spread.Cone(Spec, 0, 0.f), Spec.Rest[0]);
		}
	}
	FMath::RandInit(7);
	const FVector Forward = FRotator(12., 33., 0.).Vector();
	TestTrue(TEXT("No cone keeps the exact direction"), FieldTuning::Scatter(Forward, 0., .3, 1.) == Forward);
	double Widest = 0.;
	for (int32 I = 0; I < 2000; ++I)
	{
		const FVector Shot = FieldTuning::Scatter(Forward, 5., FMath::FRand(), FMath::FRand());
		Widest = FMath::Max(Widest, FMath::RadiansToDegrees(FMath::Acos(FMath::Min(1., FVector::DotProduct(Shot, Forward)))));
	}
	TestTrue(TEXT("Shots fill the cone and stay inside"), Widest > 4.5 && Widest < 5.001);

	for (const double Rate : {30., 60., 240.})
	{
		for (int32 Slot = 0; Slot < FieldTuning::WeaponCount; ++Slot)
		{
			// Only the weapons that a ProMod class can carry have a kick of their own.
			if (FieldTuning::Weapon(Slot).Match.Spec.Capacity == 0) continue;
			const auto& Kick = FieldTuning::Kick(Slot, false);
			double Angle = 0., Speed = Kick.UpMax, Peak = 0.;
			for (double Time = 0.; Time < 2.; Time += 1. / Rate)
			{
				FFieldRecoil::Swing(Angle, Speed, Kick.Brake, 1. / Rate);
				Peak = FMath::Max(Peak, Angle);
			}
			TestTrue(TEXT("Kick rises, stays bounded and returns to zero"), Peak > .5 && Peak <= 10. && Angle == 0. && Speed == 0.);
		}
	}
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldBurstTest, "CallOfProMod.Equipment.FieldBurst",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldBurstTest::RunTest(const FString& Parameters)
{
	constexpr int32 Heron = FieldWeapon::Heron;
	const auto& Spec = FieldTuning::Spec(Heron);
	if (!TestTrue(TEXT("Three rounds and a pause"), Spec.Burst == 3 && Spec.Pause > Spec.Interval && !Spec.bAutomatic)) return false;
	struct FGun
	{
		FSearchDestroyRifle Rifle;
		FSearchDestroyGunPose Pose;
		FSearchDestroyTrigger Trigger;
		TArray<double> Shots;

		FGun() { Rifle.Select(Pose, FieldWeapon::Heron, 0.); }
		// The same steps as the server takes on each frame.
		void Step(double Now, double Dt)
		{
			const auto& Own = Pose.Spec();
			const double Held = Trigger.Continues(Own) ? Dt : 0.;
			if (Trigger.Wants(Now, Own) && Rifle.TryShot(Pose, Now, Held, Trigger.Pauses()))
			{
				Trigger.Fired(Own);
				Shots.Add(Now);
			}
			if (!Rifle.Ammo[Pose.Slot]) Trigger.Stop();
		}
	};

	for (const double Rate : {30., 60., 144.})
	{
		const double Frame = 1. / Rate;
		const FString Tag = FString::Printf(TEXT(" at %.0f fps"), Rate);

		FGun Tap;
		Tap.Trigger.Press(1.);
		Tap.Step(1., 0.);
		Tap.Trigger.Release();
		for (int32 I = 1; I < Rate; ++I) Tap.Step(1. + I * Frame, Frame);
		if (!TestEqual(TEXT("A short click still fires the whole burst") + Tag, Tap.Shots.Num(), 3)) return false;
		TestTrue(TEXT("Burst cadence") + Tag, FMath::Abs(Tap.Shots[2] - Tap.Shots[0] - 2. * Spec.Interval) < Frame + 1.e-4);
		TestEqual(TEXT("Three rounds spent") + Tag, Tap.Rifle.Ammo[Heron], Spec.Capacity - 3);

		FGun Hold;
		Hold.Trigger.Press(1.);
		for (int32 I = 0; I < Rate; ++I) Hold.Step(1. + I * Frame, I ? Frame : 0.);
		TestEqual(TEXT("A held trigger is one burst") + Tag, Hold.Shots.Num(), 3);

		// Click as fast as the frames allow. The pause decides when the next burst starts.
		FGun Spam;
		for (int32 I = 0; I < 2. * Rate; ++I)
		{
			const double Now = 1. + I * Frame;
			Spam.Trigger.Release();
			Spam.Trigger.Press(Now);
			Spam.Step(Now, I ? Frame : 0.);
		}
		if (!TestTrue(TEXT("Several bursts") + Tag, Spam.Shots.Num() > 9)) return false;
		for (int32 I = 3; I < Spam.Shots.Num(); I += 3)
		{
			const double Pause = Spam.Shots[I] - Spam.Shots[I - 1];
			TestTrue(TEXT("Clicking faster never shortens the pause") + Tag, Pause > Spec.Pause - Frame - 1.e-4 && Pause < Spec.Pause + Frame + 1.e-4);
		}
	}

	auto Begin = [](FGun& Gun)
	{
		Gun.Trigger.Press(1.);
		Gun.Step(1., 0.);
		Gun.Trigger.Release();
	};
	FGun Lowered, Switched, Last;
	Begin(Lowered);
	Lowered.Trigger.Delay(1.01); // A sprint.
	Lowered.Step(1.2, .02);
	TestEqual(TEXT("A sprint ends the burst"), Lowered.Shots.Num(), 1);
	Begin(Switched);
	Switched.Trigger.Drop();
	Switched.Rifle.Select(Switched.Pose, FieldWeapon::Kestrel, 1.01);
	Switched.Step(2., .02);
	TestEqual(TEXT("No burst round from the next weapon"), Switched.Shots.Num(), 1);
	Last.Rifle.Ammo[Heron] = 2;
	Begin(Last);
	for (int32 I = 1; I < 60; ++I) Last.Step(1. + I / 60., 1. / 60.);
	TestTrue(TEXT("An empty magazine cuts the burst"), Last.Shots.Num() == 2 && Last.Rifle.Ammo[Heron] == 0);
	Last.Rifle.Ammo[Heron] = Spec.Capacity;
	Last.Step(3., 0.);
	TestEqual(TEXT("A new magazine does not finish it"), Last.Shots.Num(), 2);
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldHitboxTest, "CallOfProMod.Equipment.FieldHitbox",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldHitboxTest::RunTest(const FString& Parameters)
{
	using namespace FieldHitbox;
	using FieldTuning::EZone;
	const FVector Eye(0., 0., 164.);
	auto Aim = [&](const FPose& Body, const FVector& Point, FImpact& Out)
	{
		return Trace(Body, Eye, (Point - Eye).GetSafeNormal(), 30000., Out);
	};
	constexpr EStance Stances[] = { EStance::Stand, EStance::Walk, EStance::WalkBack, EStance::Sprint,
		EStance::Crouch, EStance::CrouchWalk, EStance::Prone, EStance::LeanLeft, EStance::LeanRight, EStance::Climb,
		EStance::Haul, EStance::Ledge, EStance::Vault, EStance::Kneel };
	static_assert(UE_ARRAY_COUNT(Stances) == StanceCount);
	for (const EStance Stance : Stances)
	{
		// The target faces the shooter.
		FPose Body = Rest(Stance);
		Body.Feet = FVector(1000., 50., 0.);
		Body.Yaw = 180.;
		FImpact Hit;
		TestTrue(TEXT("Head follows the stance"), Aim(Body, Body.At(Head), Hit) && Hit.Zone == EZone::Head);
		TestTrue(TEXT("Contact lies in front of the joint"), Hit.Distance < FVector::Dist(Eye, Body.At(Head)));
		TestTrue(TEXT("Chest"), Aim(Body, Body.At(Chest), Hit) && Hit.Zone <= EZone::Torso);
		TestTrue(TEXT("Knee can be hit"), Aim(Body, Body.At(LeftKnee), Hit));
		TestTrue(TEXT("Ankle can be hit"), Aim(Body, Body.At(RightAnkle), Hit));
		TestFalse(TEXT("Beside the body"), Aim(Body, Body.Feet + FVector(0., 90., 100.), Hit));
		TestFalse(TEXT("Out of range"), Trace(Body, Eye, (Body.At(Chest) - Eye).GetSafeNormal(), 500., Hit));
		TestFalse(TEXT("Behind the shooter"), Trace(Body, Eye, (Eye - Body.At(Chest)).GetSafeNormal(), 30000., Hit));
	}

	FImpact Hit;
	FPose Upright = Rest(EStance::Stand);
	Upright.Feet = FVector(1000., 0., 0.);
	Upright.Yaw = 180.;
	FPose Leaning = Rest(EStance::LeanRight);
	Leaning.Feet = Upright.Feet;
	Leaning.Yaw = Upright.Yaw;
	TestTrue(TEXT("Lean moves the head"), Leaning.At(Head).Y < Upright.At(Head).Y - 20.);
	TestFalse(TEXT("An upright head is not at the leaning spot"), Aim(Upright, Leaning.At(Head), Hit) && Hit.Zone == EZone::Head);
	TestTrue(TEXT("Leg"), Aim(Upright, Upright.At(LeftAnkle), Hit) && Hit.Zone == EZone::Limb);

	FPose Low = Rest(EStance::Crouch);
	const FVector Level = Low.Joints[Head];
	Bend(Low, 0., 1., 0.);
	TestTrue(TEXT("Low lean to the right"), Low.Joints[Head].Y > Level.Y + 15. && Low.Joints[Pelvis] == Rest(EStance::Crouch).Joints[Pelvis]);
	FPose Strolling = Rest(EStance::Walk);
	Bend(Strolling, 0., .8, 0.);
	TestTrue(TEXT("A walking lean stays close to the standing one"),
		FMath::Abs(Strolling.Joints[Head].Y - Rest(EStance::LeanRight).Joints[Head].Y) < 12.);
	FPose High = Rest(EStance::Stand);
	Bend(High, 40., 0., 0.);
	TestTrue(TEXT("Looking up lifts the hands"), High.Joints[RightHand].Z > Upright.Joints[RightHand].Z + 10.);
	TestEqual(TEXT("Standing pitch limit"), ClampPitch(300., false), -45.);
	TestEqual(TEXT("Prone pitch limit"), ClampPitch(80., true), 35.);

	FMotion Motion;
	Motion.Advance(EStance::Crouch, .135);
	const double Middle = Motion.Get().Joints[Head].Z;
	TestTrue(TEXT("Stance changes over time"), Middle < Upright.Joints[Head].Z - 10. && Middle > Level.Z + 10.);
	Motion.Advance(EStance::Crouch, .2);
	TestTrue(TEXT("Stance settles"), Motion.Get().Joints[Head].Equals(Level, 1.e-6));
	Motion.Advance(EStance::Stand, .1);
	TestTrue(TEXT("Rising takes as long as the visible body"), Motion.Get().Joints[Head].Z < Upright.Joints[Head].Z - 20.);
	Motion.Advance(EStance::Stand, .11);
	TestTrue(TEXT("Risen"), Motion.Get().Joints[Head].Equals(Upright.Joints[Head], 1.e-6));

	for (const bool bOver : { false, true })
	{
		// At the speed of a real climb, from 145 cm below the edge.
		FMotion Climb;
		Climb.Advance(EStance::Stand, 1.);
		double Left = 145., Across = 0.;
		auto Move = [&](double Seconds)
		{
			for (double Time = 0.; Time < Seconds; Time += 1. / 120.)
			{
				if (Left > 0.) Left -= 2.;
				else Across += 340. / 120.;
				Climb.Advance(Obstacle(Left, Across, bOver), 1. / 120.);
			}
			return Climb.Get().Joints[Head].Z;
		};
		TestTrue(TEXT("Hands reach up first"), Move(.2) > 145.);
		const double Folded = Move(.4);
		TestTrue(TEXT("The body folds over the edge"), bOver ? Folded < 95. : Folded > 105. && Folded < 125.);
		TestTrue(TEXT("The body rises again behind it"), Move(bOver ? .28 : .22) > 135.);
	}
	TestTrue(TEXT("A low edge skips the pull"), Obstacle(70., 0., false) == EStance::Ledge && Obstacle(70., 0., true) == EStance::Vault);

	// Eight centimetres per frame at 60 fps.
	FHistory History;
	FPose Live = Rest(EStance::Walk);
	constexpr double Frame = 1. / 60.;
	for (int32 I = 0; I < 30; ++I)
	{
		Live.Feet = FVector(I * 8., 0., 0.);
		History.Add(I * Frame, Live);
	}
	const double Now = 30 * Frame;
	Live.Feet = FVector(240., 0., 0.);
	TestTrue(TEXT("No delay uses the live body"), History.At(Now, Now, Live).Feet == Live.Feet);
	TestTrue(TEXT("Between two frames"), History.At(Now - 6.5 * Frame, Now, Live).Feet.Equals(FVector(188., 0., 0.), 1.e-6));
	TestTrue(TEXT("Never older than the record"), History.At(Now - 5., Now, Live).Feet.X >= 240. - .32 * 480.);
	Live.Feet = FVector(5000., 0., 0.);
	TestTrue(TEXT("No blend across a teleport"), History.At(Now - .1, Now, Live).Feet == Live.Feet);
	return !HasAnyErrors();
}

#endif
