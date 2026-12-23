#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldTuning.h"

class UAudioComponent;

namespace FieldFeedback
{
	inline constexpr float BreathThreshold = 35.f;
	inline constexpr float DirectionDuration = 2.f;
	inline constexpr float HitDuration = .5f;
	inline constexpr int32 BreathRate = 24000;

	inline bool NeedsBreath(float HP) { return HP > 0.f && HP < BreathThreshold; }

	inline float EdgeOpacity(float HP, float Age)
	{
		if (!(HP > 0.f && HP < FieldTuning::MaxHealth) || Age < 0.f || !FMath::IsFinite(Age)) return 0.f;
		const float Wound = 1.f - HP / FieldTuning::MaxHealth;
		const float Hit = 1.f - FMath::SmoothStep(.04f, .52f, Age);
		const float Pulse = HP <= FieldTuning::CriticalHealth ? .07f * FMath::Cos(7.f * Age) : 0.f;
		return FMath::Clamp(Wound * (.56f + Pulse) + .24f * Hit, 0.f, .8f);
	}

	inline float DirectionOpacity(float Age)
	{
		return Age >= 0.f && Age < DirectionDuration ? 1.f - FMath::SmoothStep(.6f, DirectionDuration, Age) : 0.f;
	}

	const TArray<int16>& BreathSamples();
	void UpdateBreath(APlayerController& Listener, TWeakObjectPtr<UAudioComponent>& Voice, double& NextBreath);
}
