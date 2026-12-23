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

/** Numbers of the frag and flash bursts. Everything here is picture, never damage. Distances in cm. */
namespace FieldBlast
{
	/** What makes one kind of burst different from the other. */
	struct FKind
	{
		const TCHAR* Name;
		float Seconds;
		float LightSeconds, LightDecay, LightReach;
		/** Candelas at least, and per lux of the sun. */
		float LightLeast, LightPerSun;
		FLinearColor LightColor;
		/** A cube of one metre at this scale, around this height in metres, holds the whole burst. */
		double CubeScale, Middle;
		int32 ShardCount, SparkCount;
		float SparkLow, SparkSlow, SparkFast, SparkShort, SparkLong;
		float ScorchRadius;
		/** Reach in cm, and the most in degrees and in cm. */
		double ShakeReach, ShakeMost;
	};
	inline const FKind Frag{ TEXT("frag"), 2.8f, .4f, 13.f, 1400.f, 550.f, 55.f, FLinearColor(1.f, .62f, .28f), 9., 2.5,
		44, 30, .08f, 1100.f, 2600.f, .22f, .6f, 145.f, 1500., 3. };
	inline const FKind Flash{ TEXT("flash"), 2.2f, .45f, 9.f, 2600.f, 3300.f, 330.f, FLinearColor(1.f, .97f, .92f), 12., 3.,
		0, 72, -.1f, 900.f, 3400.f, .25f, .9f, 60.f, 1200., 1.4 };
	/** The burnt spot stays longer. */
	constexpr float ScorchSeconds = 14.f;
	constexpr float ScorchFade = 3.f;
	/** The materials come from tools/art/field_blast.py and field_flashbang.py. */
	inline constexpr const TCHAR* Folder = TEXT("/Game/ProMod/Weapons/Field/Blast/");
	inline constexpr const TCHAR* FlashFolder = TEXT("/Game/ProMod/Weapons/Field/Flashbang/");

	struct FFling
	{
		FVector Velocity;
		float Size;
		float Life;
	};
	CALLOFPROMOD_API FFling Shard(FRandomStream& Random, const FKind& Kind);
	CALLOFPROMOD_API FFling Spark(FRandomStream& Random, const FKind& Kind);
	/** Seconds until something thrown at this vertical speed is this far below its start. */
	CALLOFPROMOD_API double Landing(double Rise, double Below);
	/** Roll in degrees and movement of the view. The view never turns up or sideways, so the aim stays right. */
	CALLOFPROMOD_API float Shake(const FKind& Kind, double Distance, double Age, FVector& Move);
}

/**
 * The picture of one grenade burst on this PC only. This class is the frag. It exists from the throw,
 * hidden, so that the burst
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
	explicit AFieldBlast(const FieldBlast::FKind& InKind);

	const FieldBlast::FKind* Kind = &FieldBlast::Frag;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Cloud;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Sparks;
	UPROPERTY() TObjectPtr<UMaterialInterface> CloudMaterial;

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
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Shards;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY() TObjectPtr<UMaterialInterface> ScorchMaterial;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Look;
	TArray<FPiece> Earth;
	TArray<FPiece> Splinters;
	float Age = -1.f;
	float Brightness = 0.f;
};

/** A flash: white light that fills the surroundings, white sparks and a little pale smoke. */
UCLASS(Transient, NotPlaceable)
class CALLOFPROMOD_API AFieldFlashBlast final : public AFieldBlast
{
	GENERATED_BODY()

public:
	AFieldFlashBlast();
};

/** Puts one hidden burst of each kind in the world at the start of a map, so the shaders are ready before the first throw. */
UCLASS()
class UFieldBlastPreparation final : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

protected:
	virtual bool DoesSupportWorldType(EWorldType::Type Type) const override;
};
