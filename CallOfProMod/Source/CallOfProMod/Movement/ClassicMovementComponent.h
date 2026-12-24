#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Movement/ClassicMotion.h"
#include "Movement/MatchMotion.h"
#include "ClassicMovementComponent.generated.h"

/** The way over one obstacle: up to the wall, up to its edge and across. */
struct FClassicMantle
{
	static constexpr uint8 Legs = 3;
	FVector Path[Legs] = {};
	uint8 Leg = Legs;
	double Edge = 0.;
	bool bOver = false;
	// Through a window: over the sill with the body of a crouch.
	bool bDuck = false;
	bool bLow = false;
};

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

	/** Matches with the ProMod rules use MatchMotion instead of the settings above. */
	bool UsesMatchMotion() const;
	double GetWalkSpeed() const;
	/** The weapon needs both hands. The next ProMod sprint needs a new key press. */
	void EndSprint();
	/** Server only. A slower ProMod class for this life. */
	void SetClassPace(float Scale);
	/** Owner only. Raised sights shorten the movement input itself, so each saved move carries it. */
	void SetAimPace(float Scale) { AimPace = Scale; }
	/** Centimetres below the highest point since the last contact with the ground. */
	double GetDrop() const;

	bool WantsSprint() const;
	bool WantsCrouch() const;
	bool WantsProne() const;
	bool IsSprinting() const;
	bool IsProne() const;
	bool IsClimbing() const;
	/** Pulling up onto a ledge or swinging over a thin wall. Both hands are busy. */
	bool IsMantling() const;
	/** For display while mantling, on every machine: the world height of the edge and whether the wall is thin. */
	double GetMantleEdge() const;
	bool IsMantlingOver() const;
	/** Owner and server only. The running climb goes through a window. */
	bool IsDucking() const;
	/** Seconds until the running climb ends. */
	float GetMantleSeconds() const;
	int8 GetLeanDirection() const;

	virtual float GetMaxSpeed() const override;
	virtual float GetGravityZ() const override;
	virtual float GetMaxJumpHeight() const override;
	virtual bool DoJump(bool bReplayingMoves, float DeltaTime) override;
	virtual void CalcVelocity(float DeltaTime, float Friction, bool bFluid, float BrakingDeceleration) override;
	virtual void UpdateCharacterStateBeforeMovement(float DeltaSeconds) override;
	virtual void UpdateCharacterStateAfterMovement(float DeltaSeconds) override;
	virtual void Crouch(bool bClientSimulation = false) override;
	virtual void UnCrouch(bool bClientSimulation = false) override;
	virtual bool CanCrouchInCurrentState() const override;

	virtual FNetworkPredictionData_Client* GetPredictionData_Client() const override;
	virtual void UpdateFromCompressedFlags(uint8 Flags) override;
	virtual bool ClientUpdatePositionAfterServerUpdate() override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual FVector ScaleInputAcceleration(const FVector& InputAcceleration) const override;
	virtual FVector GetFallingLateralAcceleration(float DeltaTime) override;
	virtual void SetPostLandedPhysics(const FHitResult& Hit) override;
	virtual void OnMovementModeChanged(EMovementMode PreviousMode, uint8 PreviousCustomMode) override;
	virtual void PhysCustom(float DeltaTime, int32 Iterations) override;

private:
	friend class FClassicSavedMove;
	FVector MoveFacing() const;
	// Server and client read the same replicated phase, so prediction holds still too.
	bool IsHeldInPlace() const;
	void TryMountLadder();
	bool TryMantle();
	void PhysMantle(float DeltaTime, int32 Iterations);
	bool SetDuck(bool bLow, bool bKeepFeet);
	bool StepAside(float HalfHeight);
	void RestoreMantle(const FClassicMantle& Saved);
	MatchMotion::EStance MatchStance() const;
	uint8 RequestFlags = 0;
	MatchMotion::FStamina Stamina;
	FClassicMantle Mantle;
	bool bSprintKey = false;
	float AimPace = 1.f;
	double FallTop = -UE_BIG_NUMBER;

	UPROPERTY(Replicated)
	float ClassPace = 1.f;

	// ACharacter replicates bIsCrouched. These fields describe the resolved pose for observers.
	UPROPERTY(ReplicatedUsing = OnRep_Prone)
	bool bProneActive = false;

	UPROPERTY(Replicated)
	bool bProxySprinting = false;

	UPROPERTY(Replicated)
	int8 ProxyLean = 0;

	UPROPERTY(Replicated)
	float ProxyMantleEdge = 0.f;

	UPROPERTY(Replicated)
	bool bProxyMantleOver = false;

	UFUNCTION()
	void OnRep_Prone();
};
