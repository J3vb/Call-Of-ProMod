#include "Diagnostics/ProModDiagnostics.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "HAL/PlatformMisc.h"
#include "Misc/Paths.h"

namespace
{
using EGameEvent = ProMod::Diagnostics::EEvent;

EGameEvent NetworkEvent(ENetworkFailure::Type Failure)
{
	switch (Failure)
	{
	case ENetworkFailure::ConnectionLost: return EGameEvent::Lost;
	case ENetworkFailure::ConnectionTimeout: return EGameEvent::Timeout;
	case ENetworkFailure::OutdatedServer:
	case ENetworkFailure::OutdatedClient: return EGameEvent::VersionMismatch;
	default: return EGameEvent::ConnectionFailed;
	}
}

EGameEvent TravelEvent(ETravelFailure::Type Failure)
{
	switch (Failure)
	{
	case ETravelFailure::PackageMissing:
	case ETravelFailure::NoLevel: return EGameEvent::MapMissing;
	case ETravelFailure::LoadMapFailure: return EGameEvent::MapLoadFailed;
	default: return EGameEvent::TravelFailed;
	}
}
}

void UProModDiagnostics::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Root = FPlatformMisc::GetEnvironmentVariable(TEXT("LOCALAPPDATA"));
#if WITH_EDITOR
	// Headless PIE tests must never append to or prune a player's real logs.
	if (GIsAutomationTesting)
	{
		Root = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir());
	}
#endif
	Record(EGameEvent::Started);
	FWorldDelegates::OnWorldInitializedActors.AddWeakLambda(this, [this](const FActorsInitializedParams& Params)
	{
		if (Params.World && Params.World->GetGameInstance() == GetGameInstance()) Record(EGameEvent::MapLoaded);
	});
	GEngine->OnTravelFailure().AddWeakLambda(this, [this](UWorld* World, ETravelFailure::Type Failure, const FString&)
	{
		if (World && World->GetGameInstance() == GetGameInstance()) Record(TravelEvent(Failure));
	});
	GEngine->OnNetworkFailure().AddWeakLambda(this,
		[this](UWorld* World, UNetDriver* Driver, ENetworkFailure::Type Failure, const FString&)
	{
		// During a handshake the pending driver may not have a world yet.
		if ((World && World->GetGameInstance() == GetGameInstance()) ||
			(Driver && GetGameInstance()->GetWorldContext() &&
				GEngine->GetWorldContextFromPendingNetGameNetDriver(Driver) == GetGameInstance()->GetWorldContext()))
		{
			Record(NetworkEvent(Failure));
		}
	});
}

void UProModDiagnostics::Record(EGameEvent Event)
{
#if PLATFORM_WINDOWS
	bWritten = Log.Record(*Root, Event);
#endif
}

void UProModDiagnostics::Deinitialize()
{
	FWorldDelegates::OnWorldInitializedActors.RemoveAll(this);
	if (GEngine)
	{
		GEngine->OnNetworkFailure().RemoveAll(this);
		GEngine->OnTravelFailure().RemoveAll(this);
	}
	Record(EGameEvent::Stopped);
	Super::Deinitialize();
}
