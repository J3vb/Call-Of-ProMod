#pragma once

#include "CoreMinimal.h"
#include "Engine/TimerHandle.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "ProModLanServers.generated.h"

class FLANSession;

/** Local menu service. Only an explicit Host or Refresh opens a discovery socket. */
UCLASS()
class CALLOFPROMOD_API UProModLanServers : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	void Refresh();
	void Host();
	void Host(const FString& Map, const FString& Mode, bool bProMod = false);
	void Join(int32 Index);
	void Connect(const FString& Address);
	void Leave();

	static bool IsValidAddress(const FString& Address);
	bool IsBusy() const;
	FString GetStatus() const;
	const FString& GetLastError() const { return LastError; }
	int32 NumServers() const;
	FString ServerLabel(int32 Index) const;

private:
	friend struct FLanResponseFixture;
	friend struct FServerBrowserFixture;
	enum class ETravel : uint8 { Idle, Hosting, Joining, Leaving };
	struct FServer
	{
		FString Address;
		uint32 Players;
		uint32 Preset;
	};

	bool CanStart();
	void OnMapLoaded(UWorld* World);
	void OnFailure(const FString& Reason);
	void StartBeacon();
	void StopBeacon();
	void Poll();
	void OnQuery(uint8* Data, int32 Length, uint64 Nonce);
	void OnAdvertisement(uint8* Data, int32 Length);
	void OnResponse(uint8* Data, int32 Length, uint32 Preset = 0);
	void OnTimeout();

	TArray<FServer> Servers;
	FString Status = TEXT("Refresh to find LAN servers.");
	FString LastError;
	ETravel Travel = ETravel::Idle;
	TSharedPtr<FLANSession> Beacon;
	FTimerHandle PollTimer;
	uint32 HostIp = 0;
	uint32 HostPort = 0;
	uint32 HostPreset = 0;
	bool bIncompatible = false;
};
