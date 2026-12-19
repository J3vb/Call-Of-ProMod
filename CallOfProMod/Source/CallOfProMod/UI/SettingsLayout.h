#pragma once

#include "UI/ProModHUD.h"

namespace ProMod
{
// All coordinates in this panel share a centred 1280 x 720 canvas, including hit tests.
struct FSettingsLayout
{
	float Scale;
	FVector2D Origin;

	FSettingsLayout(float Width, float Height)
	{
		Scale = FMath::Max(.01f, FMath::Min(Width / 1280.f, Height / 720.f));
		Origin = FVector2D(Width / Scale - 1280, Height / Scale - 720) * .5;
	}

	FVector2D Local(FVector2D Point) const { return Point / Scale - Origin; }

	static bool IsSettings(EFrontPage Page)
	{
		return Page == EFrontPage::Settings || Page == EFrontPage::Controls || Page == EFrontPage::Mouse ||
			Page == EFrontPage::Video || Page == EFrontPage::ConfirmVideo || Page == EFrontPage::ResetBindings;
	}

	static bool IsModal(EFrontPage Page)
	{
		return Page == EFrontPage::ConfirmVideo || Page == EFrontPage::ResetBindings;
	}

	static bool HasSlider(EFrontPage Page, int32 I)
	{
		return (Page == EFrontPage::Mouse && I < 2) || (Page == EFrontPage::Settings && I == 6);
	}

	static bool Adjustable(EFrontPage Page, int32 I, int32 Count)
	{
		if (Page == EFrontPage::Video) return I < Count - 2;
		return ((Page == EFrontPage::Settings || Page == EFrontPage::Mouse) && I < 3) || HasSlider(Page, I);
	}

	static int32 ColumnSplit(EFrontPage Page, int32 Count)
	{
		// Keep all combat bindings together to the right of movement.
		return Page == EFrontPage::Controls ? 10 : (Count - 1) / 2;
	}

	static FBox2D Row(EFrontPage Page, int32 I, int32 Count)
	{
		const auto Box = [](int X, int Y, int Width, int Height)
		{
			return FBox2D(FVector2D(X, Y), FVector2D(X + Width, Y + Height));
		};
		if (IsModal(Page)) return Box(354 + 296 * I, 385, 276, 54);
		if (Page == EFrontPage::Controls || Page == EFrontPage::Video)
		{
			if (I >= Count - 2) return Box(I == Count - 1 ? 896 : 108, 553, 276, 45);
			const int32 Split = ColumnSplit(Page, Count);
			const bool bRight = I >= Split;
			const int32 Step = Page == EFrontPage::Controls ? 35 : 38;
			return Box(bRight ? 654 : 108, 162 + Step * (bRight ? I - Split : I), 518, Step - 3);
		}
		return Box(108, 166 + (Page == EFrontPage::Mouse ? 72 : 54) * I, 536, Page == EFrontPage::Mouse ? 62 : 48);
	}

	static constexpr float SliderStart = 346;
	static constexpr float SliderEnd = 523;
	static float DecrementX(EFrontPage Page, int32 I, const FBox2D& Bounds)
	{
		return HasSlider(Page, I) ? SliderStart - 24.f : Bounds.Max.X - 207.f;
	}
};
}
