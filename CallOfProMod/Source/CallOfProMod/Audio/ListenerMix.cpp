#include "Audio/ListenerMix.h"
#include "Audio/Surroundings.h"

#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundWaveProcedural.h"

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

float FListenerMix::VoiceGain(EBus Bus, float Count) const
{
	const auto Budget = Buses[int(Bus)];
	return Budget.Gain * Levels[int(Bus)] * Budget.Voices / FMath::Max(Count, float(Budget.Voices));
}

ECover FListenerMix::CoverAt(const APlayerController& PC, FVector Origin, FVector Ear)
{
	if (CoverFrame == GFrameCounter && CoverOrigin == Origin) return LastCover;
	const AActor* Head = PC.GetPawn();
	if (!Head) Head = PC.GetViewTarget();
	CoverFrame = GFrameCounter;
	CoverOrigin = Origin;
	LastCover = CoverBetween(*PC.GetWorld(), Origin, Ear, Head, bDetailedCover);
	return LastCover;
}

void FListenerMix::SetLevel(EBus Bus, float Level)
{
	if (unsigned(Bus) >= Buses.size() || !FMath::IsFinite(Level)) return;
	Levels[int(Bus)] = FMath::Clamp(Level, 0.f, 1.f);
	int32 Used = 0;
	for (const FVoice& Voice : Voices) if (Voice.Bus == Bus) ++Used;
	for (const FVoice& Voice : Voices)
	{
		if (Voice.Bus == Bus && Voice.Player.IsValid())
		{
			Voice.Player->SetVolumeMultiplier(VoiceGain(Bus, Used) * Voice.Transmission);
		}
	}
}

void FListenerMix::StopStream(std::uint64_t Stream)
{
	Voices.RemoveAll([Stream](const FVoice& Voice)
	{
		if (Voice.Stream != Stream) return false;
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
		unsigned(Clip.Profile) >= Profiles.size() || Clip.Wave->bLooping != Clip.bLoop ||
		!FMath::IsFinite(Clip.Gain) || Clip.Gain <= 0.f || Clip.Gain > 1.f) return false;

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
	if (Levels[int(Bus)] <= 0.f || !GEngine || !GEngine->UseSound() || !PC->GetWorld()->bAllowAudioPlayback) return false;
	float Transmission = Clip.Gain;
	float Muffle = 0.f;
	if (bWorld && !Clip.bLoop)
	{
		FVector Ear, Front, Right;
		if (!PC->GetAudioListenerAttenuationOverridePosition(Ear)) PC->GetAudioListenerPosition(Ear, Front, Right);
		if (FVector::DistSquared(Ear, Origin) >= FMath::Square(Profile.OuterCm)) return false;
		const FCover& Cover = Covers[int(CoverAt(*PC, Origin, Ear))];
		Transmission *= Cover.Gain;
		Muffle = Cover.Hz;
	}

	// Keep loops until an explicit stop or reset. On a full bus retire the oldest
	// one-shot of the same stream, so gunfire cannot cut a reload or a round cue.
	Voices.RemoveAll([](const FVoice& Voice) { return !Voice.Player.IsValid() || !Voice.Player->IsPlaying(); });
	// A street answers a burst with one long roll, and not with a stack of them.
	if (Clip.Tail)
	{
		Voices.RemoveAll([&Clip](const FVoice& Voice)
		{
			if (Voice.Tail != Clip.Tail) return false;
			Voice.Player->FadeOut(.08f, 0.f);
			return true;
		});
	}
	const double Now = PC->GetWorld()->GetTimeSeconds();
	int32 Used = 0;
	int32 Rings = 0;
	int32 Oldest = INDEX_NONE;
	int32 OldestSame = INDEX_NONE;
	int32 OldestRing = INDEX_NONE;
	for (int32 I = 0; I < Voices.Num(); ++I)
	{
		if (Voices[I].Bus != Bus) continue;
		if (Now >= Voices[I].RingAt)
		{
			++Rings;
			if (OldestRing == INDEX_NONE) OldestRing = I;
			continue;
		}
		++Used;
		if (Voices[I].bLoop) continue;
		if (Oldest == INDEX_NONE) Oldest = I;
		if (OldestSame == INDEX_NONE && Voices[I].Stream == Event.Stream) OldestSame = I;
	}
	if (Used >= Settings.Limit)
	{
		const int32 Retired = OldestSame != INDEX_NONE ? OldestSame : Oldest;
		if (Retired == INDEX_NONE) return false;
		Voices[Retired].Player->Stop();
		Voices.RemoveAt(Retired);
		--Used;
	}
	else if (Rings >= RingLimit)
	{
		Voices[OldestRing].Player->Stop();
		Voices.RemoveAt(OldestRing);
		--Rings;
	}
	const float Gain = VoiceGain(Bus, Used + 1 + Rings * RingShare);
	if (Settings.Limit > Settings.Voices)
	{
		for (const FVoice& Voice : Voices)
		{
			if (Voice.Bus == Bus) Voice.Player->SetVolumeMultiplier(Gain * Voice.Transmission);
		}
	}

	auto* Player = NewObject<UAudioComponent>(PC, NAME_None, RF_Transient);
	Player->SetAutoActivate(false);
	Player->bAutoDestroy = true;
	Player->bStopWhenOwnerDestroyed = true;
	Player->bAllowSpatialization = bWorld;
	Player->bOverridePriority = true;
	Player->Priority = Settings.Priority;
	Player->SetUISound(Bus == EBus::Interface);
	Player->SetVolumeMultiplier(Gain * Transmission);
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
		if (Muffle > 0.f)
		{
			// The setters update already playing voices only.
			Player->bEnableLowPassFilter = true;
			Player->LowPassFilterFrequency = Muffle;
		}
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
	// The procedural renderer supplies silence after the last sample.
	if (!Clip.bLoop && Clip.Wave->IsA<USoundWaveProcedural>()) Player->StopDelayed(Clip.Wave->Duration + .04f);
	Voices.Add(FVoice{Player, Bus, Event.Stream, Clip.bLoop, Transmission, Clip.Tail,
		Clip.Ring > 0.f ? Now + Clip.Wave->Duration - Clip.Ring : TNumericLimits<double>::Max()});
	return true;
}
}
