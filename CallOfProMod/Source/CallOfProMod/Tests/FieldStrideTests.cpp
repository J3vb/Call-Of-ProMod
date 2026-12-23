#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Animation/AnimSequence.h"
#include "Equipment/FieldStride.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldStrideTest, "CallOfProMod.Equipment.FieldStride",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldStrideTest::RunTest(const FString& Parameters)
{
	using EMode = FFieldGait::EMode;
	using namespace FieldStride;
	TestTrue(TEXT("Standing still has no stride"), Pick(EMode::Stand, false, 5., -5.).Clip.IsNone());
	TestEqual(TEXT("Forward"), Pick(EMode::Stand, false, 490., 0.).Clip, FName(TEXT("Walk")));
	TestEqual(TEXT("Right"), Pick(EMode::Stand, false, 0., 390.).Clip, FName(TEXT("WalkR")));
	TestEqual(TEXT("Back"), Pick(EMode::Stand, false, -340., 0.).Clip, FName(TEXT("WalkB")));
	TestEqual(TEXT("Back and left"), Pick(EMode::Stand, false, -200., -200.).Clip, FName(TEXT("WalkBL")));
	TestEqual(TEXT("Crouched left"), Pick(EMode::Crouch, false, 0., -200.).Clip, FName(TEXT("CrouchL")));
	TestEqual(TEXT("Crawl back"), Pick(EMode::Prone, false, -90., 0.).Clip, FName(TEXT("CrawlB")));
	TestEqual(TEXT("Sprint"), Pick(EMode::Stand, true, 695., 0.).Clip, FName(TEXT("Dash")));
	for (int32 Angle = -180; Angle < 180; Angle += 5)
	{
		const double Radians = FMath::DegreesToRadians(double(Angle));
		const FLoop Loop = Pick(EMode::Stand, false, 400. * FMath::Cos(Radians), 400. * FMath::Sin(Radians));
		TestTrue(FString::Printf(TEXT("Small correction at %d degrees"), Angle), FMath::Abs(Loop.Turn) < 22.6 && Loop.Length > 200.);
	}
	TestTrue(TEXT("Rungs repeat"), FMath::IsNearlyEqual(ClimbPhase(100.), ClimbPhase(100. + 2. * Rung), 1.e-6));
	TestTrue(TEXT("Climbing moves the cycle on"), ClimbPhase(20.) > ClimbPhase(10.));

	TestEqual(TEXT("A climb begins below the highest edge"), MantlePhase(145., 0., false), 0.);
	TestTrue(TEXT("A climb follows the height and then the distance"),
		MantlePhase(100., 0., true) < MantlePhase(20., 0., true) && MantlePhase(20., 0., true) < MantlePhase(-2., 0., true) &&
		MantlePhase(-2., 0., true) < MantlePhase(-2., 60., true));
	TestEqual(TEXT("The ledge is crossed"), MantlePhase(-2., 80., false), 1.);

	TestEqual(TEXT("Shot from the front"), Fall(EMode::Stand, 10., 0.), FName(TEXT("FallBack")));
	TestEqual(TEXT("Shot at a run"), Fall(EMode::Stand, 10., 480.), FName(TEXT("FallFront")));
	TestEqual(TEXT("Shot from behind"), Fall(EMode::Stand, 175., 0.), FName(TEXT("FallFront")));
	TestEqual(TEXT("Shot from the right"), Fall(EMode::Crouch, 90., 0.), FName(TEXT("FallLeft")));
	TestEqual(TEXT("Shot while prone"), Fall(EMode::Prone, 0., 0.), FName(TEXT("FallProne")));

	FFieldBodyState Body;
	Body.Plant(0., 0., false, .016);
	Body.Plant(20., 0., true, .016);
	TestTrue(TEXT("Boots stay in place in a small turn"), FMath::IsNearlyZero(Body.Boots[0], .01) && Body.Lift[0] == 0.);
	double Highest = 0.;
	for (int32 I = 0; I < 40; ++I)
	{
		Body.Plant(60., 0., true, .016);
		Highest = FMath::Max3(Highest, Body.Lift[0], Body.Lift[1]);
	}
	TestTrue(TEXT("Boots catch up with a step"), FMath::IsNearlyEqual(Body.Boots[0], 60., 1.) &&
		FMath::IsNearlyEqual(Body.Boots[1], 60., 1.) && Highest > 3.);

	for (const FName Name : Clips())
	{
		const FString Asset = TEXT("AS_Field_") + Name.ToString();
		const auto* Clip = LoadObject<UAnimSequence>(nullptr,
			*FString::Printf(TEXT("/Game/ProMod/Animations/Field/%s.%s"), *Asset, *Asset));
		TestTrue(Asset, Clip && Clip->GetPlayLength() > .4f);
	}
	return !HasAnyErrors();
}
#endif
