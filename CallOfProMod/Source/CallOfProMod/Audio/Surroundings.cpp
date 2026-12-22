#include "Audio/Surroundings.h"

#include "CollisionQueryParams.h"
#include "Engine/World.h"

namespace ProMod::FieldAudio
{
bool IsIndoor(const UWorld& World, FVector Point, const AActor* Ignored)
{
	constexpr float Reach = 800.f;
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(AudioRoom), false, Ignored);
	FCollisionResponseParams Responses;
	Responses.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	int32 Closed = 0;
	for (const FVector& Way : { FVector(0, 0, 1), FVector(1, 0, 1), FVector(-1, 0, 1), FVector(0, 1, 1), FVector(0, -1, 1) })
	{
		Closed += World.LineTraceTestByChannel(Point, Point + Way.GetSafeNormal() * Reach, ECC_Visibility, Query, Responses);
	}
	// One open side is a door or a window. Under a balcony or beside a wall more sides are open.
	return Closed >= 4;
}
}
