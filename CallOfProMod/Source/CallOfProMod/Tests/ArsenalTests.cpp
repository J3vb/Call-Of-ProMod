#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Engine/SkeletalMesh.h"
#include "Equipment/FieldArsenal.h"
#include "Equipment/FieldTuning.h"
#include "ReferenceSkeleton.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldWeaponsTest, "CallOfProMod.Equipment.FieldWeapons",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldWeaponsTest::RunTest(const FString& Parameters)
{
	using namespace FieldTuning;
	TArray<FString> Labels;
	for (int32 Slot = 0; Slot < WeaponCount; ++Slot)
	{
		const FWeapon& Row = Weapon(Slot);
		const FString Name(Row.Label);
		TestFalse(TEXT("Unique label ") + Name, Labels.Contains(Name));
		Labels.Add(Name);
		TestTrue(TEXT("Known action and pellets ") + Name, Row.Pellets > 0 && *Row.Type && *Row.Model &&
			Cycles(Slot) == ((Row.Action == EAction::Pump && Slot != FieldWeapon::Nightjar) ||
				(Row.Action == EAction::Bolt && Slot != FieldWeapon::Magpie)));
		for (const bool bProMod : {false, true})
		{
			const FRules& Own = Rules(Slot, bProMod);
			const FWeaponSpec& Handling = Own.Spec;
			const FString Tag = Name + (bProMod ? TEXT(" in ProMod") : TEXT(" in standard"));
			TestTrue(Tag + TEXT(" magazine and rate"), Handling.Capacity > 0 && Own.Reserve >= Handling.Capacity && Handling.Interval > 0.f);
			TestTrue(Tag + TEXT(" sights"), Handling.AimIn > 0.f && Handling.AimOut > 0.f && Handling.Zoom > 0.f && Handling.Zoom < 1.f);
			TestTrue(Tag + TEXT(" reload"), Handling.LoadsRounds() ?
				Handling.Rounds.OpenLoad < Handling.Rounds.Open && Handling.Rounds.EachLoad < Handling.Rounds.Each && Handling.Rounds.Close > 0.f :
				Handling.Reload > Handling.LoadSeconds(false) && Handling.EmptyReload > Handling.LoadSeconds(true) &&
					(Handling.EmptyReload >= Handling.Reload || Slot == FieldWeapon::Magpie));
			TestTrue(Tag + TEXT(" burst"), !Handling.Burst || (Handling.Burst > 1 && !Handling.bAutomatic && Handling.Pause > Handling.Interval));
			TestTrue(Tag + TEXT(" damage falls with distance"), Own.Bullet.Near >= Own.Bullet.Far && Own.Bullet.NearEnd < Own.Bullet.FarStart);
			for (int32 Stance = 0; Stance < 3; ++Stance)
			{
				TestTrue(Tag + TEXT(" spread"), Own.Spread.Full[Stance] >= Own.Spread.Rest[Stance]);
			}
		}
		if (Row.Match.Spec.Capacity)
		{
			TestTrue(Name + TEXT(" has every ProMod value"), Row.Match.Kick.Brake > 0.f && Row.Match.AimPace > 0.f &&
				Row.Match.AimPace < 1.f && Row.Match.Bullet.Near > 0.);
		}
	}
	TestTrue(TEXT("An unknown slot is no weapon"), !IsWeapon(INDEX_NONE) && !IsWeapon(Unarmed) && !Reserve(Unarmed) &&
		!HasScope(Unarmed) && !IsSidearm(Unarmed) && !Cycles(Unarmed));

	for (int32 Id = 0; Id < ClassCount; ++Id)
	{
		TestTrue(TEXT("Every class has a default"), IsClassWeapon(Id, ClassWeapon(Id)));
		for (const int32 Slot : ClassWeapons[Id])
		{
			if (Slot == INDEX_NONE) continue;
			TestTrue(TEXT("Class weapon with ProMod values"), Weapon(Slot).Match.Spec.Capacity > 0 && !IsSidearm(Slot));
			for (int32 Other = 0; Other < ClassCount; ++Other)
			{
				TestEqual(TEXT("One class per weapon"), IsClassWeapon(Other, Slot), Other == Id);
			}
		}
	}
	for (const int32 Slot : ClassSidearms)
	{
		TestTrue(TEXT("Sidearm with ProMod values"), IsSidearm(Slot) && Weapon(Slot).Match.Spec.Capacity > 0);
	}
	TestTrue(TEXT("Unknown classes and weapons"), ClassWeapon(-1) == INDEX_NONE && ClassWeapon(ClassCount) == INDEX_NONE &&
		!IsClassWeapon(-1, 0) && !IsClassWeapon(ClassCount, 0) && !IsClassWeapon(1, INDEX_NONE) &&
		!IsClassWeapon(0, Unarmed) && !IsClassSidearm(FieldWeapon::Shrike) && !IsClassSidearm(INDEX_NONE));

	// Only weapons with a model of their own can be picked.
	TArray<int32> Available;
	for (int32 Slot = 0; Slot < WeaponCount; ++Slot)
	{
		if (FieldArsenal::HasModel(Slot)) Available.Add(Slot);
	}
	for (int32 Slot = 0; Slot <= FieldWeapon::AlderScoped; ++Slot)
	{
		TestTrue(TEXT("The first six weapons are always there"), Available.Contains(Slot));
	}
	if (Available.IsEmpty()) return false;
	TestFalse(TEXT("No model for an unknown slot"), FieldArsenal::HasModel(INDEX_NONE) || FieldArsenal::HasModel(Unarmed));
	for (int32 I = 0; I < Available.Num(); ++I)
	{
		const int32 After = Available[(I + 1) % Available.Num()];
		TestEqual(TEXT("Next model"), FieldArsenal::Next(Available[I], 1), After);
		TestEqual(TEXT("Previous model"), FieldArsenal::Next(After, -1), Available[I]);
	}
	TestEqual(TEXT("From empty hands to the first weapon"), FieldArsenal::Next(Unarmed, 1), Available[0]);
	TestEqual(TEXT("Or to the last"), FieldArsenal::Next(Unarmed, -1), Available.Last());
	for (int32 Id = 0; Id < ClassCount; ++Id)
	{
		const auto Choices = FieldArsenal::Primaries(Id);
		if (!TestTrue(TEXT("A class always has a weapon"), Choices.Num() > 0 && Choices[0] == ClassWeapon(Id))) return false;
		for (int32 I = 1; I < Choices.Num(); ++I)
		{
			TestTrue(TEXT("Other choices need a model"), IsClassWeapon(Id, Choices[I]) && Available.Contains(Choices[I]));
		}
	}
	TestTrue(TEXT("Sidearms begin with the Harrier"), FieldArsenal::Sidearms()[0] == FieldWeapon::Harrier);
	TestTrue(TEXT("No weapons for an unknown class"), FieldArsenal::Primaries(-1).IsEmpty() && FieldArsenal::Primaries(ClassCount).IsEmpty());

	// The view reads the sight, the muzzle and the support hand from each model.
	for (const int32 Slot : Available)
	{
		const FString Model = FString(TEXT("SKM_")) + Weapon(Slot).Model;
		const auto* Mesh = LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/ProMod/Weapons/Field/%s.%s"), *Model, *Model));
		if (!TestNotNull(TEXT("Model ") + Model, Mesh)) continue;
		for (const TCHAR* Bone : {TEXT("muzzle"), TEXT("sight"), TEXT("support_l")})
		{
			TestTrue(Model + TEXT(" bone ") + Bone, Mesh->GetRefSkeleton().FindBoneIndex(Bone) != INDEX_NONE);
		}
		const double Sight = Mesh->GetComposedRefPoseMatrix(FName(TEXT("sight"))).GetOrigin().Z;
		TestTrue(FString::Printf(TEXT("%s sight line at %.1f cm"), *Model, Sight), Sight > 6. && Sight < 21.);
	}
	AddInfo(FString::Printf(TEXT("%d of %d weapons have a model in this build"), Available.Num(), WeaponCount));
	return !HasAnyErrors();
}

#endif
