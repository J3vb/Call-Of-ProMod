#pragma once

#include "Containers/Ticker.h"
#include "CoreMinimal.h"
#include "GenericPlatform/GenericPlatformFile.h"
#include "Match/MatchSnapshot.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Templates/UniquePtr.h"
#include "ProModMatchLog.generated.h"

class APlayerState;
class ASearchDestroyGameState;
class ASearchDestroyPlayerState;
class UNetConnection;
class UNetDriver;

/**
 * One readable file per game run with network play. It holds callsigns, match events and connection
 * quality. Never pass addresses, file paths, login URLs or engine error text.
 */
UCLASS()
class CALLOFPROMOD_API UProModMatchLog final : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	// Network games only. A log problem never affects a match.
	static void Note(const UObject* Context, const TCHAR* Event, const FString& Details);
	// The server calls this after each published change. Clients compare the replicated state themselves.
	static void Watch(const ASearchDestroyGameState& State, const ProMod::FMatchSnapshot& View);
	static FString Describe(const APlayerState* Player);
	static const TCHAR* ClassLabel(uint8 Id);

	// Also for connection attempts, which start from an offline world.
	void Record(const TCHAR* Event, const FString& Details);
	const FString& GetPath() const { return Path; }

	static bool IsLogName(const FString& Name);
	static FString GetFolder();
	// Opens the folder in Explorer with the latest match log selected.
	static void OpenFolder();

private:
	struct FTraffic
	{
		int64 In = 0;
		int64 InLost = 0;
		int64 Out = 0;
		int64 OutLost = 0;
		bool bSilent = false;
	};
	struct FOwnState
	{
		uint32 Slot = 0;
		uint8 ClassId = 255;
		uint8 RefusedTeam = 0;
		int32 Kills = 0;
		int32 Deaths = 0;
	};

	bool Open();
	void Write(const FString& Line);
	void Write(const FString& Clock, const TCHAR* Event, const FString& Details);
	bool Tick(float DeltaSeconds);
	void Compare(const ASearchDestroyGameState& State, const ProMod::FMatchSnapshot& View);
	void CompareOwn(const ASearchDestroyPlayerState& Player);
	void CheckSilence(UNetDriver& Driver);
	void Quality(UNetDriver& Driver);
	FString Traffic(const UNetConnection& Connection);
	bool IsOurs(const UWorld* World, UNetDriver* Driver) const;

	TUniquePtr<IFileHandle> File;
	FString Path;
	int64 Bytes = 0;
	bool bClosed = false;
	FTSTicker::FDelegateHandle Ticker;

	TWeakObjectPtr<const ASearchDestroyGameState> Seen;
	ProMod::FMatchSnapshot Last;
	double LastStart = 0.;
	uint8 LastTimeoutTeam = 0;
	bool bLastPaused = false;
	FOwnState Own;

	TMap<TWeakObjectPtr<const UNetConnection>, FTraffic> Connections;
	float SincePoll = 0.f;
	float SinceQuality = 0.f;
	float LongestFrame = 0.f;
	int32 Frames = 0;
};
