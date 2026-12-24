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
	{ EFrontPage::Demos, "Demos", "Watch your recorded matches" },
	{ EFrontPage::Leave, "Disconnect", "Back to the main menu" },
	{ EFrontPage::Quit, "Quit game", "" }
};

// Multiplayer and solo map travel are hidden online. The kit row opens the preset
// editor in solo practice and the class page in a match.
// Demos only stand on the title menu, which has nothing to leave yet. So there are never more than nine rows.
inline constexpr bool ShowsHomeItem(EFrontPage Page, bool bSolo, bool bTitle)
{
	if (Page == EFrontPage::Demos) return bSolo && bTitle;
	if (Page == EFrontPage::Leave) return !bTitle;
	return bSolo || (Page != EFrontPage::SearchDestroy && Page != EFrontPage::Levels);
}

inline constexpr int32 HomeCount(bool bSolo, bool bTitle)
{
	int32 Count = 0;
	for (const FHomeItem& Item : HomeItems) Count += ShowsHomeItem(Item.Page, bSolo, bTitle) ? 1 : 0;
	return Count;
}

inline const FHomeItem& HomeItem(int32 Index, bool bSolo, bool bTitle)
{
	for (const FHomeItem& Item : HomeItems)
	{
		if (ShowsHomeItem(Item.Page, bSolo, bTitle) && Index-- == 0) return Item;
	}
	return HomeItems[0];
}

// Settings beside the match list. Up and Down skip them.
inline constexpr int32 RulesShortcut = -3;
inline constexpr int32 TeamsShortcut = -4;
inline constexpr int32 BotsShortcut = -5;
inline constexpr int32 KnifeShortcut = -6;
inline constexpr int32 WeatherShortcut = -7; // The time of day, in the place of the knife round, which only ProMod has.
inline constexpr int32 RainShortcut = -8;
// Arrow positions within such a row.
inline constexpr float HostPreviousX = 150;
inline constexpr float HostNextX = 440;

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
