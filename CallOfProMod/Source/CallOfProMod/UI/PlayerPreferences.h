#pragma once

#include "CoreMinimal.h"
#include "Input/DesktopControls.h"

namespace ProMod
{
// Local presentation choices. Multiplayer authority never depends on these values.
struct FPlayerPreferences
{
	FString Callsign;
	int32 Highlight = 0;
	int32 Primary = 0;
	int32 StartSlot = 0;
	int32 ScaleIndex = 0;
	int32 Crosshair = 0;
	bool bRain = true;
	int32 Volume = 100;
	FDesktopControls Desktop;

	int32 StartingWeapon() const { return StartSlot == 0 ? Primary : StartSlot + 1; }
	unsigned HighlightColor() const
	{
		constexpr unsigned Colors[] = { 0xFFB662, 0x91D8FF, 0x9FE5C3 };
		return Colors[Highlight];
	}

	static bool IsCallsign(const FString& Value);
	void Load();
	void Save() const;
};
}
