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
	int32 Open = 0;
	for (const FVector& Way : { FVector(0, 0, 1), FVector(1, 0, 1), FVector(-1, 0, 1), FVector(0, 1, 1), FVector(0, -1, 1) })
	{
		// One open side is a door or a window. Under a balcony or beside a wall more sides are open.
		if (!World.LineTraceTestByChannel(Point, Point + Way.GetSafeNormal() * Reach, ECC_Visibility, Query, Responses) &&
			++Open > 1) return false;
	}
	return true;
}

float RoomWidth(const UWorld& World, FVector Point, const AActor* Ignored)
{
	if (!IsIndoor(World, Point, Ignored)) return 0.f;
	constexpr float Reach = 800.f;
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(AudioRoom), false, Ignored);
	FCollisionResponseParams Responses;
	Responses.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	float Sum = 0.f;
	for (const FVector& Way : { FVector(1, 0, 0), FVector(-1, 0, 0), FVector(0, 1, 0), FVector(0, -1, 0) })
	{
		FHitResult Hit;
		Sum += World.LineTraceSingleByChannel(Hit, Point, Point + Way * Reach, ECC_Visibility, Query, Responses) ? Hit.Distance : Reach;
	}
	return Sum / 200.f;
}

ECover CoverBetween(const UWorld& World, FVector Origin, FVector Ear, const AActor* Head, bool bDetailed)
{
	// In competitive play player capsules block visibility for hitscan.
	// For sound only the things between source and listener count.
	FCollisionResponseParams Responses;
	Responses.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(AudioCover), false, Head);
	auto Blocked = [&](const FVector& From, const FVector& To)
	{
		return World.LineTraceTestByChannel(From, To, ECC_Visibility, Query, Responses);
	};
	if (!Blocked(Origin, Ear)) return ECover::Open;
	if (!bDetailed) return ECover::Wall;

	// A step aside or up at either end finds the way around a corner, a crate or a door post.
	constexpr double Detour = 120.;
	const FVector Way = (Ear - Origin).GetSafeNormal();
	const FVector Side = FVector::CrossProduct(Way, FVector::UpVector).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector) * Detour;
	for (const FVector& Step : { FVector(0, 0, Detour), Side, -Side })
	{
		if (!Blocked(Ear, Ear + Step) && !Blocked(Ear + Step, Origin)) return ECover::Edge;
		if (!Blocked(Origin, Origin + Step) && !Blocked(Origin + Step, Ear)) return ECover::Edge;
	}

	// From the first face on this side to the first face on the other. A room in between counts as thick.
	constexpr double Thin = 60.;
	FHitResult Near, Far;
	if (!World.LineTraceSingleByChannel(Near, Ear, Origin, ECC_Visibility, Query, Responses) ||
		!World.LineTraceSingleByChannel(Far, Origin, Ear, ECC_Visibility, Query, Responses)) return ECover::Wall;
	const double Span = FVector::Dist(Ear, Origin) - Near.Distance - Far.Distance;
	return Span * FMath::Abs(Way | Near.ImpactNormal) > Thin ? ECover::Deep : ECover::Wall;
}

void FCoverMemory::Reset()
{
	for (FEntry& Entry : Entries) Entry.At = -1.;
}

ECover FCoverMemory::Find(const UWorld& World, double Now, FVector Origin, FVector Ear, const AActor* Head, bool bDetailed)
{
	if (Frame != Now)
	{
		Frame = Now;
		Looks = 0;
	}
	for (const FEntry& Entry : Entries)
	{
		if (Entry.At < 0. || Entry.bDetailed != bDetailed) continue;
		// The plain wall is only shared by the layers of one shot, so a ProMod match hears what it always did.
		const bool bSame = bDetailed ? Now >= Entry.At && Now - Entry.At <= KeepSeconds &&
			FVector::DistSquared(Entry.Origin, Origin) < FMath::Square(SameCm) &&
			FVector::DistSquared(Entry.Ear, Ear) < FMath::Square(SameCm)
			: Now == Entry.At && Entry.Origin == Origin && Entry.Ear == Ear;
		if (bSame) return Entry.Cover;
	}
	if (bDetailed && Looks >= FrameLimit) return CoverBetween(World, Origin, Ear, Head, false);
	Looks += bDetailed;
	const ECover Cover = CoverBetween(World, Origin, Ear, Head, bDetailed);
	Entries[Next] = {Origin, Ear, Now, Cover, bDetailed};
	Next = (Next + 1) % Size;
	return Cover;
}
}
