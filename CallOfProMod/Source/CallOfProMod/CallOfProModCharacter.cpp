// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#include "CallOfProModCharacter.h"
#include "Animation/AnimInstance.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "Equipment/PracticeEquipment.h"
#include "Match/SearchDestroyCombat.h"
#include "Equipment/FieldBlast.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldWeapons.h"
#include "Match/SearchDestroyState.h"
#include "GameFramework/PlayerController.h"
#include "InputMappingContext.h"
#include "InputAction.h"
#include "Movement/ClassicMovementComponent.h"
#include "Movement/ClassicPose.h"
#include "InputActionValue.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "CallOfProMod.h"
#include "UI/ProModHUD.h"

ACallOfProModCharacter::ACallOfProModCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer
		.SetDefaultSubobjectClass<UClassicMovementComponent>(ACharacter::CharacterMovementComponentName)
		.SetDefaultSubobjectClass<UClassicPoseMesh>(ACharacter::MeshComponentName))
{
	// Set size for collision capsule
	GetCapsuleComponent()->InitCapsuleSize(55.f, 96.0f);
	CreateDefaultSubobject<USearchDestroyCombat>(TEXT("MatchCombat"));
	CreateDefaultSubobject<UFieldGrenadeComponent>(TEXT("FieldGrenades"));

	// Create the first person mesh that will be viewed only by this character's owner
	FirstPersonMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("First Person Mesh"));

	FirstPersonMesh->SetupAttachment(GetMesh());
	FirstPersonMesh->SetOnlyOwnerSee(true);
	FirstPersonMesh->FirstPersonPrimitiveType = EFirstPersonPrimitiveType::FirstPerson;
	FirstPersonMesh->SetCollisionProfileName(FName("NoCollision"));
	// Hidden in matches and never drawn for other players. CalcCamera does not read its head bone.
	FirstPersonMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;

	// Create the Camera Component
	FirstPersonCameraComponent = CreateDefaultSubobject<UCameraComponent>(TEXT("First Person Camera"));
	FirstPersonCameraComponent->SetupAttachment(FirstPersonMesh, FName("head"));
	FirstPersonCameraComponent->SetRelativeLocationAndRotation(FVector(-2.8f, 5.89f, 0.0f), FRotator(0.0f, 90.0f, -90.0f));
	FirstPersonCameraComponent->bUsePawnControlRotation = true;
	FirstPersonCameraComponent->bEnableFirstPersonFieldOfView = true;
	FirstPersonCameraComponent->bEnableFirstPersonScale = true;
	FirstPersonCameraComponent->FirstPersonFieldOfView = 70.0f;
	FirstPersonCameraComponent->FirstPersonScale = 0.6f;

	// configure the character comps
	GetMesh()->SetOwnerNoSee(true);
	GetMesh()->FirstPersonPrimitiveType = EFirstPersonPrimitiveType::WorldSpaceRepresentation;

	GetCapsuleComponent()->SetCapsuleSize(34.0f, 96.0f);

	// Configure character movement
	GetCharacterMovement()->BrakingDecelerationFalling = 1500.0f;
	GetCharacterMovement()->AirControl = 0.5f;
	GetClassicMovement()->ConfigureClassicMovement(true);
}

UClassicMovementComponent* ACallOfProModCharacter::GetClassicMovement() const
{
	return CastChecked<UClassicMovementComponent>(GetCharacterMovement());
}

bool ACallOfProModCharacter::HasLocalPlayer() const
{
	const auto* Player = Cast<APlayerController>(Controller);
	return Player && Player->IsLocalController();
}

void ACallOfProModCharacter::UseTemplateMovement()
{
	GetClassicMovement()->ConfigureClassicMovement(false);
	// The template camera and weapons follow this pose directly.
	FirstPersonMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPose;
}

void ACallOfProModCharacter::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	// Reapply capsule policy after the existing Blueprint has loaded its component defaults.
	UClassicMovementComponent* Movement = GetClassicMovement();
	Movement->ConfigureClassicMovement(Movement->bUseClassicMovement);
	CurrentEyeHeight = TargetEyeHeight();
}

void ACallOfProModCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	// Set up action bindings
	if (UEnhancedInputComponent* EnhancedInputComponent = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		// Jumping
		EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Started, this, &ACallOfProModCharacter::DoJumpStart);
		EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACallOfProModCharacter::DoJumpEnd);
		if (GetClassicMovement()->bUseClassicMovement)
		{
			EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Canceled, this, &ACallOfProModCharacter::DoJumpEnd);
			BindMovementKeys(*EnhancedInputComponent);
		}

		// Moving
		EnhancedInputComponent->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ACallOfProModCharacter::MoveInput);

		// Looking/Aiming
		EnhancedInputComponent->BindAction(LookAction, ETriggerEvent::Triggered, this, &ACallOfProModCharacter::LookInput);
		EnhancedInputComponent->BindAction(MouseLookAction, ETriggerEvent::Triggered, this, &ACallOfProModCharacter::MouseLookInput);
	}
	else
	{
		UE_LOG(LogCallOfProMod, Error, TEXT("'%s' Failed to find an Enhanced Input Component! This template is built to use the Enhanced Input system. If you intend to use the legacy system, then you will need to update this C++ file."), *GetNameSafe(this));
	}
}


void ACallOfProModCharacter::BindMovementKeys(UEnhancedInputComponent& Input)
{
	UnbindMovementKeys();
	const auto* Player = Cast<APlayerController>(Controller);
	if (!Player)
	{
		return;
	}
	MovementSubsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(Player->GetLocalPlayer());
	if (!MovementSubsystem.IsValid())
	{
		return;
	}

	// Scope this additional context to the possessed pawn. Keep the template IMCs intact.
	MovementContext = NewObject<UInputMappingContext>(this);
	auto Map = [this](const FKey& Key)
	{
		UInputAction* Action = NewObject<UInputAction>(MovementContext);
		Action->ValueType = EInputActionValueType::Boolean;
		MovementContext->MapKey(Action, Key);
		return Action;
	};
	const UInputAction* Sprint = Map(EKeys::LeftShift);
	const UInputAction* Left = Map(EKeys::Q);
	const UInputAction* Right = Map(EKeys::E);
	Input.BindAction(Map(EKeys::C), ETriggerEvent::Started, this, &ACallOfProModCharacter::ToggleLowStance, false);
	Input.BindAction(Map(EKeys::X), ETriggerEvent::Started, this, &ACallOfProModCharacter::ToggleLowStance, true);
	for (const ETriggerEvent Event : { ETriggerEvent::Started, ETriggerEvent::Completed, ETriggerEvent::Canceled })
	{
		const bool bPressed = Event == ETriggerEvent::Started;
		Input.BindAction(Sprint, Event, this, &ACallOfProModCharacter::HoldSprint, bPressed);
		Input.BindAction(Left, Event, this, &ACallOfProModCharacter::HoldLean, true, bPressed);
		Input.BindAction(Right, Event, this, &ACallOfProModCharacter::HoldLean, false, bPressed);
	}
	MovementSubsystem->AddMappingContext(MovementContext, 1);
}

void ACallOfProModCharacter::ReleaseMovementKeys()
{
	if (GetClassicMovement()->bUseClassicMovement)
	{
		HoldSprint(false);
		bLeftHeld = bRightHeld = false;
		GetClassicMovement()->SetLeanInput(0);
		StopJumping();
	}
}

void ACallOfProModCharacter::UnbindMovementKeys()
{
	if (MovementSubsystem.IsValid() && MovementContext)
	{
		MovementSubsystem->RemoveMappingContext(MovementContext);
	}
	MovementSubsystem.Reset();
	MovementContext = nullptr;
}

void ACallOfProModCharacter::DestroyPlayerInputComponent()
{
	ReleaseMovementKeys();
	UnbindMovementKeys();
	Super::DestroyPlayerInputComponent();
}

void ACallOfProModCharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	UnbindMovementKeys();
	Super::EndPlay(EndPlayReason);
}

void ACallOfProModCharacter::HoldSprint(bool bPressed)
{
	GetClassicMovement()->SetSprintHeld(bPressed);
}

