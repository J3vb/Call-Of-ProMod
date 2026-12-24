#pragma once

#include "Audio/MixPolicy.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <vector>

namespace ProMod::FieldAudio
{
// The answer of a room to one short mono sound. Portable, so that the offline preview renders what the game plays.
// A few early reflections from the walls, then four delay lines that feed each other and lose their highs.
class FRoomEcho
{
public:
	static constexpr float Rate = 48000.f;
	static constexpr float Smallest = 2.f;
	static constexpr float Largest = 16.f;

	explicit FRoomEcho(float Metres)
	{
		const float Size = std::isfinite(Metres) ? std::clamp(Metres, Smallest, Largest) : Smallest;
		const float Decay = .28f + .035f * Size;
		Ring = int(.75f * Decay * Rate);
		constexpr std::array<float, 4> Way{1.f, 1.27f, 1.61f, 1.93f};
		for (int I = 0; I < 4; ++I)
		{
			// The crossing of a small room is shorter than the ear can separate.
			Length[I] = int(Rate * (.009f + .0021f * Size) * Way[I]) | 1;
			Keep[I] = .5f * std::pow(10.f, -3.f * float(Length[I]) / (Decay * Rate));
			Early[I] = std::max(1, int(float(Length[I]) * .53f));
			Lines[I].assign(Length[I], 0.f);
		}
	}

	/** Frames that still sound after the last sample of the clip. */
	int Frames() const { return Ring; }

	/** Only the reflections. The caller adds the direct sound. */
	float Next(float In)
	{
		// Leave the lows out. They would only make every step boom.
		Low += .032f * (In - Low);
		const float Feed = In - Low;
		std::array<float, 4> Out;
		float Near = 0.f;
		for (int I = 0; I < 4; ++I)
		{
			auto& Line = Lines[I];
			Damped[I] += .42f * (Line[Cursor[I]] - Damped[I]);
			Out[I] = Damped[I];
			int Tap = Cursor[I] - Early[I];
			if (Tap < 0) Tap += Length[I];
			Near += (I & 1 ? -.16f : .16f) * Line[Tap];
		}
		const float A = Out[0] + Out[1], B = Out[0] - Out[1], C = Out[2] + Out[3], D = Out[2] - Out[3];
		const std::array<float, 4> Mixed{A + C, B + D, A - C, B - D};
		for (int I = 0; I < 4; ++I)
		{
			Lines[I][Cursor[I]] = Feed + Keep[I] * Mixed[I];
			if (++Cursor[I] == Length[I]) Cursor[I] = 0;
		}
		return Near + .2f * (Out[0] - Out[1] + Out[2] - Out[3]);
	}

private:
	std::array<std::vector<float>, 4> Lines;
	std::array<int, 4> Length{}, Early{}, Cursor{};
	std::array<float, 4> Keep{}, Damped{};
	float Low = 0.f;
	int Ring = 0;
};

// Plays a clip in a room, one sample at a time. Silent once the ring is over.
class FRoomVoice
{
public:
	/** Peak is that of the bus. The ring stays under the part of a voice that it counts for. */
	FRoomVoice(float Metres, int ClipFrames, float BusPeak) : Echo(Metres), Clip(ClipFrames), Peak(BusPeak) {}

	int Frames() const { return Clip + Echo.Frames(); }
	bool IsOver() const { return At >= Frames(); }

	float Next(float In)
	{
		const int Left = Frames() - At;
		const bool bRing = At++ >= Clip;
		if (Left <= 0) return 0.f;
		const float Wet = Echo.Next(bRing ? 0.f : In);
		if (!bRing) return std::clamp(In + Wet, -Peak, Peak);
		// End on silence.
		const float Fade = std::min(1.f, float(Left) / 4800.f);
		return std::clamp(Wet * Fade, -Peak * RingShare, Peak * RingShare);
	}

private:
	FRoomEcho Echo;
	int Clip;
	float Peak;
	int At = 0;
};
}
