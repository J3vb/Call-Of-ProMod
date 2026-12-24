#include "Input/DesktopControls.h"

#include "Input/DigitRow.h"

#include "Misc/ConfigCacheIni.h"

namespace ProMod
{
namespace
{
constexpr TCHAR DesktopSection[] = TEXT("CallOfProMod.DesktopControls");

struct FDesktopAction
{
	const TCHAR* Id;
	const TCHAR* Label;
	FKey Original;
	FKey Alternate = FKey();
};

// Keep the positions used by the controls screen separate from the stable INI keys.
const FDesktopAction DesktopActions[] = {
	{ TEXT("Forward"),    TEXT("MOVE FORWARD"),  EKeys::W, EKeys::Up },
	{ TEXT("Backward"),   TEXT("MOVE BACK"),     EKeys::S, EKeys::Down },
	{ TEXT("Left"),       TEXT("STRAFE LEFT"),   EKeys::A, EKeys::Left },
	{ TEXT("Right"),      TEXT("STRAFE RIGHT"),  EKeys::D, EKeys::Right },
	{ TEXT("Jump"),       TEXT("JUMP / GET UP"), EKeys::SpaceBar },
	{ TEXT("Sprint"),     TEXT("SPRINT"),        EKeys::LeftShift },
	{ TEXT("Crouch"),     TEXT("CROUCH"),        EKeys::C },
	{ TEXT("Prone"),      TEXT("PRONE"),         EKeys::X },
	{ TEXT("LeanLeft"),   TEXT("LEAN LEFT"),     EKeys::Q },
	{ TEXT("LeanRight"),  TEXT("LEAN RIGHT"),    EKeys::E },
	{ TEXT("Fire"),       TEXT("FIRE"),          EKeys::LeftMouseButton },
	{ TEXT("Aim"),        TEXT("AIM DOWN SIGHTS"), EKeys::RightMouseButton },
	{ TEXT("Reload"),     TEXT("RELOAD"),        EKeys::R },
	{ TEXT("Primary"),    TEXT("KESTREL / CLASS PRIMARY"), EKeys::One },
	{ TEXT("Secondary"),  TEXT("ALDER / CLASS SIDEARM"), EKeys::Two },
	{ TEXT("Unarmed"),    TEXT("UNARMED"),       EKeys::Three },
	{ TEXT("Outfit"),     TEXT("SWITCH OUTFIT"), EKeys::B },
	{ TEXT("Scoreboard"), TEXT("SCOREBOARD"),    EKeys::Tab },
	{ TEXT("Menu"),       TEXT("MENU"),          EKeys::M },
	{ TEXT("UseCase"),    TEXT("USE CASE"),      EKeys::F },
	{ TEXT("DropCase"),   TEXT("DROP CASE"),     EKeys::G },
	{ TEXT("Frag"),       TEXT("THROW FRAG"),    EKeys::Four },
	{ TEXT("Flash"),      TEXT("THROW FLASH / SMOKE"), EKeys::Five },
	{ TEXT("Harrier"),    TEXT("HARRIER"),       EKeys::Six },
	{ TEXT("Shrike"),     TEXT("SHRIKE"),        EKeys::Seven },
	{ TEXT("Osprey"),     TEXT("OSPREY"),        EKeys::Eight },
	{ TEXT("AlderScope"), TEXT("ALDER WITH SCOPE"), EKeys::Nine },
	{ TEXT("Melee"),      TEXT("MELEE (PROMOD)"), EKeys::V }
};
}

FDesktopControls::FDesktopControls()
{
	ResetBindings();
}

int32 FDesktopControls::Count()
{
	return UE_ARRAY_COUNT(DesktopActions);
}

FString FDesktopControls::Label(int32 Index) const
{
	return Bindings.IsValidIndex(Index) ? DesktopActions[Index].Label : TEXT("");
}

FKey FDesktopControls::Key(int32 Index) const
{
	return Bindings.IsValidIndex(Index) ? Bindings[Index] : FKey();
}

FKey FDesktopControls::KeyForAction(FKey Original) const
{
	for (int32 I = 0; I < Count(); ++I)
	{
		if (DesktopActions[I].Original == Original) return Key(I);
	}
	return Original;
}

FString FDesktopControls::KeyLabel(FKey Button)
{
	if (Button == EKeys::LeftMouseButton) return TEXT("LMB");
	if (Button == EKeys::RightMouseButton) return TEXT("RMB");
	if (Button == EKeys::MiddleMouseButton) return TEXT("MMB");
	if (Button == EKeys::ThumbMouseButton) return TEXT("MOUSE 4");
	if (Button == EKeys::ThumbMouseButton2) return TEXT("MOUSE 5");
	return Button.GetDisplayName(false).ToString().ToUpper();
}

int32 FDesktopControls::Find(FKey Button) const
{
	return Bindings.Find(Button);
}

bool FDesktopControls::CanBind(FKey Button)
{
	// Wheel impulses have no held state. Keep menu escape routes and system keys available.
	if (Button.IsMouseButton())
	{
		return Button == EKeys::LeftMouseButton || Button == EKeys::RightMouseButton ||
			Button == EKeys::MiddleMouseButton || Button == EKeys::ThumbMouseButton || Button == EKeys::ThumbMouseButton2;
	}
	if (!Button.IsValid() || !Button.IsDigital() || !Button.IsBindableToActions() ||
		Button.GetMenuCategory() != EKeys::NAME_KeyboardCategory || Button.IsTouch() || Button.IsGesture()) return false;
	static const FKey Reserved[] = {
		EKeys::AnyKey, EKeys::Escape, EKeys::BackSpace, EKeys::Enter, EKeys::Tilde, EKeys::Pause,
		EKeys::LeftCommand, EKeys::RightCommand, EKeys::LeftAlt, EKeys::RightAlt, EKeys::NumLock, EKeys::ScrollLock,
		EKeys::F1, EKeys::F2, EKeys::F3, EKeys::F4, EKeys::F5, EKeys::F6,
		EKeys::F7, EKeys::F8, EKeys::F9, EKeys::F10, EKeys::F11, EKeys::F12
	};
	return !MakeArrayView(Reserved).Contains(Button);
}

void FDesktopControls::Rebind(int32 Index, FKey Button)
{
	if (!Bindings.IsValidIndex(Index) || !CanBind(Button)) return;
	const int32 Other = Find(Button);
	if (Other != INDEX_NONE) Bindings[Other] = Bindings[Index];
	Bindings[Index] = Button;
}

void FDesktopControls::ResetBindings()
{
	Bindings.Reset(Count());
	for (const FDesktopAction& Action : DesktopActions) Bindings.Add(Action.Original);
}

bool FDesktopControls::Route(FKey& Button) const
{
	const int32 Index = Find(Button);
	if (Index != INDEX_NONE)
	{
		Button = DesktopActions[Index].Original;
		return true;
	}
	// IMC_Default includes arrow aliases. A vacated arrow must not keep moving the pawn.
	for (int32 I = 0; I < Count(); ++I)
	{
		const FDesktopAction& Action = DesktopActions[I];
		if (Button == Action.Original || (Button == Action.Alternate && Bindings[I] != Action.Original)) return false;
	}
	return true;
}

void FDesktopControls::Load(const FString& Ini)
{
	*this = FDesktopControls{};
	if (!GConfig || Ini.IsEmpty()) return;
	GConfig->GetInt(DesktopSection, TEXT("Sensitivity"), Sensitivity, Ini);
	GConfig->GetInt(DesktopSection, TEXT("AdsSensitivity"), AdsSensitivity, Ini);
	GConfig->GetInt(DesktopSection, TEXT("ScopeSensitivity"), ScopeSensitivity, Ini);
	if (Sensitivity < 5 || Sensitivity > 400) Sensitivity = 100;
	if (AdsSensitivity < 5 || AdsSensitivity > 200) AdsSensitivity = 100;
	if (ScopeSensitivity < 5 || ScopeSensitivity > 400) ScopeSensitivity = 100;
	GConfig->GetBool(DesktopSection, TEXT("InvertY"), bInvertY, Ini);

	const auto FreeDefault = [this]
	{
		for (const auto& Action : DesktopActions)
		{
			if (!Bindings.Contains(Action.Original)) return Action.Original;
		}
		return FKey();
	};
	// Validate the full set before accepting it, including swaps and defaults for missing keys.
	TSet<FKey> Used;
	for (int32 I = 0; I < Count(); ++I)
	{
		FString Value;
		if (GConfig->GetString(DesktopSection, DesktopActions[I].Id, Value, Ini))
		{
			Bindings[I] = Value.Len() < NAME_SIZE ? FKey(FName(*Value, FNAME_Find)) : FKey();
		}
		else if (Used.Contains(Bindings[I]))
		{
			// New actions are appended. If an older profile already uses their
			// default, keep the saved action and use a free key for the new one.
			if (const FKey Free = FreeDefault(); Free.IsValid()) Bindings[I] = Free;
		}
		if (!CanBind(Bindings[I]) || Used.Contains(Bindings[I]))
		{
			ResetBindings();
			return;
		}
		Used.Add(Bindings[I]);
	}
	// V used to switch the outfit. A profile from before the knife gives it to the more useful action.
	FString Saved;
	const int32 Outfit = Find(EKeys::V);
	if (Outfit != INDEX_NONE && DesktopActions[Outfit].Original == EKeys::B &&
		!GConfig->GetString(DesktopSection, TEXT("Melee"), Saved, Ini))
	{
		for (int32 I = 0; I < Count(); ++I)
		{
			if (DesktopActions[I].Original == EKeys::V) Rebind(I, EKeys::V);
		}
	}
	// Profiles saved on AZERTY can hold the symbol of a number key. Input now
	// reports the digit, so move the binding and give a displaced action a free key.
	for (int32 I = 0; I < Count(); ++I)
	{
		const FKey Digit = FDigitRow::Normalize(Bindings[I]);
		if (Digit == Bindings[I]) continue;
		const int32 Other = Find(Digit);
		Bindings[I] = Digit;
		if (Other != INDEX_NONE) Bindings[Other] = FreeDefault();
	}
}

void FDesktopControls::Save(const FString& Ini) const
{
	if (!GConfig || Ini.IsEmpty()) return;
	GConfig->SetInt(DesktopSection, TEXT("Sensitivity"), Sensitivity, Ini);
	GConfig->SetInt(DesktopSection, TEXT("AdsSensitivity"), AdsSensitivity, Ini);
	GConfig->SetInt(DesktopSection, TEXT("ScopeSensitivity"), ScopeSensitivity, Ini);
	GConfig->SetBool(DesktopSection, TEXT("InvertY"), bInvertY, Ini);
	for (int32 I = 0; I < Count(); ++I)
	{
		GConfig->SetString(DesktopSection, DesktopActions[I].Id, *Bindings[I].ToString(), Ini);
	}
}
}
