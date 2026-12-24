#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "FieldFragments.generated.h"

class UDecalComponent;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UStaticMeshComponent;

/** Glass is clear, a board has wood grain, a lump has torn corners and a ball is round. */
enum class EFieldFragment : uint8 { Glass, Board, Lump, Ball, Count };

/** One loose piece. Its whole flight follows from its start and its age, so it needs no physics. */
struct FFieldFragment
{
	FVector Start = FVector::ZeroVector;
	/** Where it lands first. It slides on a little from there. */
	FVector Land = FVector::ZeroVector;
	FQuat Turn = FQuat::Identity;
	FQuat Rest = FQuat::Identity;
	FVector SpinAxis = FVector::UpVector;
	/** Centimetres. The third one is the thickness, which points up at rest. */
	FVector Size = FVector::OneVector;
	FLinearColor Color = FLinearColor::White;
	float Spin = 0.f;
	/** Upward speed at the start. */
	float Rise = 0.f;
	float Seed = 0.f;
	float Life = 0.f;
	/** Below zero the piece still hangs in its place. */
	float Age = 0.f;

	bool IsLive() const { return Age < Life; }
};

namespace FieldFragments
{
	/** The oldest pieces make room for new ones. */
	inline constexpr int32 Limits[] = { 220, 110, 160, 60 };
	static_assert(UE_ARRAY_COUNT(Limits) == int32(EFieldFragment::Count));
	inline constexpr float Life = 25.f;
	/** Seconds in the air until the first landing. */
	float Fall(const FFieldFragment& Piece);
	/** The age at which nothing moves any more. */
	float Settled(const FFieldFragment& Piece);
	FTransform At(const FFieldFragment& Piece);
}

/** Everything that flies off when something breaks, and the bare spots on walls. A picture on this PC only. */
UCLASS()
class UFieldFragments final : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Adds a piece that ends this far from its start. Walls and floors on the way are found here. */
	void Throw(EFieldFragment Kind, FFieldFragment Piece, const FVector& Way);
	/** A second hit beside an earlier one knocks the plaster off a wall. */
	void Chip(UStaticMeshComponent& Wall, const FVector& Point, const FVector& Normal);
	void Clear();
	int32 CountLive(EFieldFragment Kind) const;
	int32 CountScars() const;

	static constexpr int32 MaxScars = 24;
	/** Two bare spots never lie closer together, in centimetres. */
	static constexpr double ScarGap = 17.;

	virtual bool DoesSupportWorldType(EWorldType::Type WorldType) const override;
	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool IsTickable() const override { return bActive && Super::IsTickable(); }
	virtual TStatId GetStatId() const override;

private:
	struct FPool
	{
		TArray<FFieldFragment> Pieces;
		int32 Next = 0;
		bool bDirty = false;
	};
	FPool Pools[int32(EFieldFragment::Count)];
	UPROPERTY(Transient) TObjectPtr<AActor> Holder;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Fields;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ScarMaterial;
	TArray<TWeakObjectPtr<UDecalComponent>> Scars;
	bool bActive = false;
};
