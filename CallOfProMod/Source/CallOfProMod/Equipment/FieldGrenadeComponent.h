#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/EngineBaseTypes.h"
#include "InputCoreTypes.h"
#include "Match/SearchDestroyCombat.h"
#include "FieldGrenadeComponent.generated.h"

class AFieldGrenade;

/** Lives on one pawn for one life. Only the owning player receives counts and exposure. */
UCLASS()
class CALLOFPROMOD_API UFieldGrenadeComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UFieldGrenadeComponent();
	bool HandleInput(FKey Key, EInputEvent Event);
	int32 GetFragCount() const { return bHasFrag ? 1 : 0; }
	int32 GetFlashCount() const { return bHasFlash ? 1 : 0; }
	/** Slot five holds one flash or, in ProMod, one smoke. The charge is counted by GetFlashCount. */
	bool CarriesSmoke() const { return bSmoke; }
	/** Server only. The choice of this player for the current life. */
	void Issue(bool bTakeSmoke, bool bGrenades = true);
	float GetFlashAlpha() const;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
	friend class AFieldGrenade;

	UFUNCTION(Server, Reliable)
	void ServerThrow(uint32 Round, bool bFrag, FSearchDestroyView View);

	bool CanFight(uint32 Round) const;
	void Expose(float Strength);
	float CurrentAlpha() const;
	bool IsProMod() const;

	UPROPERTY(Replicated) bool bHasFrag = true;
	UPROPERTY(Replicated) bool bHasFlash = true;
	UPROPERTY(Replicated) bool bSmoke = false;
	UPROPERTY(Replicated) double FlashAt = -1.;
	UPROPERTY(Replicated) float FlashStrength = 0.f;
	double NextThrow = 0.;
};
