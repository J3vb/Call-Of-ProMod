#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameSession.h"
#include "Subsystems/WorldSubsystem.h"
#include "ProModGameSession.generated.h"

/** Enforce the compiled release during PreLogin, independently of discovery and the UI. */
UCLASS()
class AProModGameSession : public AGameSession
{
	GENERATED_BODY()

public:
	static bool HasMatchingBuild(const FString& Options);
	virtual FString ApproveLogin(const FString& Options) override;
};

/** Install the same approval policy for map overrides and the default Blueprint game mode. */
UCLASS()
class UProModSessionPolicy : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldComponentsUpdated(UWorld& World) override;
};
