#pragma once

#include "CoreMinimal.h"
#include "GenericPlatform/GenericWindow.h"
#include "Scalability.h"
#include "UI/Dlss.h"
#include "UI/PictureOptions.h"

namespace ProMod
{
/** Per-menu draft. Only the standalone game can apply video changes. */
struct FVideoOptions
{
	/** Rows with DLSS, which is the last one and only counts when it is offered. */
	static constexpr int32 MaxRows = 22;

	void Begin(bool bWithDlss = FDlss::IsAvailable());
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
		int32 Dlss = FDlss::Off;

		/** Quality keeps the player's own render scale. DLSS replaces it while it is on. */
		float RenderScale() const { return Dlss != FDlss::Off ? FDlss::RenderScale(Dlss) : Quality.ResolutionQuality; }
		FPictureOptions Picture;
	};

	FState Initial, Draft;
	FIntPoint Desktop = FIntPoint::ZeroValue;
	FIntPoint ConfiguredSize = FIntPoint::ZeroValue;
	EWindowMode::Type ConfiguredMode = EWindowMode::WindowedFullscreen;
	TArray<FIntPoint> Windowed, Fullscreen;
	bool bConfirming = false;
	bool bOfferDlss = false;

	int32 Preset() const;
	void PreviewDisplay(const FState& State) const;
	void Commit();
};
}
