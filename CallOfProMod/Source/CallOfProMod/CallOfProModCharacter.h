// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Logging/LogMacros.h"
#include "CallOfProModCharacter.generated.h"

class UInputComponent;
class USkeletalMeshComponent;
class UCameraComponent;
class UInputAction;
class UClassicMovementComponent;
class UEnhancedInputComponent;
class UEnhancedInputLocalPlayerSubsystem;
class UInputMappingContext;
struct FInputActionValue;

DECLARE_LOG_CATEGORY_EXTERN(LogTemplateCharacter, Log, All);

/**
 *  A basic first person character
 */
UCLASS(abstract)
class ACallOfProModCharacter : public ACharacter
{
	GENERATED_BODY()

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
	friend class FCallOfProModDesktopInputTest;
#endif

	/** Pawn mesh: first person view (arms; seen only by self) */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<USkeletalMeshComponent> FirstPersonMesh;

	/** First person camera */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UCameraComponent> FirstPersonCameraComponent;

protected:

	/** Jump Input Action */
	UPROPERTY(EditAnywhere, Category ="Input")
	TObjectPtr<UInputAction> JumpAction;

	/** Move Input Action */
	UPROPERTY(EditAnywhere, Category ="Input")
	TObjectPtr<UInputAction> MoveAction;

	/** Look Input Action */
	UPROPERTY(EditAnywhere, Category ="Input")
	TObjectPtr<UInputAction> LookAction;

	/** Mouse Look Input Action */
	UPROPERTY(EditAnywhere, Category ="Input")
	TObjectPtr<UInputAction> MouseLookAction;

public:
	ACallOfProModCharacter(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
	UClassicMovementComponent* GetClassicMovement() const;
	void ReleaseMovementKeys();
	/** Somebody at this machine plays this soldier. A bot on the host counts as local for the engine only. */
	bool HasLocalPlayer() const;
	virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult) override;
	virtual FVector GetPawnViewLocation() const override;

private:
	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> MovementContext;

	TWeakObjectPtr<UEnhancedInputLocalPlayerSubsystem> MovementSubsystem;
	bool bLeftHeld = false;
	bool bRightHeld = false;
	void BindMovementKeys(UEnhancedInputComponent& Input);
	void UnbindMovementKeys();
	void HoldSprint(bool bPressed);
	void HoldLean(bool bLeft, bool bPressed);
	void ToggleLowStance(bool bProne);

	UPROPERTY(EditDefaultsOnly, Category="Classic View", meta=(ClampMin="0"))
	float StandingEyeHeight = 164.f;

	UPROPERTY(EditDefaultsOnly, Category="Classic View", meta=(ClampMin="0"))
	float CrouchEyeHeight = 104.f;

	UPROPERTY(EditDefaultsOnly, Category="Classic View", meta=(ClampMin="0"))
	float ProneEyeHeight = 48.f;

	UPROPERTY(EditDefaultsOnly, Category="Classic View", meta=(ClampMin="0"))
	float LeanDistance = 32.f;

	UPROPERTY(EditDefaultsOnly, Category="Classic View")
	float LeanRoll = 7.f;

	UPROPERTY(EditDefaultsOnly, Category="Classic View", meta=(ClampMin="1"))
	float ViewResponse = 20.f;

	float CurrentEyeHeight = 0.f;
	float CurrentLean = 0.f;
	// The aim of a teammate as a dead player watches it, smoothed between network updates.
	FRotator WatchedView = FRotator::ZeroRotator;
	double WatchedAt = -1.;
	float TargetEyeHeight() const;
	FVector ResolveView(float Height, float Lean, float& AllowedLean) const;

protected:
	void UseTemplateMovement();
	virtual void PostInitializeComponents() override;
	virtual void DestroyPlayerInputComponent() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** Called from Input Actions for movement input */
	void MoveInput(const FInputActionValue& Value);

	/** Called from Input Actions for looking input */
	void LookInput(const FInputActionValue& Value);
	void MouseLookInput(const FInputActionValue& Value);

	/** Handles aim inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoAim(float Yaw, float Pitch);

	/** Handles move inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoMove(float Right, float Forward);

	/** Handles jump start inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoJumpStart();

	/** Handles jump end inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoJumpEnd();

protected:

	/** Set up input action bindings */
	virtual void SetupPlayerInputComponent(UInputComponent* InputComponent) override;


public:

	/** Returns the first person mesh **/
	USkeletalMeshComponent* GetFirstPersonMesh() const { return FirstPersonMesh; }

	/** Returns first person camera component **/
	UCameraComponent* GetFirstPersonCameraComponent() const { return FirstPersonCameraComponent; }

};
