#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ObjectiveCase.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;
class UTexture2D;

struct FCaseReadout
{
	const TCHAR* Label;
	FColor Accent;
	int32 Percent;
	int32 Seconds;
};

/** Local cosmetic prop. Origin at the bottom, operator on the -X side. */
UCLASS()
class CALLOFPROMOD_API AObjectiveCase : public AActor
{
	GENERATED_BODY()

public:
	AObjectiveCase();

	/** Sample the caller's hold fraction. (0, false, false) resets the case. */
	UFUNCTION(BlueprintCallable, Category = "Objective")
	void SetPresentation(float Progress, bool bDefusing, bool bArmed);

	/** Optional value from the match clock. Negative hides the readout. */
	UFUNCTION(BlueprintCallable, Category = "Objective")
	void SetRemainingSeconds(float Seconds);

	FCaseReadout GetReadout() const;

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void RefreshPanel();
	void PoseHand();

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Lid;
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Keys;
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Glove;
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> IndexFinger;
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Fingertip;
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Lights;
	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Panel;

	float Fraction = 0.f;
	float Opening = 0.f;
	float Reach = 0.f;
	float Gesture = 0.f;
	int32 Remaining = INDEX_NONE;
	int32 Highlight = INDEX_NONE;
	bool bReversing = false;
	bool bActive = false;
	bool bLastGestureReversed = false;
};
