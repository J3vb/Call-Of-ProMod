#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldHitbox.h"
#include "GameFramework/Actor.h"
#include "FieldPracticeTarget.generated.h"

class UFieldHealthComponent;
class UFieldView;

/** A stationary solo target. Round-based actors never inherit its return timer. */
UCLASS(Transient, NotPlaceable)
class AFieldPracticeTarget : public AActor
{
	GENERATED_BODY()

public:
	AFieldPracticeTarget();
	bool Setup(bool bHeritage, int32 WeaponSlot, bool bAlly, int32 Class);
	int32 GetWeaponSlot() const { return Slot; }
	void Update(float DeltaSeconds);

	/** Shapes of the standing operator. False while it cannot be hit. */
	bool GetHitPose(FieldHitbox::FPose& Out) const;

private:
	void Wound(FVector Point);
	void Fall(AActor* Victim, AController* InstigatorController, AActor* Causer);

	UPROPERTY()
	TObjectPtr<UFieldHealthComponent> Health;
	UPROPERTY()
	TObjectPtr<UFieldView> Model;

	int32 Slot = 0;
	FieldFaction::FCrown Crown;
	float Stagger = 0.f;
	float WoundStart = -1.f;
	float WoundSide = 1.f;
	float FallStart = 0.f;
};
