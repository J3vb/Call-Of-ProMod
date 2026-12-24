#include "UI/PlayerPreferences.h"

#include "Equipment/FieldFaction.h"
#include "Match/Weather.h"
#include "Misc/ConfigCacheIni.h"
#include "UI/TextEntry.h"

namespace ProMod
{
namespace
{
constexpr TCHAR ProfileSection[] = TEXT("CallOfProMod.LocalPlayer");
#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
FString TestProfileIni;
#endif

FString ProfileIni()
{
	if (!GConfig) return {};
#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
	if (GIsAutomationTesting) return TestProfileIni;
#endif
	if (GIsAutomationTesting || FApp::IsUnattended()) return {};
	return GGameUserSettingsIni;
}
}

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
void FPlayerPreferences::SetTestProfile(const FString& Ini)
{
	// Never redirect the engine's settings file. Only the opted-in test reads
	// or writes preferences, and only through its isolated file.
	TestProfileIni.Reset();
	if (GIsAutomationTesting && !Ini.IsEmpty() && !FPaths::IsSamePath(Ini, GGameUserSettingsIni))
	{
		TestProfileIni = Ini;
	}
}
#endif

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
	const FString Ini = ProfileIni();
	if (Ini.IsEmpty()) return;
	GConfig->GetString(ProfileSection, TEXT("Callsign"), Callsign, Ini);
	if (!IsCallsign(Callsign)) Callsign.Reset();
	auto ReadIndex = [&Ini](const TCHAR* Key, int32& Index, int32 Max)
	{
		GConfig->GetInt(ProfileSection, Key, Index, Ini);
		if (Index < 0 || Index > Max) Index = 0;
	};
	ReadIndex(TEXT("Highlight"), Highlight, 2);
	ReadIndex(TEXT("Primary"), Primary, 1);
	ReadIndex(TEXT("StartSlot"), StartSlot, 2);
	ReadIndex(TEXT("HudScale"), ScaleIndex, 2);
	for (int32 I = 0; I < FCrosshair::Count; ++I)
	{
		int32 Value = Crosshair.Values[I];
		GConfig->GetInt(ProfileSection, ANSI_TO_TCHAR(FCrosshair::Rows[I].Key), Value, Ini);
		Crosshair.Set(I, Value);
	}
	GConfig->GetBool(ProfileSection, TEXT("MenuRain"), bRain, Ini);
	GConfig->GetInt(ProfileSection, TEXT("MasterVolume"), Volume, Ini);
	Volume = FMath::Clamp(Volume, 0, 100);
	GConfig->GetBool(ProfileSection, TEXT("HostProMod"), bProModHost, Ini);
	GConfig->GetBool(ProfileSection, TEXT("RecordDemos"), bRecordDemos, Ini);
	ReadIndex(TEXT("HostTeams"), HostTeams, FieldFaction::PairingCount - 1);
	ReadIndex(TEXT("HostBots"), HostBots, BotLevels);
	ReadIndex(TEXT("HostWeather"), HostWeather, FieldWeather::Count - 1);
	GConfig->GetBool(ProfileSection, TEXT("HostKnife"), bKnifeHost, Ini);
	GConfig->GetString(ProfileSection, TEXT("ServerAddress"), ServerAddress, Ini);
	ServerAddress = FTextEntry::Address(ServerAddress);
	Desktop.Load(Ini);
	Loadouts.Load(Ini);
}

void FPlayerPreferences::Save() const
{
	const FString Ini = ProfileIni();
	if (Ini.IsEmpty()) return;
	GConfig->SetString(ProfileSection, TEXT("Callsign"), *Callsign, Ini);
	GConfig->SetInt(ProfileSection, TEXT("Highlight"), Highlight, Ini);
	GConfig->SetInt(ProfileSection, TEXT("Primary"), Primary, Ini);
	GConfig->SetInt(ProfileSection, TEXT("StartSlot"), StartSlot, Ini);
	GConfig->SetInt(ProfileSection, TEXT("HudScale"), ScaleIndex, Ini);
	for (int32 I = 0; I < FCrosshair::Count; ++I)
	{
		GConfig->SetInt(ProfileSection, ANSI_TO_TCHAR(FCrosshair::Rows[I].Key), Crosshair.Values[I], Ini);
	}
	GConfig->SetBool(ProfileSection, TEXT("MenuRain"), bRain, Ini);
	GConfig->SetInt(ProfileSection, TEXT("MasterVolume"), Volume, Ini);
	GConfig->SetBool(ProfileSection, TEXT("HostProMod"), bProModHost, Ini);
	GConfig->SetBool(ProfileSection, TEXT("RecordDemos"), bRecordDemos, Ini);
	GConfig->SetInt(ProfileSection, TEXT("HostTeams"), HostTeams, Ini);
	GConfig->SetInt(ProfileSection, TEXT("HostBots"), HostBots, Ini);
	GConfig->SetInt(ProfileSection, TEXT("HostWeather"), HostWeather, Ini);
	GConfig->SetBool(ProfileSection, TEXT("HostKnife"), bKnifeHost, Ini);
	GConfig->SetString(ProfileSection, TEXT("ServerAddress"), *ServerAddress, Ini);
	Desktop.Save(Ini);
	GConfig->Flush(false, Ini);
}

void FPlayerPreferences::SaveLoadouts() const
{
	const FString Ini = ProfileIni();
	if (Ini.IsEmpty()) return;
	Loadouts.Save(Ini);
	GConfig->Flush(false, Ini);
}
}
