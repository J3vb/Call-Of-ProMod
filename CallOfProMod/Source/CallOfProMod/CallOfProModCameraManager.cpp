// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.


#include "CallOfProModCameraManager.h"

#include "GameFramework/Pawn.h"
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
	auto* Killcam = UKillcam::Showing(this);
	if (!Killcam && !bAway) return;
	// Without a pawn to watch, the view is that of the last frame, which was the killer's.
	if (bAway && !Cast<APawn>(OutVT.Target))
	{
		OutVT.POV.Location = HomeLocation;
		OutVT.POV.Rotation = HomeRotation;
	}
	bAway = Killcam != nullptr;
	HomeLocation = OutVT.POV.Location;
	HomeRotation = OutVT.POV.Rotation;
	if (Killcam) Killcam->ApplyCamera(OutVT.POV);
	// The first-person arms hang on this actor, and Super has put it at the live view.
	SetActorLocationAndRotation(OutVT.POV.Location, OutVT.POV.Rotation);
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
