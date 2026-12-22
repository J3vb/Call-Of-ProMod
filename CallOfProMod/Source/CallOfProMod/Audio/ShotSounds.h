#pragma once

#include "CoreMinimal.h"

namespace ProMod::FieldAudio
{
class FCueBank;

/** The families of one weapon in the Shots bank, such as Shots.Falcon.World. */
struct FShotSounds
{
	FString World; // The report close by.
	FString Local; // Working parts and stock, only for the shooter.
	FString Far;   // The report from a street away.
	FString Dry;
	FString Tail;  // What the place answers, without the name of the place.
};

/** A weapon without shots of its own sounds like its stand-in. */
FShotSounds ShotSounds(const FCueBank& Bank, int32 Slot);

/** How much of a report at this distance is the far one, as an angle from 0 to a quarter turn. */
inline float FarTurn(float Cm)
{
	return FMath::Clamp((Cm - 2500.f) / 3500.f, 0.f, 1.f) * UE_HALF_PI;
}
}
