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
	};
	void StopAll();
	float VoiceGain(EBus Bus, int32 Count) const;

	TWeakObjectPtr<APlayerController> Listener;
	TArray<FVoice> Voices;
	FPlaybackGate Gate;
	std::array<float, Buses.size()> Levels;
};
}
