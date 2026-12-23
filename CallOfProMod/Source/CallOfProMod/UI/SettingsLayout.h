#pragma once

#include "UI/MenuLayout.h"
#include "UI/ProModHUD.h"

namespace ProMod
{
struct FSettingsLayout : FMenuLayout
{
	using FMenuLayout::FMenuLayout;

	static bool IsSettings(EFrontPage Page)
	{
		return Page == EFrontPage::Settings || Page == EFrontPage::Controls || Page == EFrontPage::Mouse ||
			Page == EFrontPage::Video || Page == EFrontPage::Crosshair || Page == EFrontPage::ConfirmVideo || Page == EFrontPage::ResetBindings;
	}

	static bool IsModal(EFrontPage Page)
	{
		return Page == EFrontPage::ConfirmVideo || Page == EFrontPage::ResetBindings;
	}

	static bool HasSlider(EFrontPage Page, int32 I)
	{
		return (Page == EFrontPage::Mouse && I < 3) || (Page == EFrontPage::Settings && I == 6) ||
			(Page == EFrontPage::Crosshair && I < FCrosshair::Count && FCrosshair::IsSize(I));
	}

	static bool Adjustable(EFrontPage Page, int32 I, int32 Count)
	{
		if (Page == EFrontPage::Video) return I < Count - 2;
		if (Page == EFrontPage::Crosshair) return I < FCrosshair::Count;
		return (Page == EFrontPage::Settings && (I == 0 || I == 2)) || (Page == EFrontPage::Mouse && I < 4) || HasSlider(Page, I);
	}

	static int32 ColumnSplit(int32 Count)
	{
		// Movement, fire and reload on the left. Slots and interface on the right.
		return (Count - 1) / 2;
	}

	static FBox2D Row(EFrontPage Page, int32 I, int32 Count)
	{
		if (IsModal(Page)) return Box(80, 157 + 54 * I, 500, 46);
		if (I == Count - 1) return BackRow();
		if (Page == EFrontPage::Controls || Page == EFrontPage::Video)
		{
			if (I == Count - 2) return Box(660, 566, 260, 40);
			const int32 Split = ColumnSplit(Count);
			const bool bRight = I >= Split;
			const int32 Step = Page == EFrontPage::Controls ? 30 : 42;
			return Box(bRight ? 660 : 80, 162 + Step * (bRight ? I - Split : I), 500, Step - 4);
		}
		if (Page == EFrontPage::Crosshair)
		{
			return I == Count - 2 ? Box(660, 566, 260, 40) : Box(80, 157 + 44 * I, 500, 40);
		}
		return Box(80, 157 + 54 * I, 500, 46);
	}

	static constexpr float SliderStart = 352;
	static constexpr float SliderEnd = 502;
};
}
