#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Equipment/FieldFeedback.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "Input/DesktopControls.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldFeedbackTest, "CallOfProMod.Equipment.FieldFeedback",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldFeedbackTest::RunTest(const FString& Parameters)
{
	using namespace FieldFeedback;
	TestTrue(TEXT("No overlay after recovery or death"), EdgeOpacity(100,.2f) == 0 && EdgeOpacity(0,.1f) == 0);
	TestTrue(TEXT("Low HP pulses with greater opacity"), EdgeOpacity(5,1) > EdgeOpacity(70,1) &&
		EdgeOpacity(5,1) != EdgeOpacity(5,1.3f) && EdgeOpacity(70,1) == EdgeOpacity(70,1.3f));
	TestTrue(TEXT("Bearing ages out independently of recovery"), DirectionOpacity(.1f) == 1 &&
		DirectionOpacity(1.7f) > 0 && DirectionOpacity(2) == 0 && EdgeOpacity(20,2) > 0);
	TestTrue(TEXT("Only critical and alive"), !NeedsBreath(0) && NeedsBreath(1) &&
		NeedsBreath(34) && !NeedsBreath(35) && !NeedsBreath(100));
	const auto& PCM = BreathSamples();
	int32 Peak = 0;
	for (const int16 Sample : PCM) Peak = FMath::Max(Peak, FMath::Abs(int32(Sample)));
	TestTrue(TEXT("Breath has signal, headroom and quiet endpoints"), PCM.Num() > BreathRate &&
		PCM[0] == 0 && PCM.Last() == 0 && Peak > 2000 && Peak < 20000);
	using namespace FieldGrenadeTuning;
	TestTrue(TEXT("Looking away reduces flash and no infinite afterimage"),
		Exposure(300,-1) < Exposure(300,1) && Exposure(FlashRange,1) == 0 && Fade(1,2.21f) == 0);
	TestTrue(TEXT("Blast falloff and range"), Damage(100) > 100 && Damage(400) < 100 &&
		Damage(400) > 0 && Damage(FragRange) == 0);
	ProMod::FDesktopControls Keys;
	Keys.Rebind(Keys.Find(EKeys::Four), EKeys::Five);
	FKey Key = EKeys::Five;
	TestTrue(TEXT("Rebinding swaps throw actions without affecting the objective"), Keys.Route(Key) &&
		Key == EKeys::Four && Keys.KeyForAction(EKeys::Five) == EKeys::Four &&
		Keys.KeyForAction(EKeys::G) == EKeys::G && Keys.KeyForAction(EKeys::F) == EKeys::F);
	return !HasAnyErrors();
}
#endif
