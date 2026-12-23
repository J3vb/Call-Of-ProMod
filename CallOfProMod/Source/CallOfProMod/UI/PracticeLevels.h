#pragma once

#include "UI/ProModHUD.h"

namespace ProMod
{
struct FHomeItem
{
	EFrontPage Page;
	const char* Label;
	const char* Hint;
};

inline constexpr FHomeItem HomeItems[] = {
	{ EFrontPage::Play, "Play solo", "Practice alone against targets" },
	{ EFrontPage::SearchDestroy, "Multiplayer", "Crash and Wawa, up to 5 against 5" },
	{ EFrontPage::Levels, "Select map", "Practice on another map" },
	{ EFrontPage::Servers, "Server browser", "Join a game on your network or by address" },
	{ EFrontPage::Loadout, "Loadout", "Your weapon and outfit" },
	{ EFrontPage::Profile, "Player profile", "Your name and highlight color" },
	{ EFrontPage::Settings, "Settings", "Keys, mouse, graphics and sound" },
	{ EFrontPage::Leave, "Disconnect", "Back to the main menu" },
	{ EFrontPage::Quit, "Quit game", "" }
};

// Multiplayer and solo map travel are hidden online. The kit row opens the preset
// editor in standard matches and the server class list with ProMod on.
// The title menu has nothing to leave yet, so it skips that row.
inline constexpr int32 HomeCount(bool bSolo, bool bTitle)
{
	return UE_ARRAY_COUNT(HomeItems) - (bSolo ? 0 : 2) - (bTitle ? 1 : 0);
}

inline const FHomeItem& HomeItem(int32 Index, bool bSolo, bool bTitle)
{
	const int32 Item = Index + (!bSolo && Index > 0 ? 2 : 0);
	return HomeItems[Item + (bTitle && HomeItems[Item].Page == EFrontPage::Leave ? 1 : 0)];
}

// Settings beside the match list. Up and Down skip them.
inline constexpr int32 RulesShortcut = -3;
inline constexpr int32 TeamsShortcut = -4;
inline constexpr int32 BotsShortcut = -5;
inline constexpr int32 KnifeShortcut = -6;
inline constexpr int32 WeatherShortcut = -7; // In the place of the knife round, which only ProMod has.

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
	{ TEXT("/Game/FirstPerson/Lvl_FirstPerson"), TEXT("Training.png"), "Training", "Practice movement and fire at three targets.", .87f },
	{ TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash"), TEXT("Crash.png"), "Crash", "Three targets wait at the enemy spawn." },
	{ TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa"), TEXT("Wawa.png"), "Wawa", "Try all six weapons at fixed targets." }
};
inline constexpr int32 PracticeLevelCount = UE_ARRAY_COUNT(PracticeLevels);

struct FMatchDestination
{
	int32 Level;
	const char* Mode;
	const char* Setting;
	const char* Description;
	const TCHAR* HostMode = nullptr;
};

inline constexpr FMatchDestination MatchDestinations[] = {
	{1, "Search and Destroy", "Crash, 5 against 5", "One life per round.", TEXT("SD")},
	{1, "Team Deathmatch", "Crash, 5 against 5", "First team to 50 kills.", TEXT("TDM")},
	{1, "Deathmatch", "Crash, free for all", "First player to 20 kills.", TEXT("DM")},
	{2, "Deathmatch", "Wawa, 1 against 1", "First to 10 kills.", TEXT("DM")},
	{0, "Solo drill", "Training, Search and Destroy", "Plant as the attacker, then switch to defense."},
	{1, "Solo drill", "Crash, Search and Destroy", "Plant as the attacker, then switch to defense."}
};
}
