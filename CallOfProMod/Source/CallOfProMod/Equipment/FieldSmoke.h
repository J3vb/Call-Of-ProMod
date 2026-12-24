#pragma once

#include "CoreMinimal.h"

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
	inline constexpr int32 PuffCount = 8;
	CALLOFPROMOD_API const FPuff& Puff(int32 Index);

	/** Every point of a full-grown cloud lies within this distance of Middle. */
	constexpr double Reach = 460.;

	/** What made a gap. It decides the size and how long the gap stays. */
	enum class ECut : uint8 { Bullet, Pellets, Blast };
	/** A part of the cloud without smoke at one moment: a tunnel with flat ends, or a ball when both ends are equal. */
	struct FGap
	{
		FVector From;
		FVector To;
		double Radius;
	};
	/** The material has room for this many at once. */
	inline constexpr int32 MaxGaps = 12;
	/** The picture makes the wall of a gap rough by widening it at most this much. */
	constexpr float Ragged = 1.35f;
	using FGaps = TArray<FGap, TInlineAllocator<MaxGaps>>;

	/** When a gap is fully open and when the smoke has closed it, in seconds. */
	CALLOFPROMOD_API double OpenSeconds(ECut Cut);
	CALLOFPROMOD_API double GapSeconds(ECut Cut);
	CALLOFPROMOD_API double GapRadius(ECut Cut, double Age);

	/** Size from 0 to 1. */
	CALLOFPROMOD_API float Growth(double Age);
	/** Thickness from 0 to 1. */
	CALLOFPROMOD_API float Density(double Age);
	/** Optical depth between two points, with every puff this much wider and without the smoke in the gaps. */
	CALLOFPROMOD_API float Depth(const FVector& Origin, double Age, const FVector& From, const FVector& To, float Wide = 1.f,
		TConstArrayView<FGap> Gaps = {});
	/** All clouds in this world together, up to the outside of the lumps. */
	CALLOFPROMOD_API bool Hides(const UWorld& World, const FVector& From, const FVector& To);

	/** Server only. A shot or a frag opens a gap in every cloud on its way that reacts. */
	CALLOFPROMOD_API void Pierce(UWorld& World, const FVector& From, const FVector& To, ECut Cut = ECut::Bullet);
	CALLOFPROMOD_API void Blow(UWorld& World, const FVector& Center);
}
