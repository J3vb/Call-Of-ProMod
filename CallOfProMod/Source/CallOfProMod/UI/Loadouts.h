#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldTuning.h"

namespace ProMod
{
// Only these two IDs are relevant to a standard spawn request. The server
// must also check its own rules before applying a choice to a new life.
struct FLoadoutChoice
{
	uint8 Weapon = 0;
	uint8 Outfit = 0; // 0 Modern, 1 Heritage

	bool IsValid() const { return FieldTuning::IsWeapon(Weapon) && Outfit < 2; }
};

struct FLoadoutPreset
{
	FString Name;
	FLoadoutChoice Choice;
};

/** The weapon of each class and one sidearm for all of them. */
struct FClassArms
{
	uint8 Weapons[FieldTuning::ClassCount] = { uint8(FieldTuning::ClassWeapon(0)), uint8(FieldTuning::ClassWeapon(1)),
		uint8(FieldTuning::ClassWeapon(2)), uint8(FieldTuning::ClassWeapon(3)) };
	uint8 Sidearm = uint8(FieldTuning::ClassSidearms[0]);

	bool operator==(const FClassArms&) const = default;
};

struct FLoadouts
{
	static constexpr int32 Count = 6;
	static constexpr int32 MaxNameLength = 16;

	FLoadoutPreset Presets[Count] = {
		{ TEXT("VANGUARD"),  { 0, 0 } },
		{ TEXT("OVERWATCH"), { 1, 1 } },
		{ TEXT("OUTRIDER"),  { 2, 1 } },
		{ TEXT("LOOKOUT"),   { 3, 0 } },
		{ TEXT("SENTINEL"),  { 4, 0 } },
		{ TEXT("RANGER"),    { 5, 1 } }
	};
	int32 Active = 0;
	bool bSmoke = false; // The choice between flash and smoke, for every class and the own loadout.
	int32 Kit = INDEX_NONE; // The latest class in a standard match, or ClassCount for the own loadout.
	FClassArms Arms;

	const FLoadoutPreset& Current() const { return Presets[Active >= 0 && Active < Count ? Active : 0]; }
	static bool IsValidName(const FString& Value);
	void Load(const FString& Ini);
	void Save(const FString& Ini) const;
};
}
