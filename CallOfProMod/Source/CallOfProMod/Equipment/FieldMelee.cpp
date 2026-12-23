#include "Equipment/FieldMelee.h"

#include "Components/SceneComponent.h"
#include "Equipment/FieldShot.h"
#include "GameFramework/Pawn.h"
#include "Match/SearchDestroyGameMode.h"

void FieldMelee::Directions(const FVector& Look, FVector (&Out)[5])
{
	FVector Right, Up;
	Look.FindBestAxisVectors(Right, Up);
	const double Side = HalfWidth / Reach;
	Out[0] = Look;
	Out[1] = (Look + (Right + Up) * Side).GetSafeNormal();
	Out[2] = (Look + (Right - Up) * Side).GetSafeNormal();
	Out[3] = (Look - (Right + Up) * Side).GetSafeNormal();
	Out[4] = (Look - (Right - Up) * Side).GetSafeNormal();
}

float FieldMelee::Swing(double Age)
{
	if (Age <= 0. || Age >= Seconds) return 0.f;
	return FMath::SmoothStep(0.f, .1f, float(Age)) - FMath::SmoothStep(.16f, .5f, float(Age));
}

float FieldMelee::Turn(double Age)
{
	const float T = float(Age);
	return 2.f * FMath::SmoothStep(.05f, .26f, T) - FMath::SmoothStep(0.f, .05f, T) - FMath::SmoothStep(.3f, .5f, T);
}

bool FieldMelee::Find(const APawn& Attacker, const FVector& Look, ASearchDestroyGameMode& Mode, FHitResult& Out)
{
	if (!Attacker.HasAuthority() || Look.ContainsNaN() || !Look.IsNormalized()) return false;
	FVector Rays[5];
	Directions(Look, Rays);
	for (const FVector& Ray : Rays)
	{
		const auto Contact = FieldShot::Resolve(Attacker, Ray);
		const auto* Target = Cast<APawn>(Contact.Hit.GetActor());
		if (!Target || Contact.ThroughCover() || Contact.Hit.Distance > Reach || !Mode.CanDamage(&Attacker, Target)) continue;
		Out = Contact.Hit;
		return true;
	}
	return false;
}

void FieldMelee::PoseArms(USceneComponent& Arms, float Amount)
{
	if (Amount <= 0.f) return;
	const FTransform Thrust(FRotator(-6.f * Amount, -24.f * Amount, -14.f * Amount), FVector(15.f, -4.f, -2.f) * Amount);
	Arms.SetRelativeTransform(Arms.GetRelativeTransform() * Thrust);
}
