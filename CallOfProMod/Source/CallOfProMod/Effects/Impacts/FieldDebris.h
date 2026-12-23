#pragma once

#include "CoreMinimal.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Subsystems/WorldSubsystem.h"
#include "FieldDebris.generated.h"

class UInstancedStaticMeshComponent;

/** One loose bit or puff. Every value follows from its start and its age. */
struct FFieldSpeck
{
	FVector Start = FVector::ZeroVector;
	FVector Velocity = FVector::ZeroVector;
	FVector SpinAxis = FVector::UpVector;
	FVector Normal = FVector::UpVector;
	FLinearColor Color = FLinearColor::Black;
	float Spin = 0.f;
	float From = 0.f;
	float To = 0.f;
	float Alpha = 1.f;
	float Seed = 0.f;
	float Life = 0.f;
	float Age = 0.f;

	bool IsLive() const { return Age < Life; }
};

namespace FieldDebris
{
	inline constexpr int32 MaxPuffs = 48;
	inline constexpr int32 MaxChips = 96;
	/** A puff never gets wider or thicker than this, so it cannot hide a player. */
	inline constexpr float WidestPuff = 48.f;
	inline constexpr float ThickestPuff = .45f;
	/** Bits are too small to see from further away. */
	inline constexpr double ChipRange = 3500.;

	/** The dust and bits of one hit. The seed only changes the look. */
	void Burst(FieldImpacts::EFinish Finish, const FVector& Point, const FVector& Normal, int32 Seed,
		TArray<FFieldSpeck>& Puffs, TArray<FFieldSpeck>& Chips);
	/** Part of the thickness for a new puff beside so many live ones. Automatic fire must not build a wall of dust. */
	float Share(int32 Nearby);
	FVector PuffAt(const FFieldSpeck& Speck);
	FVector ChipAt(const FFieldSpeck& Speck);
	float PuffSize(const FFieldSpeck& Speck);
	float PuffAlpha(const FFieldSpeck& Speck);
	float ChipSize(const FFieldSpeck& Speck);
}

/** Dust and bits at bullet hits. Two draws for the whole world, no light, no collision, no gameplay. */
UCLASS()
class UFieldDebris final : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	void Hit(FieldImpacts::EFinish Finish, const FVector& Point, const FVector& Normal);
	int32 GetHits() const { return Hits; }

	virtual bool DoesSupportWorldType(EWorldType::Type WorldType) const override;
	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool IsTickable() const override { return bActive && Super::IsTickable(); }
	virtual TStatId GetStatId() const override;

private:
	struct FPool
	{
		TArray<FFieldSpeck> Specks;
		int32 Next = 0;

		void Add(const FFieldSpeck& Speck, int32 Limit);
		bool Advance(float DeltaSeconds);
	};

	UInstancedStaticMeshComponent* Build(AActor& Holder, const TCHAR* Shape, const TCHAR* Look, int32 Count) const;
	void Draw(const FVector& Eye);

	FPool PuffPool;
	FPool ChipPool;
	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Puffs;
	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Chips;
	int32 Hits = 0;
	bool bActive = false;
};
