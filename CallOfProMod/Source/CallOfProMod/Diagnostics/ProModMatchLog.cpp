#include "Diagnostics/ProModMatchLog.h"

#include "CallOfProMod.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/NetConnection.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "Equipment/FieldFaction.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformFileManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformProcess.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyState.h"
#include "Misc/App.h"
#include "Misc/DateTime.h"
#include "Misc/Paths.h"
#include "UI/PlayerPreferences.h"

using namespace ProMod;

namespace
{
constexpr int64 MatchLogBytes = 8 * 1024 * 1024;
constexpr int32 MatchLogFiles = 30;
constexpr float MatchPollSeconds = .25f;
constexpr float MatchQualitySeconds = 10.f;
constexpr double MatchSilentSeconds = 3.;

namespace MatchText
{
const TCHAR* TeamName(ETeam Team)
{
	return Team == ETeam::Blue ? TEXT("Blue") : Team == ETeam::Orange ? TEXT("Orange") : TEXT("no team");
}

const TCHAR* SiteName(ESite Site)
{
	return Site == ESite::A ? TEXT("A") : Site == ESite::B ? TEXT("B") : TEXT("-");
}

const TCHAR* ResultName(ERoundResult Result)
{
	switch (Result)
	{
	case ERoundResult::Elimination: return TEXT(" by elimination");
	case ERoundResult::Timeout: return TEXT(" on time");
	case ERoundResult::Detonation: return TEXT(" by explosion");
	case ERoundResult::Defused: return TEXT(" by defuse");
	default: return TEXT("");
	}
}

const TCHAR* ModeName(EFieldMode Mode)
{
	switch (Mode)
	{
	case EFieldMode::SearchDestroy: return TEXT("Search and Destroy");
	case EFieldMode::TeamDeathmatch: return TEXT("Team Deathmatch");
	case EFieldMode::Duel: return TEXT("Duel");
	default: return TEXT("Deathmatch");
	}
}

FString SeatName(const ASearchDestroyGameState& State, uint32 Slot)
{
	for (const APlayerState* Other : State.PlayerArray)
	{
		const auto* Player = Cast<ASearchDestroyPlayerState>(Other);
		if (Player && Player->Slot == Slot) return UProModMatchLog::Describe(Player);
	}
	return FString::Printf(TEXT("[%02u]"), Slot);
}

FString PeerName(const UNetConnection& Connection)
{
	const APlayerController* PC = Connection.PlayerController;
	return PC && PC->PlayerState ? UProModMatchLog::Describe(PC->PlayerState) : FString(TEXT("a joining player"));
}

int32 PingMs(const APlayerState* Player)
{
	return Player ? FMath::RoundToInt32(Player->GetPingInMilliseconds()) : 0;
}

TArray<FString> LogNames(const FString& Folder)
{
	TArray<FString> Names;
	IFileManager::Get().FindFiles(Names, *(Folder / TEXT("Match-*.log")), true, false);
	Names.RemoveAll([](const FString& Name) { return !UProModMatchLog::IsLogName(Name); });
	// Without the extension, the first log of a second comes before its numbered followers.
	Names.Sort([](const FString& A, const FString& B) { return FPaths::GetBaseFilename(A) < FPaths::GetBaseFilename(B); });
	return Names;
}
}
}

void UProModMatchLog::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	GEngine->OnNetworkFailure().AddWeakLambda(this,
		[this](UWorld* World, UNetDriver* Driver, ENetworkFailure::Type Failure, const FString&)
	{
		// The engine's own text holds addresses. Keep the kind of failure only.
		if (IsOurs(World, Driver)) Record(TEXT("network"), ENetworkFailure::ToString(Failure));
	});
	GEngine->OnTravelFailure().AddWeakLambda(this, [this](UWorld* World, ETravelFailure::Type Failure, const FString&)
	{
		if (File && IsOurs(World, nullptr)) Record(TEXT("network"), ETravelFailure::ToString(Failure));
	});
	Ticker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UProModMatchLog::Tick));
}

