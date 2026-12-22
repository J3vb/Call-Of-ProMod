#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Movement/ClassicMotion.h"
#include "ClassicMovementComponent.generated.h"

/** Custom inputs travel in the same predicted moves as acceleration, jump and crouch. */
UCLASS()
class CALLOFPROMOD_API UClassicMovementComponent : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	UClassicMovementComponent();

	UPROPERTY(EditDefaultsOnly, Category = "Classic Movement")
	bool bUseClassicMovement = true;

	UPROPERTY(EditDefaultsOnly, Category = "Classic Movement")
	FClassicMotionSettings Motion;

	// Configure before play. The sample variants keep the stock movement defaults.
	void ConfigureClassicMovement(bool bEnabled);
	void SetSprintHeld(bool bHeld);
	void SetLowStance(bool bCrouch, bool bProne);
	void SetLeanInput(int8 Direction);

	bool WantsSprint() const;
	bool WantsCrouch() const;
	bool WantsProne() const;
	bool IsSprinting() const;
	bool IsProne() const;
	int8 GetLeanDirection() const;

	virtual float GetMaxSpeed() const override;
	virtual float GetMaxJumpHeight() const override;
	virtual bool DoJump(bool bReplayingMoves, float DeltaTime) override;
	virtual void CalcVelocity(float DeltaTime, float Friction, bool bFluid, float BrakingDeceleration) override;
	virtual void UpdateCharacterStateBeforeMovement(float DeltaSeconds) override;
	virtual void UpdateCharacterStateAfterMovement(float DeltaSeconds) override;
	virtual void Crouch(bool bClientSimulation = false) override;
	virtual void UnCrouch(bool bClientSimulation = false) override;

	virtual FNetworkPredictionData_Client* GetPredictionData_Client() const override;
	virtual void UpdateFromCompressedFlags(uint8 Flags) override;
	virtual bool ClientUpdatePositionAfterServerUpdate() override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual FVector GetFallingLateralAcceleration(float DeltaTime) override;
	virtual void SetPostLandedPhysics(const FHitResult& Hit) override;
	virtual void PhysCustom(float DeltaTime, int32 Iterations) override;

private:
	friend class FClassicSavedMove;
	FVector MoveFacing() const;
	// Server and client read the same replicated phase, so prediction holds still too.
	bool IsHeldInPlace() const;
	void TryMountLadder();
	uint8 RequestFlags = 0;

	// ACharacter replicates bIsCrouched. These fields describe the resolved pose for observers.
	UPROPERTY(ReplicatedUsing = OnRep_Prone)
	bool bProneActive = false;

	UPROPERTY(Replicated)
	bool bProxySprinting = false;

	UPROPERTY(Replicated)
	int8 ProxyLean = 0;

	UFUNCTION()
	void OnRep_Prone();
};
