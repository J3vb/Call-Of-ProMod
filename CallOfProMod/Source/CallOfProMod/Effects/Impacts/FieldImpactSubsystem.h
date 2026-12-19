#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "FieldImpactSubsystem.generated.h"

class UDecalComponent;
class UMaterialInterface;
struct FHitResult;

namespace FieldImpacts
{
	// First tile of each family in T_FieldImpacts (4 x 4).
	enum class EFinish : uint8 { Stone = 0, Wood = 4, Metal = 7, Earth = 10, Other = 13 };
	EFinish Finish(const FString& Name, const FString& Mesh, double NormalZ);
}

/** One local budget shared by every shooter in this play world. */
UCLASS()
class UFieldImpactSubsystem final : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Present one confirmed shot. Never resolves a target or applies damage. */
	static void Show(const FHitResult& Hit);
	static constexpr int32 MaxMarks = 96;

	virtual bool DoesSupportWorldType(EWorldType::Type WorldType) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

private:
	void Place(const FHitResult& Surface);

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> Material;

	TArray<TWeakObjectPtr<UDecalComponent>> Marks;
};
