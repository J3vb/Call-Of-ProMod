#pragma once

#include "CoreMinimal.h"

/** Which weapons of the table have their own model in this build. The others stay out of the menus. */
namespace FieldArsenal
{
	/** True once the model is imported, together with its separate scope if it has one. */
	bool HasModel(int32 Slot);

	/** The next weapon with its own model, in table order. Any other weapon can be the starting point. */
	int32 Next(int32 Slot, int32 Step);

	/** What a ProMod class can carry in this build. The first choice is always there and borrows a model if needed. */
	TArray<int32, TInlineAllocator<8>> Primaries(int32 ClassId);
	TArray<int32, TInlineAllocator<8>> Sidearms();
}
