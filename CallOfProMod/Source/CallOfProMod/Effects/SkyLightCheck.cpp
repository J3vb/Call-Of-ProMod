#include "Effects/SkyLightCheck.h"

#include "CallOfProMod.h"
#include "Components/SkyLightComponent.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Math/SHMath.h"

namespace
{
	// Seconds after the map starts. Each capture costs one long frame, so the last one is skipped when
	// the light is steady. The second always runs: a sky that is not ready yet looks steady too.
	constexpr float CaptureTimes[] = { 2.f, 6.f, 14.f };
	constexpr float LastRead = 16.f;
}

bool USkyLightCheck::DoesSupportWorldType(EWorldType::Type Type) const
{
	return Type == EWorldType::Game || Type == EWorldType::PIE;
}

TStatId USkyLightCheck::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(USkyLightCheck, STATGROUP_Tickables);
}

USkyLightComponent* USkyLightCheck::FindLight() const
{
	for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It)
	{
		// A real-time sky light, as in the training map, already updates itself.
		auto* Light = It->GetLightComponent();
		if (Light && Light->IsVisible() && !Light->bRealTimeCapture) return Light;
	}
	return nullptr;
}

void USkyLightCheck::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bDone || !GetWorld()->HasBegunPlay()) return;
	Age += DeltaSeconds;
	if (Age < (Captures < UE_ARRAY_COUNT(CaptureTimes) ? CaptureTimes[Captures] : LastRead)) return;

	auto* Light = GetWorld()->GetNetMode() == NM_DedicatedServer ? nullptr : FindLight();
	if (!Light)
	{
		bDone = true;
		return;
	}
	// This is the result of the capture before this one. The level in the log shows which one was dark.
	const float Before = Level;
	const FSHVectorRGB3 Sky = Light->GetIrradianceEnvironmentMap();
	Level = Sky.R.V[0] + Sky.G.V[0] + Sky.B.V[0];
	UE_LOG(LogCallOfProMod, Log, TEXT("Sky light level %.3f at %.1f s, after %d extra captures"), Level, Age, Captures);
	if (Captures >= UE_ARRAY_COUNT(CaptureTimes) || (Captures > 1 && FMath::IsNearlyEqual(Level, Before, .02f * Before)))
	{
		bDone = true;
		return;
	}
	Light->RecaptureSky();
	++Captures;
}
