#include "Servers/ProModLanServers.h"

#include "CallOfProMod.h"
#include "Diagnostics/ProModMatchLog.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/NetDriver.h"
#include "Engine/PendingNetGame.h"
#include "Engine/World.h"
#include "EngineGlobals.h"
#include "Equipment/FieldFaction.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "GameMapsSettings.h"
#include "HAL/IConsoleManager.h"
#include "IPAddress.h"
#include "Kismet/GameplayStatics.h"
#include "Match/Weather.h"
#include "Misc/NetworkVersion.h"
#include "Misc/PackageName.h"
#include "Online/LANBeacon.h"
#include "Online/NboSerializer.h"
#include "Servers/ProModGameSession.h"
#include "Servers/ProModLobby.h"
#include "SocketSubsystem.h"
#include "TimerManager.h"

namespace
{
	constexpr int32 DiscoveryId = 0x43504D02; // CPM, wire revision 2
	constexpr int32 MaxServers = 5;
	constexpr float PollInterval = 0.1f;
	constexpr char Build[] = PROMOD_GAME_VERSION;
	constexpr int32 BuildBytes = sizeof(Build) - 1;
	constexpr int32 EndpointBytes = 4 * sizeof(uint32);
	constexpr int32 HeaderBytes = EndpointBytes + sizeof(uint32);
	constexpr uint32 ProModFlag = 0x80;
	constexpr const TCHAR* CompetitiveMode = TEXT("/Script/CallOfProMod.SearchDestroyGameMode");

	struct FHostPreset
	{
		const TCHAR* Map;
		const TCHAR* Mode;
		const TCHAR* Package;
		uint32 Capacity;
	};

	// One-based IDs are shared by discovery and the replicated lobby. Zero means no active lobby.
	constexpr const TCHAR* CrashPackage = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash");
	constexpr FHostPreset Presets[] = {
		{ TEXT("Wawa"), TEXT("DM"), TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa"), 2 },
		{ TEXT("Crash"), TEXT("SD"), CrashPackage, 10 },
		{ TEXT("Crash"), TEXT("TDM"), CrashPackage, 10 },
		{ TEXT("Crash"), TEXT("DM"), CrashPackage, 10 },
	};

	const FHostPreset* PresetById(uint32 Id)
	{
		Id &= ~ProModFlag;
		return Id && Id <= UE_ARRAY_COUNT(Presets) ? &Presets[Id - 1] : nullptr;
	}

	FString Summary(const FHostPreset& Match, uint32 Players, uint32 Id)
	{
		return FString::Printf(TEXT("%s %s %u/%u  ProMod %s"), Match.Map, Match.Mode, Players,
			Match.Capacity, (Id & ProModFlag) ? TEXT("ON") : TEXT("OFF"));
	}

	FAutoConsoleCommandWithWorldAndArgs HostCommand(TEXT("ProMod.Host"),
		TEXT("Host a LAN match: ProMod.Host Wawa DM [ON|OFF] or ProMod.Host Crash SD|TDM|DM [ON|OFF] [teams 1-5] [KNIFE] [bots 0-3] [weather 0-5]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (!World || !World->IsGameWorld() || !World->GetGameInstance() || Args.Num() < 2 || Args.Num() > 7) return;
		if (Args.Num() > 2 && Args[2] != TEXT("ON") && Args[2] != TEXT("OFF")) return;
		if (auto* Browser = World->GetGameInstance()->GetSubsystem<UProModLanServers>())
		{
			const bool bKnife = Args.Num() > 4 && Args[4] == TEXT("KNIFE");
			const int32 Last = bKnife ? 5 : 4;
			Browser->Host(Args[0], Args[1], Args.Num() > 2 && Args[2] == TEXT("ON"),
				Args.Num() > 3 ? FCString::Atoi(*Args[3]) - 1 : 0, bKnife, Args.Num() > Last ? FCString::Atoi(*Args[Last]) : 0,
				Args.Num() > Last + 1 ? FCString::Atoi(*Args[Last + 1]) : 0);
		}
	}));

	FName DefaultLevel()
	{
		return FName(*FPackageName::ObjectPathToPackageName(UGameMapsSettings::GetGameDefaultMap()));
	}

