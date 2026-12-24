#include "UI/SettingsHome.h"

#include "CallOfProMod.h"
#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

namespace ProMod
{
namespace
{
constexpr TCHAR SettingsFile[] = TEXT("CallOfProMod/Saved/Config/Windows/GameUserSettings.ini");
constexpr TCHAR OwnSection[] = TEXT("[CallOfProMod.");
constexpr TCHAR EngineSection[] = TEXT("[/Script/Engine.GameUserSettings]");
// UE_GAMEUSERSETTINGS_FILE_VERSION of Unreal 5.9, which is private to the engine.
constexpr TCHAR EngineVersion[] = TEXT("Version=5");

TArray<FString> GameFolders(const FString& Folder)
{
	TArray<FString> Found;
	IFileManager::Get().FindFiles(Found, *(Folder / TEXT("CallOfProMod*")), false, true);
	for (FString& Name : Found) Name = Folder / Name;
	return Found;
}

#if !WITH_EDITOR
// The engine reads the folder from the command line once, before it opens the log and the settings.
// Shipping builds already work this way. A folder given with -userdir still wins.
FDelayedAutoRegisterHelper SettingsFolder(EDelayedRegisterRunPhase::StartOfEnginePreInit, []
{
	FCoreDelegates::OnOutputDevicesInit.AddLambda([] { FCommandLine::Append(TEXT(" -SaveToUserDir")); });
});

FDelayedAutoRegisterHelper EarlierSettings(EDelayedRegisterRunPhase::FileSystemReady, []
{
	const FString Ini = FPaths::ConvertRelativePathToFull(FPaths::GeneratedConfigDir() / TEXT("Windows/GameUserSettings.ini"));
	FString UserFolder;
	if (!FApp::IsUnattended() && !FParse::Value(FCommandLine::Get(), TEXT("userdir="), UserFolder))
	{
		FSettingsHome::TakeOver(FPaths::ConvertRelativePathToFull(FPaths::RootDir()), Ini);
	}
	FSettingsHome::KeepProfile(Ini);
});
#endif
}

FString FSettingsHome::FindEarlier(const FString& GameFolder)
{
	FString Root = GameFolder;
	FPaths::NormalizeDirectoryName(Root);

	// Unpacking a zip often puts the game folder inside another one with the same name.
	const FString Parent = FPaths::GetPath(Root);
	TArray<FString> Folders{ Root };
	for (const FString& Near : { Parent, FPaths::GetPath(Parent) })
	{
		if (Near.IsEmpty()) continue;
		for (const FString& Folder : GameFolders(Near))
		{
			Folders.AddUnique(Folder);
			for (const FString& Inner : GameFolders(Folder)) Folders.AddUnique(Inner);
		}
	}

	// A build that was only started once has a newer file, but without the player's own choices.
	FString Best;
	FDateTime BestTime;
	bool bBestOwn = false;
	for (const FString& Folder : Folders)
	{
		const FString Ini = Folder / SettingsFile;
		FString Text;
		if (!IFileManager::Get().FileExists(*Ini) || !FFileHelper::LoadFileToString(Text, *Ini)) continue;
		const bool bOwn = Text.Contains(OwnSection);
		const FDateTime Time = IFileManager::Get().GetTimeStamp(*Ini);
		if (Best.IsEmpty() || (bOwn != bBestOwn ? bOwn : Time > BestTime))
		{
			Best = Ini;
			BestTime = Time;
			bBestOwn = bOwn;
		}
	}
	return Best;
}

bool FSettingsHome::TakeOver(const FString& GameFolder, const FString& Ini)
{
	IFileManager& Files = IFileManager::Get();
	if (Files.FileExists(*Ini)) return false;
	const FString Earlier = FindEarlier(GameFolder);
	if (Earlier.IsEmpty()) return false;
	Files.MakeDirectory(*FPaths::GetPath(Ini), true);
	if (Files.Copy(*Ini, *Earlier, false) != COPY_OK)
	{
		UE_LOG(LogCallOfProMod, Warning, TEXT("Settings: could not copy the settings of an earlier version"));
		return false;
	}
	UE_LOG(LogCallOfProMod, Log, TEXT("Settings: took over the settings of an earlier version"));
	return true;
}

bool FSettingsHome::KeepProfile(const FString& Ini)
{
	IFileManager& Files = IFileManager::Get();
	FString Text;
	if (!Files.FileExists(*Ini) || !FFileHelper::LoadFileToString(Text, *Ini) || !Text.Contains(OwnSection)) return false;

	const FString Line = FString(LINE_TERMINATOR) + EngineVersion;
	const int32 Start = Text.Find(EngineSection);
	if (Start == INDEX_NONE)
	{
		Text += FString(LINE_TERMINATOR) + EngineSection + Line + LINE_TERMINATOR;
	}
	else
	{
		const int32 Body = Start + FCString::Strlen(EngineSection);
		const int32 Next = Text.Find(TEXT("\n["), ESearchCase::CaseSensitive, ESearchDir::FromStart, Body);
		const FString Section = Next == INDEX_NONE ? Text.Mid(Body) : Text.Mid(Body, Next - Body);
		if (Section.Contains(TEXT("\nVersion="))) return false;
		Text.InsertAt(Body, Line);
	}

	// Replace the file in one step, so a crash here can't leave half of it.
	const FString Pending = Ini + TEXT(".new");
	if (!FFileHelper::SaveStringToFile(Text, *Pending) || !Files.Move(*Ini, *Pending))
	{
		Files.Delete(*Pending, false, false, true);
		UE_LOG(LogCallOfProMod, Warning, TEXT("Settings: could not protect the saved profile"));
		return false;
	}
	UE_LOG(LogCallOfProMod, Log, TEXT("Settings: protected a profile that was saved before the graphics settings"));
	return true;
}
}
