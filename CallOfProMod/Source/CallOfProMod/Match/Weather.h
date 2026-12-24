#pragma once

#include "CoreMinimal.h"

/** Time of day and weather of Crash. The host picks one, the game state sends it to everybody. */
namespace FieldWeather
{
inline constexpr int32 Day = 0;
inline constexpr int32 Sunrise = 1;
inline constexpr int32 Night = 2;
inline constexpr int32 Rain = 3;
inline constexpr int32 Count = 4;

inline int32 Clean(int32 Value) { return Value > 0 && Value < Count ? Value : Day; }

inline const TCHAR* Label(int32 Value)
{
	static const TCHAR* const Labels[Count] = { TEXT("MIDDAY"), TEXT("SUNRISE"), TEXT("NIGHT"), TEXT("RAIN") };
	return Labels[Clean(Value)];
}
}
