#pragma once

#include "CoreMinimal.h"
#include "Audio/MixPolicy.h"

class APlayerController;
class UAudioComponent;
class USoundWave;

namespace ProMod::FieldAudio
{
// Borrow a preloaded wave from the local cue catalog for the duration of Play.
struct FClip
{
	USoundWave* Wave;
	EProfile Profile;
	bool bSpatial;
	bool bLoop;
	float Gain = 1.f;
	const void* Tail = nullptr; // The source of a tail. Its next tail takes over from this one.
	float Ring = 0.f; // Seconds at the end that hold only the echo of the room.
};

// Game thread only. One per local controller, shared across every event path.
class FListenerMix
{
public:
	explicit FListenerMix(APlayerController& Controller);
	~FListenerMix();
	FListenerMix(const FListenerMix&) = delete;
	FListenerMix& operator=(const FListenerMix&) = delete;

	bool Reset(std::uint64_t NextEpoch);
	void SetLevel(EBus Bus, float Level);
	/** Tell corners, walls and thick walls apart. Without it everything in between counts as one wall. */
	void SetDetailedCover(bool bDetailed) { bDetailedCover = bDetailed; }
	bool Play(FAudioEvent Event, ERecipient Recipient, ERoute Route, FClip Clip, FVector Origin);
	void StopLoop(FAudioEvent Event);
	void StopStream(std::uint64_t Stream);

private:
	struct FVoice
	{
		TWeakObjectPtr<UAudioComponent> Player;
		EBus Bus;
		std::uint64_t Stream;
		bool bLoop;
		float Transmission;
		const void* Tail;
		double RingAt; // World time after which only the echo is left.
	};
	void StopAll();
	float VoiceGain(EBus Bus, float Count) const;
	ECover CoverAt(const APlayerController& PC, FVector Origin, FVector Ear);

	TWeakObjectPtr<APlayerController> Listener;
	TArray<FVoice> Voices;
	FPlaybackGate Gate;
	std::array<float, Buses.size()> Levels;
	bool bDetailedCover = false;
	// The layers of one shot share their cover.
	uint64 CoverFrame = 0;
	FVector CoverOrigin = FVector::ZeroVector;
	ECover LastCover = ECover::Open;
};
}
