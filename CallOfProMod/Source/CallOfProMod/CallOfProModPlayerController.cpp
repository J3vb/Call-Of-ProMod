// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.


#include "CallOfProModPlayerController.h"
#include "CallOfProModCharacter.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "InputMappingContext.h"
#include "Input/DigitRow.h"
#include "CallOfProModCameraManager.h"
#include "Blueprint/UserWidget.h"
#include "CallOfProMod.h"
#include "Widgets/Input/SVirtualJoystick.h"
#include "UI/ProModHUD.h"
#include "Equipment/PracticeEquipment.h"
#include "Engine/World.h"
#include "Match/SearchDestroyState.h"
#include "Replays/Killcam.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyCombat.h"
#include "Servers/ProModLanServers.h"
#include "Engine/GameInstance.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldFeedback.h"

ACallOfProModPlayerController::ACallOfProModPlayerController()
{
	// set the player camera manager class
	PlayerCameraManagerClass = ACallOfProModCameraManager::StaticClass();
	CreateDefaultSubobject<UPracticeEquipment>(TEXT("PracticeEquipment"));
}

bool ACallOfProModPlayerController::InputKey(const FInputKeyEventArgs& Params)
{
	FInputKeyEventArgs Routed = Params;
	const bool bDesktopKey = Params.Event != IE_Axis && !Params.IsGamepad() && !Params.bIsTouchEvent;
	if (bDesktopKey) Routed.Key = ProMod::FDigitRow::Normalize(Routed.Key);
	if (AProModHUD* Display = Cast<AProModHUD>(GetHUD()))
	{
		// Route both edges through the same map before HUD, equipment and Enhanced Input.
		// Menu navigation and binding capture always receive the actual physical button.
		if (Display->GetPage() == ProMod::EFrontPage::Play && bDesktopKey)
		{
			if (!Display->GetDesktopControls().Route(Routed.Key)) return true;
			if (Routed.Event == IE_DoubleClick) Routed.Event = IE_Pressed;
		}
		if (Display->HandleInput(Routed))
		{
			return true;
		}
	}
	if (auto* Killcam = UKillcam::Showing(this);
		Killcam && Routed.Event == IE_Pressed && (Routed.Key == EKeys::SpaceBar || Routed.Key == EKeys::Gamepad_FaceButton_Bottom))
	{
		Killcam->Skip();
		return true;
	}
	if (APawn* Controlled = GetPawn(); Controlled && (Routed.Key == EKeys::Four || Routed.Key == EKeys::Five))
	{
		if (auto* GearSlot = Controlled->FindComponentByClass<UFieldGrenadeComponent>())
		{
			if (GearSlot->HandleInput(Routed.Key, Routed.Event)) return true;
		}
	}
	if (const auto* GS = GetWorld()->GetGameState<ASearchDestroyGameState>())
	{
		// Never pass practice equipment shortcuts to the template pawn during a match.
		if (Routed.Key == EKeys::Three || Routed.Key == EKeys::B || Routed.Key == EKeys::Gamepad_DPad_Down) return true;
		const bool bDrop = Routed.Key == EKeys::G || Routed.Key == EKeys::Gamepad_FaceButton_Top;
		// The same key marks a player ready, also in a mode without a case.
		if ((GS->Mode == EFieldMode::SearchDestroy || (GS->bPaused && !bDrop)) &&
			(bDrop || Routed.Key == EKeys::F || Routed.Key == EKeys::Gamepad_FaceButton_Left))
		{
			if (Routed.Event == IE_Pressed || (!bDrop && Routed.Event == IE_Released))
			{
				if (!bDrop) bUsingCase = Routed.Event == IE_Pressed;
				ServerObjective(GS->Snapshot().Round, ++ObjectiveSequence, Routed.Event == IE_Pressed, bDrop);
			}
			return true;
		}
		if (APawn* Controlled = GetPawn())
		{
			if (auto* Combat = Controlled->FindComponentByClass<USearchDestroyCombat>())
			{
				if (Combat->HandleInput(Routed.Key, Routed.Event)) return true;
			}
		}
	}
	else if (auto* Gear = FindComponentByClass<UPracticeEquipment>())
	{
		if (Gear->HandleFieldInput(Routed.Key, Routed.Event)) return true;
	}
	return Super::InputKey(Routed);
}

void ACallOfProModPlayerController::PreInitializeComponents()
{
	Super::PreInitializeComponents();
	if (GetWorld()->GetGameState<ASearchDestroyGameState>())
	{
		if (auto* Gear = FindComponentByClass<UPracticeEquipment>()) Gear->DestroyComponent();
	}
}

void ACallOfProModPlayerController::PlayerTick(float DeltaSeconds)
{
	Super::PlayerTick(DeltaSeconds);
	if (IsLocalPlayerController()) FieldFeedback::UpdateBreath(*this, InjuryVoice, NextBreath);
	// The server names the teammate to watch only once. Ask again while the view is still on nobody.
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (IsLocalPlayerController() && GetNetMode() == NM_Client && !GetPawn() && Now >= NextViewCheck &&
		GetWorld()->GetGameState<ASearchDestroyGameState>() && !Cast<APawn>(GetViewTarget()))
	{
		NextViewCheck = Now + .25;
		ServerVerifyViewTarget();
	}
	if (IsLocalPlayerController() && FApp::CanEverRender())
	{
		if (auto* GS = GetWorld()->GetGameState<ASearchDestroyGameState>()) GS->UpdateCasePresentation(*this);
	}
}

void ACallOfProModPlayerController::AutoManageActiveCameraTarget(AActor* SuggestedTarget)
{
	// After a death the lost pawn can arrive later than the teammate to watch. It must not take that view away.
	const auto* Watched = Cast<APawn>(GetViewTarget());
	if (GetNetMode() == NM_Client && SuggestedTarget == this && Watched && Watched->GetPlayerState() &&
		Watched->GetPlayerState() != PlayerState && GetWorld()->GetGameState<ASearchDestroyGameState>()) return;
	Super::AutoManageActiveCameraTarget(SuggestedTarget);
}

void ACallOfProModPlayerController::ClientWasKicked_Implementation(const FText& KickReason)
{
	// The connection closes next. Never show text supplied by the host.
	if (auto* Servers = GetGameInstance()->GetSubsystem<UProModLanServers>()) Servers->NoteRemoval();
}

void ACallOfProModPlayerController::PawnLeavingGame()
{
	// Logout can run after the pawn is gone. Preserve the authoritative drop point.
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>())
	{
		Mode->Eliminate(GetPawn(), nullptr);
	}
	Super::PawnLeavingGame();
}

void ACallOfProModPlayerController::ServerObjective_Implementation(uint32 Round, uint32 Sequence, bool bPressed, bool bDrop)
{
	if (Sequence <= LastRequest) return;
	LastRequest = Sequence;
	const double Now = GetWorld()->GetTimeSeconds();
	if (bPressed && Now < NextPress) return;
	if (bPressed) NextPress = Now + .05;
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>())
	{
		Mode->Objective(this, Round, bPressed, bDrop);
	}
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
		if (bUsingCase)
		{
			bUsingCase = false;
			if (const auto* GS = GetWorld()->GetGameState<ASearchDestroyGameState>())
			{
				ServerObjective(GS->Snapshot().Round, ++ObjectiveSequence, false, false);
			}
		}
		if (auto* Combat = ControlledPawn->FindComponentByClass<USearchDestroyCombat>()) Combat->CancelInput();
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
