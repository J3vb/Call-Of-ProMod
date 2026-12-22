// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#include "CallOfProModGameMode.h"
#include "Diagnostics/ProModMatchLog.h"
#include "GameFramework/Controller.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerState.h"
#include "UI/ProModHUD.h"
#include "UI/PlayerPreferences.h"

ACallOfProModGameMode::ACallOfProModGameMode()
{
	HUDClass = AProModHUD::StaticClass();
}

void ACallOfProModGameMode::InitGame(const FString& MapName, const FString& Options, FString& Error)
{
	Super::InitGame(MapName, Options, Error);
	if (!MapName.EndsWith(TEXT("Lvl_Crash")) || !GetWorld()->IsGameWorld()) return;

	// Field range and respawn modes use these starts. Search & Destroy has its own layout.
	// Local transforms are fitted to the workshop and apartment cover in this project.
	struct FStart { double X, Y, Yaw; };
	static constexpr FStart Sites[] = {
		{5140,-1850,203}, {4780,-2060,192}, {5130,-2240,185}, {4760,-2500,173}, {5130,-2690,165},
		{-5320,1350,1}, {-5490,1630,7}, {-5670,1350,0}, {-5870,1630,4}, {-6040,1350,-2}
	};
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Sites)); ++I)
		{
			if (It->PlayerStartTag != FName(*FString::Printf(TEXT("Quarter%d"), I + 1))) continue;
			const FStart& Start = Sites[I];
			It->SetActorLocationAndRotation(FVector(Start.X, Start.Y, 105.), FRotator(0., Start.Yaw, 0.));
			break;
		}
	}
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
	if (!ProMod::FPlayerPreferences::IsCallsign(Name)) return;
	const APlayerState* PS = Other ? Other->PlayerState.Get() : nullptr;
	const FString Before = UProModMatchLog::Describe(PS);
	Super::ChangeName(Other, Name, bNameChange);
	const FString After = UProModMatchLog::Describe(PS);
	if (PS && After != Before) UProModMatchLog::Note(this, TEXT("name"), Before + TEXT(" is now ") + After);
}
