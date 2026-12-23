#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "WreckFire.generated.h"

class UMaterialInterface;
class UPointLightComponent;
class UStaticMeshComponent;

/** Places in the wreck of Crash. Metres in the axes of ArtSource/Environments/Crash/airframe.py. */
namespace WreckFire
{
	struct FFlame
	{
		FVector Foot;
		float Width;
		float Height;
		float Seed;
		/** Candela, zero without a light of its own. */
		float Light;
		/** How far the wreck goes on behind the flame, in metres. Beyond that the flame is faint, because somebody may stand there. */
		float Room;
	};
	struct FSmoke
	{
		FVector Foot;
		float Width;
		float Height;
		float Seed;
		/** The column is thin up to this far above its foot, because upper floors look through there. */
		float Roof;
	};
	CALLOFPROMOD_API TConstArrayView<FFlame> Flames();
	CALLOFPROMOD_API TConstArrayView<FSmoke> Columns();
	/** Where the fire is heard. */
	inline const FVector Heart(1.2, 0., 2.2);
	/** From the axes of the model in metres to the mesh in Unreal. */
	inline FVector ToMesh(const FVector& Place) { return FVector(-Place.X, Place.Y, Place.Z) * 100.; }
	/** Between about .6 and 1. */
	CALLOFPROMOD_API float Flicker(double Time, float Seed);
}

/** Flames, smoke, sparks and light at the wreck. A picture on this PC only: it has no collision and does no damage. */
UCLASS(Transient, NotPlaceable)
class CALLOFPROMOD_API AWreckFire : public AActor
{
	GENERATED_BODY()

public:
	AWreckFire();
	virtual void Tick(float DeltaSeconds) override;
	/** False without the materials from tools/art/field_fire.py. */
	bool IsReady() const { return FlameMaterial && SmokeMaterial && CoalMaterial; }
	FVector GetHeart() const { return Heart; }
	/** Build the fire around the wreck at this place. */
	void Light(const FTransform& Wreck);

private:
	UStaticMeshComponent* AddCube(UMaterialInterface* Material, const FVector& Foot, float Width, float Height, float Seed, int32 Order);

	UPROPERTY() TObjectPtr<UMaterialInterface> FlameMaterial;
	UPROPERTY() TObjectPtr<UMaterialInterface> SmokeMaterial;
	UPROPERTY() TObjectPtr<UMaterialInterface> CoalMaterial;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Lights;
	TArray<const WreckFire::FFlame*> Sources;
	FVector Heart = FVector::ZeroVector;
};

/** Lights the wreck when a map that has one starts. */
UCLASS()
class UWreckFireStarter final : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& World) override;
	const AWreckFire* GetFire() const { return Fire; }

protected:
	virtual bool DoesSupportWorldType(EWorldType::Type Type) const override;

private:
	UPROPERTY(Transient) TObjectPtr<AWreckFire> Fire;
};
