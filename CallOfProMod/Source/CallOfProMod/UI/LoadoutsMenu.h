#pragma once

#include "UI/Loadouts.h"

namespace ProMod
{
// Class availability is a projection of replicated match state. Never save it to a profile.
struct FClassMenu
{
	static constexpr int32 Count = 4;
	// The row for flash or smoke follows the classes.
	static constexpr int32 Special = Count;
	static constexpr int32 Items = Count + 1;
	static constexpr int32 Limits[Count] = { 0, 2, 1, 1 };
	bool bTeam = false;
	bool bRejected = false;
	int32 Confirmed = INDEX_NONE;
	int32 Taken[Count] = {};
	bool Available[Count] = {};

	static bool HasWeapon(int32 Id)
	{
		return Id >= 0 && Id < Count && FieldTuning::IsWeapon(FieldTuning::ClassWeapon(Id));
	}
	bool CanRequest(int32 Id) const { return HasWeapon(Id) && Available[Id]; }
};

struct FLoadoutLayout
{
	enum : int32 { Name = FLoadouts::Count, Weapon, Outfit, Back, Count };
	static constexpr float PreviousX = 239;

	float Scale;
	FVector2D Origin;

	FLoadoutLayout(float Width, float Height)
	{
		Scale = FMath::Max(.01f, FMath::Min(Width / 1280.f, Height / 720.f));
		Origin = FVector2D(Width / Scale - 1280, Height / Scale - 720) * .5;
	}

	FVector2D Local(FVector2D Point) const { return Point / Scale - Origin; }

	static FBox2D Row(bool bClasses, int32 I)
	{
		const auto Box = [](int X, int Y, int Width, int Height)
		{
			return FBox2D(FVector2D(X, Y), FVector2D(X + Width, Y + Height));
		};
		if (bClasses && I < FClassMenu::Count) return Box(106, 170 + 95 * I, 482, 87);
		if (bClasses && I == FClassMenu::Special) return Box(632, 521, 540, 41);
		if (!bClasses && I < Name) return Box(106, 164 + 64 * I, 482, 58);
		if (bClasses || I == Back) return Box(106, 562, 182, 42);
		return Box(632, 390 + (I - Name) * 55, 540, 49);
	}
};
}