void UProModMatchLog::Deinitialize()
{
	FTSTicker::RemoveTicker(Ticker);
	if (GEngine)
	{
		GEngine->OnNetworkFailure().RemoveAll(this);
		GEngine->OnTravelFailure().RemoveAll(this);
	}
	// A file without this line ends in a crash or a forced stop.
	if (File) Write(FString(), TEXT("closed"), TEXT("the game closed normally"));
	File.Reset();
	bClosed = true;
	Super::Deinitialize();
}

bool UProModMatchLog::IsOurs(const UWorld* World, UNetDriver* Driver) const
{
	const UGameInstance* Game = GetGameInstance();
	if (World) return World->GetGameInstance() == Game;
	// During a handshake the pending driver may not have a world yet.
	return Driver && Game->GetWorldContext() &&
		GEngine->GetWorldContextFromPendingNetGameNetDriver(Driver) == Game->GetWorldContext();
}

FString UProModMatchLog::GetFolder()
{
	FString Root = FPlatformMisc::GetEnvironmentVariable(TEXT("LOCALAPPDATA"));
#if WITH_EDITOR
	// Automated matches must never replace a player's real logs.
	if (GIsAutomationTesting) Root = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir());
#endif
	if (Root.IsEmpty()) return Root;
	FPaths::NormalizeDirectoryName(Root);
	return Root / TEXT("CallOfProMod/Saved/Diagnostics");
}

bool UProModMatchLog::IsLogName(const FString& Name)
{
	constexpr const TCHAR* Pattern = TEXT("Match-0000-00-00-000000");
	const int32 Length = FCString::Strlen(Pattern);
	if (Name.Len() < Length) return false;
	for (int32 I = 0; I < Length; ++I)
	{
		if (Pattern[I] == '0' ? Name[I] < '0' || Name[I] > '9' : Name[I] != Pattern[I]) return false;
	}
	// A second game in the same second gets a number.
	const FString Ending = Name.Mid(Length);
	return Ending == TEXT(".log") ||
		(Ending.Len() == 6 && Ending[0] == '-' && Ending[1] >= '2' && Ending[1] <= '9' && Ending.EndsWith(TEXT(".log")));
}

void UProModMatchLog::OpenFolder()
{
	FString Target = GetFolder();
	if (Target.IsEmpty() || FApp::IsUnattended()) return;
#if WITH_EDITOR
	if (GIsAutomationTesting) return;
#endif
	IFileManager::Get().MakeDirectory(*Target, true);
	const TArray<FString> Names = MatchText::LogNames(Target);
	if (!Names.IsEmpty()) Target /= Names.Last();
	FPaths::MakePlatformFilename(Target);
	FPlatformProcess::ExploreFolder(*Target);
}

bool UProModMatchLog::Open()
{
	if (File || bClosed) return File.IsValid();
	const FString Folder = GetFolder();
	const FDateTime Now = FDateTime::Now();
	if (!Folder.IsEmpty() && IFileManager::Get().MakeDirectory(*Folder, true))
	{
		const TArray<FString> Names = MatchText::LogNames(Folder);
		for (int32 I = 0; I + MatchLogFiles <= Names.Num(); ++I)
		{
			IFileManager::Get().Delete(*(Folder / Names[I]), false, false, true);
		}
		const FString Stem = Folder / Now.ToString(TEXT("Match-%Y-%m-%d-%H%M%S"));
		IPlatformFile& Disk = FPlatformFileManager::Get().GetPlatformFile();
		for (int32 I = 1; I < 10 && !File; ++I)
		{
			Path = I == 1 ? Stem + TEXT(".log") : FString::Printf(TEXT("%s-%d.log"), *Stem, I);
			// Others can read along. Each line goes straight to Windows, so a game crash keeps it.
			if (!Disk.FileExists(*Path)) File.Reset(Disk.OpenWrite(*Path, false, true));
		}
	}
	if (!File)
	{
		// Do not try again for every event.
		Path.Reset();
		bClosed = true;
		return false;
	}
	Write(FString::Printf(TEXT("Call Of ProMod %s match log, %s build"), TEXT(PROMOD_GAME_VERSION),
		LexToString(FApp::GetBuildConfiguration())));
	Write(FString::Printf(TEXT("Started %s local time, %s UTC"), *Now.ToString(TEXT("%Y-%m-%d %H:%M:%S")),
		*FDateTime::UtcNow().ToString(TEXT("%H:%M:%S"))));
	Write(TEXT("Holds player names and match events. No IP addresses."));
	Write(TEXT("Columns: local time, server time in seconds, event, details"));
	Write(FString());
	return true;
}

