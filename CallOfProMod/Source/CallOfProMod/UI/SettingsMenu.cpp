#include "UI/SettingsLayout.h"

#include "AudioDevice.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"

using ProMod::EFrontPage;
using ProMod::FSettingsLayout;

void AProModHUD::ApplyVolume()
{
	// A per-world mix avoids changing the editor or another application's volume.
	if (FAudioDeviceHandle Device = GetWorld()->GetAudioDevice())
	{
		Device->SetTransientPrimaryVolume(Preferences.Volume * .01f);
	}
}

void AProModHUD::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	CheckVideoTimer();
}

void AProModHUD::CheckVideoTimer()
{
	if (Page == EFrontPage::ConfirmVideo && FPlatformTime::Seconds() >= VideoDeadline)
	{
		FinishVideo(false);
	}
}

void AProModHUD::FinishVideo(bool bKeep)
{
	if (bKeep) Video.Confirm();
	else Video.Revert();
	Video.Begin();
	Page = EFrontPage::Video;
	Selection = Video.Count();
	SetNotice(bKeep ? TEXT("Display settings saved") : TEXT("Previous display settings restored"));
}

void AProModHUD::CancelSettingInput()
{
	Support.Close();
	if (bDragging) SavePreferences();
	bBinding = bDragging = bReverse = false;
}

void AProModHUD::SetNotice(const FString& Text)
{
	Notice = Text;
	NoticeUntil = FPlatformTime::Seconds() + 3.5;
}

void AProModHUD::ActivateSetting(int32 Direction)
{
	Notice.Reset();
	auto& Keys = Preferences.Desktop;
	if (FSettingsLayout::IsModal(Page))
	{
		if (Selection == 0) Back();
		else if (Page == EFrontPage::ConfirmVideo) FinishVideo(true);
		else
		{
			Keys.ResetBindings();
			SavePreferences();
			Page = EFrontPage::Controls;
			Selection = 0;
			SetNotice(TEXT("Default bindings restored"));
		}
		return;
	}
	if (Selection == BackItem())
	{
		Back();
		return;
	}
	if (Page == EFrontPage::Settings)
	{
		if (Selection == 1)
		{
			Page = EFrontPage::Crosshair;
			Selection = 0;
			return;
		}
		if (Selection >= 3 && Selection <= 5)
		{
			if (Selection == 5) Video.Begin();
			Page = Selection == 3 ? EFrontPage::Controls : Selection == 4 ? EFrontPage::Mouse : EFrontPage::Video;
			Selection = 0;
			return;
		}
		if (Selection == 0) Preferences.ScaleIndex = (Preferences.ScaleIndex + Direction + 3) % 3;
		if (Selection == 2) Preferences.bRain = !Preferences.bRain;
		if (Selection == 6)
		{
			Preferences.Volume = FMath::Clamp(Preferences.Volume + Direction * 5, 0, 100);
			ApplyVolume();
		}
	}
	else if (Page == EFrontPage::Controls)
	{
		if (Selection == ItemCount() - 2)
		{
			Page = EFrontPage::ResetBindings;
			Selection = 0;
		}
		else bBinding = true;
		return;
	}
	else if (Page == EFrontPage::Mouse)
	{
		if (Selection == 0) Keys.Sensitivity = FMath::Clamp(Keys.Sensitivity + Direction * 5, 5, 400);
		if (Selection == 1) Keys.AdsSensitivity = FMath::Clamp(Keys.AdsSensitivity + Direction * 5, 5, 200);
		if (Selection == 2) Keys.ScopeSensitivity = FMath::Clamp(Keys.ScopeSensitivity + Direction * 5, 5, 400);
		if (Selection == 3) Keys.bInvertY = !Keys.bInvertY;
		if (Selection == 4)
		{
			Keys.Sensitivity = Keys.AdsSensitivity = Keys.ScopeSensitivity = 100;
			Keys.bInvertY = false;
			SetNotice(TEXT("Mouse defaults restored"));
		}
	}
	else if (Page == EFrontPage::Crosshair)
	{
		if (Selection < ProMod::FCrosshair::Count) Preferences.Crosshair.Change(Selection, Direction);
		else
		{
			Preferences.Crosshair.Reset();
			SetNotice(TEXT("Default crosshair restored"));
		}
	}
	else if (Page == EFrontPage::Video)
	{
		if (Selection < Video.Count()) Video.Change(Selection, Direction);
		else if (!Video.CanApply()) SetNotice(TEXT("Launch the standalone game to apply changes"));
		else if (!Video.IsDirty()) SetNotice(TEXT("No changes to apply"));
		else if (Video.Apply())
		{
			Page = EFrontPage::ConfirmVideo;
			Selection = 0;
			VideoDeadline = FPlatformTime::Seconds() + 15;
		}
		else SetNotice(TEXT("Graphics settings applied"));
		return;
	}
	SavePreferences();
}

