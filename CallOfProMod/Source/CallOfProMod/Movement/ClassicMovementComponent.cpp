#include "Movement/ClassicMovementComponent.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Net/UnrealNetwork.h"

namespace ClassicRequest
{
	constexpr uint8 Sprint = FSavedMove_Character::FLAG_Custom_0;
	constexpr uint8 Prone = FSavedMove_Character::FLAG_Custom_1;
	constexpr uint8 LeanLeft = FSavedMove_Character::FLAG_Custom_2;
	constexpr uint8 LeanRight = FSavedMove_Character::FLAG_Custom_3;
	constexpr uint8 LeanMask = LeanLeft | LeanRight;

	constexpr float CrouchHalfHeight = 58.f;
	constexpr float ProneHalfHeight = 36.f;
}

class FClassicSavedMove final : public FSavedMove_Character
{
	uint8 Requests = 0;
	MatchMotion::FStamina Stamina;
	FClassicMantle Mantle;

	static UClassicMovementComponent& Movement(const ACharacter* Character)
	{
		return *CastChecked<UClassicMovementComponent>(Character->GetCharacterMovement());
	}

public:
	virtual void Clear() override
	{
		FSavedMove_Character::Clear();
		Requests = 0;
		Stamina = {};
		Mantle = {};
	}

	virtual void SetMoveFor(ACharacter* Character, float MoveDelta, const FVector& NewAccel,
		FNetworkPredictionData_Client_Character& ClientData) override
	{
		FSavedMove_Character::SetMoveFor(Character, MoveDelta, NewAccel, ClientData);
		if (Movement(Character).IsHeldInPlace()) bPressedJump = false;
		Requests = Movement(Character).RequestFlags;
		Stamina = Movement(Character).Stamina;
		Mantle = Movement(Character).Mantle;
	}

	virtual void PrepMoveFor(ACharacter* Character) override
	{
		FSavedMove_Character::PrepMoveFor(Character);
		Movement(Character).Stamina = Stamina;
		Movement(Character).RestoreMantle(Mantle);
	}

	virtual bool CanCombineWith(const FSavedMovePtr& NewMove, ACharacter* Character, float MaxDelta) const override
	{
		// The body changes size halfway through a window.
		return Mantle.bLow == static_cast<const FClassicSavedMove*>(NewMove.Get())->Mantle.bLow &&
			FSavedMove_Character::CanCombineWith(NewMove, Character, MaxDelta);
	}

	virtual void CombineWith(const FSavedMove_Character* OldMove, ACharacter* Character, APlayerController* PC,
		const FVector& OldStartLocation) override
	{
		FSavedMove_Character::CombineWith(OldMove, Character, PC, OldStartLocation);
		// The combined move starts again where the old one did.
		Stamina = static_cast<const FClassicSavedMove*>(OldMove)->Stamina;
		Mantle = static_cast<const FClassicSavedMove*>(OldMove)->Mantle;
		Movement(Character).Stamina = Stamina;
		Movement(Character).Mantle = Mantle;
	}

	// UE compares compressed flags when combining moves and decodes them again on replay.
	virtual uint8 GetCompressedFlags() const override
	{
		return FSavedMove_Character::GetCompressedFlags() | Requests;
	}
};

class FClassicPredictionData final : public FNetworkPredictionData_Client_Character
{
public:
	using FNetworkPredictionData_Client_Character::FNetworkPredictionData_Client_Character;

	virtual FSavedMovePtr AllocateNewMove() override
	{
		return MakeShared<FClassicSavedMove>();
	}
};

UClassicMovementComponent::UClassicMovementComponent()
{
	SetIsReplicatedByDefault(true);
}

void UClassicMovementComponent::ConfigureClassicMovement(bool bEnabled)
{
	bUseClassicMovement = bEnabled;
	GetNavAgentPropertiesRef().bCanCrouch = bEnabled;
	SetCrouchedHalfHeight(bEnabled ? ClassicRequest::CrouchHalfHeight : 40.f);
	// Bound integration error during acceleration and allow a 125 ms network move.
	MaxSimulationTimeStep = bEnabled ? 1.f / 120.f : 0.05f;
	MaxSimulationIterations = bEnabled ? 16 : 8;
}

void UClassicMovementComponent::SetSprintHeld(bool bHeld)
{
	bSprintKey = bHeld;
	// One tap starts a ProMod sprint. The request ends together with that sprint.
	if (!bHeld && UsesMatchMotion()) return;
	RequestFlags = bHeld ? RequestFlags | ClassicRequest::Sprint : RequestFlags & ~ClassicRequest::Sprint;
}

