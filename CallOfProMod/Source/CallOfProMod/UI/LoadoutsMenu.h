#pragma once

#include "Equipment/FieldArsenal.h"
#include "InputCoreTypes.h"
#include "UI/Loadouts.h"

namespace ProMod
{
// Class availability is a projection of replicated match state. Never save it to a profile.
struct FClassMenu
{
	static constexpr int32 Count = FieldTuning::ClassCount;
	static constexpr int32 Sidearm = Count; // The menu rows below the classes.
	static constexpr int32 Special = Count + 1; // Flash or smoke.
	static constexpr int32 Items = Count + 2;
	static constexpr int32 Limits[Count] = { 0, 2, 1, 1 };
	bool bTeam = false;
	bool bRejected = false;
	int32 Confirmed = INDEX_NONE;
	int32 Taken[Count] = {};
	bool Available[Count] = {};
	FString Holders[Count]; // Who fills the limited classes of the team.

	static bool HasWeapon(int32 Id)
	{
		return Id >= 0 && Id < Count && FieldTuning::IsWeapon(FieldTuning::ClassWeapon(Id));
	}
	static TArray<int32, TInlineAllocator<8>> Choices(int32 Item)
	{
		return Item == Sidearm ? FieldArsenal::Sidearms() : FieldArsenal::Primaries(Item);
	}
	/** The saved choice for a row, or the default while this build has no model for it. */
	static int32 Weapon(const FClassArms& Arms, int32 Item)
	{
		const auto List = Choices(Item);
		if (List.IsEmpty()) return INDEX_NONE;
		const int32 Wanted = Item == Sidearm ? Arms.Sidearm : Arms.Weapons[Item];
		return List.Contains(Wanted) ? Wanted : List[0];
	}
	/** The class behind a number key, or INDEX_NONE. */
	static int32 FromKey(const FKey& Key)
	{
		const FKey Digits[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four };
		static_assert(UE_ARRAY_COUNT(Digits) == Count);
		for (int32 I = 0; I < Count; ++I) if (Key == Digits[I]) return I;
		return INDEX_NONE;
	}
	bool CanRequest(int32 Id) const { return HasWeapon(Id) && Available[Id]; }
};

struct FLoadoutLayout
{
	enum : int32 { Name = FLoadouts::Count, Weapon, Outfit, Back, Count };
	// Arrow positions within a row: the preset fields, the class rows and the sidearm.
	static constexpr float PreviousX = 239;
	static constexpr float NextX = 510;
	static constexpr float ClassPreviousX = 272;
	static constexpr float ClassNextX = 448;
	static constexpr float SidearmPreviousX = 122;
	static constexpr float SidearmNextX = 278;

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
		if (bClasses && I < FClassMenu::Count) return Box(80, 176 + 92 * I, 470, 86);
		if (bClasses && I == FClassMenu::Sidearm) return Box(620, 506, 300, 60);
		if (bClasses && I == FClassMenu::Special) return Box(1060, 506, 140, 60);
		if (!bClasses && I < Name) return Box(106, 164 + 64 * I, 482, 58);
		if (bClasses) return Box(80, 566, 150, 40);
		if (I == Back) return Box(106, 562, 182, 42);
		return Box(632, 390 + (I - Name) * 55, 540, 49);
	}

	/** -1 or 1 on an arrow beside a class weapon or the sidearm, otherwise 0. */
	static int32 ArmsStep(int32 I, FVector2D Point)
	{
		const auto Area = Row(true, I);
		const bool bSidearm = I == FClassMenu::Sidearm;
		if (I > FClassMenu::Sidearm) return 0;
		const double X = Point.X - Area.Min.X;
		if (FMath::Abs(X - (bSidearm ? SidearmPreviousX : ClassPreviousX)) <= 23) return -1;
		return FMath::Abs(X - (bSidearm ? SidearmNextX : ClassNextX)) <= 23 ? 1 : 0;
	}
};
}
