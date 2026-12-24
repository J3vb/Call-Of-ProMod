#pragma once

#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "UI/ProModHUD.h"

/** A standard match asks for a class first. Five takes the own loadout, with the free choice of weapons. */
inline void ChooseOwnLoadout(APlayerController& PC)
{
	const auto* HUD = Cast<AProModHUD>(PC.GetHUD());
	if (!HUD || HUD->GetPage() != ProMod::EFrontPage::Classes) return;
	PC.InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Five, IE_Pressed, 1.f));
	PC.InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Five, IE_Released, 0.f));
}
