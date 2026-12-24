#pragma once

#include "Containers/Ticker.h"
#include "CoreMinimal.h"
#include "Match/MatchSnapshot.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "ProModDemos.generated.h"

class ASearchDestroyGameState;
class INetworkReplayStreamer;

namespace ProMod
{
/** What the demo list and the playback need to know. It travels inside the demo file. */
struct FDemoInfo
{
	FString Version;
	FString Map; // Short name of the level.
	int32 Mode = 0; // EFieldMode
	bool bProMod = false;
	int32 Slot = 0; // The seat of the player who recorded, or zero.
	double ServerTime = 0.; // The match clock at the start of the recording.

	FString Write() const;
	/** False for anything that this game did not write. */
	static bool Read(const FString& Text, FDemoInfo& Out);
	FString MapLabel() const;
	FString ModeLabel() const;

	static FString FileName(const FDateTime& Now);
	static bool IsFileName(const FString& Name);
	/** Phases that belong in a demo. A ready-up pause is part of its match. */
	static bool Records(EMatchPhase Phase, bool bPaused);
};

struct FDemoEntry
{
	FString Name;
	FDateTime Taken;
	FDemoInfo Info;
	float Seconds = 0.f;
	int64 Bytes = 0;

	/** Another version of the game can have other classes and weapons. */
	bool IsPlayable() const;
};

/** Minutes and seconds. */
FString DemoClock(float Seconds);
}

/**
 * Records online matches as Unreal replays and plays them back. The files stay on this PC, in
 * Saved/Demos. They hold what this game received during the match, and never an address, a
 * Windows name or an account id.
 */
UCLASS()
class CALLOFPROMOD_API UProModDemos final : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static constexpr int32 KeepFiles = 10;

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Reads the list from disk. The entries arrive a moment later. */
	void Refresh();
	bool IsListing() const { return Lister.IsValid(); }
	/** Newest first, at most KeepFiles. */
	const TArray<ProMod::FDemoEntry>& GetEntries() const { return Entries; }

	bool Play(int32 Index, FString& OutError);
	/** Back to the title menu. */
	void Leave();
	/** The seat to watch first. */
	int32 GetStartSlot() const { return Playing.Slot; }
	/** The match clock of the demo on screen. */
	double GetServerTime() const;

	static FString GetFolder();
	/** Names to delete before a new demo, oldest first. */
	static TArray<FString> Surplus(TArray<FString> Names);

private:
	bool Tick(float DeltaSeconds);
	bool Start(UWorld& World, const ASearchDestroyGameState& State);

	FTSTicker::FDelegateHandle Ticker;
	TSharedPtr<INetworkReplayStreamer> Lister;
	TArray<ProMod::FDemoEntry> Entries;
	ProMod::FDemoInfo Playing;
	bool bRecording = false;
	bool bSkipMatch = false; // One attempt per match.
	double EndsAt = -1.;
};
