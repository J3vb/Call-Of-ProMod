#include "Movement/ClassicMovementComponent.h"

#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Match/SearchDestroyState.h"

bool UClassicMovementComponent::IsHeldInPlace() const
{
	const auto* State = GetWorld() ? GetWorld()->GetGameState<ASearchDestroyGameState>() : nullptr;
	return State && State->IsFrozen();
}

bool UClassicMovementComponent::UsesMatchMotion() const
{
	const auto* State = bUseClassicMovement && GetWorld() ? GetWorld()->GetGameState<ASearchDestroyGameState>() : nullptr;
	return State && State->bProMod;
}

MatchMotion::EStance UClassicMovementComponent::MatchStance() const
{
	return IsProne() ? MatchMotion::EStance::Prone : IsCrouching() ? MatchMotion::EStance::Crouch : MatchMotion::EStance::Stand;
}

double UClassicMovementComponent::GetWalkSpeed() const
{
	return UsesMatchMotion() ? MatchMotion::WalkSpeed * ClassPace : Motion.WalkSpeed;
}

double UClassicMovementComponent::GetDrop() const
{
	return FMath::Max(0., FallTop - UpdatedComponent->GetComponentLocation().Z);
}

void UClassicMovementComponent::OnMovementModeChanged(EMovementMode PreviousMode, uint8 PreviousCustomMode)
{
	Super::OnMovementModeChanged(PreviousMode, PreviousCustomMode);
	// A jump right after landing leaves the ground before the next update measures the height.
	if (IsFalling() && UpdatedComponent) FallTop = UpdatedComponent->GetComponentLocation().Z;
}

float UClassicMovementComponent::GetGravityZ() const
{
	return UsesMatchMotion() ? -float(MatchMotion::Gravity) * GravityScale : Super::GetGravityZ();
}

FVector UClassicMovementComponent::ScaleInputAcceleration(const FVector& InputAcceleration) const
{
	// The round starts earlier on the server. Keys held until then must not move the player there first.
	if (IsHeldInPlace()) return FVector::ZeroVector;
	return Super::ScaleInputAcceleration(InputAcceleration) * (UsesMatchMotion() ? AimPace : 1.f);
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
	if (UsesMatchMotion()) return IsMovingOnGround() && !IsHeldInPlace() && Stamina.bSprinting;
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
	if (UsesMatchMotion() && (IsFalling() || IsMovingOnGround()))
	{
		const FVector Forward = MoveFacing();
		const bool bProxy = CharacterOwner && CharacterOwner->GetLocalRole() == ROLE_SimulatedProxy;
		return float(MatchMotion::Speed(bProxy ? Forward : Acceleration, Forward, MatchStance(), IsSprinting()) * ClassPace);
	}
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
	if (UsesMatchMotion())
	{
		const FVector Wish = Input.GetClampedToMaxSize2D(1.) * GetMaxSpeed();
		Velocity = IsFalling() ? MatchMotion::AirStep(Velocity, Wish, DeltaTime)
			: MatchMotion::GroundStep(Velocity, Wish, MatchStance(), Stamina.Heavy, DeltaTime);
		return;
	}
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
	const bool bMatch = UsesMatchMotion();
	TGuardValue<float> JumpOverride(JumpZVelocity, bMatch ? float(MatchMotion::JumpSpeed(Stamina.Heavy)) : Motion.JumpSpeed);
	if (!Super::DoJump(bReplayingMoves, DeltaTime)) return false;
	if (bMatch)
	{
		Stamina.bJumped = true;
		EndSprint();
	}
	return true;
}

float UClassicMovementComponent::GetMaxJumpHeight() const
{
	if (!bUseClassicMovement)
	{
		return Super::GetMaxJumpHeight();
	}
	const float Gravity = GetGravityZ();
	const float Speed = UsesMatchMotion() ? float(MatchMotion::JumpSpeed(Stamina.Heavy)) : FMath::Max(0.f, Motion.JumpSpeed);
	return Gravity < -UE_KINDA_SMALL_NUMBER ? FMath::Square(Speed) / (-2.f * Gravity) : 0.f;
}

void UClassicMovementComponent::SetPostLandedPhysics(const FHitResult& Hit)
{
	Super::SetPostLandedPhysics(Hit);
	// Charge the landing once, after impact and before the remaining walking substep.
	if (bUseClassicMovement && IsMovingOnGround() && !HasCustomGravity())
	{
		Velocity = UsesMatchMotion() ? MatchMotion::Land(Stamina, Velocity) : Motion.Land(Velocity);
	}
}
