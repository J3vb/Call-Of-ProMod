#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Equipment/FieldFaction.h"
#include "Equipment/FieldHandling.h"
#include "Equipment/FieldHitbox.h"
#include "Equipment/FieldStride.h"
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
			for (const bool bProMod : {false, true})
			{
				for (const bool bAimed : {false, true})
				{
					const FString Name = FString::Printf(TEXT("%s, ProMod %d, aimed %d"), FieldTuning::Weapon(Slot).Model, bProMod, bAimed);
					const auto& Kick = FieldTuning::Kick(Slot, bAimed, bProMod);
					if (!TestTrue(Name + TEXT(" has a kick"), Kick.Brake > 0.f && Kick.UpMin < Kick.UpMax && Kick.RightMin < Kick.RightMax)) continue;
					double Angle = 0., Speed = Kick.UpMax, Peak = 0.;
					for (double Time = 0.; Time < 2.; Time += 1. / Rate)
					{
						FFieldRecoil::Swing(Angle, Speed, Kick.Brake, 1. / Rate);
						Peak = FMath::Max(Peak, Angle);
					}
					TestTrue(Name + TEXT(" rises, stays bounded and returns to zero"), Peak > .5 && Peak <= 10. && Angle == 0. && Speed == 0.);

					// A held trigger must not find the sights back in place before every shot.
					const auto& Spec = FieldTuning::Spec(Slot, bProMod);
					if (!Spec.bAutomatic) continue;
					Angle = 0.;
					Speed = Kick.UpMax;
					for (double Left = Spec.Interval; Left > 1.e-9; Left -= 1. / Rate)
					{
						FFieldRecoil::Swing(Angle, Speed, Kick.Brake, FMath::Min(Left, 1. / Rate));
					}
					TestTrue(Name + TEXT(" carries into the next shot"), Angle > .2);
				}
			}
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
	auto Standing = [&](FName Clip, double Share = 1.)
	{
		// The target faces the shooter.
		FPose Body = Sample(Clip, Share * ClipSeconds(Clip));
		Body.Feet = FVector(1000., 50., 0.);
		Body.Yaw = 180.;
		return Body;
	};
	TArray<FName> Names = FieldStride::Clips();
	Names.RemoveAll([](FName Name) { return Name.ToString().StartsWith(TEXT("Fall")); });
	for (const TCHAR* Name : { TEXT("Idle"), TEXT("ADS"), TEXT("LeanL"), TEXT("LeanR"), TEXT("Crouch"), TEXT("Prone"), TEXT("Jump"), TEXT("Land") }) Names.Add(Name);
	FImpact Hit;
	for (const FName Name : Names)
	{
		TestTrue(FString::Printf(TEXT("Hit shapes of %s"), *Name.ToString()), ClipSeconds(Name) > 0.);
		for (const double Share : { 0., .3, .55, .8, 1. })
		{
			const FPose Body = Standing(Name, Share);
			TestTrue(TEXT("Head follows the clip"), Aim(Body, Body.At(Head), Hit) && Hit.Zone == EZone::Head);
			TestTrue(TEXT("Contact lies in front of the joint"), Hit.Distance < FVector::Dist(Eye, Body.At(Head)));
			TestTrue(TEXT("Chest"), Aim(Body, Body.At(Ribs), Hit) && Hit.Zone <= EZone::Torso);
			TestTrue(TEXT("Knee can be hit"), Aim(Body, Body.At(LeftKnee), Hit));
			TestTrue(TEXT("Toe can be hit"), Aim(Body, Body.At(RightToe), Hit));
			TestFalse(TEXT("Beside the body"), Aim(Body, Body.Feet + FVector(0., 90., 100.), Hit));
			TestFalse(TEXT("Out of range"), Trace(Body, Eye, (Body.At(Ribs) - Eye).GetSafeNormal(), 500., Hit));
			TestFalse(TEXT("Behind the shooter"), Trace(Body, Eye, (Eye - Body.At(Ribs)).GetSafeNormal(), 30000., Hit));
		}
	}
	TestEqual(TEXT("Unknown clip"), ClipSeconds(TEXT("Nothing")), 0.);

	// The narrowest helmet is 21 cm wide and the face 17 cm. A round beside them passes.
	const FPose Upright = Standing(TEXT("Idle"));
	for (const double Side : { -1., 1. })
	{
		const FVector Out(0., Side, 0.);
		TestTrue(TEXT("Edge of the helmet"), Aim(Upright, Upright.At(Head) + 9. * Out, Hit) && Hit.Zone == EZone::Head);
		TestFalse(TEXT("Beside the helmet"), Aim(Upright, Upright.At(Head) + 12. * Out, Hit));
		TestFalse(TEXT("Beside the jaw"), Aim(Upright, Upright.At(Jaw) + 9.5 * Out, Hit));
	}
	TestFalse(TEXT("Over the helmet"), Aim(Upright, Upright.At(Head) + FVector(0., 0., 12.), Hit));

	FPose Wide = Upright;
	Wide.Crown = Crown(FieldFaction::Germans, 0);
	const FVector Rim = Upright.At(Head) + FVector(0., 11.5, 0.);
	TestTrue(TEXT("A wide helmet can be hit at its edge"), Aim(Wide, Rim, Hit) && Hit.Zone == EZone::Head);
	TestFalse(TEXT("A narrow one is not there"), Aim(Upright, Rim, Hit));
	TestTrue(TEXT("Each class has its own headgear"), Crown(FieldFaction::Marines, 1).Radius > Crown(FieldFaction::Marines, 2).Radius);
	TestEqual(TEXT("An unknown class wears the common helmet"), Crown(FieldFaction::OpFor, INDEX_NONE).Height, 168.);
	for (int32 Id = 0; Id < FieldFaction::Count; ++Id)
	{
		for (int32 Class = INDEX_NONE; Class < 5; ++Class) TestTrue(TEXT("Size of a head"), FMath::IsWithinInclusive(Crown(uint8(Id), Class).Radius, 9., 13.));
	}

	const FPose Leaning = Standing(TEXT("LeanR"));
	TestTrue(TEXT("Lean moves the head"), Leaning.At(Head).Y < Upright.At(Head).Y - 20.);
	TestFalse(TEXT("An upright head is not at the leaning spot"), Aim(Upright, Leaning.At(Head), Hit) && Hit.Zone == EZone::Head);
	TestTrue(TEXT("Leg"), Aim(Upright, Upright.At(LeftAnkle), Hit) && Hit.Zone == EZone::Limb);

	const FPose Level = Sample(TEXT("Crouch"), 1.);
	FPose Low = Level;
	Bend(Low, 0., 1., 0.);
	TestTrue(TEXT("Low lean to the right"), Low.Joints[Head].Y > Level.Joints[Head].Y + 15. && Low.Joints[LeftPelvis] == Level.Joints[LeftPelvis]);
	TestTrue(TEXT("The head keeps its shape in a lean"), FMath::IsNearlyEqual(FVector::Dist(Low.Joints[Head], Low.Joints[Jaw]),
		FVector::Dist(Level.Joints[Head], Level.Joints[Jaw]), 1.e-6));
	FPose High = Sample(TEXT("Idle"), 0.);
	const double Hands = High.Joints[RightHand].Z;
	Bend(High, 40., 0., 0.);
	TestTrue(TEXT("Looking up lifts the hands"), High.Joints[RightHand].Z > Hands + 10.);
	TestEqual(TEXT("Standing pitch limit"), ClampPitch(300., false), -45.);
	TestEqual(TEXT("Prone pitch limit"), ClampPitch(80., true), 35.);

	using EMode = FFieldGait::EMode;
	constexpr double Tick = 1. / 120.;
	auto Play = [&](FMotion& Motion, const FFieldGait& Gait, double Seconds, double Aiming = 0., double Yaw = 0.)
	{
		for (double Time = 0.; Time < Seconds - 1.e-6; Time += Tick) Motion.Advance(Gait, Yaw, Aiming, Tick);
		return Motion.Get();
	};
	FFieldGait Gait;
	FMotion Motion;
	const FVector Rested = Play(Motion, Gait, .5).Joints[Head];
	const double Lowered = Level.Joints[Head].Z;
	Gait.Mode = EMode::Crouch;
	const double Middle = Play(Motion, Gait, .14).Joints[Head].Z;
	TestTrue(TEXT("Stance changes over time"), Middle < Rested.Z - 10. && Middle > Lowered + 10.);
	TestTrue(TEXT("Stance settles"), Play(Motion, Gait, .3).Joints[Head].Equals(Level.Joints[Head], .2));
	Gait.Mode = EMode::Stand;
	TestTrue(TEXT("Rising takes as long as the visible body"), Play(Motion, Gait, .1).Joints[Head].Z < Rested.Z - 20.);
	TestTrue(TEXT("Risen"), Play(Motion, Gait, .2).Joints[Head].Equals(Rested, .2));

	const FVector Sights = Play(Motion, Gait, .4, 1.).Joints[Head];
	TestTrue(TEXT("The head comes to the sights"), Sights.X > Rested.X + 4. && Sights.Z < Rested.Z - 1.);
	Play(Motion, Gait, .4);
	Play(Motion, Gait, Tick, 0., 30.);
	TestTrue(TEXT("The boots stay in place while the view turns"), Motion.Get().Joints[LeftToe].Equals(
		FRotator(0., -30., 0.).RotateVector(Sample(TEXT("Idle"), 0.).Joints[LeftToe]), 3.));

	// Both legs swing past each other in one stride.
	FMotion Walking;
	Gait.Velocity = FVector(400., 0., 0.);
	double Ahead = -1000., Behind = 1000.;
	for (double Time = 0.; Time < 1.2; Time += Tick)
	{
		const FPose Step = Play(Walking, Gait, Tick);
		if (Time < .3) continue;
		const double Gap = Step.Joints[LeftAnkle].X - Step.Joints[RightAnkle].X;
		Ahead = FMath::Max(Ahead, Gap);
		Behind = FMath::Min(Behind, Gap);
	}
	TestTrue(TEXT("The legs follow the stride"), Ahead > 40. && Behind < -40.);

	for (const bool bOver : { false, true })
	{
		// At the speed of a real climb, from 145 cm below the edge.
		FMotion Climb;
		FFieldGait Climber;
		Play(Climb, Climber, .5);
		Climber.Mode = EMode::Mantle;
		Climber.bOver = bOver;
		Climber.Edge = 145.;
		double Lowest = 1000., Last = 0.;
		for (double Time = 0.; Time < (bOver ? .9 : .82); Time += Tick)
		{
			if (Climber.Height < Climber.Edge) Climber.Height += 2.;
			else Climber.Velocity = FVector(340., 0., 0.);
			Last = Play(Climb, Climber, Tick).Joints[Head].Z;
			Lowest = FMath::Min(Lowest, Last);
		}
		TestTrue(TEXT("The body folds over the edge"), bOver ? Lowest < 100. : Lowest > 95. && Lowest < 125.);
		TestTrue(TEXT("The body rises again behind it"), Last > 130.);
	}

	// Eight centimetres per frame at 60 fps.
	FHistory History;
	FPose Live = Sample(TEXT("Walk"), 0.);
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
