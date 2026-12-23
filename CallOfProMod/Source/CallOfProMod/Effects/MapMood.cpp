#include "Effects/MapMood.h"

#include "CallOfProMod.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	// 0 is the level file. 1 keeps its cool, dusty look and adds depth. 2 is a warm, low sun.
	TAutoConsoleVariable<int32> CVarMood(TEXT("promod.Mood"), 2,
		TEXT("Light and colour of Crash. 0: as saved in the level, 1: clear, 2: warm. Read when the map starts."), ECVF_Cheat);

	TAutoConsoleVariable<float> CVarRoomLight(TEXT("promod.RoomLight"), 1.5f,
		TEXT("Candelas of the ceiling lamps in the room at bomb site A of Crash. Read when the map starts."), ECVF_Cheat);

	// Two under the light fittings of the room, one between the stair wall and the divider, which their light does not reach.
	const FVector RoomLamps[] = { {133, 2822, 308}, {133, 2289, 308}, {427, 2491, 308} };

	const FMapMood Moods[] = {
		{
			.Name = TEXT("Clear"),
			.Sun = 5.2f, .SunColor = FLinearColor(1.f, .93f, .82f), .SunSize = 1.1f,
			.Sky = .95f, .SkyColor = FLinearColor(.66f, .83f, 1.f),
			.Haze = .034f, .HazeColor = FLinearColor(.55f, .67f, .72f),
			.bRays = true, .RayLight = 1.6f,
			.Contrast = 1.05f, .Saturation = .9f,
			.Gain = FLinearColor(1.02f, 1.f, .97f), .Shadow = FLinearColor(.98f, 1.f, 1.02f),
			.Bloom = .4f
		},
		{
			.Name = TEXT("Warm"),
			.Sun = 5.6f, .SunColor = FLinearColor(1.f, .82f, .6f), .SunSize = 1.4f,
			.Sky = .95f, .SkyColor = FLinearColor(.72f, .84f, 1.f),
			.Haze = .038f, .HazeColor = FLinearColor(.72f, .64f, .52f),
			.bRays = true, .RayLight = 2.2f,
			.Contrast = 1.06f, .Saturation = .97f,
			.Gain = FLinearColor(1.04f, 1.f, .93f), .Shadow = FLinearColor(.97f, 1.f, 1.03f),
			.Bloom = .5f
		}
	};

	template<class T>
	T* Only(UWorld* World)
	{
		TActorIterator<T> It(World);
		return It ? *It : nullptr;
	}
}

bool UMapMood::DoesSupportWorldType(EWorldType::Type Type) const
{
	return Type == EWorldType::Game || Type == EWorldType::PIE;
}

int32 UMapMood::Count()
{
	return UE_ARRAY_COUNT(Moods) + 1;
}

const FMapMood& UMapMood::Get(int32 Index) const
{
	return Index > 0 && Index < Count() ? Moods[Index - 1] : Level;
}

const TCHAR* UMapMood::GetName() const
{
	return Get(Current).Name;
}

float UMapMood::ClearView(int32 Index, float Centimetres) const
{
	// The engine's height fog near the ground: density per 1000 cm, base two.
	const float Start = Fog ? Fog->GetComponent()->StartDistance : 0.f;
	return FMath::Pow(2.f, -Get(Index).Haze / 1000.f * FMath::Max(0.f, Centimetres - Start));
}

void UMapMood::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	if (World.GetNetMode() == NM_DedicatedServer || UGameplayStatics::GetCurrentLevelName(&World, true) != TEXT("Lvl_Crash")) return;

	Sun = Only<ADirectionalLight>(&World);
	Sky = Only<ASkyLight>(&World);
	Fog = Only<AExponentialHeightFog>(&World);
	Colour = Only<APostProcessVolume>(&World);
	if (!Sun || !Sky || !Fog || !Colour)
	{
		UE_LOG(LogCallOfProMod, Warning, TEXT("Map mood: a light, the haze or the colour volume of Crash is missing"));
		Sun = nullptr;
		return;
	}
	const auto* Beam = CastChecked<UDirectionalLightComponent>(Sun->GetLightComponent());
	const auto* Dome = Sky->GetLightComponent();
	const auto* Haze = Fog->GetComponent();
	Level.Sun = Beam->Intensity;
	Level.SunColor = Beam->GetLightColor();
	Level.SunSize = Beam->LightSourceAngle;
	Level.Sky = Dome->Intensity;
	Level.SkyColor = Dome->GetLightColor();
	Level.Haze = Haze->FogDensity;
	Level.HazeColor = Haze->FogInscatteringLuminance;
	Level.bRays = Haze->bEnableVolumetricFog;
	Level.RayLight = Beam->VolumetricScatteringIntensity;
	Level.Contrast = Colour->Settings.ColorContrast.W;
	Level.Saturation = Colour->Settings.ColorSaturation.W;
	Level.Bloom = Colour->Settings.BloomIntensity;

	int32 Index = CVarMood.GetValueOnGameThread();
	FParse::Value(FCommandLine::Get(), TEXT("Mood="), Index);
	Apply(FMath::Clamp(Index, 0, Count() - 1));
	UE_LOG(LogCallOfProMod, Log, TEXT("Map mood: %s"), GetName());
	AddLamps(World);
}