	// Discovery is unauthenticated. Don't let a LAN broadcast point the Join button off the LAN.
	bool IsLocalAddress(uint32 Ip)
	{
		return (Ip >> 24) == 10 || (Ip >> 24) == 127 || (Ip >> 20) == 0xAC1
			|| (Ip >> 16) == 0xC0A8 || (Ip >> 16) == 0xA9FE;
	}

	bool IsLocalHost(const FString& Host)
	{
		TArray<FString> Parts;
		Host.ParseIntoArray(Parts, TEXT("."));
		uint32 Ip = 0;
		for (const FString& Part : Parts) Ip = Ip << 8 | (uint32(FCString::Atoi(*Part)) & 255u);
		return Parts.Num() == 4 && IsLocalAddress(Ip);
	}

	// Home routers mostly use 192.168. The 172.16 block is typical for virtual adapters.
	int32 LanRank(uint32 Ip)
	{
		if ((Ip >> 8) == 0xC0A838) return 1; // 192.168.56, the VirtualBox host-only default
		if ((Ip >> 16) == 0xC0A8) return 4;
		if ((Ip >> 24) == 10) return 3;
		if ((Ip >> 20) == 0xAC1) return 2;
		return (Ip >> 16) == 0xA9FE ? 1 : 0;
	}

	FString HostOptions(const FHostPreset& Match, bool bProMod, int32 Pairing, bool bKnife, int32 Bots, int32 Weather)
	{
		FString Options = FString::Printf(TEXT("listen?LAN?ProModMode=%s?MaxPlayers=%u?MaxSpectators=0?ProModRules=%d?ProModTeams=%d"),
			Match.Mode, Match.Capacity, bProMod ? 1 : 0, Pairing);
		if (bKnife && bProMod && !FCString::Strcmp(Match.Mode, TEXT("SD"))) Options += TEXT("?ProModKnife=1");
		if (Bots > 0) Options += FString::Printf(TEXT("?ProModBots=%d"), Bots);
		if (Weather && !bProMod && !FCString::Strcmp(Match.Map, TEXT("Crash"))) Options += FString::Printf(TEXT("?ProModWeather=%d"), Weather);
		// The competitive mode is integrated separately. Its native class is registered at module load.
		if (FindObject<UClass>(nullptr, CompetitiveMode)) Options += FString(TEXT("?game=")) + CompetitiveMode;
		return Options;
	}

	FString Endpoint(uint32 Ip, uint32 Port)
	{
		return FString::Printf(TEXT("%u.%u.%u.%u:%u"), Ip >> 24, (Ip >> 16) & 255u, (Ip >> 8) & 255u, Ip & 255u, Port);
	}
}

