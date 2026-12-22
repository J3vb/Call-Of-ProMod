#include "Input/DigitRow.h"

#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#endif

namespace ProMod
{
namespace
{
TArray<FKey, TInlineAllocator<10>> ActiveDigitRow()
{
	TArray<FKey, TInlineAllocator<10>> Layout;
#if PLATFORM_WINDOWS
	// Slate resolves a key press through the same two calls, so both agree on the name.
	for (uint32 Code = '0'; Code <= '9'; ++Code)
	{
		Layout.Add(FInputKeyManager::Get().GetKeyFromCodes(Code, ::MapVirtualKeyW(Code, MAPVK_VK_TO_CHAR)));
	}
#endif
	return Layout;
}
}

FKey FDigitRow::Normalize(FKey Key, TConstArrayView<FKey> Layout)
{
	static const FKey Digits[] = { EKeys::Zero, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four,
		EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
	if (!Key.IsValid() || MakeArrayView(Digits).Contains(Key)) return Key;
	const int32 Digit = Layout.Find(Key);
	return Digit >= 0 && Digit < UE_ARRAY_COUNT(Digits) ? Digits[Digit] : Key;
}

FKey FDigitRow::Normalize(FKey Key)
{
	const auto Layout = ActiveDigitRow();
	return Normalize(Key, Layout);
}

bool FDigitRow::IsShifted()
{
	const auto Layout = ActiveDigitRow();
	return Layout.Num() > 1 && Layout[1].IsValid() && Layout[1] != EKeys::One;
}
}