bool AProModHUD::SetSlider(const FVector2D& Pointer, bool bDrag)
{
	if (!FSettingsLayout::HasSlider(Page, Selection)) return false;
	const float Start = FSettingsLayout::SliderStart;
	const float End = FSettingsLayout::SliderEnd;
	if (!bDrag && (Pointer.X < Start - 6 || Pointer.X > End + 6)) return false;
	const float Fraction = FMath::Clamp(float(Pointer.X - Start) / (End - Start), 0.f, 1.f);
	if (Page == EFrontPage::Settings)
	{
		Preferences.Volume = FMath::RoundToInt(Fraction * 100);
		ApplyVolume();
	}
	else if (Page == EFrontPage::Crosshair) Preferences.Crosshair.Slide(Selection, Fraction);
	else
	{
		auto& Keys = Preferences.Desktop;
		int32& Value = Selection == 0 ? Keys.Sensitivity : Selection == 1 ? Keys.AdsSensitivity : Keys.ScopeSensitivity;
		Value = 5 + FMath::RoundToInt(Fraction * (Selection == 1 ? 195 : 395));
	}
	Notice.Reset();
	bDragging = true;
	return true;
}

bool AProModHUD::HandleSettingInput(const FInputKeyEventArgs& Input)
{
	const FKey Key = Input.Key;
	const bool bPress = Input.Event == IE_Pressed || Input.Event == IE_DoubleClick;
	const bool bCancel = Key == EKeys::Escape || Key == EKeys::BackSpace || Key == EKeys::Gamepad_FaceButton_Right;
	if (Page == EFrontPage::ConfirmVideo && FPlatformTime::Seconds() >= VideoDeadline)
	{
		FinishVideo(false);
		return true;
	}
	if (bDragging)
	{
		if ((Input.Event == IE_Released && Key == EKeys::LeftMouseButton) || (bPress && bCancel)) CancelSettingInput();
		return true;
	}
	if (bBinding)
	{
		// The second half of a double click on the row is not a request to bind fire.
		if (Input.Event != IE_Pressed) return true;
		if (bCancel)
		{
			bBinding = false;
			Notice.Reset();
			return true;
		}
		auto& Keys = Preferences.Desktop;
		if (!Keys.CanBind(Key))
		{
			SetNotice(TEXT("Reserved key. Choose a keyboard key or mouse button."));
			return true;
		}
		const int32 Other = Keys.Find(Key);
		const int32 Action = BindingIndex(Selection);
		Keys.Rebind(Action, Key);
		bBinding = false;
		SavePreferences();
		SetNotice(Other != INDEX_NONE && Other != Action
			? FString::Printf(TEXT("Swapped with %s"), *Keys.Label(Other)) : TEXT("Binding saved"));
		return true;
	}
	if (!bPress) return false;
	bGamepad = Key.IsGamepadKey();
	const bool bLeft = Key == EKeys::Left || Key == EKeys::Gamepad_DPad_Left;
	const bool bRight = Key == EKeys::Right || Key == EKeys::Gamepad_DPad_Right;
	if (bLeft || bRight)
	{
		if (FSettingsLayout::IsModal(Page)) Selection = bRight ? 1 : 0;
		else if (FSettingsLayout::Adjustable(Page, Selection, ItemCount())) ActivateSetting(bLeft ? -1 : 1);
		else if (Page == EFrontPage::Controls || Page == EFrontPage::Video)
		{
			const int32 Split = FSettingsLayout::ColumnSplit(ItemCount());
			if (Selection >= ItemCount() - 2) Selection = ItemCount() - (bRight ? 2 : 1);
			else if (bRight && Selection < Split) Selection = FMath::Min(Selection + Split, ItemCount() - 3);
			else if (bLeft && Selection >= Split) Selection = FMath::Min(Selection - Split, Split - 1);
		}
		return true;
	}
	if (Key == EKeys::LeftMouseButton)
	{
		const int32 Item = PointerItem();
		if (Item == INDEX_NONE) return true;
		Selection = Item;
		auto* PC = GetOwningPlayerController();
		int32 W, H;
		PC->GetViewportSize(W, H);
		FVector2D Position;
		if (!PC->GetMousePosition(Position.X, Position.Y)) return true;
		const FVector2D Local = FSettingsLayout(W, H).Local(Position);
		if (SetSlider(Local, false) || FSettingsLayout::HasSlider(Page, Selection)) return true;
		const auto Row = FSettingsLayout::Row(Page, Selection, ItemCount());
		const float Dec = Row.Min.X + FSettingsLayout::PreviousX;
		const bool bDecrease = FSettingsLayout::Adjustable(Page, Selection, ItemCount()) &&
			FMath::Abs(Local.X - Dec) <= 23;
		ActivateSetting(bDecrease ? -1 : 1);
		return true;
	}
	return false;
}
