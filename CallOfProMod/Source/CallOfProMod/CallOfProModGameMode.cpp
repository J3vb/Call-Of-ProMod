// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#include "CallOfProModGameMode.h"
#include "GameFramework/Controller.h"
#include "GameFramework/PlayerState.h"
#include "UI/ProModHUD.h"
#include "UI/PlayerPreferences.h"

ACallOfProModGameMode::ACallOfProModGameMode()
{
	HUDClass = AProModHUD::StaticClass();
}

void ACallOfProModGameMode::ChangeName(AController* Other, const FString& Name, bool bNameChange)
{
	// Never publish a machine-derived login name to the roster. A local profile
	// submits its explicit callsign after the owning HUD is ready.
	if (!bNameChange && Other && Other->PlayerState)
	{
		const FString Guest = FString::Printf(TEXT("PLAYER-%d"), Other->PlayerState->GetPlayerId());
		Super::ChangeName(Other, Guest, false);
		return;
	}
	if (ProMod::FPlayerPreferences::IsCallsign(Name)) Super::ChangeName(Other, Name, bNameChange);
}