void UClassicMovementComponent::EndSprint()
{
	if (!UsesMatchMotion() || !(RequestFlags & ClassicRequest::Sprint)) return;
	Stamina.bSprinting = false;
	Stamina.bSpent = true;
	// The server still needs to see the owner drop the request.
	if (CharacterOwner && CharacterOwner->IsLocallyControlled()) RequestFlags &= ~ClassicRequest::Sprint;
}

void UClassicMovementComponent::SetClassPace(float Scale)
{
	if (CharacterOwner && CharacterOwner->HasAuthority()) ClassPace = Scale;
}

void UClassicMovementComponent::SetLowStance(bool bCrouch, bool bProne)
{
	bWantsToCrouch = bCrouch || bProne;
	RequestFlags = bProne ? RequestFlags | ClassicRequest::Prone : RequestFlags & ~ClassicRequest::Prone;
}

void UClassicMovementComponent::SetLeanInput(int8 Direction)
{
	RequestFlags &= ~ClassicRequest::LeanMask;
	RequestFlags |= Direction < 0 ? ClassicRequest::LeanLeft : Direction > 0 ? ClassicRequest::LeanRight : 0;
}

bool UClassicMovementComponent::WantsSprint() const
{
	if (CharacterOwner && CharacterOwner->GetLocalRole() == ROLE_SimulatedProxy)
	{
		return bProxySprinting;
	}
	return bUseClassicMovement && (RequestFlags & ClassicRequest::Sprint) && !(RequestFlags & ClassicRequest::LeanMask);
}

bool UClassicMovementComponent::WantsCrouch() const
{
	return bWantsToCrouch && !WantsProne();
}

bool UClassicMovementComponent::WantsProne() const
{
	return bUseClassicMovement && bWantsToCrouch && (RequestFlags & ClassicRequest::Prone);
}

bool UClassicMovementComponent::IsProne() const
{
	return bProneActive && IsCrouching();
}

int8 UClassicMovementComponent::GetLeanDirection() const
{
	if (CharacterOwner && CharacterOwner->GetLocalRole() == ROLE_SimulatedProxy)
	{
		return ProxyLean;
	}
	if (!bUseClassicMovement || !IsMovingOnGround() || IsSprinting())
	{
		return 0;
	}
	return (RequestFlags & ClassicRequest::LeanRight ? 1 : 0) - (RequestFlags & ClassicRequest::LeanLeft ? 1 : 0);
}

void UClassicMovementComponent::UpdateCharacterStateBeforeMovement(float DeltaSeconds)
{
	Super::UpdateCharacterStateBeforeMovement(DeltaSeconds);
	// A climb that broke off in a window ends as an ordinary crouch.
	if (IsMovingOnGround()) Mantle.bLow = false;
	// UE handles standing <-> low. Changing between low poses also needs a capsule fit check.
	if (bUseClassicMovement && CharacterOwner->GetLocalRole() != ROLE_SimulatedProxy
		&& IsMovingOnGround() && IsCrouching() && bWantsToCrouch && WantsProne() != IsProne())
	{
		Crouch(false);
	}
	if (bUseClassicMovement && (IsMovingOnGround() || (IsFalling() && !HasAnimRootMotion())) && !IsCrouching() && !bWantsToCrouch
		&& CharacterOwner->GetLocalRole() != ROLE_SimulatedProxy && !HasCustomGravity() && !bHasRequestedVelocity)
	{
		TryMountLadder();
	}
	// The acceleration of this move is known here, not yet when the jump itself is checked.
	if (bUseClassicMovement && CharacterOwner->bPressedJump && IsFalling() && !IsCrouching() && !bWantsToCrouch
		&& CharacterOwner->GetLocalRole() != ROLE_SimulatedProxy && !IsHeldInPlace() && !HasCustomGravity()
		&& !bHasRequestedVelocity && !HasAnimRootMotion() && TryMantle())
	{
		Stamina.bJumped = false;
	}
	const double Height = UpdatedComponent->GetComponentLocation().Z;
	FallTop = IsFalling() ? FMath::Max(FallTop, Height) : Height;
	if (UsesMatchMotion() && CharacterOwner->GetLocalRole() != ROLE_SimulatedProxy)
	{
		const bool bAllowed = !IsHeldInPlace() && !bWantsToCrouch &&
			Motion.CanSprint(Acceleration, MoveFacing(), true, IsCrouching(), IsProne());
		MatchMotion::Advance(Stamina, WantsSprint(), bAllowed, IsMovingOnGround(), DeltaSeconds);
	}
}

