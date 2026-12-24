#pragma once

#include "CoreMinimal.h"

namespace ProMod
{
// Every packaged version keeps its settings in one folder of the player's Windows account.
// Builds up to 0.1.0.11 kept them next to the game, so a new version started without them.
struct FSettingsHome
{
	// The settings file of an earlier build around this game folder, or nothing.
	static FString FindEarlier(const FString& GameFolder);
	// Copies those settings, but never over settings that are already there.
	static bool TakeOver(const FString& GameFolder, const FString& Ini);
	// The engine deletes the whole file at startup when its own version line is missing, and only
	// writes that line with the graphics settings. Adds it, so a profile saved first survives.
	static bool KeepProfile(const FString& Ini);
};
}
