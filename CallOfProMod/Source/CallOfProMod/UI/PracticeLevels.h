#pragma once

#include "UI/ProModHUD.h"

namespace ProMod
{
struct FHomeItem
{
	EFrontPage Page;
	const char* Label;
};

inline constexpr FHomeItem HomeItems[] = {
	{ EFrontPage::Play, "PLAY" },
	{ EFrontPage::Levels, "SELECT MAP" },
	{ EFrontPage::Servers, "SERVER BROWSER" },
	{ EFrontPage::Loadout, "LOADOUT" },
	{ EFrontPage::Profile, "PLAYER PROFILE" },
	{ EFrontPage::Settings, "SETTINGS" },
	{ EFrontPage::Quit, "QUIT GAME" }
};

// Keep drawing and activation in sync when the solo-only row is hidden.
inline const FHomeItem& HomeItem(int32 Index, bool bSolo)
{
	return HomeItems[Index + (!bSolo && Index > 0 ? 1 : 0)];
}

struct FPracticeLevel
{
	const TCHAR* Package;
	const TCHAR* Preview;
	const char* Name;
	const char* Description;
	float PreviewHeight = 1.f;
};

// Travel destinations are fixed. Include the same packages in DefaultGame.ini.
inline constexpr FPracticeLevel PracticeLevels[] = {
	{ TEXT("/Game/FirstPerson/Lvl_FirstPerson"), TEXT("Training.png"), "TRAINING", "Practice movement and fire at three targets.", .87f },
	{ TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash"), TEXT("Crash.png"), "CRASH", "Explore the wreck, side streets and rooftops." },
	{ TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa"), TEXT("Wawa.png"), "WAWA", "Fire the Kestrel and Alder at fixed targets." }
};
inline constexpr int32 PracticeLevelCount = UE_ARRAY_COUNT(PracticeLevels);
}
