#include "Equipment/FieldSynth.h"

#include "Audio/GameAudio.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWaveProcedural.h"

void FieldSynth::Play(const AActor& Source, const FVector& At, const TArray<int16>& Pcm, float Volume, float Falloff, const TCHAR* Cue)
{
	if (Source.GetNetMode() == NM_DedicatedServer || !GEngine || !GEngine->UseSound() || Pcm.IsEmpty()) return;
	if (GIsAutomationTesting && !(FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio")) &&
		FParse::Param(FCommandLine::Get(), TEXT("MuteAudio")))) return;
	auto* Wave = NewObject<USoundWaveProcedural>();
	Wave->SetSampleRate(Rate);
	Wave->NumChannels = 1;
	Wave->Duration = float(Pcm.Num()) / Rate;
	Wave->bLooping = false;
	Wave->QueueAudio(reinterpret_cast<const uint8*>(Pcm.GetData()), Pcm.Num() * sizeof(int16));
	auto* Spatial = NewObject<USoundAttenuation>();
	Spatial->Attenuation.AttenuationShapeExtents = FVector(200.);
	Spatial->Attenuation.FalloffDistance = Falloff;
	auto* Player = UGameplayStatics::SpawnSoundAtLocation(&Source, Wave, At, FRotator::ZeroRotator, Volume, 1.f, 0.f, Spatial);
	if (!Player) return;
	Player->StopDelayed(Wave->Duration + .02f);
#if WITH_DEV_AUTOMATION_TESTS
	if (GIsAutomationTesting && Player->IsPlaying())
	{
		if (auto* Audio = Source.GetWorld()->GetSubsystem<UGameAudio>()) ++Audio->Started.FindOrAdd(Cue);
	}
#endif
}
