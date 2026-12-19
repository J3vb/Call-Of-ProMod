#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

namespace ProMod
{
/** Per-player keyboard and mouse profile. Shared input assets stay immutable. */
struct FDesktopControls
{
	FDesktopControls();

	int32 Sensitivity = 100;
	int32 AdsSensitivity = 100;
	bool bInvertY = false;

	static int32 Count();
	FString Label(int32 Index) const;
	FKey Key(int32 Index) const;
	FKey KeyForAction(FKey Original) const;
	static FString KeyLabel(FKey Button);
	int32 Find(FKey Button) const;
	static bool CanBind(FKey Button);
	void Rebind(int32 Index, FKey Button);
	void ResetBindings();

	/** Translate a game button to its original action key. Discard vacated defaults. */
	bool Route(FKey& Button) const;
	void Load(const FString& Ini);
	void Save(const FString& Ini) const;

private:
	TArray<FKey> Bindings;
};
}
