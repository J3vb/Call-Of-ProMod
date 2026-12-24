#include "Effects/MapMood.h"

#include "CallOfProMod.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Effects/MapWeather.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyState.h"
#include "Match/Weather.h"

namespace
{
	// 0 is the level file. 1 keeps its cool, dusty look and adds depth. 2 is a warm, low sun. The others are weather.
	constexpr int32 Standard = 2;
	TAutoConsoleVariable<int32> CVarMood(TEXT("promod.Mood"), Standard,
		TEXT("Light and colour of Crash. 0: as saved in the level, 1: clear, 2: warm, 3: sunrise, 4: night, 5: rain, 6: rain at sunrise, 7: rain at night. ")
		TEXT("Read when the map starts, not in online matches."), ECVF_Cheat);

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
		},
		{
			// The light comes from the side of the map, so neither team looks into it.
			.Name = TEXT("Sunrise"),
			.Sun = 5.4f, .SunColor = FLinearColor(1.f, .58f, .3f), .SunSize = 1.2f,
			.Sky = 1.f, .SkyColor = FLinearColor(.86f, .88f, 1.f),
			.Haze = .044f, .HazeColor = FLinearColor(.78f, .5f, .38f),
			.bRays = true, .RayLight = 2.4f,
			.Contrast = 1.04f, .Saturation = 1.f,
			.Gain = FLinearColor(1.04f, 1.f, .95f), .Shadow = FLinearColor(.99f, .98f, 1.05f),
			.Bloom = .6f,
			.Turn = FRotator(-17.f, 78.f, 0.f),
			.bOwnSky = true, .Zenith = FLinearColor(.4f, .56f, .86f), .Horizon = FLinearColor(1.75f, 1.02f, .66f),
			.Glow = FLinearColor(2.6f, 1.1f, .4f), .Clouds = .45f
		},
		{
			// Bright for a night. A soldier in the shade has to stand out without a lamp.
			.Name = TEXT("Night"),
			.Sun = 2.f, .SunColor = FLinearColor(.56f, .74f, 1.f), .SunSize = 1.f,
			.Sky = 5.f, .SkyColor = FLinearColor(.95f, .97f, 1.f),
			.Haze = .03f, .HazeColor = FLinearColor(.06f, .085f, .14f),
			.bRays = true, .RayLight = 1.f,
			.Contrast = 1.f, .Saturation = .85f,
			.Gain = FLinearColor(1.f, 1.f, 1.04f), .Shadow = FLinearColor(1.08f, 1.1f, 1.16f),
			.Bloom = .6f, .Daylight = .3f,
			.Turn = FRotator(-46.f, -62.f, 0.f),
			.bOwnSky = true, .Zenith = FLinearColor(.022f, .04f, .095f), .Horizon = FLinearColor(.12f, .17f, .28f),
			.Glow = FLinearColor(.16f, .21f, .3f), .Clouds = .2f, .Stars = 1.f,
			.bLamps = true
		},
		{
			.Name = TEXT("Rain"),
			.Sun = .9f, .SunColor = FLinearColor(.86f, .94f, 1.f), .SunSize = 9.f,
			.Sky = 1.1f, .SkyColor = FLinearColor(.88f, .95f, 1.f),
			.Haze = .05f, .HazeColor = FLinearColor(.4f, .46f, .5f),
			.bRays = false, .RayLight = 1.f,
			.Contrast = 1.04f, .Saturation = .85f,
			.Gain = FLinearColor(.98f, 1.f, 1.02f), .Shadow = FLinearColor(1.f, 1.f, 1.02f),
			.Bloom = .3f, .Daylight = .85f,
			.Turn = FRotator(-62.f, 48.f, 0.f),
			.bOwnSky = true, .Zenith = FLinearColor(.6f, .68f, .76f), .Horizon = FLinearColor(.95f, 1.02f, 1.06f),
			.Clouds = 1.f,
			.bRain = true
		},
		{
			// A clouded sky that is warm along the horizon. The sun of the sunrise barely comes through.
			.Name = TEXT("Rain at sunrise"),
			.Sun = 2.f, .SunColor = FLinearColor(1.f, .7f, .48f), .SunSize = 5.f,
			.Sky = 1.05f, .SkyColor = FLinearColor(.92f, .9f, .96f),
			.Haze = .05f, .HazeColor = FLinearColor(.55f, .42f, .38f),
			.bRays = false, .RayLight = 1.f,
			.Contrast = 1.04f, .Saturation = .92f,
			.Gain = FLinearColor(1.03f, 1.f, .97f), .Shadow = FLinearColor(.99f, .99f, 1.04f),
			.Bloom = .45f, .Daylight = .85f,
			.Turn = FRotator(-17.f, 78.f, 0.f),
			.bOwnSky = true, .Zenith = FLinearColor(.36f, .42f, .58f), .Horizon = FLinearColor(1.5f, .94f, .68f),
			.Glow = FLinearColor(1.2f, .5f, .2f), .Clouds = .9f,
			.bRain = true, .RainColor = FLinearColor(.72f, .62f, .56f)
		},
		{
			// The night without moon disc or stars. The light on a soldier stays that of the night.
			.Name = TEXT("Rain at night"),
			.Sun = 1.2f, .SunColor = FLinearColor(.6f, .74f, 1.f), .SunSize = 7.f,
			.Sky = 5.f, .SkyColor = FLinearColor(.93f, .97f, 1.f),
			.Haze = .036f, .HazeColor = FLinearColor(.055f, .07f, .105f),
			.bRays = true, .RayLight = 1.f,
			.Contrast = 1.02f, .Saturation = .82f,
			.Gain = FLinearColor(.99f, 1.f, 1.04f), .Shadow = FLinearColor(1.08f, 1.1f, 1.16f),
			.Bloom = .65f, .Daylight = .3f,
			.Turn = FRotator(-46.f, -62.f, 0.f),
			.bOwnSky = true, .Zenith = FLinearColor(.03f, .042f, .07f), .Horizon = FLinearColor(.11f, .14f, .2f),
			.Clouds = 1.f,
			.bLamps = true,
			.bRain = true, .RainColor = FLinearColor(.2f, .23f, .29f)
		}
	};
	static_assert(UE_ARRAY_COUNT(Moods) == Standard + FieldWeather::Count - 1);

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

