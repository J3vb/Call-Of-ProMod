#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Actor.h"
#include "FieldCorpse.generated.h"

class UBoxComponent;
class UFieldView;
class UPhysicsAsset;
class USkeletalMesh;

namespace FieldCorpse
{
	/** Seconds that the clip of the fall plays before the body goes limp. */
	inline constexpr float TakeOver = .18f;
	/** A body disappears after this time, once nobody looks at it, and in any case after the second time. */
	inline constexpr float RestSeconds = 8.f;
	inline constexpr float MostSeconds = 20.f;
	/** Nothing moves any more after this time. */
	inline constexpr float SettleSeconds = 5.f;

	/** Capsules and joints on the bones of a Field body. The models come without a physics asset. */
	UPhysicsAsset* Build(const USkeletalMesh& Mesh, UObject& Outer);

	/** Speed that an explosion gives to something at this place, in cm/s. Zero out of reach. */
	FVector Shove(const FVector& Blast, const FVector& At, double Reach, double Speed);

	/** Loose things and bodies stop at the scenery only. No trace, player or grenade ever notices them. */
	void Loosen(UPrimitiveComponent& Part);
}

/** Starts in the pose it was given and leaves the rest to its bodies. */
UCLASS(Transient)
class UFieldCorpseSkin final : public USkeletalMeshComponent
{
	GENERATED_BODY()

public:
	TArray<FTransform> Start;
	virtual void FinalizeBoneTransform() override;
};

/** The body of a player who just died, on this PC only. It never changes the game. */
UCLASS(Transient, NotPlaceable)
class AFieldCorpse final : public AActor
{
	GENERATED_BODY()

public:
	AFieldCorpse();
	/** Copies the body and weapon as they look now. The own body stays out of sight until the player watches someone. */
	bool Begin(const UFieldView& From, UPhysicsAsset& Shapes, const FVector& Speed, const FVector& Push, bool bOwn);
	void Shove(const FVector& Blast);
	bool IsMoving() const { return bMoving; }
	const USkeletalMeshComponent* GetSkin() const { return Skin; }

	virtual void Tick(float DeltaSeconds) override;

private:
	void AddWeapon(const UFieldView& From, const FVector& Speed);
	void Settle();

	UPROPERTY(Transient)
	TObjectPtr<UFieldCorpseSkin> Skin;

	UPROPERTY(Transient)
	TObjectPtr<UBoxComponent> Gun;

	TWeakObjectPtr<const AActor> Life;
	double Lowest = 0.;
	float Age = 0.f;
	bool bOwnBody = false;
	bool bMoving = false;
};
