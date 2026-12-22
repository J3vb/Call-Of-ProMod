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
	{ EFrontPage::Play, "PLAY SOLO" },
	{ EFrontPage::Levels, "SELECT MAP" },
	{ EFrontPage::Servers, "SERVER BROWSER" },
	{ EFrontPage::Loadout, "LOADOUT" },
	{ EFrontPage::Profile, "PLAYER PROFILE" },
	{ EFrontPage::Settings, "SETTINGS" },
	{ EFrontPage::Quit, "QUIT GAME" }
};

// Only solo map travel is hidden online. The kit row opens the preset
// editor in standard matches and the server class list with ProMod on.
inline const FHomeItem& HomeItem(int32 Index, bool bSolo)
{
	return HomeItems[Index + (!bSolo && Index > 0 ? 1 : 0)];
}

// Separate horizontal shortcut. Vertical navigation stays in the original menu.
inline constexpr int32 MatchShortcut = -2;
inline constexpr int32 RulesShortcut = -3;
inline constexpr int32 TeamsShortcut = -4;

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
	{ TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash"), TEXT("Crash.png"), "CRASH", "Engage three targets and explore the rooftops." },
	{ TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa"), TEXT("Wawa.png"), "WAWA", "Try all six weapons at fixed targets." }
};
inline constexpr int32 PracticeLevelCount = UE_ARRAY_COUNT(PracticeLevels);

struct FMatchDestination
{
	int32 Level;
	const char* Mode;
	const char* Description;
	const TCHAR* HostMode = nullptr;
};

inline constexpr FMatchDestination MatchDestinations[] = {
	{1, "SEARCH & DESTROY", "5v5   /   One life per round. First to seven.", TEXT("SD")},
	{1, "TEAM DEATHMATCH", "5v5   /   First team to 50 kills.", TEXT("TDM")},
	{1, "DEATHMATCH", "Free for all   /   First player to 20 kills.", TEXT("DM")},
	{2, "DEATHMATCH", "1v1   /   First to 10 kills.", TEXT("DM")},
	{0, "S&D   /   SOLO DRILL", "Plant as the attacker, then switch to defense."},
	{1, "S&D   /   SOLO DRILL", "Plant as the attacker, then switch to defense."}
};
}
