#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Equipment/FieldTuning.h"
#include "TimerManager.h"
#include "FieldHealthComponent.generated.h"

class AController;
class UDamageType;
class UPrimitiveComponent;

/** Replicated damage receiver. Only the authority decides when a new life begins. */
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

	void ReceiveGrenadeDamage(AActor* Source, APawn* Shooter, float Damage, FVector Origin);
	/** ProMod only. The owner landed after a drop of that many centimetres. */
	void ReceiveFall(double Drop);
	float GetDamageAge() const;
	float GetDamageYaw() const { return FRotator::DecompressAxisFromByte(DamageBearing); }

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

	void ApplyWound(APawn* Shooter, AActor* Causer, float Damage, FVector Point, FVector Origin);
	void Recover();
	void ClearInjury();

	// No shooter identity or position is sent to the victim or observers.
	UPROPERTY(Replicated)
	double LastInjury = -1.;

	UPROPERTY(Replicated)
	uint8 DamageBearing = 0;
	FTimerHandle RecoveryTimer;
	bool bGradualRecovery = false;

	UPROPERTY(Replicated)
	float Health = FieldTuning::MaxHealth;
};

/** What one shot, attack or blast did to its victims, for the marker of the player behind it. */
struct FFieldHitReport
{
	bool bHit = false;
	bool bKill = false;

	void Add(const UFieldHealthComponent& Victim, float Before)
	{
		if (Victim.GetHealth() >= Before) return;
		bHit = true;
		bKill |= !Victim.IsAlive();
	}
};
