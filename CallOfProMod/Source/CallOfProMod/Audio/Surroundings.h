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

// Remembers the cover of the last sounds, so that a burst of fire doesn't look for it with every bullet.
class FCoverMemory
{
public:
	/** Detailed looks in one frame. Any more sounds in that frame get the plain wall. */
	static constexpr int32 FrameLimit = 4;

	ECover Find(const UWorld& World, double Now, FVector Origin, FVector Ear, const AActor* Head, bool bDetailed);
	void Reset();
	int32 GetLooks() const { return Looks; }

private:
	static constexpr int32 Size = 16;
	static constexpr double KeepSeconds = .25;
	static constexpr double SameCm = 75.;
	struct FEntry
	{
		FVector Origin = FVector::ZeroVector;
		FVector Ear = FVector::ZeroVector;
		double At = -1.;
		ECover Cover = ECover::Open;
		bool bDetailed = false;
	};
	FEntry Entries[Size];
	int32 Next = 0;
	int32 Looks = 0; // Detailed looks in this frame.
	double Frame = -1.;
};
}