void UProModLanServers::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	TArray<FString> Tokens, Switches;
	FCommandLine::Parse(FCommandLine::Get(), Tokens, Switches);
	const bool bWrongBuild = Switches.ContainsByPredicate([](const FString& Arg)
	{
		return (Arg == TEXT("ProModExpectedBuild") || Arg.StartsWith(TEXT("ProModExpectedBuild=")))
			&& Arg != TEXT("ProModExpectedBuild=") TEXT(PROMOD_GAME_VERSION);
	});
	if (bWrongBuild || FParse::Param(FCommandLine::Get(), TEXT("ProModOffline")))
	{
		// UE checks this before Browse(?listen) and PendingNetGame::InitNetDriver, including console travel.
		GDisallowNetworkTravel = true;
		Status = bWrongBuild ? TEXT("Version mismatch. Update game. Local ") TEXT(PROMOD_GAME_VERSION)
			: TEXT("Offline. Restart online to play multiplayer.");
		LastError = Status;
	}
	// Retain UE's native network compatibility check, including connections to older builds.
	FNetworkVersion::SetProjectVersion(TEXT(PROMOD_GAME_VERSION));
	FNetDelegates::OnPendingNetGameConnectionCreated.AddWeakLambda(this, [this](UPendingNetGame* Pending)
	{
		if (!Pending || GEngine->GetWorldContextFromPendingNetGame(Pending) != GetGameInstance()->GetWorldContext()) return;
		// All connection paths (including "open") use the compiled identity. Replace any user URL option.
		Pending->URL.AddOption(TEXT("ProModBuild=") TEXT(PROMOD_GAME_VERSION));
		Pending->NetDriver->InitialConnectTimeout = 15.f;
		Pending->NetDriver->ConnectionTimeout = 20.f;
		LastError.Reset();
		Travel = ETravel::Joining;
		Status = TEXT("Connecting...");
		NoteMatchLog(FString::Printf(TEXT("connecting to %s address, UDP port %d"),
			IsLocalHost(Pending->URL.Host) ? TEXT("a LAN") : TEXT("an internet or VPN"), Pending->URL.Port));
	});
	FGameModeEvents::OnGameModePreLoginEvent().AddWeakLambda(this,
		[this](AGameModeBase* Mode, const FUniqueNetIdRepl&, FString& Error)
	{
		// A future map with a custom session must never silently omit approval.
		if (Mode && Mode->GetGameInstance() == GetGameInstance() && !Cast<AProModGameSession>(Mode->GameSession))
		{
			Error = TEXT("Game build verification unavailable. Update the server.");
		}
	});
	FCoreUObjectDelegates::PostLoadMapWithWorld.AddUObject(this, &UProModLanServers::OnMapLoaded);
	GEngine->OnTravelFailure().AddWeakLambda(this, [this](UWorld* World, ETravelFailure::Type, const FString& Reason)
	{
		if (World && World->GetGameInstance() == GetGameInstance()) OnFailure(Reason);
	});
	GEngine->OnNetworkFailure().AddWeakLambda(this,
		[this](UWorld* World, UNetDriver* Driver, ENetworkFailure::Type Type, const FString& Reason)
	{
		// During a failed handshake the driver can still belong to PendingNetGame, with no world.
		if ((World && World->GetGameInstance() == GetGameInstance())
			|| (Driver && GEngine->GetWorldContextFromPendingNetGameNetDriver(Driver) == GetGameInstance()->GetWorldContext()))
		{
			OnFailure(Type == ENetworkFailure::OutdatedClient || Type == ENetworkFailure::OutdatedServer
				? TEXT("incompatible version") : Reason);
		}
	});
}

void UProModLanServers::Deinitialize()
{
	FCoreUObjectDelegates::PostLoadMapWithWorld.RemoveAll(this);
	FNetDelegates::OnPendingNetGameConnectionCreated.RemoveAll(this);
	FGameModeEvents::OnGameModePreLoginEvent().RemoveAll(this);
	if (GEngine)
	{
		GEngine->OnTravelFailure().RemoveAll(this);
		GEngine->OnNetworkFailure().RemoveAll(this);
	}
	StopBeacon();
	Super::Deinitialize();
}

bool UProModLanServers::IsBusy() const
{
	return Travel != ETravel::Idle || (Beacon && Beacon->GetBeaconState() == ELanBeaconState::Searching);
}

int32 UProModLanServers::NumServers() const
{
	// Publish one complete set so incoming replies cannot move the Back button on every poll.
	return Beacon && Beacon->GetBeaconState() == ELanBeaconState::Searching ? 0 : Servers.Num();
}

bool UProModLanServers::CanStart()
{
	if (IsBusy()) return false;
	if (GDisallowNetworkTravel)
	{
		Status = LastError.IsEmpty() ? TEXT("Offline. Restart online to play multiplayer.") : LastError;
		return false;
	}
	const UWorld* World = GetGameInstance()->GetWorld();
	if (!World || !GetGameInstance()->GetFirstLocalPlayerController()) return false;
	if (World->GetNetMode() != NM_Standalone)
	{
		Status = TEXT("Leave the current server first.");
		return false;
	}
	LastError.Reset();
	return true;
}

bool UProModLanServers::IsValidAddress(const FString& Address)
{
	// Canonical dotted decimal only. Never pass URL options, commands or hostnames into travel.
	if (Address.Len() < 7 || Address.Len() > 21) return false;
	int32 Pos = 0;
	for (int32 Part = 0; Part <= 4; ++Part)
	{
		const int32 Start = Pos;
		int32 Value = 0;
		const int32 Limit = Part == 4 ? 65535 : 255;
		while (Pos < Address.Len() && Address[Pos] >= '0' && Address[Pos] <= '9')
		{
			Value = Value * 10 + (Address[Pos++] - '0');
			if (Value > Limit) return false;
		}
		if (Pos == Start || (Pos - Start > 1 && Address[Start] == '0')) return false;
		if (Part == 0 && (Value == 0 || Value >= 224)) return false;
		if (Part == 4) return Value != 0 && Pos == Address.Len();
		if (Part == 3 && Pos == Address.Len()) return true;
		if (Pos == Address.Len() || Address[Pos++] != (Part == 3 ? ':' : '.')) return false;
	}
	return false;
}

