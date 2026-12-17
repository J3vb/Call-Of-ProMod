#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "UI/HudModel.h"
#include "ProModHUD.generated.h"

/** Local display only. Opt in by choosing this HUD on a competitive game mode. */
UCLASS()
class CALLOFPROMOD_API AProModHUD : public AHUD
{
	GENERATED_BODY()

public:
	/** Call on the game thread after receiving a fresh, ordered snapshot. */
	void PresentMatch(const ProMod::FHudInput& Snapshot, uint32 LocalPlayerId);
	virtual void DrawHUD() override;

private:
	ProMod::FHudModel Model = ProMod::BuildHudModel({});
	ProMod::FHudControls Controls;
};
