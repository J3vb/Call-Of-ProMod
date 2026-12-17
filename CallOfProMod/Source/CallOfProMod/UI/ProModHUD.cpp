#include "UI/ProModHUD.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "UI/HudLayout.h"

namespace
{
FLinearColor HudTint(unsigned Rgb)
{
	return FLinearColor::FromSRGBColor(FColor(
		static_cast<uint8>(Rgb >> 16), static_cast<uint8>(Rgb >> 8), static_cast<uint8>(Rgb)));
}

struct FProModCanvasPainter
{
	AHUD& Hud;
	UFont* Font;

	void Rect(float X, float Y, float Width, float Height, unsigned Color) const
	{
		Hud.DrawRect(HudTint(Color), X, Y, Width, Height);
	}

	void Label(float X, float Y, float MaxWidth, float Size, unsigned Color,
		std::string_view Text, bool bCenter) const
	{
		// All labels are ASCII literals or derived from numeric values in HudModel.
		const FString Content(static_cast<int32>(Text.size()), Text.data());
		float Width = 0;
		float Height = 0;
		Hud.GetTextSize(Content, Width, Height, Font);
		if (Width > 0 && Height > 0)
		{
			const float Scale = FMath::Min(MaxWidth / Width, Size / Height);
			const float Left = bCenter ? X - Width * Scale * 0.5f : X;
			Hud.DrawText(Content, HudTint(Color), Left, Y - Height * Scale * 0.5f, Font, Scale);
		}
	}
};
}

void AProModHUD::PresentMatch(const ProMod::FHudInput& Snapshot, uint32 LocalPlayerId)
{
	Model = ProMod::BuildHudModel(Snapshot, LocalPlayerId);
}

void AProModHUD::DrawHUD()
{
	Super::DrawHUD();
	APlayerController* OwnerPC = GetOwningPlayerController();
	if (!Canvas || !GEngine || !OwnerPC || !OwnerPC->IsLocalPlayerController())
	{
		return;
	}

	// Non-modal overlay. Poll the owning player only, without modifying input
	// mappings, focus, cursor state or the controller's move/look lock stack.
	const auto Pressed = [OwnerPC](const FKey& Key, const FKey& Pad)
	{
		return OwnerPC->WasInputKeyJustPressed(Key) || OwnerPC->WasInputKeyJustPressed(Pad);
	};
	using ProMod::EHudCommand;
	if (Pressed(EKeys::M, EKeys::Gamepad_Special_Right))
	{
		Controls.Handle(EHudCommand::ToggleMenu);
	}
	else if (Pressed(EKeys::BackSpace, EKeys::Gamepad_DPad_Left))
	{
		Controls.Handle(EHudCommand::Back);
	}
	else if (Controls.Overlay == ProMod::EHudOverlay::Menu)
	{
		if (Pressed(EKeys::Up, EKeys::Gamepad_DPad_Up))
		{
			Controls.Handle(EHudCommand::Previous);
		}
		else if (Pressed(EKeys::Down, EKeys::Gamepad_DPad_Down))
		{
			Controls.Handle(EHudCommand::Next);
		}
		else if (Pressed(EKeys::Enter, EKeys::Gamepad_DPad_Right))
		{
			Controls.Handle(EHudCommand::Select);
		}
	}

	const bool bHoldBoard = OwnerPC->IsInputKeyDown(EKeys::Tab) || OwnerPC->IsInputKeyDown(EKeys::Gamepad_Special_Left);
	FProModCanvasPainter Painter{ *this, GEngine->GetLargeFont() };
	ProMod::RenderHud(Painter, Canvas->ClipX, Canvas->ClipY, Model, Controls, bHoldBoard);
}
