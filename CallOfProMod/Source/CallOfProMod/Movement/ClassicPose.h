#pragma once

#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "ClassicPose.generated.h"

/** Adds stance and lean to the mannequin's evaluated world pose, including its shadow. */
UCLASS()
class CALLOFPROMOD_API UClassicPoseMesh : public USkeletalMeshComponent
{
	GENERATED_BODY()

public:
	virtual void FinalizeBoneTransform() override;

protected:
	virtual void BeginPlay() override;
	virtual void OnVisibilityChanged() override;

private:
	void ApplyClassicPose(const class UClassicMovementComponent& Movement, float DeltaTime);

	float Crouch = 0.f;
	float Prone = 0.f;
	float Lean = 0.f;
};
