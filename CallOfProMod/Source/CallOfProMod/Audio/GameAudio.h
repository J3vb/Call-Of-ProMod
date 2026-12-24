#pragma once

#include "CoreMinimal.h"
#include "Audio/CueBank.h"
#include "Audio/Footsteps.h"
#include "Audio/HandlingPlan.h"
#include "Audio/RoundAudio.h"
#include "Audio/WorldSounds.h"
#include "Subsystems/WorldSubsystem.h"
#include "GameAudio.generated.h"

namespace FieldImpacts { enum class EFinish : uint8; }

namespace ProMod::FieldAudio
{
enum class EMenu { Navigate, Select, Confirm, Cancel, Error, Connect, Team, Class };
enum class EWeapon { Shot, Dry, Equip, Switch };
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
	void Weapon(APawn& Source, int32 Slot, ProMod::FieldAudio::EWeapon Action);
	/** A shot of the killcam, heard as the own shot of whoever fired it from this eye. */
	void ReplayedShot(int32 Slot, FVector Eye);
	/** Play the contacts of a reload or a bolt stroke. Players close by hear those of others as well.
	 *  An action that only got another length keeps what already sounds. */
	void Handle(APawn& Source, const ProMod::FieldAudio::FHandling& Action, bool bNewLength = false);
	/** The shot that emptied the magazine. Some weapons throw out their clip. */
	void LastShot(APawn& Source, int32 Slot);
	/** Stop the handling of this pawn, or else of everybody. */
	void CancelHandling(const APawn* Source = nullptr);
	/** Glance is zero along the surface and one straight into it. A flat hit on stone or metal can ricochet. */
	void SceneryImpact(const FString& Material, FieldImpacts::EFinish Finish, FVector Origin, float Glance);
	/** A bullet of somebody else flew from the eye to this end. Heard only close to its path. */
	void BulletPath(const APawn& Shooter, int32 Slot, FVector End);
	/** The burst of a grenade, with another recording far away. */
	void Blast(bool bFrag, FVector Origin);
	/** A public sound in the world. The source, if it is the pawn that the listener is or watches, hears it in 2D. */
	void WorldSound(const FString& Family, ProMod::FieldAudio::EProfile Profile, FVector Origin,
		const APawn* Source = nullptr);
	void ConfirmedHit(APawn& Shooter);

#if WITH_DEV_AUTOMATION_TESTS
	int32 RemoteSteps = 0;
	int32 LocalSteps = 0;
	TMap<FString, int32> RemoteContacts;
	TMap<FString, int32> Started;
	bool bMuteAmbienceForTest = false;
	const APawn* GetHearing() const { return Hearing.Get(); }
	bool ProbeStep(FVector Point, ProMod::FieldAudio::EProfile Profile = ProMod::FieldAudio::EProfile::Heavy);
#endif

protected:
	virtual bool DoesSupportWorldType(EWorldType::Type Type) const override;

private:
	enum class EStream : uint8 { Movement = 1, WorldShot, LocalShot, Handling, Feedback, Round, Bed, Impact, Menu, World, Tail, OtherHandling, Music, Blaze };
	struct FHands
	{
		// Contacts of the running action that still have to sound.
		TArray<ProMod::FieldAudio::FContact> Contacts;
		int32 Slot = 0;
		double Start = 0.;
		float Last = 0.f;
	};
	struct FLoop
	{
		EStream Layer;
		FString Family;
		bool bPlaying = false;
		double NextAttempt = 0.;
	};
	APlayerController* ResolveListener();
	void ResetVoices();
	void ChangePawn();
	void UpdateRound(APlayerController& PC);
	/** Start, keep or stop one loop. A loop that could not start tries again after a second. */
	void UpdateLoop(FLoop& Loop, bool bActive, ProMod::FieldAudio::EProfile Profile,
		ProMod::FieldAudio::ERoute Route = ProMod::FieldAudio::ERoute::Public2D, FVector Origin = FVector::ZeroVector);
	/** Whether the listener is close enough to the burning wreck to hear it. */
	bool NearFire(FVector& Origin) const;
	bool Play(EStream Layer, const FString& Family, ProMod::FieldAudio::EProfile Profile,
		ProMod::FieldAudio::ERoute Route, FVector Origin = FVector::ZeroVector, bool bOwn = true, float Skip = 0.f,
		float Gain = 1.f, const void* Tail = nullptr);
	void Shot(const APlayerController& PC, const APawn& Source, int32 Slot, bool bOwn);
	void UpdateHandling();
	/** Corners, thick walls and echoing rooms. A ProMod match keeps the plain wall. */
	bool HasRooms() const;

	TUniquePtr<ProMod::FieldAudio::FListenerMix> Mix;
	TUniquePtr<ProMod::FieldAudio::FCueBank> Bank;
	ProMod::FieldAudio::FFootsteps Footsteps;
	ProMod::FieldAudio::FWorldSounds Surrounding;
	ProMod::FieldAudio::FRoundAudio Rounds;
	TWeakObjectPtr<APlayerController> Listener;
	/** The own pawn. After a death the watched teammate. */
	TWeakObjectPtr<APawn> Hearing;
	uint64 Epoch = 0;
	uint64 Serial = 0;
	TMap<TWeakObjectPtr<const APawn>, FHands> Hands;
	uint32 Round = 0;
	float Health = 0.f;
	double LastDamage = -1.;
	double LastMenuMove = -1.;
	FLoop Bed{EStream::Bed};
	FLoop Music{EStream::Music, TEXT("Interface.Music.Staging")};
	FLoop Blaze{EStream::Blaze, TEXT("Environment.Wreck.Fire")};
};
