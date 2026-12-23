#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "MapMood.generated.h"

class ADirectionalLight;
class AExponentialHeightFog;
class APostProcessVolume;
class ASkyLight;
class USpotLightComponent;

/** Light, haze and colour of a map. The first one always holds what the level file says. */
struct FMapMood
{
	const TCHAR* Name = TEXT("Level");
	float Sun = 0.f;
	FLinearColor SunColor = FLinearColor::White;
	/** Degrees. A smaller sun draws sharper shadows. */
	float SunSize = 0.f;
	float Sky = 0.f;
	FLinearColor SkyColor = FLinearColor::White;
	float Haze = 0.f;
	FLinearColor HazeColor = FLinearColor::White;
	/** Sun rays in the haze. High and Epic shadows only, the engine skips them on Low and Medium. */
	bool bRays = false;
	float RayLight = 1.f;
	float Contrast = 1.f;
	float Saturation = 1.f;
	/** Tint of the bright parts, and of the shadows. */
	FLinearColor Gain = FLinearColor::White;
	FLinearColor Shadow = FLinearColor::White;
	float Bloom = 0.f;
};

/**
 * Applies the chosen mood of Crash when the map starts.
 * Everyone gets the same haze and colours on every quality level, so no setting shows an enemy better.
 */
UCLASS()
class UMapMood final : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& World) override;

	/** The level itself plus the moods in the code. */
	static int32 Count();
	/** Zero restores the level. Returns false on a map without moods. */
	bool Apply(int32 Index);
	int32 GetIndex() const { return Current; }
	const TCHAR* GetName() const;

	/** Candelas of each ceiling lamp in the room at bomb site A. Zero turns them off. The same on every quality level. */
	void SetRoomLight(float Candelas);
	const TArray<TObjectPtr<USpotLightComponent>>& GetLamps() const { return Lamps; }

	/** Share of the light of something that far away that still reaches the eye, at standing height. */
	float ClearView(int32 Index, float Centimetres) const;

protected:
	virtual bool DoesSupportWorldType(EWorldType::Type Type) const override;

private:
	const FMapMood& Get(int32 Index) const;
	void AddLamps(UWorld& World);

	UPROPERTY(Transient)
	TObjectPtr<ADirectionalLight> Sun;
	UPROPERTY(Transient)
	TObjectPtr<ASkyLight> Sky;
	UPROPERTY(Transient)
	TObjectPtr<AExponentialHeightFog> Fog;
	UPROPERTY(Transient)
	TObjectPtr<APostProcessVolume> Colour;
	UPROPERTY(Transient)
	TArray<TObjectPtr<USpotLightComponent>> Lamps;

	FMapMood Level;
	int32 Current = INDEX_NONE;
};
