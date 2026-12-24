#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Replays/Killcam.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FKillcamTrackTest, "CallOfProMod.Replays.Killcam",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FKillcamTrackTest::RunTest(const FString& Parameters)
{
	using namespace ProMod;
	FKillcamTrack Track;
	FKillcamMoment Moment, Seen;
	TestFalse(TEXT("Nothing to show yet"), Track.Read(0., Seen));
	TestTrue(TEXT("Ready for the first moment"), Track.IsDue(0.));

	const auto Add = [&](double Time, double X, double Yaw)
	{
		Moment.Time = Time;
		Moment.Feet.SetLocation(FVector(X, 0, 0));
		Moment.Eye = FVector(X, 0, 164);
		Moment.View = FRotator(0, Yaw, 0);
		Track.Add(Moment);
	};
	Add(1., 0., 170.);
	Add(1.1, 40., -170.);
	TestTrue(TEXT("Between two moments"), Track.Read(1.05, Seen) && FMath::IsNearlyEqual(Seen.Eye.X, 20., .01) &&
		FMath::IsNearlyEqual(Seen.Feet.GetLocation().X, 20., .01));
	TestTrue(TEXT("The view takes the short way round"), FMath::Abs(FRotator::NormalizeAxis(Seen.View.Yaw - 180.)) < .01);
	TestTrue(TEXT("It never runs past the last moment"), Track.Read(9., Seen) && Seen.Time == 1.1 && Seen.Eye.X == 40.);
	TestTrue(TEXT("It never runs before the first"), Track.Read(0., Seen) && Seen.Time == 1.);
	TestTrue(TEXT("About thirty moments per second"), !Track.IsDue(1.11) && Track.IsDue(1.14));

	Add(2.1, 1040., 0.);
	TestTrue(TEXT("A stall of the PC keeps what came before"), Track.Num() == 3 && Track.First() == 1. &&
		Track.Read(1.6, Seen) && FMath::IsNearlyEqual(Seen.Eye.X, 540., .01));
	Moment.Life = 1;
	Add(2.2, 1040., 0.);
	TestEqual(TEXT("Another body is another life"), Track.Num(), 1);
	Add(4., 2010., 0.);
	TestEqual(TEXT("So is a long absence"), Track.Num(), 1);
	Add(2., 2010., 0.);
	TestEqual(TEXT("And a clock that goes back"), Track.Num(), 1);

	for (int32 I = 1; I <= 600; ++I) Add(2. + I / 30., 2010., 0.);
	TestTrue(TEXT("Only the last seconds stay"), Track.Last() - Track.First() <= FKillcamTrack::Seconds + .001 && Track.Num() <= 212);

	const double Shot = Track.Last() + .05;
	Track.Fire(Shot);
	TestTrue(TEXT("A shot after the last pose is there"), Track.LastShot(Shot) == Shot);
	TestTrue(TEXT("Not before its time"), Track.LastShot(Shot - .01) < 0.);
	FKillcamMoment Again;
	Track.Read(Track.Last(), Again);
	++Again.Life;
	Again.Time = Shot + .1;
	Track.Add(Again);
	TestTrue(TEXT("Another life drops the shots"), Track.LastShot(Again.Time) < 0.);
	return true;
}

#endif