void UProModLanServers::Connect(const FString& Address)
{
	if (!CanStart()) return;
	if (!IsValidAddress(Address))
	{
		Status = TEXT("Enter an IPv4 address with optional port.");
		return;
	}
	Travel = ETravel::Joining;
	Status = TEXT("Connecting...");
	const FString Destination = Address.Contains(TEXT(":")) ? Address : Address + TEXT(":7777");
	GetGameInstance()->GetFirstLocalPlayerController()->ClientTravel(Destination, TRAVEL_Absolute);
}

void UProModLanServers::Join(int32 Index)
{
	if (IsBusy() || !Servers.IsValidIndex(Index)) return;
	const FServer& Server = Servers[Index];
	const FHostPreset* Match = PresetById(Server.Preset);
	if (!Match || Server.Players >= Match->Capacity)
	{
		Status = TEXT("Server full. Refresh to check for space.");
		return;
	}
	Connect(Server.Address);
}

FString UProModLanServers::ServerLabel(int32 Index) const
{
	if (!Servers.IsValidIndex(Index)) return FString();
	const FServer& Server = Servers[Index];
	if (const FHostPreset* Match = PresetById(Server.Preset))
	{
		return Summary(*Match, Server.Players, Server.Preset) + TEXT("   ") + Server.Address;
	}
	return FString::Printf(TEXT("%s   /   %u %s"), *Server.Address, Server.Players,
		Server.Players == 1 ? TEXT("player") : TEXT("players"));
}

FString UProModLanServers::GetStatus() const
{
	const UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_Standalone || Travel != ETravel::Idle) return Status;
	const AGameStateBase* State = World->GetGameState();
	const auto* Lobby = State ? State->FindComponentByClass<UProModLobby>() : nullptr;
	const FHostPreset* Match = Lobby ? PresetById(Lobby->Preset) : nullptr;
	if (!Match) return Status;
	uint32 Players = 0;
	for (const APlayerState* Player : State->PlayerArray)
	{
		if (IsValid(Player) && !Player->IsOnlyASpectator() && !Player->IsABot()) ++Players;
	}
	return Summary(*Match, Players, Lobby->Preset) + TEXT("   ") + Status;
}

void UProModLanServers::Host()
{
	const bool bWawa = UGameplayStatics::GetCurrentLevelName(this, true) == TEXT("Lvl_Wawa");
	Host(bWawa ? TEXT("Wawa") : TEXT("Crash"), bWawa ? TEXT("DM") : TEXT("SD"));
}

void UProModLanServers::Host(const FString& Map, const FString& Mode, bool bProMod, int32 Pairing, bool bKnife, int32 Bots, int32 Weather)
{
	if (!CanStart()) return;
	for (uint32 Id = 1; Id <= UE_ARRAY_COUNT(Presets); ++Id)
	{
		const FHostPreset& Match = Presets[Id - 1];
		if (Map != Match.Map || Mode != Match.Mode) continue;
		if (!FPackageName::DoesPackageExist(Match.Package))
		{
			Status = TEXT("Map missing. Update your game.");
			return;
		}
		if (!FieldFaction::IsInstalled(Pairing))
		{
			Status = TEXT("Soldiers missing. Update your game.");
			return;
		}
		Travel = ETravel::Hosting;
		HostPreset = Id | (bProMod ? ProModFlag : 0u);
		HostPairing = Pairing;
		bHostKnife = bKnife;
		HostBots = FMath::Clamp(Bots, 0, 3);
		HostWeather = FieldWeather::Clean(Weather);
		Status = TEXT("Starting LAN server...");
		UGameplayStatics::OpenLevel(GetGameInstance(), FName(Match.Package), true, HostOptions(Match, bProMod, Pairing, bHostKnife, HostBots, HostWeather));
		return;
	}
	Status = TEXT("Choose Wawa DM or Crash SD, TDM or DM.");
}

