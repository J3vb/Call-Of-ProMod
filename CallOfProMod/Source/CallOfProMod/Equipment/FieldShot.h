#pragma once

#include "CoreMinimal.h"
#include "Engine/HitResult.h"

class APawn;
class UPrimitiveComponent;

namespace FieldShot
{
	/** How hard a bullet is. None stops at the first body and passes only thin wood. */
	enum class EPower : uint8 { None, Light, Rifle, Sniper };
	EPower Power(int32 Slot);

	/** One body that the bullet reaches. */
	struct FStrike
	{
		FHitResult Hit;
		/** A wall or prop was in between. */
		bool bCover = false;
		/** Share of the damage that is left after the bodies in front. */
		float Keep = 1.f;

		bool ThroughCover() const { return Hit.bBlockingHit && bCover; }
		bool AllowsMarker(bool bProMod) const { return Hit.bBlockingHit && !(bProMod && ThroughCover()); }
		int32 Damage(int32 Slot, bool bProMod = false) const;
	};

	/** First contact drives local effects. Only Hit and the bodies behind it can receive damage. */
	struct FResult : FStrike
	{
		FHitResult Contact;
		/** Where the bullet came out of the wall at Contact. Only drawn and heard. */
		FHitResult Leaves;
		TArray<FStrike, TInlineAllocator<2>> Behind;
	};

	/** One server-side query shared by the solo range and live matches. Without a slot the held weapon counts. */
	FResult Resolve(const APawn& Shooter, const FVector& Direction, int32 Slot = INDEX_NONE);

	/** Cone is the hip spread in degrees. At zero a rifle hits dead centre and the shotgun keeps its fixed ring. */
	void Fire(APawn& Shooter, const FVector& Direction, int32 Slot, TArray<FResult, TInlineAllocator<8>>& Out, float Cone = 0.f);

	/** Independently retrace to the reported point, using the current server pose and equipment. */
	bool Revalidate(const APawn& Shooter, const UPrimitiveComponent& Component, const FVector& Point, float Damage);
}
