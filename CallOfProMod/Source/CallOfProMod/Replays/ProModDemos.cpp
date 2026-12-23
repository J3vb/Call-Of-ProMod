#include "Replays/ProModDemos.h"

#include "CallOfProMod.h"
#include "Diagnostics/ProModMatchLog.h"
#include "Engine/DemoNetDriver.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyState.h"
#include "Misc/DateTime.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "NetworkReplayStreaming.h"
#include "ReplaySubsystem.h"
#include "UI/PlayerPreferences.h"
#include "UI/PracticeLevels.h"

using namespace ProMod;

namespace
{
constexpr const TCHAR* DemoFormat = TEXT("1");
constexpr const TCHAR* DemoPattern = TEXT("Demo-00000000-000000");
constexpr float DemoPollSeconds = .25f;
// The final board stays in the demo for a moment.
constexpr double DemoTailSeconds = 5.;
constexpr uint64 DemoFreeBytes = 1024ull * 1024 * 1024;

const FPracticeLevel* DemoLevel(const FString& Map)
{
	for (const FPracticeLevel& Level : PracticeLevels)
	{
		if (Map == FPackageName::GetShortName(Level.Package)) return &Level;
	}
	return nullptr;
}

void SetDemoVariable(const TCHAR* Name, float Value)
{
	if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name)) Variable->Set(Value, ECVF_SetByCode);
}
}

FString FDemoInfo::Write() const
{
	return FString::Printf(TEXT("%s;%s;%s;%d;%d;%d;%.3f"), DemoFormat, *Version, *Map, Mode, bProMod ? 1 : 0, Slot, ServerTime);
}

bool FDemoInfo::Read(const FString& Text, FDemoInfo& Out)
{
	TArray<FString> Parts;
	Text.ParseIntoArray(Parts, TEXT(";"), false);
	if (Parts.Num() != 7 || Parts[0] != DemoFormat) return false;
	for (int32 I = 3; I < 7; ++I) if (Parts[I].Len() > 16 || !Parts[I].IsNumeric()) return false;
	FDemoInfo Info;
	Info.Version = Parts[1];
	Info.Map = Parts[2];
	Info.Mode = FCString::Atoi(*Parts[3]);
	Info.bProMod = FCString::Atoi(*Parts[4]) != 0;
	Info.Slot = FCString::Atoi(*Parts[5]);
	Info.ServerTime = FCString::Atod(*Parts[6]);
	if (Info.Version.IsEmpty() || Info.Version.Len() > 24 || !DemoLevel(Info.Map) || Info.Mode < 0 ||
		Info.Mode > int32(EFieldMode::FreeForAll) || Info.Slot < 0 || Info.Slot > 2 * PlayersPerTeam || Info.ServerTime < 0.) return false;
	Out = MoveTemp(Info);
	return true;
}

FString FDemoInfo::MapLabel() const
{
	const FPracticeLevel* Level = DemoLevel(Map);
	return Level ? FString(UTF8_TO_TCHAR(Level->Name)) : FString();
}

FString FDemoInfo::ModeLabel() const
{
	const TCHAR* Label = TEXT("Deathmatch");
	if (Mode == int32(EFieldMode::SearchDestroy)) Label = TEXT("Search and Destroy");
	else if (Mode == int32(EFieldMode::TeamDeathmatch)) Label = TEXT("Team Deathmatch");
	else if (Mode == int32(EFieldMode::Duel)) Label = TEXT("Deathmatch, 1 against 1");
	return FString(Label) + (bProMod ? TEXT(", ProMod") : TEXT(""));
}

FString FDemoInfo::FileName(const FDateTime& Now)
{
	return Now.ToString(TEXT("Demo-%Y%m%d-%H%M%S"));
}

bool FDemoInfo::IsFileName(const FString& Name)
{
	if (Name.Len() != FCString::Strlen(DemoPattern)) return false;
	for (int32 I = 0; I < Name.Len(); ++I)
	{
		if (DemoPattern[I] == '0' ? Name[I] < '0' || Name[I] > '9' : Name[I] != DemoPattern[I]) return false;
	}
	return true;
}

bool FDemoInfo::Records(EMatchPhase Phase, bool bPaused)
{
	switch (Phase)
	{
	case EMatchPhase::Knife: // The choice of sides after it is a RoundOver, so both are in the same demo as round one.
	case EMatchPhase::Strategy:
	case EMatchPhase::Live:
	case EMatchPhase::Planted:
	case EMatchPhase::RoundOver: return true;
	case EMatchPhase::WarmUp: // It also waits for everybody to be ready.
	case EMatchPhase::MatchOver: return false;
	default: return bPaused;
	}
}

