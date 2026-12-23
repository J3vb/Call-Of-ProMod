#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "Equipment/FieldHands.h"
#include "Equipment/FieldMelee.h"
#include "Equipment/FieldTuning.h"
#include "Misc/PackageName.h"
#include "ReferenceSkeleton.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldHandsTest, "CallOfProMod.Equipment.FieldHands",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldHandsTest::RunTest(const FString& Parameters)
{
	using namespace FieldHands;

	// Shoulders. The arm always reaches, wherever the weapon goes in front of the player.
	const double Length = 56.;
	for (const bool bLeft : { false, true })
	{
		const FVector Start(0., bLeft ? -16. : 16., 146.);
		for (int32 X = 10; X <= 75; X += 5)
		{
			for (int32 Z = 100; Z <= 175; Z += 5)
			{
				const FVector Goal(X, bLeft ? 4. : 10., Z);
				const FVector Place = Shoulder(Goal, Start, bLeft, Length);
				if (FVector::Dist(Goal, Place) > .97 * Length + .001)
				{
					AddError(FString::Printf(TEXT("The arm misses a wrist at %d, %d"), X, Z));
				}
			}
		}
	}
	TestTrue(TEXT("The forearm takes half of a turn"), FMath::IsNearlyEqual(ForearmTurn(100., false), 55., .01) &&
		FMath::IsNearlyEqual(ForearmTurn(90., true), 49.5, .01));
	TestTrue(TEXT("The left palm never turns past its range"), ForearmTurn(-100., true) > 0. && ForearmTurn(-100., false) < 0.);

	// Loading round by round.
	const FieldTuning::FRounds Rounds{ 1.f, .8f, .5f, .3f, .75f };
	const float Total = Rounds.Seconds(3);
	TestTrue(TEXT("Opening"), Turns(Rounds, .5f, Total).Clip == TEXT("ReloadStart") && FMath::IsNearlyEqual(Turns(Rounds, .5f, Total).Share, .5f));
	TestTrue(TEXT("Second round"), Turns(Rounds, 1.25f, Total).Clip == TEXT("ReloadRound") && FMath::IsNearlyEqual(Turns(Rounds, 1.25f, Total).Share, .5f, .001f));
	TestTrue(TEXT("Third round"), Turns(Rounds, 1.625f, Total).Clip == TEXT("ReloadRound") && FMath::IsNearlyEqual(Turns(Rounds, 1.625f, Total).Share, .25f, .001f));
	TestTrue(TEXT("Closing"), Turns(Rounds, 2.375f, Total).Clip == TEXT("ReloadEnd") && FMath::IsNearlyEqual(Turns(Rounds, 2.375f, Total).Share, .5f, .001f));
	TestTrue(TEXT("Every share stays in its clip"), Turns(Rounds, -1.f, Total).Share == 0.f && Turns(Rounds, 9.f, Total).Share == 1.f);

	// Choice of the reload.
	FFieldClips Some;
	FFieldAction Action;
	Action.Seconds = 2.f;
	TestTrue(TEXT("No clips"), FieldHands::Reload(Some, Action, .5f).Clip.IsNone());
	Some.Arms.Add(TEXT("Reload"), nullptr);
	Action.bFromEmpty = true;
	TestTrue(TEXT("One reload serves both"), FieldHands::Reload(Some, Action, .5f).Clip == TEXT("Reload"));
	Some.Arms.Add(TEXT("ReloadEmpty"), nullptr);
	TestTrue(TEXT("From empty"), FieldHands::Reload(Some, Action, .5f).Clip == TEXT("ReloadEmpty"));
	Action.bFromEmpty = false;
	TestTrue(TEXT("With a round left"), FieldHands::Reload(Some, Action, .5f).Clip == TEXT("Reload"));
	for (const TCHAR* Name : { TEXT("ReloadStart"), TEXT("ReloadRound"), TEXT("ReloadEnd") }) Some.Arms.Add(Name, nullptr);
	TestTrue(TEXT("A magazine goes before single rounds"), FieldHands::Reload(Some, Action, .5f).Clip == TEXT("Reload"));
	Action.Rounds = Rounds;
	Action.Seconds = Total;
	TestTrue(TEXT("The table asks for single rounds"), FieldHands::Reload(Some, Action, .01f).Clip == TEXT("ReloadStart"));

	// Imported clips. A weapon without a Hold clip keeps the shared hands.
	const auto* Operator = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/ProMod/Characters/Field/SKM_FieldModern_Arms.SKM_FieldModern_Arms"));
	FRig Rig;
	if (!TestNotNull(TEXT("Operator arms"), Operator) || !TestTrue(TEXT("Two complete hands"), Rig.Build(*Operator))) return false;
	// The climb takes the left hand off the weapon and brings it back.
	const auto* Climb = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/ProMod/Animations/Field/AS_FieldFP_Mantle.AS_FieldFP_Mantle"));
	if (TestNotNull(TEXT("Climb of the owner"), Climb) && TestTrue(TEXT("The climb fits the operator"), Rig.Fits(*Climb)))
	{
		const FTransform Start = Rig.GripOf(*Climb, 0.f);
		FMoment Moments[3];
		for (int32 I = 0; I < 3; ++I) Rig.Sample(*Climb, Climb->GetPlayLength() * .5f * I, Start, Moments[I]);
		const auto Place = [&](int32 I, int32 Side) { return Moments[I].Hands[Side].GetTranslation(); };
		TestTrue(TEXT("The right hand keeps the weapon"), Place(0, 1).Equals(Place(1, 1), .1));
		TestTrue(TEXT("The left hand leaves the weapon"), FVector::Dist(Place(0, 0), Place(1, 0)) > 15.);
		TestTrue(TEXT("The left hand returns"), Place(0, 0).Equals(Place(2, 0), .1) && Moments[2].Gun.Equals(FTransform::Identity, .1));
	}
	// So does the knife attack. The knife goes away once the hand is low.
	const auto* Attack = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/ProMod/Animations/Field/AS_FieldFP_Melee.AS_FieldFP_Melee"));
	if (TestNotNull(TEXT("Knife attack"), Attack) && TestTrue(TEXT("The knife attack fits the operator"), Rig.Fits(*Attack)))
	{
		TestTrue(TEXT("The clip lasts as long as the attack"), FMath::IsNearlyEqual(Attack->GetPlayLength(), float(FieldMelee::Seconds), .02f));
		const FTransform Start = Rig.GripOf(*Attack, 0.f);
		FMoment Moments[4];
		const float Shares[] = { 0.f, .25f, .6f, 1.f };
		for (int32 I = 0; I < 4; ++I) Rig.Sample(*Attack, Attack->GetPlayLength() * Shares[I], Start, Moments[I]);
		const auto Height = [&](int32 I) { return (Moments[I].Hands[0] * Moments[I].Gun * Start).GetTranslation().Z; };
		TestTrue(TEXT("The slash runs high in front of the eyes"), Height(1) > Height(0) + 10.);
		TestTrue(TEXT("The knife disappears below the view"), Height(2) < Height(1) - 25.);
		TestTrue(TEXT("The left hand returns to the weapon"), Moments[0].Hands[0].Equals(Moments[3].Hands[0], .1) &&
			Moments[3].Gun.Equals(FTransform::Identity, .1));
	}
	int32 Weapons = 0, Count = 0;
	for (int32 Slot = 0; Slot < FieldTuning::WeaponCount; ++Slot)
	{
		const auto& Row = FieldTuning::Weapon(Slot);
		const FString Model(Row.Model);
		const FString Folder(TEXT("/Game/ProMod/Animations/Field/"));
		if (!FPackageName::DoesPackageExist(Folder + TEXT("AS_FieldFP_") + Model + TEXT("_Hold"))) continue;
		const FString Path = FString::Printf(TEXT("/Game/ProMod/Weapons/Field/SKM_%s.SKM_%s"), *Model, *Model);
		const auto* Gun = LoadObject<USkeletalMesh>(nullptr, *Path);
		if (!TestNotNull(TEXT("Weapon of the clips ") + Model, Gun)) continue;
		FFieldClips Own;
		Load(Own, Row, Rig, *Operator, *Gun);
		if (!TestTrue(Model + TEXT(" clips fit the operator"), Own.Has(Hold))) continue;
		++Weapons;
		const FTransform Rest = Rig.GripOf(*Own.Arms[Hold], 0.f);
		FMoment Moment;
		Rig.Sample(*Own.Arms[Hold], 0.f, Rest, Moment);
		const double Firing = Moment.Hands[1].GetTranslation().Length();
		const double Supporting = Moment.Hands[0].GetTranslation().Length();
		TestTrue(FString::Printf(TEXT("%s firing hand at %.1f cm"), *Model, Firing), Firing < 16.);
		TestTrue(FString::Printf(TEXT("%s support hand at %.1f cm"), *Model, Supporting), Supporting < 60.);
		TestTrue(Model + TEXT(" can be reloaded"), !FieldHands::Reload(Own, FFieldAction{ 2.f }, .5f).Clip.IsNone());
		for (const auto& Clip : Own.Arms)
		{
			++Count;
			const FString Tag = Clip.Value->GetName();
			const float Seconds = Clip.Value->GetPlayLength();
			const auto* Parts = Own.Gun.Find(Clip.Key);
			if (TestNotNull(Tag + TEXT(" has a clip for the weapon"), Parts))
			{
				TestTrue(Tag + TEXT(" runs as long as the weapon"), FMath::IsNearlyEqual(Seconds, (*Parts)->GetPlayLength(), .02f));
			}
			for (int32 I = 0; I <= 8; ++I)
			{
				Rig.Sample(*Clip.Value, Seconds * I / 8.f, Rest, Moment);
				bool bSound = !Moment.Gun.ContainsNaN() && Moment.Gun.GetTranslation().Length() < 90.;
				for (int32 Side = 0; Side < 2; ++Side)
				{
					// A hand that leaves the weapon stays within reach of it.
					bSound &= !Moment.Hands[Side].ContainsNaN() && Moment.Hands[Side].GetTranslation().Length() < 95.;
				}
				if (!bSound)
				{
					AddError(FString::Printf(TEXT("%s loses the weapon or a hand at %.2f s"), *Tag, Seconds * I / 8.f));
					break;
				}
			}
		}
	}
	AddInfo(FString::Printf(TEXT("%d weapons bring %d clips of their own"), Weapons, Count));
	return !HasAnyErrors();
}

#endif
