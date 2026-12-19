// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "CallOfProModGameMode.generated.h"

/**
 *  Simple GameMode for a first person game
 */
UCLASS(abstract)
class ACallOfProModGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ACallOfProModGameMode();
	virtual void InitGame(const FString& MapName, const FString& Options, FString& Error) override;
	virtual void ChangeName(AController* Other, const FString& Name, bool bNameChange) override;
};
