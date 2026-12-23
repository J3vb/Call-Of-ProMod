#include "Equipment/FieldArsenal.h"

#include "Containers/StaticArray.h"
#include "Equipment/FieldWeapons.h"
#include "Misc/PackageName.h"

namespace FieldArsenal
{
	static TArray<int32, TInlineAllocator<8>> Pick(TConstArrayView<int32> List)
	{
		TArray<int32, TInlineAllocator<8>> Result;
		for (const int32 Slot : List)
		{
			if (FieldTuning::IsWeapon(Slot) && (Result.IsEmpty() || HasModel(Slot))) Result.Add(Slot);
		}
		return Result;
	}

	bool HasModel(int32 Slot)
	{
		static const auto Found = []
		{
			const FString Folder(TEXT("/Game/ProMod/Weapons/Field/"));
			TStaticArray<bool, FieldTuning::WeaponCount> Result;
			for (const auto& Row : FieldTuning::Weapons)
			{
				Result[Row.Slot] = FPackageName::DoesPackageExist(Folder + TEXT("SKM_") + Row.Model) &&
					(!Row.ScopePart || FPackageName::DoesPackageExist(Folder + TEXT("SM_") + Row.ScopePart));
			}
			return Result;
		}();
		return FieldTuning::IsWeapon(Slot) && Found[Slot];
	}

	int32 Next(int32 Slot, int32 Step)
	{
		const int32 Direction = Step < 0 ? -1 : 1;
		int32 Result = FieldTuning::IsWeapon(Slot) ? Slot : Direction > 0 ? FieldTuning::WeaponCount - 1 : 0;
		for (int32 I = 0; I < FieldTuning::WeaponCount; ++I)
		{
			Result = (Result + Direction + FieldTuning::WeaponCount) % FieldTuning::WeaponCount;
			if (HasModel(Result)) return Result;
		}
		return Slot;
	}

	TArray<int32, TInlineAllocator<8>> Primaries(int32 ClassId)
	{
		if (ClassId < 0 || ClassId >= FieldTuning::ClassCount) return {};
		return Pick(FieldTuning::ClassWeapons[ClassId]);
	}

	TArray<int32, TInlineAllocator<8>> Sidearms()
	{
		return Pick(FieldTuning::ClassSidearms);
	}
}
