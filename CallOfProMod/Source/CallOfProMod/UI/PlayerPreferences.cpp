#include "UI/PlayerPreferences.h"

#include "Misc/ConfigCacheIni.h"

namespace ProMod
{
namespace
{
constexpr TCHAR ProfileSection[] = TEXT("CallOfProMod.LocalPlayer");

bool UseSavedProfile()
{
	return GConfig && !GGameUserSettingsIni.IsEmpty() && !GIsAutomationTesting && !FApp::IsUnattended();
}
}

bool FPlayerPreferences::IsCallsign(const FString& Value)
{
	if (Value.IsEmpty() || Value.Len() > 16) return false;
	for (const TCHAR Ch : Value)
	{
		if (!(Ch >= 'A' && Ch <= 'Z') && !(Ch >= '0' && Ch <= '9') && Ch != '-' && Ch != '_')
		{
			return false;
		}
	}
	return true;
}

void FPlayerPreferences::Load()
{
	if (!UseSavedProfile()) return;
	GConfig->GetString(ProfileSection, TEXT("Callsign"), Callsign, GGameUserSettingsIni);
	if (!IsCallsign(Callsign)) Callsign.Reset();
	auto ReadIndex = [](const TCHAR* Key, int32& Index, int32 Max)
	{
		GConfig->GetInt(ProfileSection, Key, Index, GGameUserSettingsIni);
		if (Index < 0 || Index > Max) Index = 0;
	};
	ReadIndex(TEXT("Highlight"), Highlight, 2);
	ReadIndex(TEXT("Primary"), Primary, 1);
	ReadIndex(TEXT("StartSlot"), StartSlot, 2);
	ReadIndex(TEXT("HudScale"), ScaleIndex, 2);
	ReadIndex(TEXT("Crosshair"), Crosshair, 2);
	GConfig->GetBool(ProfileSection, TEXT("MenuRain"), bRain, GGameUserSettingsIni);
	GConfig->GetInt(ProfileSection, TEXT("MasterVolume"), Volume, GGameUserSettingsIni);
	Volume = FMath::Clamp(Volume, 0, 100);
	Desktop.Load(GGameUserSettingsIni);
}

void FPlayerPreferences::Save() const
{
	if (!UseSavedProfile()) return;
	GConfig->SetString(ProfileSection, TEXT("Callsign"), *Callsign, GGameUserSettingsIni);
	GConfig->SetInt(ProfileSection, TEXT("Highlight"), Highlight, GGameUserSettingsIni);
	GConfig->SetInt(ProfileSection, TEXT("Primary"), Primary, GGameUserSettingsIni);
	GConfig->SetInt(ProfileSection, TEXT("StartSlot"), StartSlot, GGameUserSettingsIni);
	GConfig->SetInt(ProfileSection, TEXT("HudScale"), ScaleIndex, GGameUserSettingsIni);
	GConfig->SetInt(ProfileSection, TEXT("Crosshair"), Crosshair, GGameUserSettingsIni);
	GConfig->SetBool(ProfileSection, TEXT("MenuRain"), bRain, GGameUserSettingsIni);
	GConfig->SetInt(ProfileSection, TEXT("MasterVolume"), Volume, GGameUserSettingsIni);
	Desktop.Save(GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}
}
