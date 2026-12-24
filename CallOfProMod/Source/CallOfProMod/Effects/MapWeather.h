#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MapWeather.generated.h"

class ULocalLightComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMeshComponent;
class UTexture2D;
struct FMapMood;

/**
 * What a mood of Crash needs besides the lights of the level: another sky, lamps at night, and rain with a wet street.
 * A picture on this PC only, without collision. The same on every quality level.
 */
UCLASS(Transient, NotPlaceable)
class AMapWeather : public AActor
{
	GENERATED_BODY()

public:
	AMapWeather();
	virtual void Tick(float DeltaSeconds) override;
	void Show(const FMapMood& Mood, const FVector& TowardsSun);

	/** False without the materials from tools/art/field_weather.py. */
	bool IsReady() const { return SkyMaterial && RainMaterial && WetMaterial && LampMaterial; }
	/** Whether rain reaches this place. Only known once it has rained. */
	bool IsOpen(const FVector& Place) const;
	int32 CountLamps() const { return Lamps.Num(); }
	static int32 CountRooms();

private:
	void FindRoofs();
	void HangLamps();
	void AddLamp(ULocalLightComponent* Light, const FVector& Place, float Strength, float Reach);
	UStaticMeshComponent* AddShape(const TCHAR* Shape, UMaterialInterface* Material, const FVector& Place, const FVector& Scale);

	UPROPERTY() TObjectPtr<UMaterialInterface> SkyMaterial;
	UPROPERTY() TObjectPtr<UMaterialInterface> RainMaterial;
	UPROPERTY() TObjectPtr<UMaterialInterface> WetMaterial;
	UPROPERTY() TObjectPtr<UMaterialInterface> LampMaterial;

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Dome;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> DomeMaterial;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SkyLook;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> Roofs;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Drops;
	UPROPERTY(Transient) TObjectPtr<class UDecalComponent> Wet;
	UPROPERTY(Transient) TArray<TObjectPtr<ULocalLightComponent>> Lamps;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Fittings;
	/** The heads of the street lamps, with the material that the level gives them. */
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Posts;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInterface>> PostMaterials;
	TArray<float> Heights;
};