void ACallOfProModCharacter::HoldLean(bool bLeft, bool bPressed)
{
	(bLeft ? bLeftHeld : bRightHeld) = bPressed;
	GetClassicMovement()->SetLeanInput(int8(bRightHeld) - int8(bLeftHeld));
}

void ACallOfProModCharacter::ToggleLowStance(bool bProne)
{
	UClassicMovementComponent* Movement = GetClassicMovement();
	Movement->SetLowStance(!bProne && !Movement->WantsCrouch(), bProne && !Movement->WantsProne());
}

void ACallOfProModCharacter::MoveInput(const FInputActionValue& Value)
{
	// get the Vector2D move axis
	FVector2D MovementVector = Value.Get<FVector2D>();

	// pass the axis values to the move input
	DoMove(MovementVector.X, MovementVector.Y);

}

void ACallOfProModCharacter::LookInput(const FInputActionValue& Value)
{
	// get the Vector2D look axis
	FVector2D LookAxisVector = Value.Get<FVector2D>();

	// pass the axis values to the aim input
	DoAim(LookAxisVector.X, LookAxisVector.Y);

}

void ACallOfProModCharacter::MouseLookInput(const FInputActionValue& Value)
{
	const auto* Player = Cast<APlayerController>(Controller);
	const auto* Display = Player ? Cast<AProModHUD>(Player->GetHUD()) : nullptr;
	if (!Display)
	{
		LookInput(Value);
		return;
	}

	// Mouse samples are deltas. Only scale them once, independent of frame time and gamepad look.
	const auto& Settings = Display->GetDesktopControls();
	// The controller already maps the player's aim binding to the canonical button.
	const auto AimGain = [&Settings](int32 Slot, bool bProMod)
	{
		return Settings.AimGain(FieldTuning::HasScope(Slot), FieldTuning::Spec(Slot, bProMod).Zoom);
	};
	float Multiplier = Player->IsInputKeyDown(EKeys::RightMouseButton) ? Settings.AimGain(false, 1.f) : 1.f;
	// Field consumes the button itself and blends the sights over time.
	if (const auto* Match = GetWorld()->GetGameState<ASearchDestroyGameState>())
	{
		const auto* Combat = FindComponentByClass<USearchDestroyCombat>();
		Multiplier = FMath::Lerp(1.f, AimGain(Combat->GetWeaponIndex(), Match->bProMod), Combat->GetAim());
	}
	else if (Display->IsFieldRange())
	{
		if (const auto* Gear = Player->FindComponentByClass<UPracticeEquipment>())
		{
			Multiplier = FMath::Lerp(1.f, AimGain(Gear->GetEquippedIndex(), false), Gear->GetCombat().Aim);
		}
	}
	const float Gain = .01f * Settings.Sensitivity * Multiplier;
	const FVector2D Delta = Value.Get<FVector2D>() * Gain;
	DoAim(Delta.X, Settings.bInvertY ? -Delta.Y : Delta.Y);
}

void ACallOfProModCharacter::DoAim(float Yaw, float Pitch)
{
	if (GetController())
	{
		// pass the rotation inputs
		AddControllerYawInput(Yaw);
		AddControllerPitchInput(Pitch);
	}
}

void ACallOfProModCharacter::DoMove(float Right, float Forward)
{
	if (GetController())
	{
		// pass the move inputs
		AddMovementInput(GetActorRightVector(), Right);
		AddMovementInput(GetActorForwardVector(), Forward);
	}
}

void ACallOfProModCharacter::DoJumpStart()
{
	UClassicMovementComponent* Movement = GetClassicMovement();
	if (Movement->bUseClassicMovement && (Movement->IsCrouching() || Movement->WantsCrouch() || Movement->WantsProne()))
	{
		Movement->SetLowStance(false, false);
		return;
	}

	// pass Jump to the character
	Jump();
}

void ACallOfProModCharacter::DoJumpEnd()
{
	// pass StopJumping to the character
	StopJumping();
}

float ACallOfProModCharacter::TargetEyeHeight() const
{
	const UClassicMovementComponent* Movement = GetClassicMovement();
	return Movement->IsProne() ? ProneEyeHeight : Movement->IsCrouching() || Movement->IsDucking() ? CrouchEyeHeight : StandingEyeHeight;
}