bool FDemoEntry::IsPlayable() const
{
	return Info.Version == TEXT(PROMOD_GAME_VERSION);
}

FString ProMod::DemoClock(float Seconds)
{
	const int32 Whole = FMath::Max(0, FMath::FloorToInt32(Seconds));
	return FString::Printf(TEXT("%d:%02d"), Whole / 60, Whole % 60);
}

void UProModDemos::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Ticker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UProModDemos::Tick), DemoPollSeconds);
}

void UProModDemos::Deinitialize()
{
	FTSTicker::RemoveTicker(Ticker);
	Lister.Reset();
	Super::Deinitialize();
}

FString UProModDemos::GetFolder()
{
	// The engine's local replay files have a fixed place.
	return FPaths::ProjectSavedDir() / TEXT("Demos");
}

TArray<FString> UProModDemos::Surplus(TArray<FString> Names)
{
	Names.RemoveAll([](const FString& Name) { return !FDemoInfo::IsFileName(Name); });
	Names.Sort();
	Names.SetNum(FMath::Max(0, Names.Num() - (KeepFiles - 1)));
	return Names;
}

void UProModDemos::Refresh()
{
	if (Lister) return;
	Lister = FNetworkReplayStreaming::Get().GetFactory().CreateReplayStreamer();
	if (!Lister) return;
	Lister->EnumerateStreams(FNetworkReplayVersion(), INDEX_NONE, FString(), TArray<FString>(),
		FEnumerateStreamsCallback::CreateWeakLambda(this, [this](const FEnumerateStreamsResult& Result)
	{
		TArray<FDemoEntry> Found;
		for (const FNetworkReplayStreamInfo& Stream : Result.FoundStreams)
		{
			FDemoEntry Entry;
			if (!FDemoInfo::IsFileName(Stream.Name) || !FDemoInfo::Read(Stream.FriendlyName, Entry.Info)) continue;
			const FString& Name = Stream.Name;
			const auto Part = [&Name](int32 At, int32 Length) { return FCString::Atoi(*Name.Mid(At, Length)); };
			if (!FDateTime::Validate(Part(5, 4), Part(9, 2), Part(11, 2), Part(14, 2), Part(16, 2), Part(18, 2), 0)) continue;
			Entry.Name = Name;
			Entry.Taken = FDateTime(Part(5, 4), Part(9, 2), Part(11, 2), Part(14, 2), Part(16, 2), Part(18, 2));
			Entry.Seconds = Stream.LengthInMS * .001f;
			Entry.Bytes = int64(Stream.SizeInBytes);
			Found.Add(MoveTemp(Entry));
		}
		Found.Sort([](const FDemoEntry& A, const FDemoEntry& B) { return A.Name > B.Name; });
		if (Found.Num() > KeepFiles) Found.SetNum(KeepFiles);
		Entries = MoveTemp(Found);
		// The streamer is still busy with this call. Let it go on the next tick.
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this, [this](float)
		{
			Lister.Reset();
			return false;
		}));
	}));
}

bool UProModDemos::Play(int32 Index, FString& OutError)
{
	if (!Entries.IsValidIndex(Index)) return false;
	const FDemoEntry& Entry = Entries[Index];
	if (!Entry.IsPlayable())
	{
		OutError = FString::Printf(TEXT("This demo needs game version %s."), *Entry.Info.Version);
		return false;
	}
	Playing = Entry.Info;
	// A demo without a proper end, after a crash, would otherwise open near its last seconds.
	SetDemoVariable(TEXT("demo.JumpToEndOfLiveReplay"), 0.f);
	const FString Name = Entry.Name;
	if (GetGameInstance()->PlayReplay(Name)) return true;
	OutError = TEXT("This demo can't be opened.");
	UE_LOG(LogCallOfProMod, Warning, TEXT("Demo %s could not be opened"), *Name);
	return false;
}

void UProModDemos::Leave()
{
	const UWorld* World = GetGameInstance()->GetWorld();
	if (World && World->IsPlayingReplay()) GetGameInstance()->StopRecordingReplay();
}

