#pragma once

#include "Components/ActorComponent.h"
#include "ProModLobby.generated.h"

/** Direct connections receive the host's preset through GameState, never from their own travel URL. */
UCLASS()
class UProModLobby : public UActorComponent
{
	GENERATED_BODY()

public:
	UPROPERTY(Replicated)
	uint8 Preset = 0;

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};