float UMapMood::GetDaylight() const
{
	return Get(Current).Daylight;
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
	Level.Turn = Sun->GetActorRotation();

	Choose();
}

int32 UMapMood::ForWeather(int32 Row)
{
	return Standard + FieldWeather::Clean(Row);
}

const AMapWeather* UMapMood::GetWeather() const
{
	return Weather;
}

void UMapMood::Choose()
{
	if (!Sun) return;
	// A client gets the game state after the map has started. Until then it shows the day.
	const auto* Match = GetWorld()->GetGameState<ASearchDestroyGameState>();
	int32 Index = ForWeather(Match ? Match->Weather : FieldWeather::Day);
	if (Index == Standard && GetWorld()->GetNetMode() == NM_Standalone)
	{
		Index = CVarMood.GetValueOnGameThread();
		FParse::Value(FCommandLine::Get(), TEXT("Mood="), Index);
		Index = FMath::Clamp(Index, 0, Count() - 1);
	}
	// Put it back if it was removed, for example by a jump in a demo.
	const FMapMood& Mood = Get(Index);
	const bool bLost = !IsValid(Weather) && (Mood.bOwnSky || Mood.bLamps || Mood.bRain);
	if (Index == Current && !bLost) return;
	Apply(Index);
	UE_LOG(LogCallOfProMod, Log, TEXT("Map mood: %s"), GetName());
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

	// Clear and Warm keep the direction of the level.
	const FRotator Turn = Mood.Turn.IsZero() ? Level.Turn : Mood.Turn;
	Sun->SetActorRotation(Turn);

	if (!IsValid(Weather) && (Mood.bOwnSky || Mood.bLamps || Mood.bRain))
	{
		FActorSpawnParameters Spawn;
		Spawn.ObjectFlags |= RF_Transient;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Weather = GetWorld()->SpawnActor<AMapWeather>(FVector::ZeroVector, FRotator::ZeroRotator, Spawn);
		if (Weather && !Weather->IsReady())
		{
			UE_LOG(LogCallOfProMod, Warning, TEXT("No rain, lamps or other sky without the materials of tools/art/field_weather.py"));
		}
	}
	if (IsValid(Weather)) Weather->Show(Mood, -Turn.Vector());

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
