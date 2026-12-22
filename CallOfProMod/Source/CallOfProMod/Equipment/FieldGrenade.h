#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "GameFramework/Actor.h"
#include "FieldGrenade.generated.h"

class USphereComponent;
class UProjectileMovementComponent;
class UStaticMeshComponent;
class UStaticMesh;
class UFieldGrenadeComponent;

UENUM()
enum class EFieldBounce : uint8 { Hard, Metal, Wood, Loose };

/** The last contact with the ground, for its sound. Count makes two equal bounces different. */
USTRUCT()
struct FFieldBounce
{
	GENERATED_BODY()

	UPROPERTY() uint8 Count = 0;
	UPROPERTY() EFieldBounce Surface = EFieldBounce::Hard;
	UPROPERTY() bool bStrong = false;
};

/** Simulated only by the server. Clients receive the flight and a single burst. */
UCLASS(Transient, NotPlaceable)
class CALLOFPROMOD_API AFieldGrenade : public AActor
{
	GENERATED_BODY()

public:
	AFieldGrenade();
	bool IsFrag() const { return bFrag; }
	bool IsDetonating() const { return bApplying; }
	uint32 GetThrowRound() const { return ThrowRound; }
	/** Match slot of the thrower, or zero on the range. It stays known when the pawn is gone. */
	uint32 GetThrower() const { return Thrower; }
	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;

private:
	friend class UFieldGrenadeComponent;

	void Detonate();
	void Affect(AActor& Target);
	void Dress();
	void Tumble();

	UFUNCTION()
	void OnRep_Burst();
	UFUNCTION()
	void OnRep_Bounce();
	UFUNCTION()
	void Bounced(const FHitResult& Hit, const FVector& Velocity);

	UPROPERTY() TObjectPtr<USphereComponent> Collision;
	UPROPERTY() TObjectPtr<UProjectileMovementComponent> Flight;
	/** Parent of everything visible, so presentation can move apart from collision. */
	UPROPERTY() TObjectPtr<USceneComponent> Visual;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Band;
	UPROPERTY() TObjectPtr<UStaticMesh> Sphere;
	UPROPERTY() TObjectPtr<UStaticMesh> Cylinder;
	UPROPERTY() TObjectPtr<UStaticMesh> FragModel;
	UPROPERTY() TObjectPtr<UStaticMesh> FlashModel;
	UPROPERTY(Replicated) bool bFrag = true;
	UPROPERTY(ReplicatedUsing=OnRep_Burst) bool bBurst = false;
	UPROPERTY(ReplicatedUsing=OnRep_Bounce) FFieldBounce Bounce;
	double BouncedAt = -1.;
	uint32 ThrowRound = 0;
	uint32 Thrower = 0;
	bool bProMod = false;
	bool bApplying = false;
	float PulseAge = 0.f;
	FVector LastLocation = FVector::ZeroVector;
	FieldGrenadeTuning::FGlide Glide;
};