double UProModDemos::GetServerTime() const
{
	const UWorld* World = GetGameInstance()->GetWorld();
	const UDemoNetDriver* Driver = World ? World->GetDemoNetDriver() : nullptr;
	return Playing.ServerTime + (Driver ? double(Driver->GetDemoCurrentTime()) : 0.);
}

bool UProModDemos::Tick(float DeltaSeconds)
{
	UWorld* World = GetGameInstance()->GetWorld();
	const auto* Replays = GetGameInstance()->GetSubsystem<UReplaySubsystem>();
	if (!World || !Replays || World->IsPlayingReplay()) return true;
	const auto* State = World->HasBegunPlay() ? World->GetGameState<ASearchDestroyGameState>() : nullptr;
	const ENetMode Net = World->GetNetMode();
	const bool bMatch = State && !State->bPractice && (Net == NM_ListenServer || Net == NM_Client) &&
		FDemoInfo::Records(State->Snapshot().Phase, State->bPaused);
	if (bRecording)
	{
		// The engine closes the file itself when another map loads, or when it can't write any more.
		if (!Replays->IsRecording()) bRecording = false;
		else if (bMatch) EndsAt = -1.;
		else if (EndsAt < 0.) EndsAt = FPlatformTime::Seconds() + DemoTailSeconds;
		else if (FPlatformTime::Seconds() >= EndsAt)
		{
			GetGameInstance()->StopRecordingReplay();
			bRecording = false;
		}
		return true;
	}
	if (!bMatch) bSkipMatch = false;
	else if (!bSkipMatch) bRecording = Start(*World, *State);
	return true;
}

bool UProModDemos::Start(UWorld& World, const ASearchDestroyGameState& State)
{
	const auto* PC = GetGameInstance()->GetFirstLocalPlayerController(&World);
	const auto* Player = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
	// These can still be on their way to a client who just joined.
	if (!Player || !State.GameModeClass) return false;
	bSkipMatch = true;
#if WITH_DEV_AUTOMATION_TESTS
	if (GIsAutomationTesting) return false;
#endif
	FPlayerPreferences Preferences;
	Preferences.Load();
	if (!Preferences.bRecordDemos) return false;

	const FString Folder = GetFolder();
	IFileManager& Files = IFileManager::Get();
	Files.MakeDirectory(*Folder, true);
	uint64 Total = 0, Free = 0;
	if (FPlatformMisc::GetDiskTotalAndFreeSpace(Folder, Total, Free) && Free < DemoFreeBytes)
	{
		UE_LOG(LogCallOfProMod, Warning, TEXT("No demo, because the disk is almost full"));
		return false;
	}
	const FString Extension = FNetworkReplayStreaming::GetReplayFileExtension();
	TArray<FString> Names;
	Files.FindFiles(Names, *(Folder / TEXT("Demo-*") + Extension), true, false);
	for (FString& Name : Names) Name = FPaths::GetBaseFilename(Name);
	for (const FString& Name : Surplus(Names)) Files.Delete(*(Folder / Name + Extension), false, false, true);

	FDemoInfo Info;
	Info.Version = TEXT(PROMOD_GAME_VERSION);
	Info.Map = UGameplayStatics::GetCurrentLevelName(&World, true);
	Info.Mode = int32(State.Mode);
	Info.bProMod = State.bProMod;
	Info.Slot = int32(Player->Slot);
	Info.ServerTime = State.GetServerWorldTimeSeconds();
	FDemoInfo Check;
	if (!FDemoInfo::Read(Info.Write(), Check)) return false; // A map that the menu doesn't know.

	// Samples per second. The engine's default of 8 is too coarse for a shooter.
	SetDemoVariable(TEXT("demo.RecordHz"), 30.f);
	const FString Name = FDemoInfo::FileName(FDateTime::Now());
	GetGameInstance()->StartRecordingReplay(Name, Info.Write());
	auto* Replays = GetGameInstance()->GetSubsystem<UReplaySubsystem>();
	if (!Replays->IsRecording())
	{
		UE_LOG(LogCallOfProMod, Warning, TEXT("The engine refused to record a demo"));
		return false;
	}
	// Spread the full snapshots, which make jumping possible, over several frames.
	Replays->SetCheckpointSaveMaxMSPerFrame(2.f);
	EndsAt = -1.;
	UProModMatchLog::Note(&World, TEXT("demo"), FString::Printf(TEXT("recording %s"), *Name));
	return true;
}