bool UProModLanServers::OpenNextMap()
{
	UWorld* World = GetGameInstance()->GetWorld();
	if (World && !World->NextURL.IsEmpty()) return true; // Already on the way.
	const FHostPreset* Match = PresetById(HostPreset);
	if (!Match || Travel != ETravel::Idle || !World || World->GetNetMode() != NM_ListenServer) return false;
	TArray<uint32, TInlineAllocator<UE_ARRAY_COUNT(Presets)>> Others;
	for (uint32 Id = 1; Id <= UE_ARRAY_COUNT(Presets); ++Id)
	{
		const FHostPreset& Other = Presets[Id - 1];
		if (FCString::Strcmp(Other.Map, Match->Map) && !FCString::Strcmp(Other.Mode, Match->Mode) &&
			Other.Capacity == Match->Capacity && FPackageName::DoesPackageExist(Other.Package)) Others.Add(Id);
	}
	if (Others.IsEmpty()) return false;
	const uint32 Rules = HostPreset & ProModFlag;
	const uint32 Id = Others[FMath::RandHelper(Others.Num())];
	const FHostPreset& Next = Presets[Id - 1];
	// Connected players follow to the same address.
	if (!World->ServerTravel(FString(Next.Package) + TEXT("?") + HostOptions(Next, Rules != 0, HostPairing, bHostKnife, HostBots, HostWeather), true)) return false;
	Travel = ETravel::Hosting;
	HostPreset = Id | Rules;
	Status = TEXT("Loading the next map...");
	NoteMatchLog(FString(TEXT("next map ")) + Next.Map);
	return true;
}

void UProModLanServers::NoteMatchLog(const FString& Details) const
{
	if (auto* Output = GetGameInstance()->GetSubsystem<UProModMatchLog>()) Output->Record(TEXT("server"), Details);
}

void UProModLanServers::NoteRemoval()
{
	LastError = Status = TEXT("Removed by the host.");
	NoteMatchLog(Status);
	Travel = ETravel::Idle;
}

uint32 UProModLanServers::PickLanAddress(TConstArrayView<uint32> Addresses)
{
	uint32 Best = 0;
	for (const uint32 Ip : Addresses)
	{
		if (LanRank(Ip) > LanRank(Best)) Best = Ip;
	}
	return Best;
}

uint32 UProModLanServers::FindLanAddress()
{
	ISocketSubsystem* Sockets = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
	if (!Sockets) return 0;
	bool bBindAll = false;
	uint32 Default = 0;
	Sockets->GetLocalHostAddr(*GLog, bBindAll)->GetIp(Default);
	TArray<uint32> Addresses = { Default };
	TArray<TSharedPtr<FInternetAddr>> Adapters;
	if (Sockets->GetLocalAdapterAddresses(Adapters))
	{
		for (const auto& Adapter : Adapters)
		{
			uint32 Ip = 0;
			if (Adapter) Adapter->GetIp(Ip);
			Addresses.Add(Ip);
		}
	}
	// A VPN or virtual machine adapter can be the system default. Advertise the home network.
	const uint32 Lan = PickLanAddress(Addresses);
	return Lan ? Lan : Default;
}

void UProModLanServers::Leave()
{
	const UWorld* World = GetGameInstance()->GetWorld();
	if (IsBusy() || !World || World->GetNetMode() == NM_Standalone
		|| !GetGameInstance()->GetFirstLocalPlayerController()) return;
	Travel = ETravel::Leaving;
	Status = TEXT("Leaving server...");
	NoteMatchLog(World->GetNetMode() == NM_Client ? TEXT("leaving the server") : TEXT("the host stops the match"));
	StopBeacon();
	UGameplayStatics::OpenLevel(GetGameInstance(), DefaultLevel(), true);
}

void UProModLanServers::OnFailure(const FString& Reason)
{
	// FailureReceived can be followed by ConnectionLost in the same frame. Keep the specific reason.
	if (Travel == ETravel::Idle && (!LastError.IsEmpty() || !GetWorld() || GetWorld()->GetNetMode() != NM_Client)) return;
	// Never display arbitrary text supplied by an unauthenticated host.
	if (Reason.Contains(TEXT("Game build")) || Reason.Contains(TEXT("incompatible version")))
	{
		Status = TEXT("Version mismatch. Update both games. Local ") TEXT(PROMOD_GAME_VERSION);
	}
	else if (Reason.Contains(TEXT("Server full")))
	{
		Status = TEXT("Server full. Refresh to check for space.");
	}
	else if (Travel == ETravel::Idle)
	{
		Status = TEXT("Host disconnected. Refresh or reconnect.");
	}
	else
	{
		Status = TEXT("Connection failed. Check host and port.");
	}
	LastError = Status;
	UE_LOG(LogCallOfProMod, Display, TEXT("Server browser: %s"), *Status);
	NoteMatchLog(Status);
	Travel = ETravel::Idle;
}

