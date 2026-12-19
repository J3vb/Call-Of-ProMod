#pragma once

#include "CoreMinimal.h"
#include "Diagnostics/GameLog.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "ProModDiagnostics.generated.h"

/** A local game session, independent of the Unreal output log and console. */
UCLASS()
class UProModDiagnostics final : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	bool LastWriteSucceeded() const { return bWritten; }

private:
	void Record(ProMod::Diagnostics::EEvent Event);
	ProMod::Diagnostics::FGameLog Log;
	FString Root;
	bool bWritten = false;
};