FVector ACallOfProModCharacter::ResolveView(float Height, float Lean, float& AllowedLean) const
{
	// Sweep up, then sideways. A diagonal sweep alone can miss the edge of a corner at eye level.
	const FVector Center = GetActorLocation();
	const float Scale = GetCapsuleComponent()->GetShapeScale();
	const float Offset = Height * Scale - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(ClassicView), false, this);
	const FCollisionShape Probe = FCollisionShape::MakeSphere(14.f);
	auto Clearance = [&](const FVector& Start, const FVector& End)
	{
		float Fraction = 1.f;
		for (const auto Channel : { ECC_Camera, ECC_Pawn })
		{
			FHitResult Hit;
			if (GetWorld()->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, Channel, Probe, Params))
			{
				Fraction = FMath::Min(Fraction, Hit.Time);
			}
		}
		return Fraction;
	};
	const FVector Up(0, 0, Offset);
	const FVector Eye = Center + Up * Clearance(Center, Center + Up);
	AllowedLean = Lean;
	if (FMath::IsNearlyZero(Lean))
	{
		return Eye;
	}
	const FVector Side = GetActorRightVector() * LeanDistance * Scale;
	AllowedLean *= Clearance(Eye, Eye + Side * Lean);
	return Eye + Side * AllowedLean;
}

FVector ACallOfProModCharacter::GetPawnViewLocation() const
{
	if (!GetClassicMovement()->bUseClassicMovement || !GetWorld())
	{
		return Super::GetPawnViewLocation();
	}
	float AllowedLean;
	return ResolveView(TargetEyeHeight(), GetClassicMovement()->GetLeanDirection(), AllowedLean);
}

void ACallOfProModCharacter::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
	Super::CalcCamera(DeltaTime, OutResult);
	if (!GetClassicMovement()->bUseClassicMovement)
	{
		return;
	}

	// Smooth relative to the feet so the jump arc remains immediate and capsule resizing never jolts the view.
	const float Alpha = 1.f - FMath::Exp(-ViewResponse * FMath::Max(0.f, DeltaTime));
	// A watching teammate looks through these eyes. The camera component only follows a local controller.
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bStillWatched = WatchedAt >= 0. && Now - WatchedAt < .25;
	const bool bWatched = !HasLocalPlayer() && (GetPlayerState() || bStillWatched);
	if (bWatched)
	{
		if (GetPlayerState())
		{
			const FRotator Aim = GetBaseAimRotation().GetNormalized();
			const FRotator Wanted(FMath::Clamp(Aim.Pitch, -89., 89.), Aim.Yaw, 0.);
			WatchedView = bStillWatched ? WatchedView + (Wanted - WatchedView).GetNormalized() * Alpha : Wanted;
		}
		if (!bStillWatched)
		{
			CurrentEyeHeight = TargetEyeHeight();
			CurrentLean = GetClassicMovement()->GetLeanDirection();
		}
		WatchedAt = Now;
		OutResult.Rotation = WatchedView;
	}
	CurrentEyeHeight = FMath::Lerp(CurrentEyeHeight, TargetEyeHeight(), Alpha);
	CurrentLean = FMath::Lerp(CurrentLean, float(GetClassicMovement()->GetLeanDirection()), Alpha);
	float AllowedLean;
	OutResult.Location = ResolveView(CurrentEyeHeight, CurrentLean, AllowedLean);
	OutResult.Rotation.Roll = AllowedLean * LeanRoll;
	// The engine smooths remote pawns by moving their mesh inside the capsule.
	if (bWatched) OutResult.Location += GetActorQuat().RotateVector(GetMesh()->GetRelativeLocation() - GetBaseTranslationOffset());
	const bool bOwnView = HasLocalPlayer();
	if (bOwnView || bWatched) AFieldBlast::ShakeView(*GetWorld(), OutResult);
	if (bOwnView)
	{
		if (const auto* GS = GetWorld()->GetGameState<ASearchDestroyGameState>()) GS->ApplyCaseCamera(OutResult);
	}
}
