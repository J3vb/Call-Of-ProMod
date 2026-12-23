#pragma once

#include "CoreMinimal.h"
#include "GenericPlatform/GenericWindow.h"
#include "Scalability.h"
#include "UI/PictureOptions.h"

namespace ProMod
{
/** Per-menu draft. Only the standalone game can apply video changes. */
struct FVideoOptions
{
	void Begin();
	int32 Count() const;
	FString Label(int32 Row) const;
	FString Value(int32 Row) const;
	FString Hint(int32 Row) const;
	void Change(int32 Row, int32 Direction);
	bool IsDirty() const;
	bool CanApply() const;

	/** True when the caller must offer Keep/Revert and start the rollback timer. */
	bool Apply();
	bool IsConfirming() const { return bConfirming; }
	void Confirm();
	void Revert();

private:
	struct FState
	{
		Scalability::FQualityLevels Quality;
		EWindowMode::Type Mode = EWindowMode::WindowedFullscreen;
		FIntPoint Size = FIntPoint::ZeroValue;
		float Limit = 0.f;
		bool bVSync = false;
		FPictureOptions Picture;
	};

	FState Initial, Draft;
	FIntPoint Desktop = FIntPoint::ZeroValue;
	FIntPoint ConfiguredSize = FIntPoint::ZeroValue;
	EWindowMode::Type ConfiguredMode = EWindowMode::WindowedFullscreen;
	TArray<FIntPoint> Windowed, Fullscreen;
	bool bConfirming = false;

	int32 Preset() const;
	void PreviewDisplay(const FState& State) const;
	void Commit();
};
}
