#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "SkyLightCheck.generated.h"

class USkyLightComponent;

/**
 * Captures the sky light again after a map has loaded.
 *
 * The engine captures a movable sky light once, on the first frame. For players who joined
 * a match that capture held about a third of the light, so rooms without a lamp were far darker
 * than on the host. Every game world gets its own check, so travelling and rejoining are covered too.
 */
UCLASS()
class USkyLightCheck final : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override;
	// The solo menu pauses the world while its map is already in view.
	virtual bool IsTickableWhenPaused() const override { return true; }

	int32 GetCaptures() const { return Captures; }
	/** Light in the last capture that was read. Stays zero without a renderer. */
	float GetLevel() const { return Level; }

protected:
	virtual bool DoesSupportWorldType(EWorldType::Type Type) const override;

private:
	USkyLightComponent* FindLight() const;

	float Age = 0.f;
	float Level = 0.f;
	int32 Captures = 0;
	bool bDone = false;
};
