#pragma once

#include "CoreMinimal.h"
#include "Audio/CueBank.h"
#include "Audio/Footsteps.h"
#include "Audio/RoundAudio.h"
#include "Subsystems/WorldSubsystem.h"
#include "GameAudio.generated.h"

namespace FieldImpacts { enum class EFinish : uint8; }

namespace ProMod::FieldAudio
{
enum class EMenu { Navigate, Select, Confirm, Cancel, Error, Connect };
enum class EWeapon { Shot, Dry, Reload, Bolt, Equip, Switch };
}

// One presentation path per game world. No input prediction, networking,
// simulation writes or persistent ownership across world transitions.
UCLASS()
class UGameAudio final : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override;
	virtual void Deinitialize() override;

	void Menu(ProMod::FieldAudio::EMenu Action);
	void Weapon(APawn& Source, int32 Slot, ProMod::FieldAudio::EWeapon Action, float ActionSeconds = 0.f);
	void CancelHandling();
	void SceneryImpact(FieldImpacts::EFinish Finish, FVector Origin);
	void ConfirmedHit(APawn& Shooter);

#if WITH_DEV_AUTOMATION_TESTS
	int32 RemoteSteps = 0;
	int32 LocalSteps = 0;
	TMap<FString, int32> RemoteContacts;
	TMap<FString, int32> Started;
	bool bMuteAmbienceForTest = false;
	bool ProbeStep(FVector Point, ProMod::FieldAudio::EProfile Profile = ProMod::FieldAudio::EProfile::Heavy);
#endif

protected:
	virtual bool DoesSupportWorldType(EWorldType::Type Type) const override;

private:
	enum class EStream : uint8 { Movement = 1, WorldShot, LocalShot, Handling, Feedback, Round, Bed, Impact, Menu };
	APlayerController* ResolveListener();
	void ResetVoices();
	void ChangePawn();
	void UpdateRound(APlayerController& PC);
	void Ambience(bool bActive);
	bool Play(EStream Layer, const FString& Family, ProMod::FieldAudio::EProfile Profile,
		ProMod::FieldAudio::ERoute Route, FVector Origin = FVector::ZeroVector, bool bOwn = true, float ActionSeconds = 0.f);

	TUniquePtr<ProMod::FieldAudio::FListenerMix> Mix;
	TUniquePtr<ProMod::FieldAudio::FCueBank> Bank;
	ProMod::FieldAudio::FFootsteps Footsteps;
	ProMod::FieldAudio::FRoundAudio Rounds;
	TWeakObjectPtr<APlayerController> Listener;
	TWeakObjectPtr<APawn> Controlled;
	uint64 Epoch = 0;
	uint64 Serial = 0;
	uint32 Round = 0;
	float Health = 0.f;
	double LastDamage = -1.;
	double LastMenuMove = -1.;
	FString Bed;
	bool bPlayingBed = false;
	double NextBedAttempt = 0.;
};