void UMapMood::AddLamps(UWorld& World)
{
	AActor* Room = World.SpawnActor<AActor>();
	if (!Room) return;
	for (const FVector& Place : RoomLamps)
	{
		auto* Lamp = NewObject<USpotLightComponent>(Room, NAME_None, RF_Transient);
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetWorldLocationAndRotation(Place, FRotator(-90, 0, 0));
		Lamp->SetIntensityUnits(ELightUnits::Candelas);
		Lamp->SetAttenuationRadius(650.f);
		// Wide, so that it lights walls and players without a bright spot on the ceiling.
		Lamp->SetOuterConeAngle(80.f);
		Lamp->SetInnerConeAngle(65.f);
		Lamp->SetLightColor(FLinearColor(1.f, .93f, .82f));
		Lamp->SetSourceRadius(20.f);
		Lamp->RegisterComponent();
		Lamps.Add(Lamp);
	}
	SetRoomLight(CVarRoomLight.GetValueOnGameThread());
}

void UMapMood::SetRoomLight(float Candelas)
{
	for (USpotLightComponent* Lamp : Lamps)
	{
		Lamp->SetIntensity(FMath::Max(0.f, Candelas));
		Lamp->SetVisibility(Candelas > 0.f);
	}
}

bool UMapMood::Apply(int32 Index)
{
	if (!Sun || Index < 0 || Index >= Count()) return false;
	const FMapMood& Mood = Get(Index);

	auto* Beam = CastChecked<UDirectionalLightComponent>(Sun->GetLightComponent());
	Beam->SetIntensity(Mood.Sun);
	Beam->SetLightColor(Mood.SunColor);
	Beam->SetLightSourceAngle(Mood.SunSize);
	Beam->SetVolumetricScatteringIntensity(Mood.RayLight);

	auto* Dome = Sky->GetLightComponent();
	Dome->SetIntensity(Mood.Sky);
	Dome->SetLightColor(Mood.SkyColor);

	auto* Haze = Fog->GetComponent();
	Haze->SetFogDensity(Mood.Haze);
	Haze->SetFogInscatteringColor(Mood.HazeColor);
	Haze->SetVolumetricFog(Mood.bRays);
	if (Mood.bRays)
	{
		Haze->SetVolumetricFogScatteringDistribution(.55f);
		// The map is 132 m long. Rays further away than this fall back to the plain haze.
		Haze->SetVolumetricFogDistance(7000.f);
	}

	FPostProcessSettings& Look = Colour->Settings;
	Look.bOverride_ColorContrast = Look.bOverride_ColorSaturation = true;
	Look.bOverride_ColorGain = Look.bOverride_ColorGammaShadows = Look.bOverride_BloomIntensity = true;
	Look.ColorContrast = FVector4(1., 1., 1., Mood.Contrast);
	Look.ColorSaturation = FVector4(1., 1., 1., Mood.Saturation);
	Look.ColorGain = FVector4(Mood.Gain.R, Mood.Gain.G, Mood.Gain.B, 1.);
	Look.ColorGammaShadows = FVector4(Mood.Shadow.R, Mood.Shadow.G, Mood.Shadow.B, 1.);
	Look.BloomIntensity = Mood.Bloom;

	// The first capture comes from the engine. A later change needs a new one, because the haze is in it.
	if (Current != INDEX_NONE) Dome->RecaptureSky();
	Current = Index;
	return true;
}
