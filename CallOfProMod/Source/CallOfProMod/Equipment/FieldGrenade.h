#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldGrenadeFlight.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "Equipment/FieldSmoke.h"
#include "Engine/NetSerialization.h"
#include "GameFramework/Actor.h"
#include "FieldGrenade.generated.h"

class USphereComponent;
class UStaticMeshComponent;
class UStaticMesh;
class UFieldGrenadeComponent;
struct FFieldHitReport;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class AFieldBlast;

/** Everything a client needs to draw the same cloud as everybody else. */
USTRUCT()
struct FFieldCloud
{
	GENERATED_BODY()

	/** Server time, or negative while the canister is closed. */
	UPROPERTY() double At = -1.;
	UPROPERTY() FVector Origin = FVector::ZeroVector;
};

/** One gap in a cloud. The server decides it, and size and duration follow from the kind and the time. */
USTRUCT()
struct FFieldGap
{
	GENERATED_BODY()

	/** Server time. */
	UPROPERTY() double At = -1.;
	UPROPERTY() FVector_NetQuantize From = FVector::ZeroVector;
	UPROPERTY() FVector_NetQuantize To = FVector::ZeroVector;
	/** A FieldSmoke::ECut. */
	UPROPERTY() uint8 Cut = 0;
};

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
	bool IsSmoke() const { return bSmoke; }
	/** False without an open smoke cloud. Age is in seconds on the server clock, or what it was so many seconds ago. */
	bool GetCloud(FVector& Origin, double& Age, double Ago = 0.) const;
	/** ProMod smoke never changes, as in the original. */
	bool Reacts() const { return bSmoke && !bProMod; }
	/** Server only. Opens a gap between two points of the open cloud. */
	void Cut(const FVector& From, const FVector& To, FieldSmoke::ECut Kind);
	/** The gaps that are open now, or were so many seconds ago. */
	void GetGaps(FieldSmoke::FGaps& Out, double Ago = 0.) const;
	bool IsDetonating() const { return bApplying; }
	uint32 GetThrowRound() const { return ThrowRound; }
	/** Match slot of the thrower, or zero on the range. It stays known when the pawn is gone. */
	uint32 GetThrower() const { return Thrower; }
	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	friend class UFieldGrenadeComponent;

	void Detonate();
	void Affect(AActor& Target, FFieldHitReport& Report);
	void Dress();
	bool IsSettled() const;
	void UpdateCloud();
	void Tumble(float DeltaSeconds);
	void PrepareBlast();

	UFUNCTION()
	void OnRep_Burst();
	UFUNCTION()
	void OnRep_Bounce();
	UFUNCTION()
	void Bounced(const FHitResult& Hit, const FVector& Velocity);

	UFUNCTION()
	void OnRep_Cloud();

	UPROPERTY() TObjectPtr<USphereComponent> Collision;
	UPROPERTY() TObjectPtr<UFieldGrenadeFlight> Flight;
	/** Parent of everything visible, so presentation can move apart from collision. */
	UPROPERTY() TObjectPtr<USceneComponent> Visual;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Band;
	UPROPERTY() TObjectPtr<UStaticMesh> Sphere;
	UPROPERTY() TObjectPtr<UStaticMesh> Cylinder;
	UPROPERTY() TObjectPtr<UStaticMesh> FragModel;
	UPROPERTY() TObjectPtr<UStaticMesh> FlashModel;
	UPROPERTY() TObjectPtr<UStaticMesh> SmokeModel;
	UPROPERTY(Replicated) bool bFrag = true;
	UPROPERTY(ReplicatedUsing=OnRep_Burst) bool bBurst = false;
	UPROPERTY(ReplicatedUsing=OnRep_Bounce) FFieldBounce Bounce;
	double BouncedAt = -1.;
	UPROPERTY(Replicated) bool bSmoke = false;
	UPROPERTY(ReplicatedUsing=OnRep_Cloud) FFieldCloud Cloud;
	UPROPERTY() TObjectPtr<UStaticMesh> Cube;
	UPROPERTY() TObjectPtr<UMaterialInterface> SmokeMaterial;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Haze;
	UPROPERTY(Transient) TObjectPtr<AFieldBlast> Blast;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> HazeLook;
	uint32 ThrowRound = 0;
	uint32 Thrower = 0;
	bool bProMod = false;
	bool bApplying = false;
	FVector LastLocation = FVector::ZeroVector;
	FieldGrenadePhysics::FTumble Turning;
	FieldGrenadeTuning::FGlide Glide;
	/** At most FieldSmoke::MaxGaps. Closed ones are used again. */
	UPROPERTY(Replicated) TArray<FFieldGap> Gaps;
	int32 DrawnGaps = 0;
};
