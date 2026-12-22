#pragma once

#include "CoreMinimal.h"

class AFieldGrenade;

/**
 * One smoke cloud. Its shape follows only from the replicated origin and start time, so every
 * player sees the same area at the same moment. There is no randomness and no quality setting here.
 */
namespace FieldSmoke
{
	constexpr float GrowSeconds = 1.5f;
	constexpr float FadeSeconds = 2.5f;
	constexpr float Seconds = 12.f;
	/** Extinction in the middle of a puff of radius one. It falls to zero at the edge. */
	constexpr float Extinction = 8.f;
	/** Optical depth that hides names and markers. About half of the light is gone. */
	constexpr float HiddenDepth = .7f;
	/** The picture has lumps that make a puff at most this much wider. */
	constexpr float Swell = 1.12f;
	/** The unlit material that draws Depth for every pixel, from tools/art/field_smoke.py. */
	inline constexpr const TCHAR* MaterialPackage = TEXT("/Game/ProMod/Weapons/Field/Smoke/M_FieldSmoke");
	/** A cube of one metre at this scale, around this point, holds the whole cloud. */
	constexpr double CubeScale = 9.2;
	inline const FVector Middle(0, 0, 130);

	struct FPuff
	{
		FVector Offset;
		float Radius;
	};
	inline constexpr int32 PuffCount = 4;
	CALLOFPROMOD_API const FPuff& Puff(int32 Index);

	/** Size from 0 to 1. */
	CALLOFPROMOD_API float Growth(double Age);
	/** Thickness from 0 to 1. */
	CALLOFPROMOD_API float Density(double Age);
	/** Optical depth between two points, with every puff this much wider. */
	CALLOFPROMOD_API float Depth(const FVector& Origin, double Age, const FVector& From, const FVector& To, float Wide = 1.f);
	/** All clouds in this world together, up to the outside of the lumps. */
	CALLOFPROMOD_API bool Hides(const UWorld& World, const FVector& From, const FVector& To);

	void PlayRelease(const AFieldGrenade& Source);
}
