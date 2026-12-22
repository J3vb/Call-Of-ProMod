#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

namespace ProMod
{
/** The number row above the letters. AZERTY names these keys after their unshifted symbols. */
struct FDigitRow
{
	/** Turn a symbol from the number row into its digit key. Leave every other key unchanged. */
	static FKey Normalize(FKey Key);
	/** Layout holds the keys reported by the physical digits 0 through 9. */
	static FKey Normalize(FKey Key, TConstArrayView<FKey> Layout);
	/** True when the active layout needs Shift for digits. */
	static bool IsShifted();
};
}
