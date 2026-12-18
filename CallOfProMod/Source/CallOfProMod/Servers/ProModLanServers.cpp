#include "Servers/ProModLanServers.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "IPAddress.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/NetworkVersion.h"
#include "Misc/PackageName.h"
#include "Online/LANBeacon.h"
#include "Online/NboSerializer.h"
#include "SocketSubsystem.h"
#include "TimerManager.h"
#include "UI/HudModel.h"

namespace
{
	constexpr int32 DiscoveryId = 0x43504D01; // CPM, wire revision 1
	constexpr int32 MaxServers = 5;
	constexpr float PollInterval = 0.1f;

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

	FString Endpoint(uint32 Ip, uint32 Port)
	{
		return FString::Printf(TEXT("%u.%u.%u.%u:%u"), Ip >> 24, (Ip >> 16) & 255u, (Ip >> 8) & 255u, Ip & 255u, Port);
	}
}

void UProModLanServers::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	FCoreUObjectDelegates::PostLoadMapWithWorld.AddUObject(this, &UProModLanServers::OnMapLoaded);
	GEngine->OnTravelFailure().AddWeakLambda(this, [this](UWorld* World, ETravelFailure::Type, const FString&)
	{
		if (World && World->GetGameInstance() == GetGameInstance()) OnFailure();
	});
	GEngine->OnNetworkFailure().AddWeakLambda(this,
		[this](UWorld* World, UNetDriver* Driver, ENetworkFailure::Type, const FString&)
	{
		// During a failed handshake the driver can still belong to PendingNetGame, with no world.
		if ((World && World->GetGameInstance() == GetGameInstance())
			|| (Driver && GEngine->GetWorldContextFromPendingNetGameNetDriver(Driver) == GetGameInstance()->GetWorldContext()))
		{
			OnFailure();
		}
	});
}

void UProModLanServers::Deinitialize()
{
	FCoreUObjectDelegates::PostLoadMapWithWorld.RemoveAll(this);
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
	const UWorld* World = GetGameInstance()->GetWorld();
	if (!World || !GetGameInstance()->GetFirstLocalPlayerController()) return false;
	if (World->GetNetMode() != NM_Standalone)
	{
		Status = TEXT("Leave the current server first.");
		return false;
	}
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
	if (Servers.IsValidIndex(Index)) Connect(Servers[Index].Address);
}

FString UProModLanServers::ServerLabel(int32 Index) const
{
	if (!Servers.IsValidIndex(Index)) return FString();
	const FServer& Server = Servers[Index];
	return FString::Printf(TEXT("%s   /   %u %s"), *Server.Address, Server.Players,
		Server.Players == 1 ? TEXT("player") : TEXT("players"));
}

void UProModLanServers::Host()
{
	if (!CanStart()) return;
	Travel = ETravel::Hosting;
	Status = TEXT("Starting LAN server...");
	const FString Options = FString::Printf(TEXT("listen?LAN?MaxPlayers=%d"), 2 * ProMod::HudSlotsPerSide);
	UGameplayStatics::OpenLevel(GetGameInstance(), DefaultLevel(), true, Options);
}

void UProModLanServers::Leave()
{
	const UWorld* World = GetGameInstance()->GetWorld();
	if (IsBusy() || !World || World->GetNetMode() == NM_Standalone
		|| !GetGameInstance()->GetFirstLocalPlayerController()) return;
	Travel = ETravel::Leaving;
	Status = TEXT("Leaving server...");
	StopBeacon();
	UGameplayStatics::OpenLevel(GetGameInstance(), DefaultLevel(), true);
}

void UProModLanServers::OnFailure()
{
	if (Travel == ETravel::Idle)
	{
		const UWorld* World = GetGameInstance()->GetWorld();
		if (World && World->GetNetMode() == NM_Client) Status = TEXT("Connection lost.");
		return;
	}
	Status = TEXT("Connection failed. Check the address and try again.");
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
		if (World->GetNetMode() != NM_ListenServer || !Driver)
		{
			Status = TEXT("Could not start the LAN server.");
			return;
		}

		// Use the actual bound port. It can differ from the requested port.
		const TSharedPtr<const FInternetAddr> Bound = Driver->GetLocalAddr();
		HostIp = 0;
		HostPort = Bound ? Bound->GetPort() : 0;
		if (Bound) Bound->GetIp(HostIp);
		if (!HostIp)
		{
			if (ISocketSubsystem* Sockets = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM))
			{
				bool bBindAll = false;
				Sockets->GetLocalHostAddr(*GLog, bBindAll)->GetIp(HostIp);
			}
		}

		Status = TEXT("Hosting. Use direct connect.");
		if (!IsLocalAddress(HostIp) || !HostPort || (HostIp >> 24) == 127) return;
		StartBeacon();
		auto Query = FOnValidQueryPacketDelegate::CreateUObject(this, &UProModLanServers::OnQuery);
		if (Beacon->Host(Query)) Status = TEXT("Hosting at ") + Endpoint(HostIp, HostPort);
		else StopBeacon();
	}
	else if (Completed == ETravel::Joining)
	{
		Status = World->GetNetMode() == NM_Client ? TEXT("Connected.") : TEXT("Connection failed.");
	}
	else if (Completed == ETravel::Leaving)
	{
		Status = TEXT("Disconnected.");
	}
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
	Status = TEXT("Searching the LAN...");
	StartBeacon();
	GenerateNonce(reinterpret_cast<uint8*>(&Beacon->LanNonce), sizeof(Beacon->LanNonce));
	FNboSerializeToBuffer Packet(64);
	Beacon->CreateClientQueryPacket(Packet, Beacon->LanNonce);
	auto Response = FOnValidResponsePacketDelegate::CreateUObject(this, &UProModLanServers::OnResponse);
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
	FNboSerializeToBuffer Packet(64);
	Beacon->CreateHostResponsePacket(Packet, Nonce);
	Packet << FNetworkVersion::GetLocalNetworkVersion() << HostIp << HostPort
		<< uint32(World->GetAuthGameMode()->GetNumPlayers());
	Beacon->BroadcastPacket(Packet, Packet.GetByteCount());
}

void UProModLanServers::OnResponse(uint8* Data, int32 Length)
{
	if (Length != 4 * sizeof(uint32) || Servers.Num() >= MaxServers) return;
	uint32 Version = 0, Ip = 0, Port = 0, Players = 0;
	FNboSerializeFromBuffer Packet(Data, Length);
	Packet >> Version >> Ip >> Port >> Players;
	if (Version != FNetworkVersion::GetLocalNetworkVersion() || !IsLocalAddress(Ip)
		|| !Port || Port > 65535 || Players > 999) return;

	const FString Address = Endpoint(Ip, Port);
	if (!Servers.ContainsByPredicate([&Address](const FServer& Entry) { return Entry.Address == Address; }))
	{
		Servers.Add(FServer{ Address, Players });
	}
}

void UProModLanServers::OnTimeout()
{
	StopBeacon();
	Status = Servers.IsEmpty() ? TEXT("No servers found. Try direct connect.") : TEXT("Select a server to join.");
}