void UProModLanServers::OnMapLoaded(UWorld* World)
{
	if (!World || World->GetGameInstance() != GetGameInstance()) return;
	StopBeacon();
	Servers.Reset();
	const ETravel Completed = Travel;
	Travel = ETravel::Idle;
	if (Completed == ETravel::Hosting)
	{
		UNetDriver* Driver = World->GetNetDriver();
		AGameModeBase* Mode = World->GetAuthGameMode();
		AGameStateBase* State = World->GetGameState();
		const FHostPreset* Match = PresetById(HostPreset);
		const UClass* ExpectedMode = FindObject<UClass>(nullptr, CompetitiveMode);
		if (World->GetNetMode() != NM_ListenServer || !Driver || !Mode || !State || !Match
			|| (ExpectedMode && !Mode->IsA(ExpectedMode))
			|| !Cast<AProModGameSession>(Mode->GameSession) || Mode->GameSession->MaxPlayers != int32(Match->Capacity)
			|| UGameplayStatics::GetCurrentLevelName(World, true) != FPackageName::GetShortName(Match->Package)
			|| UGameplayStatics::ParseOption(Mode->OptionsString, TEXT("ProModMode")) != Match->Mode
			|| UGameplayStatics::GetIntOption(Mode->OptionsString, TEXT("ProModRules"), -1) != ((HostPreset & ProModFlag) ? 1 : 0)
			|| UGameplayStatics::GetIntOption(Mode->OptionsString, TEXT("ProModTeams"), -1) != HostPairing)
		{
			HostPreset = 0;
			LastError = Status = TEXT("Could not start the selected LAN match.");
			NoteMatchLog(Status);
			if (World->GetNetMode() == NM_ListenServer)
			{
				// Don't leave a mismatched server accepting direct connections.
				GEngine->ShutdownWorldNetDriver(World);
				UGameplayStatics::OpenLevel(GetGameInstance(), DefaultLevel(), true);
			}
			return;
		}
		auto* Lobby = NewObject<UProModLobby>(State);
		Lobby->Preset = uint8(HostPreset);
		Lobby->SetIsReplicated(true);
		Lobby->RegisterComponent();

		// A crashed or unplugged player frees the seat after 20 seconds. Loading keeps the longer initial timeout.
		Driver->ConnectionTimeout = 20.f;

		// Use the actual bound port. It can differ from the requested port.
		const TSharedPtr<const FInternetAddr> Bound = Driver->GetLocalAddr();
		HostIp = 0;
		HostPort = Bound ? Bound->GetPort() : 0;
		if (Bound) Bound->GetIp(HostIp);
		if (!HostIp) HostIp = FindLanAddress();

		Status = FString::Printf(TEXT("Direct only, port %u"), HostPort);
		NoteMatchLog(FString::Printf(TEXT("hosting %s, UDP port %u"), *Summary(*Match, 1, HostPreset), HostPort));
		if (!IsLocalAddress(HostIp) || !HostPort || (HostIp >> 24) == 127) return;
		StartBeacon();
		auto Query = FOnValidQueryPacketDelegate::CreateUObject(this, &UProModLanServers::OnQuery);
		if (Beacon->Host(Query)) Status = Endpoint(HostIp, HostPort);
		else StopBeacon();
	}
	else if (Completed == ETravel::Joining)
	{
		Status = World->GetNetMode() == NM_Client ? TEXT("Connected.") : TEXT("Connection failed.");
		NoteMatchLog(Status);
	}
	else if (Completed == ETravel::Leaving)
	{
		Status = TEXT("Disconnected.");
	}
	if (Completed != ETravel::Hosting) HostPreset = 0;
}

void UProModLanServers::StartBeacon()
{
	Beacon = MakeShared<FLANSession>();
	Beacon->LanGameUniqueId = DiscoveryId;
	Beacon->LanQueryTimeout = 2.5f;
	GetGameInstance()->GetTimerManager().SetTimer(PollTimer, this, &UProModLanServers::Poll, PollInterval, true);
}

