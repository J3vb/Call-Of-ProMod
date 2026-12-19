#include "Servers/ProModLobby.h"

#include "Net/UnrealNetwork.h"

void UProModLobby::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(UProModLobby, Preset, COND_InitialOnly);
}
