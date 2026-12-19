#include "Equipment/FieldFeedback.h"

#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Equipment/FieldHealthComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyState.h"
#include "Sound/SoundWaveProcedural.h"

namespace FieldFeedback
{
	const TArray<int16>& BreathSamples()
	{
		// A shorter intake through a narrow air band, then a lower, voiced exhale.
		static const TArray<int16> Samples = []()
		{
			FRandomStream Air(484);
			TArray<int16> PCM;
			constexpr float Intake = .59f, Release = .89f, Gap = .13f;
			PCM.SetNumUninitialized(FMath::RoundToInt((Intake + Gap + Release) * BreathRate));
			float Low = 0.f, High = 0.f, Phase = 0.f;
			for (int32 I = 0; I < PCM.Num(); ++I)
			{
				const float T = float(I) / BreathRate;
				const bool In = T < Intake;
				const float U = FMath::Clamp(In ? T / Intake : (T - Intake - Gap) / Release, 0.f, 1.f);
				const float Envelope = FMath::Square(FMath::Sin(UE_PI * U));
				const float Noise = Air.FRandRange(-1.f, 1.f);
				High += (In ? .55f : .32f) * (Noise - High);
				Low += (In ? .31f : .14f) * (Noise - Low);
				Phase += (2.f * UE_PI / BreathRate) * (129.f - 36.f * U);
				const float Tone = In ? 0.f : .045f * (FMath::Sin(Phase) + .52f * FMath::Sin(Phase * 2.f));
				PCM[I] = int16(18000.f * Envelope * FMath::Clamp(High - Low + Tone, -1.f, 1.f));
			}
			return PCM;
		}();
		return Samples;
	}

	void UpdateBreath(APlayerController& Listener, TWeakObjectPtr<UAudioComponent>& Voice, double& NextBreath)
	{
		const auto* World = Listener.GetWorld();
		const APawn* Pawn = Listener.GetPawn();
		const auto* Match = World->GetGameState<ASearchDestroyGameState>();
		const auto* Health = Pawn ? Pawn->FindComponentByClass<UFieldHealthComponent>() : nullptr;
		if (!Health || !NeedsBreath(Health->GetHealth()) || (Match && Match->IsBetweenRounds()))
		{
			if (Voice.IsValid()) Voice->FadeOut(.08f, 0.f);
			Voice.Reset();
			NextBreath = 0.;
			return;
		}
		if (NextBreath > World->GetTimeSeconds() || !GEngine || !GEngine->UseSound()) return;
		const auto& PCM = BreathSamples();
		auto* Wave = NewObject<USoundWaveProcedural>();
		Wave->SetSampleRate(BreathRate);
		Wave->NumChannels = 1;
		Wave->Duration = float(PCM.Num()) / BreathRate;
		Wave->bLooping = false;
		Wave->QueueAudio(reinterpret_cast<const uint8*>(PCM.GetData()), PCM.Num() * sizeof(int16));
		Voice = UGameplayStatics::SpawnSound2D(&Listener, Wave, .48f);
		if (Voice.IsValid()) Voice->StopDelayed(Wave->Duration + .02f);
		NextBreath = World->GetTimeSeconds() + Wave->Duration + .19f;
	}
}
