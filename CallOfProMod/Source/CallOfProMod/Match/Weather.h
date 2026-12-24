#pragma once

#include "CoreMinimal.h"

/**
 * Time of day and rain of Crash. The host picks both, the game state sends them to everybody as one number:
 * the time of day, plus three when it rains.
 */
namespace FieldWeather
{
inline constexpr int32 Day = 0;
inline constexpr int32 Sunrise = 1;
inline constexpr int32 Night = 2;
inline constexpr int32 Times = 3;
inline constexpr int32 Rain = Times + Day;
inline constexpr int32 SunriseRain = Times + Sunrise;
inline constexpr int32 NightRain = Times + Night;
inline constexpr int32 Count = 2 * Times;

inline int32 Clean(int32 Value) { return Value > 0 && Value < Count ? Value : Day; }
inline int32 Time(int32 Value) { return Clean(Value) % Times; }
inline bool IsRain(int32 Value) { return Clean(Value) >= Times; }
/** Way is 1 forward and -1 back. */
inline int32 NextTime(int32 Value, int32 Way) { return (Time(Value) + Way + Times) % Times + (IsRain(Value) ? Times : 0); }
inline int32 SwitchRain(int32 Value) { return Time(Value) + (IsRain(Value) ? 0 : Times); }

inline const TCHAR* TimeLabel(int32 Value)
{
	static const TCHAR* const Labels[Times] = { TEXT("MIDDAY"), TEXT("SUNRISE"), TEXT("NIGHT") };
	return Labels[Time(Value)];
}
}
