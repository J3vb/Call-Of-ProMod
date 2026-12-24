// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#pragma once

#include "CoreMinimal.h"
#include "Camera/PlayerCameraManager.h"
#include "CallOfProModCameraManager.generated.h"

/**
 *  Basic First Person camera manager.
 *  Limits min/max look pitch.
 */
UCLASS()
class ACallOfProModCameraManager : public APlayerCameraManager
{
	GENERATED_BODY()

public:

	/** Constructor */
	ACallOfProModCameraManager();

protected:
	virtual void UpdateViewTarget(FTViewTarget& OutVT, float DeltaTime) override;
	// The server keeps following the live view during a killcam.
	virtual void GetCameraCacheLocationAndRotationForServer(FVector& OutLocation, FRotator& OutRotation) const override;
	virtual void GetLastFrameCameraCacheLocationAndRotationForServer(FVector& OutLocation, FRotator& OutRotation) const override;

private:
	/** The live view, to go back to after a killcam. */
	FVector HomeLocation = FVector::ZeroVector;
	FRotator HomeRotation = FRotator::ZeroRotator;
	bool bAway = false;
};
