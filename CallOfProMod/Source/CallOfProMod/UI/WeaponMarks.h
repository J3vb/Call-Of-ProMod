#pragma once

// Written by tools/art/weapon_drawings.py. Cells of the two weapon sheets, in the order of the weapon IDs.
namespace ProMod
{
struct FWeaponSheet
{
	static constexpr int Columns = 5, Rows = 10;
	// Both sheets hold two pixels per HUD unit at 1280 x 720.
	static constexpr float MarkWidth = 80, MarkHeight = 20;
	static constexpr float SmallWidth = 88, SmallHeight = 56;
};

// Pixels from the left of the cell to the muzzle.
inline constexpr unsigned char WeaponMarkSpans[] = {
	129, 152, 66, 100, 147, 152, 152, 130, 146, 94,
	60, 106, 110, 152, 120, 143, 61, 152, 100, 97,
	54, 60, 152, 152, 152, 152, 152, 62, 59, 152,
	110, 146, 152, 152, 115, 152, 152, 152, 152, 135,
	149, 152, 90, 152, 130, 66, 58, 152, 152, 152,
};

inline constexpr int WeaponMarkCount = sizeof(WeaponMarkSpans);

constexpr bool HasWeaponMark(int Id)
{
	return Id >= 0 && Id < WeaponMarkCount;
}

constexpr float WeaponMarkSpan(int Id)
{
	return HasWeaponMark(Id) ? (WeaponMarkSpans[Id] + 2) * .5f : 0.f;
}
}
