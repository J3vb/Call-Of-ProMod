#include "Movement/ClassicMovementComponent.h"

#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Match/SearchDestroyState.h"

bool UClassicMovementComponent::IsHeldInPlace() const
{
	const auto* State = GetWorld() ? GetWorld()->GetGameState<ASearchDestroyGameState>() : nullptr;
	return State && State->IsFrozen();
}

FVector UClassicMovementComponent::MoveFacing() const
{
	// During correction the actor may already have turned since this move was sent.
	if (const auto* Move = GetCurrentReplayedSavedMove())
	{
		return Move->StartRotation.Vector();
	}
	return CharacterOwner ? CharacterOwner->GetActorForwardVector() : FVector::ForwardVector;
}

bool UClassicMovementComponent::IsSprinting() const
{
	if (!bUseClassicMovement || !CharacterOwner || HasCustomGravity())
	{
		return false;
	}
	if (CharacterOwner->GetLocalRole() == ROLE_SimulatedProxy)
	{
		// Simulated proxies receive the resolved sprint state instead of input.
		return WantsSprint();
	}
	return IsMovingOnGround() && !IsHeldInPlace() && Motion.CanSprint(Acceleration, MoveFacing(),
		WantsSprint(), IsCrouching(), IsProne());
}

float UClassicMovementComponent::GetMaxSpeed() const
{
	if (!bUseClassicMovement || HasCustomGravity() || bHasRequestedVelocity)
	{
		return Super::GetMaxSpeed();
	}
	if (IsHeldInPlace()) return 0.f;
	if (MovementMode == MOVE_Falling)
	{
		return FMath::Max(0.f, Motion.AirSpeedCap);
	}
	if (MovementMode == MOVE_Walking || MovementMode == MOVE_NavWalking)
	{
		const FVector Forward = MoveFacing();
		const bool bProxy = CharacterOwner && CharacterOwner->GetLocalRole() == ROLE_SimulatedProxy;
		return Motion.GroundSpeed(bProxy ? Forward : Acceleration, Forward, WantsSprint(), IsCrouching(), IsProne());
	}
	return Super::GetMaxSpeed();
}

void UClassicMovementComponent::CalcVelocity(float DeltaTime, float Friction, bool bFluid, float BrakingDeceleration)
{
	if (!bUseClassicMovement || bFluid || HasCustomGravity() || bHasRequestedVelocity || (!IsMovingOnGround() && !IsFalling()))
	{
		Super::CalcVelocity(DeltaTime, Friction, bFluid, BrakingDeceleration);
		return;
	}
	if (!HasValidData() || DeltaTime < MIN_TICK_TIME || HasAnimRootMotion() ||
		(CharacterOwner->GetLocalRole() == ROLE_SimulatedProxy && !bWasSimulatingRootMotion))
	{
		return;
	}

	// Use the same acceleration that CMC saves and replays, including partial stick input.
	const float FullInput = GetMaxAcceleration();
	const FVector Input = FullInput > UE_SMALL_NUMBER && !IsHeldInPlace() ? Acceleration / FullInput : FVector::ZeroVector;
	Velocity = IsFalling() ? Motion.AirStep(Velocity, Input, DeltaTime)
		: Motion.GroundStep(Velocity, Input, GetMaxSpeed(), DeltaTime);
}

FVector UClassicMovementComponent::GetFallingLateralAcceleration(float DeltaTime)
{
	if (!bUseClassicMovement || HasCustomGravity() || bHasRequestedVelocity)
	{
		return Super::GetFallingLateralAcceleration(DeltaTime);
	}
	// AirStep controls steering strength, so do not first scale input by stock AirControl.
	return FVector(Acceleration.X, Acceleration.Y, 0);
}

bool UClassicMovementComponent::DoJump(bool bReplayingMoves, float DeltaTime)
{
	if (!bUseClassicMovement)
	{
		return Super::DoJump(bReplayingMoves, DeltaTime);
	}
	if (Motion.JumpSpeed <= 0.f || IsHeldInPlace() || IsProne() || WantsProne() || WantsCrouch())
	{
		return false;
	}
	// Leave jump count, plane constraints, base velocity and movement mode changes to CMC.
	TGuardValue<float> JumpOverride(JumpZVelocity, Motion.JumpSpeed);
	return Super::DoJump(bReplayingMoves, DeltaTime);
}

float UClassicMovementComponent::GetMaxJumpHeight() const
{
	if (!bUseClassicMovement)
	{
		return Super::GetMaxJumpHeight();
	}
	const float Gravity = GetGravityZ();
	return Gravity < -UE_KINDA_SMALL_NUMBER ? FMath::Square(FMath::Max(0.f, Motion.JumpSpeed)) / (-2.f * Gravity) : 0.f;
}

void UClassicMovementComponent::SetPostLandedPhysics(const FHitResult& Hit)
{
	Super::SetPostLandedPhysics(Hit);
	// Charge the landing once, after impact and before the remaining walking substep.
	if (bUseClassicMovement && IsMovingOnGround() && !HasCustomGravity())
	{
		Velocity = Motion.Land(Velocity);
	}
}
