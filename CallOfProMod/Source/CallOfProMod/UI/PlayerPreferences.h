#pragma once

#include "CoreMinimal.h"
#include "Input/DesktopControls.h"
#include "UI/Crosshair.h"
#include "UI/Loadouts.h"

namespace ProMod
{
// Local preferences. The server validates any requested equipment separately.
struct FPlayerPreferences
{
	FString Callsign;
	int32 Highlight = 0;
	// Template preview indices have a different meaning from the Field IDs.
	int32 Primary = 0;
	int32 StartSlot = 0;
	FLoadouts Loadouts;
	int32 ScaleIndex = 0;
	FCrosshair Crosshair;
	bool bRain = true;
	int32 Volume = 100;
	bool bProModHost = false;
	bool bRecordDemos = true;
	int32 HostTeams = 0; // A row of FieldFaction::Pairings.
	static constexpr int32 BotLevels = 3;
	int32 HostBots = 0; // Off, easy, normal or hard.
	int32 HostWeather = 0; // A row of FieldWeather, for Crash without ProMod.
	bool bKnifeHost = true; // A knife round before a ProMod Search and Destroy match.
	FString ServerAddress;
	FDesktopControls Desktop;

	int32 StartingWeapon() const { return StartSlot == 0 ? Primary : StartSlot + 1; }
	unsigned HighlightColor() const
	{
		constexpr unsigned Colors[] = { 0xFFB662, 0x91D8FF, 0x9FE5C3 };
		return Colors[Highlight];
	}

	static bool IsCallsign(const FString& Value);
	void Load();
	// Keep settings changes and standard preset edits independent.
	void Save() const;
	void SaveLoadouts() const;
#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
	static void SetTestProfile(const FString& Ini);
#endif
};
}