void UProModMatchLog::Write(const FString& Line)
{
	if (!File) return;
	const bool bFull = Bytes >= MatchLogBytes;
	const FString Text = (bFull ? FString(TEXT("The log is full.")) : Line) + TEXT("\r\n");
	const FTCHARToUTF8 Utf8(*Text);
	Bytes += Utf8.Length();
	File->Write(reinterpret_cast<const uint8*>(Utf8.Get()), Utf8.Length());
	if (!bFull) return;
	File.Reset();
	bClosed = true;
}

void UProModMatchLog::Write(const FString& Clock, const TCHAR* Event, const FString& Details)
{
	const FDateTime Now = FDateTime::Now();
	Write(FString::Printf(TEXT("%s.%03d %s  %s %s"), *Now.ToString(TEXT("%H:%M:%S")), Now.GetMillisecond(),
		*Clock.LeftPad(9), *FString(Event).RightPad(8), *Details));
}

void UProModMatchLog::Record(const TCHAR* Event, const FString& Details)
{
	if (!Open()) return;
	const UWorld* World = GetGameInstance()->GetWorld();
	const AGameStateBase* State = World && World->GetNetMode() != NM_Standalone ? World->GetGameState() : nullptr;
	Write(State ? FString::Printf(TEXT("%.2f"), State->GetServerWorldTimeSeconds()) : FString(TEXT("-")), Event, Details);
	UE_LOG(LogCallOfProMod, Log, TEXT("Match: %s, %s"), Event, *Details);
}

void UProModMatchLog::Note(const UObject* Context, const TCHAR* Event, const FString& Details)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	const UGameInstance* Game = World && World->GetNetMode() != NM_Standalone ? World->GetGameInstance() : nullptr;
	if (auto* Output = Game ? Game->GetSubsystem<UProModMatchLog>() : nullptr) Output->Record(Event, Details);
}

void UProModMatchLog::Watch(const ASearchDestroyGameState& State, const FMatchSnapshot& View)
{
	const UGameInstance* Game = State.GetNetMode() != NM_Standalone ? State.GetGameInstance() : nullptr;
	if (auto* Output = Game ? Game->GetSubsystem<UProModMatchLog>() : nullptr) Output->Compare(State, View);
}

const TCHAR* UProModMatchLog::ClassLabel(uint8 Id)
{
	switch (Id)
	{
	case 0: return TEXT("Assault");
	case 1: return TEXT("Spec Ops");
	case 2: return TEXT("Demolitions");
	case 3: return TEXT("Sniper");
	default: return TEXT("an unknown class");
	}
}

FString UProModMatchLog::Describe(const APlayerState* Player)
{
	if (!Player) return TEXT("nobody");
	// Another build can send any text as a name.
	FString Name = Player->GetPlayerName();
	if (!FPlayerPreferences::IsCallsign(Name)) Name = TEXT("UNNAMED");
	const auto* Seated = Cast<ASearchDestroyPlayerState>(Player);
	if (!Seated || !Seated->Slot) return Name;
	const UWorld* World = Player->GetWorld();
	const auto* State = World ? World->GetGameState<ASearchDestroyGameState>() : nullptr;
	const TCHAR* Team = !State || !State->HasTeams() ? TEXT("") : Seated->IsBlue() ? TEXT(" (Blue)") : TEXT(" (Orange)");
	return FString::Printf(TEXT("[%02u] %s%s"), Seated->Slot, *Name, Team);
}

