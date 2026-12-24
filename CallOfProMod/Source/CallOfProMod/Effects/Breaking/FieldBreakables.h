#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "FieldBreakables.generated.h"

class AStaticMeshActor;
class UInstancedStaticMeshComponent;

namespace FieldBreaking
{
	/** One window. Level axes, centimetres. */
	struct FPane
	{
		FVector Middle;
		FVector Along;
		float Width;
		float Height;

		FVector Normal() const { return FVector(-Along.Y, Along.X, 0.); }
	};
	/** The windows of this map. Empty on a map without glass. */
	CALLOFPROMOD_API TConstArrayView<FPane> Panes(const UWorld& World);
	/** Where a path goes through the glass, as distances from its middle along the pane and up. */
	CALLOFPROMOD_API bool Crosses(const FPane& Pane, const FVector& From, const FVector& To, FVector2D& Place);
	/** A standing body in the hole, or one that passed it since the last look. */
	CALLOFPROMOD_API bool Touches(const FPane& Pane, const FVector& Before, const FVector& Now, double HalfHeight);

	/** What a small prop turns into. */
	struct FProp
	{
		const TCHAR* Mesh;
		/** Hits until it falls apart. */
		uint8 Strength;
		bool bWood;
	};
	CALLOFPROMOD_API const FProp* FindProp(const UStaticMeshComponent* Mesh);

	/** How far a grenade breaks things in free air. */
	inline constexpr double FragGlass = 900.;
	inline constexpr double FragProps = 320.;
	inline constexpr double FlashGlass = 250.;
	inline constexpr double CaseGlass = 2500.;
	inline constexpr double CaseProps = 900.;
}

/** The state of one pane or prop, the same for everybody. */
USTRUCT()
struct FFieldBreak
{
	GENERATED_BODY()

	/** A pane: 0 whole, 1 cracked, 2 gone. A prop: 0 whole, 2 gone. */
	UPROPERTY() uint8 Stage = 0;
	/** The first hit as parts of 255 of the width and height. */
	UPROPERTY() uint8 Across = 128;
	UPROPERTY() uint8 High = 128;
	/** The pieces fly to the side the normal points at. */
	UPROPERTY() bool bForward = false;
};

/** Holds what is broken on this map. The host decides. Every PC draws the glass and the pieces itself. */
UCLASS(Transient, NotPlaceable)
class CALLOFPROMOD_API AFieldBreakables : public AActor
{
	GENERATED_BODY()

public:
	AFieldBreakables();
	static AFieldBreakables* Find(const UWorld* World);
	/** The host reports every bullet, up to what stopped it. Glass never stops one. */
	static void Shot(const UWorld* World, const FHitResult& Contact);
	static void Blast(const UWorld* World, const FVector& Origin, double GlassReach, double PropReach);
	/** Everything whole again, for a new round. */
	static void Restore(const UWorld* World);
	/** Shows at once, without pieces or sound, what changed while a killcam was on the screen. */
	static void CatchUp(const UWorld* World);

	TConstArrayView<FFieldBreak> GetItems() const { return Items; }
	int32 CountPanes() const { return Panes.Num(); }
	const AStaticMeshActor* GetProp(int32 Index) const { return Props.IsValidIndex(Index) ? Props[Index].Get() : nullptr; }
	int32 CountProps() const { return Props.Num(); }

	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void Hit(int32 Index, uint8 Stage, const FVector2D& Place, bool bForward);
	void HitProp(int32 Index, int32 Damage, const FVector& Direction);
	void Changed();
	UFUNCTION() void OnRep_Items();
	void Present(bool bQuiet = false);
	void DrawPane(int32 Index);
	void ShowProp(int32 Index, bool bWhole);
	void BlockProp(int32 Index, bool bWhole);
	void BurstPane(const FieldBreaking::FPane& Pane, const FFieldBreak& State);
	void BurstProp(const AStaticMeshActor& Prop, const FFieldBreak& State);

	/** First the panes in the order of the map, then the props. */
	UPROPERTY(ReplicatedUsing=OnRep_Items) TArray<FFieldBreak> Items;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Glass;
	TConstArrayView<FieldBreaking::FPane> Panes;
	TArray<TWeakObjectPtr<AStaticMeshActor>> Props;
	TArray<uint8> Wear;
	/** What this PC shows. Empty until the first state arrived, so a late player hears no old breaks. */
	TArray<FFieldBreak> Shown;
	TMap<TWeakObjectPtr<AActor>, FVector> Before;
	double BrokenAt = 0.;
};

/** Sets the breakable things ready when a map that has them starts. */
UCLASS()
class UFieldBreakingStarter final : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& World) override;

protected:
	virtual bool DoesSupportWorldType(EWorldType::Type Type) const override;
};
