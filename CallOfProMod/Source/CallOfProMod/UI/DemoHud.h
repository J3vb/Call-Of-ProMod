#pragma once

#include "UI/ProModHUD.h"
#include "DemoHud.generated.h"

/** The match display with the time bar and keys of a demo above it. */
UCLASS()
class CALLOFPROMOD_API AProModDemoHUD final : public AProModHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;
};