void UClassicMovementComponent::Crouch(bool bClientSimulation)
{
	if (!bUseClassicMovement || !HasValidData())
	{
		Super::Crouch(bClientSimulation);
		return;
	}
	const bool bTargetProne = bClientSimulation ? bProneActive : WantsProne();
	// Keep the capsule and eye anchor stable in flight. The saved request survives to landing.
	if (!bClientSimulation && !IsMovingOnGround())
	{
		return;
	}
	const float PreviousHeight = GetCrouchedHalfHeight();
	const float TargetHeight = bTargetProne ? ClassicRequest::ProneHalfHeight : ClassicRequest::CrouchHalfHeight;
	SetCrouchedHalfHeight(TargetHeight);
	Super::Crouch(bClientSimulation);
	if (!bClientSimulation)
	{
		if (IsCrouching() && CharacterOwner->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() < TargetHeight - .1f &&
			StepAside(TargetHeight))
		{
			Super::Crouch(false);
		}
		if (IsCrouching() && FMath::IsNearlyEqual(CharacterOwner->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight(), TargetHeight))
		{
			bProneActive = bTargetProne;
		}
		else
		{
			// A ceiling blocked expansion from prone. Retry next movement update.
			SetCrouchedHalfHeight(PreviousHeight);
		}
	}
}

void UClassicMovementComponent::UnCrouch(bool bClientSimulation)
{
	if (bUseClassicMovement && !bClientSimulation && (IsFalling() || IsMantling()))
	{
		return;
	}
	Super::UnCrouch(bClientSimulation);
	if (bUseClassicMovement && !bClientSimulation && IsCrouching() && IsMovingOnGround())
	{
		const auto* Standing = CharacterOwner->GetClass()->GetDefaultObject<ACharacter>()->GetCapsuleComponent();
		if (StepAside(Standing->GetUnscaledCapsuleHalfHeight())) Super::UnCrouch(false);
	}
	if (bUseClassicMovement && !IsCrouching())
	{
		bProneActive = false;
		SetCrouchedHalfHeight(ClassicRequest::CrouchHalfHeight);
	}
}

bool UClassicMovementComponent::StepAside(float HalfHeight)
{
	// UE refuses to rise at the slightest overlap, so a body that rests against a wall can stay down.
	constexpr float Touch = 1.f;
	constexpr double Step = .5;
	const auto* Capsule = CharacterOwner->GetCapsuleComponent();
	const float Scale = Capsule->GetShapeScale();
	const float Radius = Capsule->GetScaledCapsuleRadius();
	const float Half = HalfHeight * Scale;
	const FVector Risen = UpdatedComponent->GetComponentLocation() +
		FVector(0., 0., Half - Capsule->GetScaledCapsuleHalfHeight());
	FCollisionQueryParams Params(SCENE_QUERY_STAT(ClassicRise), false, CharacterOwner);
	FCollisionResponseParams Response;
	InitCollisionParams(Params, Response);
	auto IsFree = [&](const FVector& At, float Size)
	{
		return !GetWorld()->OverlapBlockingTestByChannel(At, FQuat::Identity, UpdatedComponent->GetCollisionObjectType(),
			FCollisionShape::MakeCapsule(Size, Half), Params, Response);
	};
	// A ceiling, or anything deeper than a touch, still keeps the body down.
	if (HasCustomGravity() || !IsFree(Risen, Radius - Touch)) return false;
	for (int32 Way = 0; Way < 8; ++Way)
	{
		const FVector Offset = FRotator(0., 45. * Way, 0.).Vector() * Step;
		if (IsFree(Risen + Offset, Radius)) return MoveUpdatedComponent(Offset, UpdatedComponent->GetComponentQuat(), false);
	}
	return false;
}

bool UClassicMovementComponent::CanCrouchInCurrentState() const
{
	return Super::CanCrouchInCurrentState() || IsMantling();
}

