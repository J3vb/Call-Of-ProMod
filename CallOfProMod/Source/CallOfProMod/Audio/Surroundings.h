#pragma once

#include "CoreMinimal.h"

namespace ProMod::FieldAudio
{
/** Whether a point is in a room. Most of the way up has to be closed within eight metres. */
bool IsIndoor(const UWorld& World, FVector Point, const AActor* Ignored = nullptr);
}
