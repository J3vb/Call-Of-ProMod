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
	FInputKeyEventArgs Routed = Params;
	if (AProModHUD* Display = Cast<AProModHUD>(GetHUD()))
	{
		// Route both edges through the same map before HUD, equipment and Enhanced Input.
		// Menu navigation and binding capture always receive the actual physical button.
		if (Display->GetPage() == ProMod::EFrontPage::Play &&
			Params.Event != IE_Axis && !Params.IsGamepad() && !Params.bIsTouchEvent)
		{
			if (!Display->GetDesktopControls().Route(Routed.Key)) return true;
			if (Routed.Event == IE_DoubleClick) Routed.Event = IE_Pressed;
		}
		if (Display->HandleInput(Routed))
		{
			return true;
		}
	}
	if (auto* Gear = FindComponentByClass<UPracticeEquipment>())
	{
		if (Gear->HandleFieldInput(Routed.Key, Routed.Event)) return true;
	}
	return Super::InputKey(Routed);
}

void ACallOfProModPlayerController::FlushPressedKeys()
{
	Super::FlushPressedKeys();
	if (auto* Gear = FindComponentByClass<UPracticeEquipment>()) Gear->CancelInput();
	if (AProModHUD* Display = Cast<AProModHUD>(GetHUD()))
	{
		Display->ReleaseBoard();
		Display->CancelSettingInput();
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
