#pragma once

#include "CoreMinimal.h"
#include "Engine/HitResult.h"

class APawn;
class UPrimitiveComponent;

namespace FieldShot
{
	/** First contact drives local effects. Only Hit can receive damage. */
	struct FResult
	{
		FHitResult Contact;
		FHitResult Hit;

		bool ThroughCover() const { return Hit.bBlockingHit && Hit.GetComponent() != Contact.GetComponent(); }
		bool AllowsMarker(bool bProMod) const { return Hit.bBlockingHit && !(bProMod && ThroughCover()); }
		int32 Damage(int32 Slot, bool bProMod = false) const;
	};

	/** One server-side query shared by the solo range and live matches. */
	FResult Resolve(const APawn& Shooter, const FVector& Direction);

	/** Cone is the hip spread in degrees. At zero a rifle hits dead centre and the shotgun keeps its fixed ring. */
	void Fire(APawn& Shooter, const FVector& Direction, int32 Slot, TArray<FResult, TInlineAllocator<8>>& Out, float Cone = 0.f);

	/** Independently retrace to the reported point, using the current server pose and equipment. */
	bool Revalidate(const APawn& Shooter, const UPrimitiveComponent& Component, const FVector& Point, float Damage);
}
