#include "UI/Loadouts.h"

#include "Misc/ConfigCacheIni.h"

namespace ProMod
{
namespace
{
constexpr TCHAR LoadoutSection[] = TEXT("CallOfProMod.Loadouts");
}

bool FLoadouts::IsValidName(const FString& Value)
{
	if (Value.IsEmpty() || Value.Len() > MaxNameLength || Value[0] == ' ' || Value[Value.Len() - 1] == ' ') return false;
	for (const TCHAR Ch : Value)
	{
		if (!(Ch >= 'A' && Ch <= 'Z') && !(Ch >= '0' && Ch <= '9') && Ch != '-' && Ch != '_' && Ch != ' ')
		{
			return false;
		}
	}
	return true;
}

void FLoadouts::Load(const FString& Ini)
{
	*this = FLoadouts{};
	if (!GConfig || Ini.IsEmpty()) return;

	// Reject malformed or overflowing values before narrowing to a byte.
	// A bad field leaves its own default intact.
	auto ReadId = [&Ini](const TCHAR* Key, int32 Limit, int32 Fallback)
	{
		FString Value;
		if (!GConfig->GetString(LoadoutSection, Key, Value, Ini) || Value.IsEmpty() || Value.Len() > 3) return Fallback;
		int32 Id = 0;
		for (const TCHAR Ch : Value)
		{
			if (Ch < '0' || Ch > '9') return Fallback;
			Id = Id * 10 + (Ch - '0');
		}
		return Id < Limit ? Id : Fallback;
	};
	Active = ReadId(TEXT("Active"), Count, 0);
	bSmoke = ReadId(TEXT("Smoke"), 2, 0) == 1;
	Kit = ReadId(TEXT("Kit"), FieldTuning::ClassCount + 1, INDEX_NONE);
	for (int32 I = 0; I < Count; ++I)
	{
		FLoadoutPreset& Preset = Presets[I];
		FString Name;
		if (GConfig->GetString(LoadoutSection, *FString::Printf(TEXT("Name%d"), I), Name, Ini) && IsValidName(Name))
		{
			Preset.Name = MoveTemp(Name);
		}
		Preset.Choice.Weapon = uint8(ReadId(*FString::Printf(TEXT("Weapon%d"), I), FieldTuning::WeaponCount, Preset.Choice.Weapon));
		Preset.Choice.Outfit = uint8(ReadId(*FString::Printf(TEXT("Outfit%d"), I), 2, Preset.Choice.Outfit));
	}
	for (int32 I = 0; I < FieldTuning::ClassCount; ++I)
	{
		const int32 Weapon = ReadId(*FString::Printf(TEXT("Class%d"), I), FieldTuning::WeaponCount, Arms.Weapons[I]);
		if (FieldTuning::IsClassWeapon(I, Weapon)) Arms.Weapons[I] = uint8(Weapon);
	}
	const int32 Sidearm = ReadId(TEXT("Sidearm"), FieldTuning::WeaponCount, Arms.Sidearm);
	if (FieldTuning::IsClassSidearm(Sidearm)) Arms.Sidearm = uint8(Sidearm);
}

void FLoadouts::Save(const FString& Ini) const
{
	if (!GConfig || Ini.IsEmpty()) return;
	GConfig->SetInt(LoadoutSection, TEXT("Active"), Active >= 0 && Active < Count ? Active : 0, Ini);
	GConfig->SetInt(LoadoutSection, TEXT("Smoke"), bSmoke ? 1 : 0, Ini);
	if (Kit >= 0 && Kit <= FieldTuning::ClassCount) GConfig->SetInt(LoadoutSection, TEXT("Kit"), Kit, Ini);
	for (int32 I = 0; I < Count; ++I)
	{
		const FLoadoutPreset& Preset = Presets[I];
		if (IsValidName(Preset.Name))
		{
			GConfig->SetString(LoadoutSection, *FString::Printf(TEXT("Name%d"), I), *Preset.Name, Ini);
		}
		if (Preset.Choice.IsValid())
		{
			GConfig->SetInt(LoadoutSection, *FString::Printf(TEXT("Weapon%d"), I), Preset.Choice.Weapon, Ini);
			GConfig->SetInt(LoadoutSection, *FString::Printf(TEXT("Outfit%d"), I), Preset.Choice.Outfit, Ini);
		}
	}
	for (int32 I = 0; I < FieldTuning::ClassCount; ++I)
	{
		if (FieldTuning::IsClassWeapon(I, Arms.Weapons[I]))
		{
			GConfig->SetInt(LoadoutSection, *FString::Printf(TEXT("Class%d"), I), Arms.Weapons[I], Ini);
		}
	}
	if (FieldTuning::IsClassSidearm(Arms.Sidearm)) GConfig->SetInt(LoadoutSection, TEXT("Sidearm"), Arms.Sidearm, Ini);
}
}
