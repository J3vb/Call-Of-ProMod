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
	void Join(int32 Index);
	void Connect(const FString& Address);
	void Leave();

	static bool IsValidAddress(const FString& Address);
	bool IsBusy() const;
	FString GetStatus() const { return Status; }
	int32 NumServers() const;
	FString ServerLabel(int32 Index) const;

private:
	friend struct FLanResponseFixture;
	enum class ETravel : uint8 { Idle, Hosting, Joining, Leaving };
	struct FServer
	{
		FString Address;
		uint32 Players;
	};

	bool CanStart();
	void OnMapLoaded(UWorld* World);
	void OnFailure();
	void StartBeacon();
	void StopBeacon();
	void Poll();
	void OnQuery(uint8* Data, int32 Length, uint64 Nonce);
	void OnResponse(uint8* Data, int32 Length);
	void OnTimeout();

	TArray<FServer> Servers;
	FString Status = TEXT("Refresh to find LAN servers.");
	ETravel Travel = ETravel::Idle;
	TSharedPtr<FLANSession> Beacon;
	FTimerHandle PollTimer;
	uint32 HostIp = 0;
	uint32 HostPort = 0;
};