void UProModMatchLog::Compare(const ASearchDestroyGameState& State, const FMatchSnapshot& View)
{
	const bool bNew = Seen.Get() != &State;
	if (bNew)
	{
		Seen = &State;
		Last = {};
		LastStart = 0.;
		LastTimeoutTeam = 0;
		bLastPaused = false;
		Own = {};
		Record(TEXT("match"), FString::Printf(TEXT("%s, %s, ProMod %s%s, %s"),
			*UGameplayStatics::GetCurrentLevelName(&State, true), MatchText::ModeName(State.Mode),
			State.bProMod ? TEXT("ON") : TEXT("OFF"), State.bPractice ? TEXT(", practice") : TEXT(""),
			*FieldFaction::Label(State.Pairing)));
	}
	const FMatchSnapshot Before = Last;
	Last = View;
	const bool bPhase = bNew || Before.Phase != View.Phase || Before.Round != View.Round;

	if (State.TimeoutTeam && State.TimeoutTeam != LastTimeoutTeam && !State.bPaused)
	{
		Record(TEXT("pause"), FString::Printf(TEXT("%s calls a timeout for after this round"), MatchText::TeamName(ETeam(State.TimeoutTeam))));
	}
	LastTimeoutTeam = State.TimeoutTeam;

	// Only the server knows who carries the case and who holds it.
	if (View.HolderId && View.HolderId != Before.HolderId)
	{
		Record(TEXT("case"), MatchText::SeatName(State, View.HolderId) + (View.Phase == EMatchPhase::Planted ? FString(TEXT(" starts to defuse")) :
			FString::Printf(TEXT(" starts to plant at %s"), MatchText::SiteName(View.HoldSite))));
	}
	else if (Before.HolderId && !View.HolderId && !bPhase)
	{
		Record(TEXT("case"), MatchText::SeatName(State, Before.HolderId) + TEXT(" stops"));
	}

	const FString Score = State.Mode == EFieldMode::FreeForAll ? FString() :
		FString::Printf(TEXT(", Blue %u - %u Orange"), View.BlueScore, View.OrangeScore);
	const FString Outcome = View.WinnerId ? TEXT("won by ") + MatchText::SeatName(State, View.WinnerId) :
		View.Winner == ETeam::Unassigned ? FString(TEXT("a draw")) : FString::Printf(TEXT("won by %s"), MatchText::TeamName(View.Winner));
	if (bPhase)
	{
		switch (View.Phase)
		{
		case EMatchPhase::Waiting:
			Record(TEXT("round"), TEXT("waiting for players"));
			break;
		case EMatchPhase::WarmUp:
			Record(TEXT("round"), TEXT("warm-up, nothing counts"));
			break;
		case EMatchPhase::Knife:
			Record(TEXT("round"), TEXT("knife round, nothing counts"));
			break;
		case EMatchPhase::Strategy:
			Record(TEXT("round"), FString::Printf(TEXT("%u starts frozen, %s attacks%s"), View.Round, MatchText::TeamName(View.Attackers), *Score));
			break;
		case EMatchPhase::Live:
			Record(TEXT("round"), State.Mode == EFieldMode::SearchDestroy ?
				FString::Printf(TEXT("%u live, %s attacks%s"), View.Round, MatchText::TeamName(View.Attackers), *Score) : FString(TEXT("live")));
			break;
		case EMatchPhase::Planted:
			Record(TEXT("case"), FString::Printf(TEXT("armed at %s"), MatchText::SiteName(View.ActiveSite)) +
				(Before.HolderId ? TEXT(" by ") + MatchText::SeatName(State, Before.HolderId) : FString()));
			break;
		case EMatchPhase::RoundOver:
			if (IsSideChoice(View))
			{
				Record(TEXT("round"), FString::Printf(TEXT("knife round %s%s, they pick a side"), *Outcome, MatchText::ResultName(View.Result)));
				break;
			}
			[[fallthrough]];
		case EMatchPhase::MatchOver:
			Record(TEXT("round"), FString::Printf(TEXT("%u %s, %s%s%s%s"), View.Round,
				View.Phase == EMatchPhase::MatchOver ? TEXT("ends the match") : TEXT("over"), *Outcome, MatchText::ResultName(View.Result),
				View.Result == ERoundResult::Defused && Before.HolderId ? *(TEXT(" of ") + MatchText::SeatName(State, Before.HolderId)) : TEXT(""),
				*Score));
			break;
		}
	}
	if (View.CarrierId != Before.CarrierId)
	{
		if (View.CarrierId) Record(TEXT("case"), MatchText::SeatName(State, View.CarrierId) + TEXT(" has the case"));
		else if (View.Phase == EMatchPhase::Live) Record(TEXT("case"), TEXT("on the ground"));
	}

	if (State.bPaused != bLastPaused)
	{
		Record(TEXT("pause"), !State.bPaused ? FString(TEXT("over")) : State.TimeoutTeam ?
			FString::Printf(TEXT("timeout for %s"), MatchText::TeamName(ETeam(State.TimeoutTeam))) :
			FString(TEXT("waiting until every player is ready")));
	}
	bLastPaused = State.bPaused;
	if (State.StartsAt != LastStart)
	{
		if (State.StartsAt > 0.)
		{
			Record(TEXT("round"), FString::Printf(TEXT("%s in %d s"), View.Phase == EMatchPhase::MatchOver ? TEXT("next match") : TEXT("start"),
				State.SecondsToStart()));
		}
		else if (!bPhase) Record(TEXT("round"), TEXT("countdown stopped"));
	}
	LastStart = State.StartsAt;
}

