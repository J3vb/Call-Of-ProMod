#pragma once

#include "Equipment/FieldArsenal.h"
#include "InputCoreTypes.h"
#include "UI/Loadouts.h"
#include "UI/MenuLayout.h"

namespace ProMod
{
// Class availability is a projection of replicated match state. Never save it to a profile.
struct FClassMenu
{
	static constexpr int32 Count = FieldTuning::ClassCount;
	static constexpr int32 Sidearm = Count; // The menu rows below the classes.
	static constexpr int32 Special = Count + 1; // Flash or smoke.
	static constexpr int32 Items = Count + 2;
	static constexpr int32 Own = Items; // Standard only: the own loadout instead of a class.
	static constexpr int32 Limits[Count] = { 0, 2, 1, 1 };
	bool bTeam = false;
	bool bOwn = false; // This match offers the own loadout.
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
	/** The class or own loadout behind a number key, or INDEX_NONE. */
	static int32 FromKey(const FKey& Key, bool bOwn = false)
	{
		if (bOwn && Key == EKeys::Five) return Own;
		const FKey Digits[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four };
		static_assert(UE_ARRAY_COUNT(Digits) == Count);
		for (int32 I = 0; I < Count; ++I) if (Key == Digits[I]) return I;
		return INDEX_NONE;
	}
	/** The row above or below, in the order on screen. The own loadout follows the classes. */
	static int32 Neighbor(int32 Item, int32 Step, int32 Total, bool bOwn)
	{
		if (!bOwn) return (Item + Step + Total) % Total;
		TArray<int32, TInlineAllocator<8>> Order;
		for (int32 I = 0; I < Total; ++I) if (I != Own) Order.Add(I);
		Order.Insert(Own, Count);
		return Order[(Order.Find(Item) + Step + Total) % Total];
	}
	/** The row of the saved choice in a standard match. */
	static int32 FromKit(int32 Kit) { return Kit == Count ? int32(Own) : FMath::Max(0, Kit); }
	bool CanRequest(int32 Id) const { return HasWeapon(Id) && Available[Id]; }
};

struct FLoadoutLayout : FMenuLayout
{
	enum : int32 { Weapon = FLoadouts::Count, Outfit, Name, Back, Count };
	// Arrow positions within a row: the preset fields, the class rows and the sidearm.
	static constexpr float FieldPreviousX = 180;
	static constexpr float FieldNextX = 420;
	static constexpr float ClassPreviousX = 272;
	static constexpr float ClassNextX = 448;
	static constexpr float SidearmPreviousX = 122;
	static constexpr float SidearmNextX = 278;

	using FMenuLayout::FMenuLayout;

	static FBox2D Row(bool bClasses, int32 I, bool bOwn = false)
	{
		if (bClasses && bOwn && I == FClassMenu::Own) return Box(80, 176 + 76 * FClassMenu::Count, 470, 72);
		if (bClasses && I < FClassMenu::Count) return Box(80, 176 + (bOwn ? 76 : 92) * I, 470, bOwn ? 72 : 86);
		if (bClasses && I == FClassMenu::Sidearm) return Box(620, 506, 300, 60);
		if (bClasses && I == FClassMenu::Special) return Box(1060, 506, 140, 60);
		if (bClasses || I == Back) return BackRow();
		if (I < FLoadouts::Count) return Box(80, 150 + 66 * I, 440, 60);
		return Box(620, 463 + 42 * (I - Weapon), 440, 38);
	}

	/** -1 or 1 on an arrow beside a class weapon or the sidearm, otherwise 0. The own loadout has the right one only. */
	static int32 ArmsStep(int32 I, FVector2D Point, bool bOwn = false)
	{
		const auto Area = Row(true, I, bOwn);
		if (bOwn && I == FClassMenu::Own) return FMath::Abs(Point.X - Area.Min.X - ClassNextX) <= 23 ? 1 : 0;
		const bool bSidearm = I == FClassMenu::Sidearm;
		if (I > FClassMenu::Sidearm) return 0;
		const double X = Point.X - Area.Min.X;
		if (FMath::Abs(X - (bSidearm ? SidearmPreviousX : ClassPreviousX)) <= 23) return -1;
		return FMath::Abs(X - (bSidearm ? SidearmNextX : ClassNextX)) <= 23 ? 1 : 0;
	}
};
}
