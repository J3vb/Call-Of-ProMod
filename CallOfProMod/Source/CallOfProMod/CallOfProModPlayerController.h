// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "CallOfProModPlayerController.generated.h"

class UInputMappingContext;
class UUserWidget;
#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
namespace CombatView { class FSession; }
#endif

/**
 *  Simple first person Player Controller
 *  Manages the input mapping context.
 *  Overrides the Player Camera Manager class.
 */
UCLASS(abstract, config="Game")
class CALLOFPROMOD_API ACallOfProModPlayerController : public APlayerController
{
	GENERATED_BODY()

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
	friend class FCallOfProModDesktopInputTest;
	friend class CombatView::FSession;
#endif

public:

	/** Constructor */
	ACallOfProModPlayerController();
	virtual bool InputKey(const FInputKeyEventArgs& Params) override;
	virtual void FlushPressedKeys() override;
	virtual void PreInitializeComponents() override;
	virtual void PawnLeavingGame() override;
	virtual void PlayerTick(float DeltaSeconds) override;
	virtual void AutoManageActiveCameraTarget(AActor* SuggestedTarget) override;
	virtual void ClientWasKicked_Implementation(const FText& KickReason) override;

private:
	UFUNCTION(Server, Reliable)
	void ServerObjective(uint32 Round, uint32 Sequence, bool bPressed, bool bDrop);

	uint32 ObjectiveSequence = 0;
	uint32 LastRequest = 0;
	double NextPress = 0.;
	bool bUsingCase = false;
	TWeakObjectPtr<UAudioComponent> InjuryVoice;
	double NextBreath = 0.;
	double NextViewCheck = 0.;

protected:

	/** Input Mapping Contexts */
	UPROPERTY(EditAnywhere, Category="Input|Input Mappings")
	TArray<UInputMappingContext*> DefaultMappingContexts;

	/** Input Mapping Contexts */
	UPROPERTY(EditAnywhere, Category="Input|Input Mappings")
	TArray<UInputMappingContext*> MobileExcludedMappingContexts;

	/** Mobile controls widget to spawn */
	UPROPERTY(EditAnywhere, Category="Input|Touch Controls")
	TSubclassOf<UUserWidget> MobileControlsWidgetClass;

	/** Pointer to the mobile controls widget */
	UPROPERTY()
	TObjectPtr<UUserWidget> MobileControlsWidget;

	/** If true, the player will use UMG touch controls even if not playing on mobile platforms */
	UPROPERTY(EditAnywhere, Config, Category = "Input|Touch Controls")
	bool bForceTouchControls = false;

	/** Gameplay initialization */
	virtual void BeginPlay() override;

	/** Input mapping context setup */
	virtual void SetupInputComponent() override;

	/** Returns true if the player should use UMG touch controls */
	bool ShouldUseTouchControls() const;
};
