#pragma once

#include "CoreMinimal.h"

/** Short original sounds that are generated at runtime. Mono, for positional playback. */
namespace FieldSynth
{
	constexpr int32 Rate = 24000;
	constexpr float Peak = 18000.f;

	/** Does nothing on a dedicated server or in tests without muted deterministic audio. */
	void Play(const AActor& Source, const FVector& At, const TArray<int16>& Pcm, float Volume, float Falloff, const TCHAR* Cue);
}
