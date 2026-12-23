#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Engine/SkeletalMesh.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/FieldView.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldFactionTest, "CallOfProMod.Equipment.Factions",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldFactionTest::RunTest(const FString& Parameters)
{
	using namespace FieldFaction;
	TSet<uint8> Playable;
	const auto Load = [](const TCHAR* Outfit, const TCHAR* Module)
	{
		const FString Name = FString::Printf(TEXT("SKM_%s_%s"), Outfit, Module);
		return LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/ProMod/Characters/Field/%s.%s"), *Name, *Name));
	};
	const auto* Reference = Load(Spec(Marines).Outfit, TEXT("Body"));
	if (!TestNotNull(TEXT("Shared operator body"), Reference)) return false;
	for (int32 Pairing = 0; Pairing < PairingCount; ++Pairing)
	{
		const uint8 Blue = Side(Pairing, true), Orange = Side(Pairing, false);
		TestTrue(TEXT("Two different factions"), Blue != Orange && Blue < Count && Orange < Count);
		TestFalse(TEXT("Britain never meets the USSR"), (Blue == British && Orange == Soviets) || (Blue == Soviets && Orange == British));
		TestFalse(TEXT("The Marines never meet Taiga"), (Blue == Marines && Orange == Taiga) || (Blue == Taiga && Orange == Marines));
		Playable.Add(Blue);
		Playable.Add(Orange);
		if (!IsInstalled(Pairing))
		{
			AddInfo(FString::Printf(TEXT("%s is not imported yet"), *Label(Pairing)));
			continue;
		}
		for (const uint8 Id : { Blue, Orange })
		{
			for (const TCHAR* Module : { TEXT("Body"), TEXT("Arms"), TEXT("Vest"), TEXT("Gear"), UFieldView::Headgear(Id, INDEX_NONE),
				UFieldView::Headgear(Id, 0), UFieldView::Headgear(Id, 1), UFieldView::Headgear(Id, 2), UFieldView::Headgear(Id, 3) })
			{
				const auto* Mesh = Load(Spec(Id).Outfit, Module);
				if (!TestNotNull(*FString::Printf(TEXT("%s %s"), Spec(Id).Label, Module), Mesh)) return false;
				TestTrue(TEXT("Shared skeleton"), Mesh->GetSkeleton() == Reference->GetSkeleton());
			}
		}
	}
	TestEqual(TEXT("Every faction is playable"), Playable.Num(), int32(Count));
	TestEqual(TEXT("Default teams"), Label(0), FString(TEXT("MARINES V OPFOR")));
	TestTrue(TEXT("Unknown pairings are never installed"), !IsInstalled(-1) && !IsInstalled(PairingCount));
	TestTrue(TEXT("Unknown pairings fall back"), Side(PairingCount, true) == Marines && Side(-1, false) == OpFor);
	int32 Current = 0, Steps = 0;
	do
	{
		const int32 Following = Next(Current, 1);
		TestTrue(TEXT("Only installed teams can be chosen"), IsInstalled(Following));
		TestEqual(TEXT("Both directions agree"), Next(Following, -1), Current);
		Current = Following;
	} while (Current && ++Steps < PairingCount);
	TestEqual(TEXT("The choice wraps around"), Current, 0);
	return !HasAnyErrors();
}

#endif
