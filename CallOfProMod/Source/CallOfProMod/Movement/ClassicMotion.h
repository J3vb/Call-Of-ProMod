#pragma once

#include "CoreMinimal.h"
#include "ClassicMotion.generated.h"

/** Horizontal movement in world space. Input length is the analog fraction, up to one. */
USTRUCT(BlueprintType)
struct CALLOFPROMOD_API FClassicMotionSettings
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ground", meta=(ClampMin="0", Units="cm/s"))
	float WalkSpeed = 490.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ground")
	bool bEnableSprint = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ground", meta=(ClampMin="0", Units="cm/s", EditCondition="bEnableSprint"))
	float SprintSpeed = 695.f;

	/** Minimum forward alignment. Includes forward diagonals, excludes pure strafes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ground", meta=(ClampMin="0.01", ClampMax="1", EditCondition="bEnableSprint"))
	float SprintForwardThreshold = 0.65f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ground", meta=(ClampMin="0", Units="cm/s"))
	float CrouchSpeed = 290.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ground", meta=(ClampMin="0", Units="cm/s"))
	float ProneSpeed = 120.f;

	/** Rate of gaining speed in the requested direction. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ground", meta=(ClampMin="0", Units="cm/s^2"))
	float GroundAcceleration = 4800.f;

	/** Rate of cancelling opposing velocity on a direction change. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ground", meta=(ClampMin="0", Units="cm/s^2"))
	float CounterAcceleration = 9300.f;

	/** Rate of slowing down on release. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Ground", meta=(ClampMin="0", Units="cm/s^2"))
	float GroundBraking = 8400.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Air", meta=(ClampMin="0", Units="cm/s"))
	float JumpSpeed = 405.f;

	/** Maximum steering acceleration. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Air", meta=(ClampMin="0", Units="cm/s^2"))
	float AirAcceleration = 1050.f;

	/** Stop adding velocity once this much speed points along the requested direction. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Air", meta=(ClampMin="0", Units="cm/s"))
	float AirProjectionLimit = 200.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Air", meta=(ClampMin="0", Units="cm/s"))
	float AirSpeedCap = 790.f;

	/** Fraction of horizontal velocity kept on contact with a walkable surface. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Air", meta=(ClampMin="0", ClampMax="1"))
	float LandingRetention = 0.79f;

	bool CanSprint(const FVector& Input, const FVector& Forward, bool bSprint, bool bCrouched, bool bProne) const;
	float GroundSpeed(const FVector& Input, const FVector& Forward, bool bSprint, bool bCrouched, bool bProne) const;
	FVector GroundStep(const FVector& Velocity, const FVector& Input, float MaxSpeed, float DeltaTime) const;
	FVector AirStep(const FVector& Velocity, const FVector& Input, float DeltaTime) const;
	FVector Land(const FVector& Velocity) const;
};
