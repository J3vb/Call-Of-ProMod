#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"
#include "UI/SettingsHome.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSettingsHomeTest, "CallOfProMod.UI.SettingsHome",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSettingsHomeTest::RunTest(const FString& Parameters)
{
	using ProMod::FSettingsHome;
	IFileManager& Files = IFileManager::Get();
	const FString Base = FPaths::ConvertRelativePathToFull(
		FPaths::ProjectSavedDir() / (TEXT("SettingsHome-") + FGuid::NewGuid().ToString(EGuidFormats::Digits)));
	// Two levels above the game folder are searched too. Keep those inside the test folder.
	const FString Builds = Base / TEXT("Games/Builds");
	const FString Current = Builds / TEXT("CallOfProMod-0.1.0.12");
	const FString Home = Base / TEXT("Account/Config/Windows/GameUserSettings.ini");
	const FDateTime Start(2026, 12, 23, 12);

	auto Write = [&](const FString& Folder, const TCHAR* Text, int32 Hour)
	{
		const FString Ini = Folder / TEXT("CallOfProMod/Saved/Config/Windows/GameUserSettings.ini");
		TestTrue(TEXT("Write a build's settings"), FFileHelper::SaveStringToFile(Text, *Ini) &&
			Files.SetTimeStamp(*Ini, Start + FTimespan::FromHours(Hour)));
		return Ini;
	};
	auto Read = [&Home]
	{
		FString Text;
		FFileHelper::LoadFileToString(Text, *Home);
		return Text;
	};
	const TCHAR* Empty = TEXT("[/Script/Engine.GameUserSettings]\nResolutionSizeX=1920\n");
	const TCHAR* Old = TEXT("[CallOfProMod.LocalPlayer]\nCallsign=OLD\n");
	const TCHAR* Own = TEXT("[CallOfProMod.LocalPlayer]\nCallsign=OWN\n");
	const TCHAR* Later = TEXT("[CallOfProMod.LocalPlayer]\nCallsign=LATER\n");

	Files.MakeDirectory(*Current, true);
	Write(Builds / TEXT("OtherGame"), Later, 9);
	TestFalse(TEXT("A first install has nothing to take over"), FSettingsHome::TakeOver(Current, Home));
	TestFalse(TEXT("A first install leaves no file"), Files.FileExists(*Home));

	const FString Started = Write(Builds / TEXT("CallOfProMod-0.1.0.11"), Empty, 5);
	TestEqual(TEXT("Screen settings alone are still used"), FSettingsHome::FindEarlier(Current), Started);
	Write(Builds / TEXT("CallOfProMod-0.1.0.9"), Old, 1);
	const FString Played = Write(Builds / TEXT("CallOfProMod-0.1.0.10/CallOfProMod-0.1.0.10"), Own, 2);
	TestEqual(TEXT("The last build with the player's own choices wins"), FSettingsHome::FindEarlier(Current), Played);
	TestEqual(TEXT("A build inside a folder of its own finds them too"),
		FSettingsHome::FindEarlier(Current / TEXT("CallOfProMod-0.1.0.12/")), Played);

	TestTrue(TEXT("Take over the earlier settings"), FSettingsHome::TakeOver(Current, Home));
	TestEqual(TEXT("Settings arrive complete"), Read(), FString(Own));
	TestTrue(TEXT("The earlier build keeps its settings"), Files.FileExists(*Played));

	Write(Current, Later, 8);
	TestFalse(TEXT("Existing settings are never replaced"), FSettingsHome::TakeOver(Current, Home));
	TestEqual(TEXT("Existing settings stay the same"), Read(), FString(Own));

	Files.Delete(*Home);
	TestTrue(TEXT("A version unpacked over an older one"), FSettingsHome::TakeOver(Current, Home));
	TestEqual(TEXT("Its own folder counts as an earlier build"), Read(), FString(Later));

	Files.DeleteDirectory(*Base, false, true);
	return true;
}

#endif
