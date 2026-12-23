#pragma once

#include "CoreMinimal.h"
#include "Audio/MixPolicy.h"

class ACallOfProModCharacter;
class UWorld;
struct FHitResult;

namespace ProMod::FieldAudio
{
/** Concrete, Wood, Metal, Gravel, Sand, Dirt or Snow. */
const TCHAR* StepSurface(const FHitResult& Hit);

/** One observer per listening world. Sample resolved movement once, outside saved-move replay. */
struct FFootsteps
{
	using FEmit = TFunctionRef<void(ACallOfProModCharacter&, const FString&, EProfile, FVector)>;
	void Update(UWorld& World, float DeltaTime, FEmit Emit);
	void Reset() { Tracks.Reset(); }

private:
	struct FTrack
	{
		FVector Feet = FVector::ZeroVector;
		float Phase = .6f;
		float PendingSeconds = 0.f;
		float AirSeconds = 0.f;
		double Top = 0.;
		double Rung = 0.;
		bool bClimbing = false;
		bool bMantling = false;
		bool bOverEdge = false;
		bool bObserved = false;
		bool bGrounded = false;
	};
	TMap<TWeakObjectPtr<ACallOfProModCharacter>, FTrack> Tracks;
};
}