void UProModLanServers::StopBeacon()
{
	if (!Beacon) return;
	GetGameInstance()->GetTimerManager().ClearTimer(PollTimer);
	Beacon->StopLANSession();
	Beacon.Reset();
}

void UProModLanServers::Poll()
{
	// The timeout callback can release the subsystem's reference during Tick.
	const TSharedPtr<FLANSession> Active = Beacon;
	if (Active) Active->Tick(PollInterval);
}

void UProModLanServers::Refresh()
{
	if (!CanStart()) return;
	Servers.Reset();
	bIncompatible = false;
	Status = TEXT("Searching the LAN...");
	StartBeacon();
	GenerateNonce(reinterpret_cast<uint8*>(&Beacon->LanNonce), sizeof(Beacon->LanNonce));
	FNboSerializeToBuffer Packet(64);
	Beacon->CreateClientQueryPacket(Packet, Beacon->LanNonce);
	auto Response = FOnValidResponsePacketDelegate::CreateUObject(this, &UProModLanServers::OnAdvertisement);
	auto Timeout = FOnSearchingTimeoutDelegate::CreateUObject(this, &UProModLanServers::OnTimeout);
	if (!Beacon->Search(Packet, Response, Timeout))
	{
		StopBeacon();
		Status = TEXT("Discovery unavailable. Try direct connect.");
	}
}

void UProModLanServers::OnQuery(uint8*, int32, uint64 Nonce)
{
	UWorld* World = GetGameInstance()->GetWorld();
	if (!World || World->GetNetMode() != NM_ListenServer || !World->GetAuthGameMode()) return;

	// Fixed-size reply in network byte order. No user identities or machine names.
	FNboSerializeToBuffer Packet(LAN_BEACON_PACKET_HEADER_SIZE + HeaderBytes + BuildBytes);
	Beacon->CreateHostResponsePacket(Packet, Nonce);
	Packet << FNetworkVersion::GetLocalNetworkVersion() << HostIp << HostPort
		<< uint32(World->GetAuthGameMode()->GetNumPlayers()) << HostPreset;
	Packet.WriteBinary(reinterpret_cast<const uint8*>(Build), BuildBytes);
	Beacon->BroadcastPacket(Packet, Packet.GetByteCount());
}

void UProModLanServers::OnAdvertisement(uint8* Data, int32 Length)
{
	// No deserialization of network-supplied strings or lengths. Reject older packets outright.
	if (!Data || Length < HeaderBytes) return;
	if (Length != HeaderBytes + BuildBytes || FMemory::Memcmp(Data + HeaderBytes, Build, BuildBytes))
	{
		bIncompatible = true;
		return;
	}
	uint32 Id = 0;
	FNboSerializeFromBuffer Packet(Data + EndpointBytes, sizeof(Id));
	Packet >> Id;
	if (PresetById(Id)) OnResponse(Data, EndpointBytes, Id);
}

void UProModLanServers::OnResponse(uint8* Data, int32 Length, uint32 Preset)
{
	if (!Data || Length != EndpointBytes) return;
	uint32 Version = 0, Ip = 0, Port = 0, Players = 0;
	FNboSerializeFromBuffer Packet(Data, Length);
	Packet >> Version >> Ip >> Port >> Players;
	const FHostPreset* Match = PresetById(Preset);
	if (!IsLocalAddress(Ip) || !Port || Port > 65535 || !Players || Players > (Match ? Match->Capacity : 10u)) return;
	if (Version != FNetworkVersion::GetLocalNetworkVersion())
	{
		bIncompatible = true;
		return;
	}

	const FString Address = Endpoint(Ip, Port);
	FServer* Existing = Servers.FindByPredicate([&Address](const FServer& Entry) { return Entry.Address == Address; });
	if (Existing)
	{
		*Existing = FServer{ Address, Players, Preset };
	}
	else if (Servers.Num() < MaxServers)
	{
		Servers.Add(FServer{ Address, Players, Preset });
	}
}

void UProModLanServers::OnTimeout()
{
	StopBeacon();
	Status = Servers.IsEmpty() ? TEXT("No servers found. Try direct connect.") : TEXT("Select a server to join.");
	if (bIncompatible && Servers.IsEmpty()) Status = TEXT("Version mismatch. Update both games. Local ") TEXT(PROMOD_GAME_VERSION);
}
