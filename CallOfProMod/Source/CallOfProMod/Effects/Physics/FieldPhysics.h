#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "FieldPhysics.generated.h"

class AFieldCorpse;
class UFieldView;
class UPhysicsAsset;
class USkeletalMesh;
class UStaticMeshComponent;

/** What the picture needs to know about a death. */
struct FFieldDeath
{
	/** Where the body was going, in cm/s. */
	FVector Speed = FVector::ZeroVector;
	/** From the attacker to the body. Its length does not matter. */
	FVector Away = FVector::ZeroVector;
	bool bOwn = false;
};

/** Falling bodies and small loose things, each PC for itself. They only change the picture: nothing here can stop a
 *  player, a bullet or a grenade. Everything shares one budget of moving pieces. */
UCLASS()
class UFieldPhysics final : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Level actors with this tag fly away when they are hit. */
	static const FName LooseTag;
	static constexpr int32 MaxCorpses = 4;
	static constexpr int32 MaxLoose = 12;
	/** Beyond this distance a death keeps its clip. */
	static constexpr double Range = 6000.;

	/** The physics of this world, or null where the rules or the machine leave it out. ProMod has none. */
	static UFieldPhysics* Find(const UObject* Context);

	/** Turns the shown body into a falling one. False leaves the clip in charge. */
	bool Drop(const UFieldView& Body, const FFieldDeath& Death);
	/** One shot from the shooter to its first surface. */
	void Shot(const FVector& From, const FVector& To);
	void Blast(const FVector& At);
	/** Finds the tagged actors of the level. */
	void Gather();
	/** Every loose thing back in its place and no bodies. */
	void Reset();

	int32 CountMoving() const;
	int32 CountCorpses() const;

	virtual bool DoesSupportWorldType(EWorldType::Type WorldType) const override;
	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool IsTickable() const override { return bActive && Super::IsTickable(); }
	virtual TStatId GetStatId() const override;

private:
	struct FLoose
	{
		TWeakObjectPtr<UStaticMeshComponent> Mesh;
		FTransform Home;
		double MovedAt = 0.;
		bool bMoving = false;
		bool bAway = false;
	};
	void Kick(FLoose& Thing, const FVector& Speed);
	static void Rest(FLoose& Thing);
	int32 GetRound() const;

	TArray<FLoose> Things;
	TArray<TWeakObjectPtr<AFieldCorpse>> Corpses;

	UPROPERTY(Transient)
	TMap<TObjectPtr<USkeletalMesh>, TObjectPtr<UPhysicsAsset>> Shapes;

	FVector LastBlast = FVector::ZeroVector;
	double LastBlastAt = -100.;
	int32 Round = INDEX_NONE;
	bool bActive = false;
};
