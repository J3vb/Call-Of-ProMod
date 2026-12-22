#include "Equipment/FieldTuning.h"

#include "Components/CapsuleComponent.h"
#include "Engine/HitResult.h"
#include "GameFramework/Pawn.h"

FName FieldTuning::ZoneName(EZone Zone)
{
	static const FName Names[] = {
		TEXT("FieldHead"), TEXT("FieldNeck"), TEXT("FieldTorso"), TEXT("FieldStomach"), TEXT("FieldLimb")
	};
	return Names[int32(Zone)];
}

FieldTuning::EZone FieldTuning::HitZone(const FHitResult& Hit)
{
	for (const EZone Zone : { EZone::Head, EZone::Neck, EZone::Torso, EZone::Stomach, EZone::Limb })
	{
		if (Hit.BoneName == ZoneName(Zone)) return Zone;
	}
	const auto* Capsule = Cast<UCapsuleComponent>(Hit.GetComponent());
	if (!Capsule) return EZone::Torso;
	const double Half = Capsule->GetScaledCapsuleHalfHeight();
	const double Radius = Capsule->GetScaledCapsuleRadius();
	if (Half <= 0. || Radius <= 0.) return EZone::Torso;
	const FVector Local = Capsule->GetComponentQuat().UnrotateVector(Hit.ImpactPoint - Capsule->GetComponentLocation());
	// Perpendicular distance to the shot line separates outer arms from the chest.
	const FVector Ray = Capsule->GetComponentQuat().UnrotateVector(Hit.TraceEnd - Hit.TraceStart).GetSafeNormal2D();
	const double Side = FMath::Abs(Local.X * Ray.Y - Local.Y * Ray.X) / Radius;
	// Match the gameplay eye as the pawn crouches or goes prone. The static Field
	// operator's eye sits 164 cm above the floor in its 178 cm query capsule.
	const APawn* Pawn = Cast<APawn>(Hit.GetActor());
	const FVector Eye = Pawn ? Capsule->GetComponentQuat().UnrotateVector(Pawn->GetPawnViewLocation() -
		Capsule->GetComponentLocation()) : FVector(0., 0., Half * 75. / 89.);
	const FVector Offset = Local - Eye;
	const double HeadSide = FMath::Abs(Offset.X * Ray.Y - Offset.Y * Ray.X) / Radius;
	const double BelowEye = -Offset.Z / Capsule->GetShapeScale();
	if (BelowEye <= 10. && HeadSide < .5) return EZone::Head;
	if (BelowEye <= 18. && HeadSide < .4) return EZone::Neck;
	if (Local.Z < 0. || Side > .68) return EZone::Limb;
	return EZone::Torso;
}
