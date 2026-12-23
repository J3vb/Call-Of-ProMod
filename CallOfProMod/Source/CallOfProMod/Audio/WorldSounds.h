#pragma once

#include "CoreMinimal.h"
#include "Audio/MixPolicy.h"

class ACallOfProModCharacter;
class APawn;
class APlayerController;
class UWorld;
namespace FieldImpacts { enum class EFinish : uint8; }

namespace ProMod::FieldAudio
{
/** The impact family of one material. Glass, cloth and snow have a sound but no decal of their own. */
const TCHAR* ImpactFamily(const FString& Material, FieldImpacts::EFinish Finish);

/** The point where a bullet passes close by the ear. False if it was fired or stopped too near, or missed by far. */
bool PassesBy(FVector Eye, FVector End, FVector Ear, FVector& Point);

/**
 * One observer per listening world for everything that is not a footfall: stances, bodies, the ringing after a
 * flash and the sparse details of a map. Reads replicated state only and never changes it.
 */
struct FWorldSounds
{
	using FEmit = TFunctionRef<void(const FString&, EProfile, FVector, const APawn*)>;
	void Update(UWorld& World, APlayerController& Listener, bool bDetails, FEmit Emit);
	void Reset();
	/** Heard now and then from a random side. Empty on a map without details. */
	FString Detail;

private:
	enum class EStance : uint8 { Stand, Crouch, Prone };
	struct FTrack
	{
		EStance Stance = EStance::Stand;
		bool bSprinting = false;
		bool bEliminated = false;
		bool bObserved = false;
		double WoundAt = -1.;
		double FallAt = -1.;
		double GearAt = -1.;
	};
	void Observe(ACallOfProModCharacter& Pawn, const APawn* Own, FVector Ear, double Now, FEmit Emit);

	TMap<TWeakObjectPtr<ACallOfProModCharacter>, FTrack> Tracks;
	double NextDetail = -1.;
	bool bFlashed = false;
};
}
