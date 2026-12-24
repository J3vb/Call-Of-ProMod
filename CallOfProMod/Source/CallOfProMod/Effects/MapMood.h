#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "MapMood.generated.h"

class ADirectionalLight;
class AMapWeather;
class AExponentialHeightFog;
class APostProcessVolume;
class ASkyLight;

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
	/** Brightness of the smoke grenade, which no light of the map reaches. How much it hides stays the same. */
	float Daylight = 1.f;
	/** Direction of the sunlight, or of the moonlight. */
	FRotator Turn = FRotator::ZeroRotator;
	/** Another sky than the picture in the level. Brightness as in the level, where the horizon is about 1.6. */
	bool bOwnSky = false;
	FLinearColor Zenith = FLinearColor::Black;
	FLinearColor Horizon = FLinearColor::Black;
	/** Light around the sun or the moon. */
	FLinearColor Glow = FLinearColor::Black;
	float Clouds = 0.f;
	float Stars = 0.f;
	/** Street lamps and a bulb in every room. */
	bool bLamps = false;
	/** Drops, puddles and a wet street, but not under a roof. */
	bool bRain = false;
	/** The drops glow by themselves, so in the dark they need less. */
	FLinearColor RainColor = FLinearColor(.62f, .68f, .74f);
};

/**
 * Applies the chosen mood of Crash when the map starts.
 * In a match that is the weather of the host, see Match/Weather.h. A command line or console choice only counts offline.
 * Everyone gets the same haze and colours on every quality level, so no setting shows an enemy better.
 */
UCLASS()
class UMapMood final : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& World) override;

	/** Take the mood that belongs to this match. Runs again when the choice of the host arrives. */
	void Choose();
	/** The mood behind a row of FieldWeather. */
	static int32 ForWeather(int32 Row);
	const AMapWeather* GetWeather() const;

	/** The level itself plus the moods in the code. */
	static int32 Count();
	/** Zero restores the level. Returns false on a map without moods. */
	bool Apply(int32 Index);
	int32 GetIndex() const { return Current; }
	const TCHAR* GetName() const;
	float GetDaylight() const;

	/** Share of the light of something that far away that still reaches the eye, at standing height. */
	float ClearView(int32 Index, float Centimetres) const;

protected:
	virtual bool DoesSupportWorldType(EWorldType::Type Type) const override;

private:
	const FMapMood& Get(int32 Index) const;

	UPROPERTY(Transient)
	TObjectPtr<ADirectionalLight> Sun;
	UPROPERTY(Transient)
	TObjectPtr<ASkyLight> Sky;
	UPROPERTY(Transient)
	TObjectPtr<AExponentialHeightFog> Fog;
	UPROPERTY(Transient)
	TObjectPtr<APostProcessVolume> Colour;
	UPROPERTY(Transient)
	TObjectPtr<AMapWeather> Weather;

	FMapMood Level;
	int32 Current = INDEX_NONE;
};
