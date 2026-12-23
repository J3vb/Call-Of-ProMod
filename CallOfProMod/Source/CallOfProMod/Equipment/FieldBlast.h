#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Math/RandomStream.h"
#include "Subsystems/WorldSubsystem.h"
#include "FieldBlast.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
struct FMinimalViewInfo;

/** Numbers of the frag burst. Everything here is picture, never damage. Distances in cm. */
namespace FieldBlast
{
	constexpr float Seconds = 2.8f;
	constexpr float LightSeconds = .4f;
	/** The burnt spot stays longer. */
	constexpr float ScorchSeconds = 14.f;
	constexpr float ScorchFade = 3.f;
	constexpr float LightReach = 1400.f;
	constexpr double ShakeReach = 1500.;
	/** A cube of one metre at this scale, around this point in metres, holds the whole burst. */
	constexpr double CubeScale = 9.;
	inline const FVector Middle(0, 0, 2.5);
	inline constexpr int32 ShardCount = 44;
	inline constexpr int32 SparkCount = 30;
	/** The materials come from tools/art/field_blast.py. */
	inline constexpr const TCHAR* Folder = TEXT("/Game/ProMod/Weapons/Field/Blast/");

	struct FFling
	{
		FVector Velocity;
		float Size;
		float Life;
	};
	CALLOFPROMOD_API FFling Shard(FRandomStream& Random);
	CALLOFPROMOD_API FFling Spark(FRandomStream& Random);
	/** Seconds until something thrown at this vertical speed is this far below its start. */
	CALLOFPROMOD_API double Landing(double Rise, double Below);
	/** Roll in degrees and movement of the view. The view never turns up or sideways, so the aim stays right. */
	CALLOFPROMOD_API float Shake(double Distance, double Age, FVector& Move);
}

/**
 * The picture of one frag burst on this PC only. It exists from the throw, hidden, so that the burst
 * itself does not have to create or load anything. It outlives the grenade.
 */
UCLASS(Transient, NotPlaceable)
class CALLOFPROMOD_API AFieldBlast : public AActor
{
	GENERATED_BODY()

public:
	AFieldBlast();
	void Ignite(const FVector& At);
	bool IsLit() const { return Age >= 0.f; }
	float GetAge() const { return Age; }
	/** Draw the burst as it is this many seconds after the start. */
	void Present(float Time);
	/** Let every burst in this world shake a view. */
	static void ShakeView(const UWorld& World, FMinimalViewInfo& View);
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	struct FPiece
	{
		FVector Velocity;
		/** Until the first wall in its way, and until the ground. */
		double Wall;
		double Land;
		float Size;
		float Life;
		FRotator Spin;
	};
	void Survey();
	void Scorch(const FHitResult& Floor);
	FPiece Launch(const FieldBlast::FFling& Fling, FRandomStream& Random, const FCollisionQueryParams& Query) const;
	static FVector Place(const FPiece& Piece, double Time);

	UPROPERTY() TObjectPtr<USceneComponent> Root;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Cloud;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Shards;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Sparks;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY() TObjectPtr<UMaterialInterface> CloudMaterial;
	UPROPERTY() TObjectPtr<UMaterialInterface> ScorchMaterial;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Look;
	TArray<FPiece> Earth;
	TArray<FPiece> Splinters;
	float Age = -1.f;
	float Brightness = 0.f;
};

/** Puts one hidden burst in the world at the start of a map, so the shaders are ready before the first throw. */
UCLASS()
class UFieldBlastPreparation final : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

protected:
	virtual bool DoesSupportWorldType(EWorldType::Type Type) const override;
};
