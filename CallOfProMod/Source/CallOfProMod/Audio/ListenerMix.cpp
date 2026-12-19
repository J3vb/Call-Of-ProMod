#include "Audio/ListenerMix.h"

#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"

namespace ProMod::FieldAudio
{
FListenerMix::FListenerMix(APlayerController& Controller) : Listener(&Controller)
{
	Levels.fill(1.f);
}

FListenerMix::~FListenerMix()
{
	StopAll();
}

void FListenerMix::StopAll()
{
	for (const FVoice& Voice : Voices)
	{
		if (auto* Player = Voice.Player.Get()) Player->Stop();
	}
	Voices.Reset();
}

bool FListenerMix::Reset(std::uint64_t NextEpoch)
{
	if (!Gate.Reset(NextEpoch)) return false;
	StopAll();
	return true;
}

void FListenerMix::SetLevel(EBus Bus, float Level)
{
	if (unsigned(Bus) >= Buses.size() || !FMath::IsFinite(Level)) return;
	Levels[int(Bus)] = FMath::Clamp(Level, 0.f, 1.f);
	for (const FVoice& Voice : Voices)
	{
		if (Voice.Bus == Bus && Voice.Player.IsValid())
		{
			Voice.Player->SetVolumeMultiplier(Buses[int(Bus)].Gain * Levels[int(Bus)]);
		}
	}
}

void FListenerMix::StopStream(std::uint64_t Stream)
{
	Voices.RemoveAll([Stream](const FVoice& Voice)
	{
		if (Voice.LoopStream != Stream) return false;
		if (auto* Player = Voice.Player.Get()) Player->Stop();
		return true;
	});
}

void FListenerMix::StopLoop(FAudioEvent Event)
{
	if (Gate.Consume(Event, true)) StopStream(Event.Stream);
}

bool FListenerMix::Play(FAudioEvent Event, ERecipient Recipient, ERoute Route, FClip Clip, FVector Origin)
{
	auto* PC = Listener.Get();
	if (!PC || !PC->GetWorld() || !PC->GetGameInstance() ||
		!CanRender(PC->IsLocalPlayerController(), PC->GetNetMode() == NM_DedicatedServer,
			PC->GetGameInstance()->GetNumLocalPlayers()))
	{
		StopAll();
		return false;
	}
	if (!CanHear(Recipient, Route) || !IsValid(Clip.Wave) ||
		unsigned(Clip.Profile) >= Profiles.size() || Clip.Wave->bLooping != Clip.bLoop) return false;

	const auto Profile = Profiles[int(Clip.Profile)];
	const auto Bus = Profile.Bus;
	const bool bWorld = IsSpatial(Route);
	// A spatial mono source may also supply the owner's dry perspective.
	if ((bWorld != Clip.bSpatial && Route != ERoute::Owner2D) ||
		(Clip.bSpatial && (Clip.Wave->NumChannels != 1 || Profile.OuterCm <= 0)) ||
		Clip.Wave->NumChannels < 1 || Clip.Wave->NumChannels > 2 || (bWorld && Origin.ContainsNaN())) return false;

	if (!Gate.Consume(Event, Clip.bLoop)) return false;
	if (Clip.bLoop) StopStream(Event.Stream);
	const auto Settings = Buses[int(Bus)];
	const float Gain = Settings.Gain * Levels[int(Bus)];
	if (Gain <= 0.f || !GEngine || !GEngine->UseSound() || !PC->GetWorld()->bAllowAudioPlayback) return false;
	if (bWorld && !Clip.bLoop)
	{
		FVector Ear, Front, Right;
		if (!PC->GetAudioListenerAttenuationOverridePosition(Ear)) PC->GetAudioListenerPosition(Ear, Front, Right);
		if (FVector::DistSquared(Ear, Origin) >= FMath::Square(Profile.OuterCm)) return false;
	}

	// Keep loops until an explicit stop or reset. Retire the oldest one-shot on a full bus.
	Voices.RemoveAll([](const FVoice& Voice) { return !Voice.Player.IsValid() || !Voice.Player->IsPlaying(); });
	int32 Used = 0;
	int32 Oldest = INDEX_NONE;
	for (int32 I = 0; I < Voices.Num(); ++I)
	{
		if (Voices[I].Bus != Bus) continue;
		++Used;
		if (Oldest == INDEX_NONE && !Voices[I].LoopStream) Oldest = I;
	}
	if (Used >= Settings.Voices)
	{
		if (Oldest == INDEX_NONE) return false;
		Voices[Oldest].Player->Stop();
		Voices.RemoveAt(Oldest);
	}

	auto* Player = NewObject<UAudioComponent>(PC, NAME_None, RF_Transient);
	Player->SetAutoActivate(false);
	Player->bAutoDestroy = true;
	Player->bStopWhenOwnerDestroyed = true;
	Player->bAllowSpatialization = bWorld;
	Player->bOverridePriority = true;
	Player->Priority = Settings.Priority;
	Player->SetUISound(Bus == EBus::Interface);
	Player->SetVolumeMultiplier(Gain);
	Player->SetSound(Clip.Wave);
	if (bWorld)
	{
		FSoundAttenuationSettings Attenuation;
		Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
		Attenuation.AttenuationShape = EAttenuationShape::Sphere;
		Attenuation.AttenuationShapeExtents = FVector(Profile.InnerCm, 0, 0);
		Attenuation.FalloffDistance = Profile.OuterCm - Profile.InnerCm;
		Attenuation.NonSpatializedRadiusStart = DirectionalCm;
		Attenuation.NonSpatializedRadiusEnd = OmniCm;
		Attenuation.bEnableOcclusion = true;
		Attenuation.OcclusionTraceChannel = ECC_Visibility;
		Attenuation.OcclusionLowPassFilterFrequency = OccludedHz;
		Attenuation.OcclusionVolumeAttenuation = OccludedGain;
		Attenuation.OcclusionInterpolationTime = .06f;
		Player->AdjustAttenuation(Attenuation);
		Player->SetWorldLocation(Origin);
	}
	Player->RegisterComponent();
	Player->Play();
	if (!Player->IsPlaying())
	{
		Player->DestroyComponent();
		return false;
	}
	Voices.Add(FVoice{Player, Bus, Clip.bLoop ? Event.Stream : 0});
	return true;
}
}
