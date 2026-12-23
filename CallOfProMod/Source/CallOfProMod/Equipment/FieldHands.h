#pragma once

#include "CoreMinimal.h"
#include "Equipment/FieldWeapons.h"
#include "FieldHands.generated.h"

class UAnimSequence;
class USkeletalMesh;

/** What the hands do with the weapon, on top of the phase that UFieldView::Update receives. */
struct FFieldAction
{
	float Seconds = 0.f; // Whole length of the reload that runs now.
	bool bFromEmpty = false; // This reload began with an empty magazine.
	bool bEmpty = false; // Nothing left to fire.
	FieldTuning::FRounds Rounds;
};

/** The clips that one weapon brings, by action name such as Hold, Fire or ReloadEmpty. docs/art/WeaponClips.md. */
USTRUCT()
struct FFieldClips
{
	GENERATED_BODY()

	UPROPERTY()
	TMap<FName, TObjectPtr<UAnimSequence>> Arms;

	UPROPERTY()
	TMap<FName, TObjectPtr<UAnimSequence>> Gun;

	bool bLoaded = false;

	bool Has(FName Name) const { return Arms.Contains(Name); }
};

namespace FieldHands
{
	inline constexpr int32 FingerBones = 15;

	/** One moment of a clip. The arms are left out, because they depend on the stance. */
	struct CALLOFPROMOD_API FMoment
	{
		FTransform Gun; // Movement of the weapon from its resting place, in its own axes.
		FTransform Hands[2]; // Left and right, from the grip of the weapon.
		FTransform Fingers[2][FingerBones]; // From the parent bone.
		FVector Elbows[2] = { FVector::ZeroVector, FVector::ZeroVector }; // The side to which each elbow points.

		void Blend(const FMoment& From, const FMoment& To, float Alpha);
	};

	/** Bones of the operator skeleton that a clip moves. */
	class CALLOFPROMOD_API FRig
	{
	public:
		bool Build(const USkeletalMesh& Mesh);
		bool IsValid() const { return Grip != INDEX_NONE; }
		/** Clips made for other finger bones would stretch the skin. */
		bool Fits(const UAnimSequence& Clip) const;
		FTransform GripOf(const UAnimSequence& Clip, float Time) const;
		void Sample(const UAnimSequence& Clip, float Time, const FTransform& Rest, FMoment& Out) const;

		/** One arm: indices in the mesh and the bind pose in component space. */
		struct FArm
		{
			int32 Clavicle = INDEX_NONE;
			int32 Shoulder = INDEX_NONE;
			int32 Elbow = INDEX_NONE;
			int32 Hand = INDEX_NONE;
			int32 Fingers[FingerBones] = {};
			int32 FingerParents[FingerBones] = {};
			FTransform Bind[3]; // Shoulder, elbow and hand.
			FTransform Socket; // The shoulder from the clavicle.
			double Upper = 0.;
			double Fore = 0.;
		};
		FArm Arms[2];
		int32 Grip = INDEX_NONE;

	private:
		FTransform Local(const UAnimSequence& Clip, int32 Bone, float Time) const;
		FTransform Component(const UAnimSequence& Clip, int32 Bone, float Time, TMap<int32, FTransform>& Known) const;

		// Clips store the bones of the skeleton asset, not those of the mesh.
		TArray<int32> SkeletonBones;
		TArray<int32> Parents;
		TArray<FVector> Lengths;
	};

	/**
	 * The owner never sees the shoulders. Slides one along the view so that its arm keeps an easy bend and always
	 * reaches the wrist. Goal is the wrist and Start the shoulder of the pose, both as forward, right and up.
	 */
	CALLOFPROMOD_API FVector Shoulder(const FVector& Goal, const FVector& Start, bool bLeft, double Length);

	/** Share of the turn of a wrist that its forearm takes over, in degrees. Turn runs in the artist's axes. */
	CALLOFPROMOD_API double ForearmTurn(double Turn, bool bLeft);

	struct FStep
	{
		FName Clip;
		float Share = 0.f;
	};

	/** Clip and place in it for a reload of this many seconds. No clip when the weapon brings none that fits. */
	CALLOFPROMOD_API FStep Reload(const FFieldClips& Clips, const FFieldAction& Action, float Phase);

	/** An opening with the first round, a turn for each next round and a closing part. */
	CALLOFPROMOD_API FStep Turns(const FieldTuning::FRounds& Rounds, float Seconds, float Total);

	/** Loads every clip of a weapon that exists and fits. A weapon without a Hold clip gets none. */
	CALLOFPROMOD_API void Load(FFieldClips& Clips, const FieldTuning::FWeapon& Weapon, const FRig& Rig, const USkeletalMesh& Operator, const USkeletalMesh& Gun);

	inline const FName Hold(TEXT("Hold"));
	inline const FName Fire(TEXT("Fire"));
	inline const FName FireLast(TEXT("FireLast"));
	inline const FName Cycle(TEXT("Cycle"));
	inline const FName Draw(TEXT("Draw"));
}

/** Plays the clips of one weapon at a time. Owned by UFieldView. */
struct FFieldHandState
{
	FName Clip;
	float Time = 0.f; // Seconds in a clip that runs at its own speed.
	float Kick = 0.f;
	float Fade = 1.f;
	float FadeSeconds = .1f;
	float Weight = 0.f;
	FieldHands::FMoment Shown;
	FieldHands::FMoment From;
};