bool UClassicMovementComponent::SetDuck(bool bLow, bool bKeepFeet)
{
	// The mode of a climb would keep the middle of the body in place instead of its feet.
	const bool bBase = bCrouchMaintainsBaseLocation;
	bCrouchMaintainsBaseLocation = bKeepFeet;
	SetCrouchedHalfHeight(ClassicRequest::CrouchHalfHeight);
	if (bLow) Super::Crouch(false);
	else Super::UnCrouch(false);
	bCrouchMaintainsBaseLocation = bBase;
	Mantle.bLow = bLow || IsCrouching();
	return IsCrouching() == bLow;
}

void UClassicMovementComponent::RestoreMantle(const FClassicMantle& Saved)
{
	// The corrected position is the middle of the body of that moment.
	if (Mantle.bLow != Saved.bLow) SetDuck(Saved.bLow, false);
	const bool bLow = Mantle.bLow;
	Mantle = Saved;
	Mantle.bLow = bLow;
}

void UClassicMovementComponent::OnRep_Prone()
{
	// bIsCrouched and this subobject may arrive in either order. The character
	// calls Crouch(true) itself when the low-stance bit arrives last.
	if (IsCrouching() && GetCrouchedHalfHeight() != (bProneActive ? ClassicRequest::ProneHalfHeight : ClassicRequest::CrouchHalfHeight))
	{
		// UE resets the proxy capsule to standing before a simulated crouch.
		// Smooth only the difference between the two low stances.
		const float PreviousHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		FNetworkPredictionData_Client_Character* ClientData = GetPredictionData_Client_Character();
		const FVector PreviousOffset = ClientData->MeshTranslationOffset;
		Crouch(true);
		const float NewHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		ClientData->MeshTranslationOffset = PreviousOffset + (PreviousHeight - NewHeight) * GetGravityDirection();
		ClientData->OriginalMeshTranslationOffset = ClientData->MeshTranslationOffset;
	}
}

void UClassicMovementComponent::UpdateCharacterStateAfterMovement(float DeltaSeconds)
{
	Super::UpdateCharacterStateAfterMovement(DeltaSeconds);
	// The moving player's own PC fills these too, because a demo recorded there reads them from this body.
	if (bUseClassicMovement && CharacterOwner->GetLocalRole() != ROLE_SimulatedProxy)
	{
		bProxySprinting = IsSprinting();
		ProxyLean = GetLeanDirection();
	}
	if (UsesMatchMotion() && CharacterOwner->IsLocallyControlled() && !CharacterOwner->bClientUpdating &&
		!bSprintKey && !Stamina.bSprinting)
	{
		RequestFlags &= ~ClassicRequest::Sprint;
	}
}

void UClassicMovementComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(UClassicMovementComponent, bProneActive, COND_SimulatedOnly);
	DOREPLIFETIME_CONDITION(UClassicMovementComponent, bProxySprinting, COND_SimulatedOnly);
	DOREPLIFETIME_CONDITION(UClassicMovementComponent, ProxyLean, COND_SimulatedOnly);
	DOREPLIFETIME_CONDITION(UClassicMovementComponent, ProxyMantleEdge, COND_SimulatedOnly);
	DOREPLIFETIME_CONDITION(UClassicMovementComponent, bProxyMantleOver, COND_SimulatedOnly);
	DOREPLIFETIME_CONDITION(UClassicMovementComponent, ClassPace, COND_OwnerOnly);
}

FNetworkPredictionData_Client* UClassicMovementComponent::GetPredictionData_Client() const
{
	if (bUseClassicMovement && !ClientPredictionData)
	{
		const_cast<UClassicMovementComponent*>(this)->ClientPredictionData = new FClassicPredictionData(*this);
	}
	return Super::GetPredictionData_Client();
}

void UClassicMovementComponent::UpdateFromCompressedFlags(uint8 Flags)
{
	Super::UpdateFromCompressedFlags(Flags);
	RequestFlags = Flags & (ClassicRequest::Sprint | ClassicRequest::Prone | ClassicRequest::LeanMask);
	if ((RequestFlags & ClassicRequest::LeanMask) == ClassicRequest::LeanMask)
	{
		RequestFlags &= ~ClassicRequest::LeanMask;
	}
}

bool UClassicMovementComponent::ClientUpdatePositionAfterServerUpdate()
{
	// As UE does for bWantsToCrouch, retain input sampled since the last saved move.
	const uint8 LiveRequests = RequestFlags;
	const bool bReplayed = Super::ClientUpdatePositionAfterServerUpdate();
	RequestFlags = LiveRequests;
	return bReplayed;
}