void UProModMatchLog::CompareOwn(const ASearchDestroyPlayerState& Player)
{
	if (Player.Slot != Own.Slot)
	{
		Record(TEXT("you"), Player.Slot ? TEXT("are ") + Describe(&Player) : FString(TEXT("have no seat")));
	}
	if (Player.RefusedTeam && Player.RefusedTeam != Own.RefusedTeam)
	{
		Record(TEXT("you"), FString::Printf(TEXT("cannot join %s, it is full"), MatchText::TeamName(ETeam(Player.RefusedTeam))));
	}
	if (Player.SelectedClass != Own.ClassId && Player.SelectedClass != 255)
	{
		Record(TEXT("you"), FString::Printf(TEXT("pick %s"), ClassLabel(Player.SelectedClass)));
	}
	if ((Player.Kills != Own.Kills || Player.Deaths != Own.Deaths) && (Player.Kills || Player.Deaths))
	{
		Record(TEXT("you"), FString::Printf(TEXT("have %d kills and %d deaths"), Player.Kills, Player.Deaths));
	}
	Own = {Player.Slot, Player.SelectedClass, Player.RefusedTeam, Player.Kills, Player.Deaths};
}

bool UProModMatchLog::Tick(float DeltaSeconds)
{
	UWorld* World = GetGameInstance()->GetWorld();
	UNetDriver* Driver = World && World->GetNetMode() != NM_Standalone ? World->GetNetDriver() : nullptr;
	if (!Driver)
	{
		Connections.Reset();
		SincePoll = SinceQuality = LongestFrame = 0.f;
		Frames = 0;
		return true;
	}
	++Frames;
	LongestFrame = FMath::Max(LongestFrame, DeltaSeconds);
	SincePoll += DeltaSeconds;
	SinceQuality += DeltaSeconds;
	if (SincePoll < MatchPollSeconds) return true;
	SincePoll = 0.f;
	if (World->GetNetMode() == NM_Client)
	{
		if (const auto* State = World->GetGameState<ASearchDestroyGameState>())
		{
			Compare(*State, State->Snapshot());
			const APlayerController* PC = GetGameInstance()->GetFirstLocalPlayerController();
			if (const auto* Player = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr) CompareOwn(*Player);
		}
	}
	CheckSilence(*Driver);
	if (SinceQuality < MatchQualitySeconds) return true;
	Quality(*Driver);
	SinceQuality = LongestFrame = 0.f;
	Frames = 0;
	return true;
}

