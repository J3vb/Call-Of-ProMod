#pragma once

#include "CoreMinimal.h"

class UTexture2D;

namespace CasePanel
{
	constexpr int32 Width = 384;
	constexpr int32 Height = 144;

	void Draw(UTexture2D& Panel, const TCHAR* Label, FColor Accent, int32 Percent, int32 Seconds);
}
