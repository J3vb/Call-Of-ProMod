// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.


#include "CallOfProModPlayerController.h"
#include "CallOfProModCharacter.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "InputMappingContext.h"
#include "CallOfProModCameraManager.h"
#include "Blueprint/UserWidget.h"
#include "CallOfProMod.h"
#include "Widgets/Input/SVirtualJoystick.h"
#include "UI/ProModHUD.h"
#include "Equipment/PracticeEquipment.h"

ACallOfProModPlayerController::ACallOfProModPlayerController()
{
	// set the player camera manager class
	PlayerCameraManagerClass = ACallOfProModCameraManager::StaticClass();
	CreateDefaultSubobject<UPracticeEquipment>(TEXT("PracticeEquipment"));
}

bool ACallOfProModPlayerController::InputKey(const FInputKeyEventArgs& Params)
{
	if (AProModHUD* Display = Cast<AProModHUD>(GetHUD()))
	{
		if (Display->HandleInput(Params))
		{
			return true;
		}
	}
	return Super::InputKey(Params);
}

void ACallOfProModPlayerController::FlushPressedKeys()
{
	Super::FlushPressedKeys();
	if (AProModHUD* Display = Cast<AProModHUD>(GetHUD()))
	{
		Display->ReleaseBoard();
	}
	if (ACallOfProModCharacter* ControlledPawn = Cast<ACallOfProModCharacter>(GetPawn()))
	{
		ControlledPawn->ReleaseMovementKeys();
	}
}

void ACallOfProModPlayerController::BeginPlay()
{
	Super::BeginPlay();


	// only spawn touch controls on local player controllers
	if (IsLocalPlayerController() && ShouldUseTouchControls())
	{
		// spawn the mobile controls widget
		MobileControlsWidget = CreateWidget<UUserWidget>(this, MobileControlsWidgetClass);

		if (MobileControlsWidget)
		{
			// add the controls to the player screen
			MobileControlsWidget->AddToPlayerScreen(0);

		} else {

			UE_LOG(LogCallOfProMod, Error, TEXT("Could not spawn mobile controls widget."));

		}

	}
}

void ACallOfProModPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	// only add IMCs for local player controllers
	if (IsLocalPlayerController())
	{
		// Add Input Mapping Context
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
		{
			for (UInputMappingContext* CurrentContext : DefaultMappingContexts)
			{
				Subsystem->AddMappingContext(CurrentContext, 0);
			}

			// only add these IMCs if we're not using mobile touch input
			if (!ShouldUseTouchControls())
			{
				for (UInputMappingContext* CurrentContext : MobileExcludedMappingContexts)
				{
					Subsystem->AddMappingContext(CurrentContext, 0);
				}
			}
		}
	}

}

bool ACallOfProModPlayerController::ShouldUseTouchControls() const
{
	// are we on a mobile platform? Should we force touch?
	return SVirtualJoystick::ShouldDisplayTouchInterface() || bForceTouchControls;
}