void UProModMatchLog::CheckSilence(UNetDriver& Driver)
{
	const auto Check = [this, &Driver](const UNetConnection* Connection)
	{
		if (!Connection) return;
		FTraffic& Totals = Connections.FindOrAdd(TWeakObjectPtr<const UNetConnection>(Connection));
		// A client that loads the map is quiet as well.
		const bool bSilent = Driver.GetElapsedTime() - Connection->LastReceiveTime > MatchSilentSeconds;
		if (bSilent == Totals.bSilent) return;
		Totals.bSilent = bSilent;
		const FString Who = Connection == Driver.ServerConnection.Get() ? FString(TEXT("the host")) : MatchText::PeerName(*Connection);
		Record(TEXT("network"), bSilent ? FString::Printf(TEXT("no data from %s for %.0f s"), *Who, MatchSilentSeconds) :
			FString::Printf(TEXT("data from %s again"), *Who));
	};
	Check(Driver.ServerConnection);
	for (const UNetConnection* Connection : Driver.ClientConnections) Check(Connection);
}

FString UProModMatchLog::Traffic(const UNetConnection& Connection)
{
	FTraffic& Totals = Connections.FindOrAdd(TWeakObjectPtr<const UNetConnection>(&Connection));
	FTraffic Now;
	Now.In = Connection.InTotalPackets;
	Now.InLost = Connection.InTotalPacketsLost;
	Now.Out = Connection.OutTotalPackets;
	Now.OutLost = Connection.OutTotalPacketsLost;
	Now.bSilent = Totals.bSilent;
	const FString Text = FString::Printf(TEXT("packets lost in %lld of %lld, out %lld of %lld"),
		Now.InLost - Totals.InLost, Now.In - Totals.In, Now.OutLost - Totals.OutLost, Now.Out - Totals.Out);
	Totals = Now;
	return Text;
}

void UProModMatchLog::Quality(UNetDriver& Driver)
{
	for (auto It = Connections.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid()) It.RemoveCurrent();
	}
	const FString Speed = FString::Printf(TEXT("this PC %d fps, longest frame %d ms"),
		FMath::RoundToInt32(Frames / SinceQuality), FMath::RoundToInt32(LongestFrame * 1000.f));
	if (const UNetConnection* Connection = Driver.ServerConnection)
	{
		const APlayerController* PC = GetGameInstance()->GetFirstLocalPlayerController();
		Record(TEXT("quality"), FString::Printf(TEXT("ping %d ms, %s, %s"), MatchText::PingMs(PC ? PC->PlayerState.Get() : nullptr),
			*Traffic(*Connection), *Speed));
		return;
	}
	for (const UNetConnection* Connection : Driver.ClientConnections)
	{
		if (!Connection) continue;
		const APlayerController* PC = Connection->PlayerController;
		Record(TEXT("quality"), FString::Printf(TEXT("%s ping %d ms, %s"), *MatchText::PeerName(*Connection),
			MatchText::PingMs(PC ? PC->PlayerState.Get() : nullptr), *Traffic(*Connection)));
	}
	if (!Driver.ClientConnections.IsEmpty()) Record(TEXT("quality"), Speed);
}
