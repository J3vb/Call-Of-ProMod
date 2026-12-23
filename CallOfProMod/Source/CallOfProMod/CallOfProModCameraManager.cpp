// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.


#include "CallOfProModCameraManager.h"

#include "Replays/Killcam.h"

ACallOfProModCameraManager::ACallOfProModCameraManager()
{
	// set the min/max pitch
	ViewPitchMin = -70.0f;
	ViewPitchMax = 80.0f;
}

void ACallOfProModCameraManager::UpdateViewTarget(FTViewTarget& OutVT, float DeltaTime)
{
	Super::UpdateViewTarget(OutVT, DeltaTime);
	if (auto* Killcam = UKillcam::Showing(this)) Killcam->ApplyCamera(OutVT.POV);
}

void ACallOfProModCameraManager::GetCameraCacheLocationAndRotationForServer(FVector& OutLocation, FRotator& OutRotation) const
{
	Super::GetCameraCacheLocationAndRotationForServer(OutLocation, OutRotation);
	if (const auto* Killcam = UKillcam::Showing(this))
	{
		OutLocation = Killcam->GetLiveLocation();
		OutRotation = Killcam->GetLiveRotation();
	}
}

void ACallOfProModCameraManager::GetLastFrameCameraCacheLocationAndRotationForServer(FVector& OutLocation, FRotator& OutRotation) const
{
	Super::GetLastFrameCameraCacheLocationAndRotationForServer(OutLocation, OutRotation);
	if (const auto* Killcam = UKillcam::Showing(this))
	{
		OutLocation = Killcam->GetLiveLocation();
		OutRotation = Killcam->GetLiveRotation();
	}
}
