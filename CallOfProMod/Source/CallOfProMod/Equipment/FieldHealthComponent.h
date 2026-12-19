#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Equipment/FieldTuning.h"
#include "TimerManager.h"
#include "FieldHealthComponent.generated.h"

class AController;
class UDamageType;
class UPrimitiveComponent;

/** Replicated point-damage receiver. Only the authority decides when a new life begins. */
UCLASS(ClassGroup=(Field), meta=(BlueprintSpawnableComponent))
class CALLOFPROMOD_API UFieldHealthComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UFieldHealthComponent();

	UFUNCTION(BlueprintPure, Category="Field")
	bool IsAlive() const { return Health > 0.f; }

	UFUNCTION(BlueprintPure, Category="Field")
	float GetHealth() const { return Health; }

	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category="Field")
	void ResetForRound();

	/** Server only, once per life. The owning mode controls collision, scoring and respawn. */
	DECLARE_MULTICAST_DELEGATE_ThreeParams(FEliminated, AActor* /*Victim*/, AController* /*Instigator*/, AActor* /*DamageCauser*/);
	FEliminated OnEliminated;

	/** Accepted, non-lethal impacts on the authority, in world space. */
	DECLARE_MULTICAST_DELEGATE_OneParam(FWounded, FVector /*Point*/);
	FWounded OnWounded;

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void ReceivePointDamage(AActor* Victim, float Damage, AController* InstigatedBy, FVector Point,
		UPrimitiveComponent* HitComponent, FName Bone, FVector Direction, const UDamageType* Type, AActor* Causer);

	void Recover();
	FTimerHandle RecoveryTimer;
	bool bGradualRecovery = false;

	UPROPERTY(Replicated)
	float Health = FieldTuning::MaxHealth;
};
