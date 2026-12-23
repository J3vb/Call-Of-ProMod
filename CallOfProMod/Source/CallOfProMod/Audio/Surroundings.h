#pragma once

#include "CoreMinimal.h"
#include "Audio/MixPolicy.h"

namespace ProMod::FieldAudio
{
/** Whether a point is in a room. Most of the way up has to be closed within eight metres. */
bool IsIndoor(const UWorld& World, FVector Point, const AActor* Ignored = nullptr);
/** The mean width in metres of the room around a point, or zero outside. */
float RoomWidth(const UWorld& World, FVector Point, const AActor* Ignored = nullptr);
/** What a sound meets on its way to the ear. Players never count as cover.
 *  Without detail everything that blocks the straight line is a wall. */
ECover CoverBetween(const UWorld& World, FVector Origin, FVector Ear, const AActor* Head, bool bDetailed);
}
