#pragma once

#include "CoreMinimal.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "FieldGrenadeFlight.generated.h"

UENUM()
enum class EFieldBounce : uint8 { Hard, Metal, Wood, Loose };

namespace FieldGrenadePhysics
{
	/** How a surface treats a grenade. */
	struct FSurface
	{
		/** The part of the speed into the surface that comes back. */
		double Bounce;
		/** Sliding friction during a hit. */
		double Scrape;
		/** What slows a rolling grenade, as a part of gravity. */
		double Roll;
	};

	/** A slower hit no longer bounces but rolls. */
	inline constexpr double SettleSpeed = 60.;
	/** A slower grenade on flat ground lies still. */
	inline constexpr double RestSpeed = 12.;
	/** A body that starts to roll gives up no more speed than this in one hit. */
	inline constexpr double BallGrip = .42;
	inline constexpr double CanGrip = .5;
	/** A can wobbles and turns sideways, so it rolls less far. */
	inline constexpr double CanRoll = 1.4;

	constexpr FSurface SurfaceOf(EFieldBounce Kind)
	{
		switch (Kind)
		{
		// Up like steel, but no further along than on stone. Otherwise every car roof makes a throw unpredictable.
		case EFieldBounce::Metal: return { .42, .9, .6 };
		case EFieldBounce::Wood: return { .33, .7, .48 };
		case EFieldBounce::Loose: return { .15, 1.1, .8 };
		default: return { .4, .75, .42 };
		}
	}

	/** Speed after a hit. Only depends on its input, so equal throws land equally. */
	CALLOFPROMOD_API FVector Rebound(const FVector& Velocity, const FVector& Normal, const FSurface& Ground, double Grip);

	/** Whether a grenade can lie still here. On a steeper slope, and against a wall, it keeps moving. */
	inline bool Holds(const FVector& Normal, double Roll) { return Normal.Z > 0. && Normal.Size2D() < Roll * Normal.Z; }

	/** Size of a drawn grenade in centimetres: around its long axis and half its length. */
	struct FShape { double Radius, HalfLength; };

	/** Turns the model by itself on each screen. It never moves the grenade. */
	struct CALLOFPROMOD_API FTumble
	{
		void Reset(const FQuat& Start, const FVector& Direction);
		/** GroundNormal is zero in the air. */
		void Step(const FVector& Travel, const FVector& GroundNormal, const FShape& Shape, double DeltaSeconds);

		FQuat Turn = FQuat::Identity;
		/** From the centre of the model down to its lowest point. */
		double Depth = 0.;

	private:
		FVector Spin = FVector::ZeroVector;
	};
}

/**
 * Flight, bounce and roll of a grenade, on the server only. A ProMod match keeps the plain bounce of the
 * engine, the same on every surface. Otherwise the surface decides how far a grenade bounces and rolls.
 */
UCLASS()
class CALLOFPROMOD_API UFieldGrenadeFlight : public UProjectileMovementComponent
{
	GENERATED_BODY()

public:
	/** Call before the throw starts. */
	void UseSurfaces(bool bBall);
	/** The kind of surface of the last hit. */
	EFieldBounce GetSurface() const { return Surface; }

protected:
	virtual FVector ComputeBounceResult(const FHitResult& Hit, float TimeSlice, const FVector& MoveDelta) override;

private:
	EFieldBounce FindSurface(const FHitResult& Hit) const;

	EFieldBounce Surface = EFieldBounce::Hard;
	bool bSurfaces = false;
	bool bRound = true;
};
