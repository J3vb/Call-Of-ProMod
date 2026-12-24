#pragma once

#include <array>
#include <cstdint>

namespace ProMod::FieldAudio
{
enum class EBus { Weapons, Movement, Match, Environment, Interface, Impacts, Tails, Count };
enum class EProfile { Fire, Handling, Step, Heavy, Soft, Objective, Ambience, Menu, Impact, Tail,
	PassBy, Bounce, Body, Blaze, Count };

struct FBusSettings
{
	float Gain;
	int Voices; // Voices at full gain. Any above this share the same total.
	int Limit;
	float Priority;
	float Peak; // No clip on this bus may have a louder sample.
};

// All buses together, full and at their peaks, stay under full scale.
// Reserve independent voice budgets so a burst cannot evict a step or objective.
// Weapons hold several overlapping shots, because each own shot plays two layers.
inline constexpr std::array<FBusSettings, int(EBus::Count)> Buses{{
	{.115f, 8, 14, 3.f, .57f}, {.060f, 4, 10, 4.f, .50f}, {.070f, 2, 4, 5.f, .57f}, {.026f, 3, 3, 1.f, .26f},
	{.036f, 2, 3, 2.f, .57f}, {.055f, 4, 10, 3.5f, .50f}, {.050f, 4, 6, 2.5f, .50f}
}};

struct FProfile
{
	EBus Bus;
	float InnerCm;
	float OuterCm;
};

inline constexpr std::array<FProfile, int(EProfile::Count)> Profiles{{
	{EBus::Weapons, 300, 12000}, {EBus::Weapons, 100, 1200},
	{EBus::Movement, 100, 2200}, {EBus::Movement, 100, 3200}, {EBus::Movement, 100, 600},
	{EBus::Match, 100, 2500}, {EBus::Environment, 200, 4000}, {EBus::Interface, 0, 0},
	{EBus::Impacts, 200, 4000}, {EBus::Tails, 600, 12000},
	{EBus::Impacts, 50, 700}, {EBus::Impacts, 100, 2500}, {EBus::Impacts, 100, 2000},
	{EBus::Environment, 200, 1800}
}};

inline constexpr float OmniCm = 20.f;
inline constexpr float DirectionalCm = 80.f;
inline constexpr float OccludedGain = .38f;
inline constexpr float OccludedHz = 1600.f;

// What stands between a sound and the ear. ProMod matches know only Open and Wall.
enum class ECover { Open, Edge, Wall, Deep, Count };

struct FCover
{
	float Gain;
	float Hz; // Zero leaves the sound as bright as it is.
};

// Edge is a corner, a crate or a door post that the sound bends around. Deep is a thick wall or a second one.
// Deep takes away highs and no level, so nobody can hide better than behind a plain wall.
inline constexpr std::array<FCover, int(ECover::Count)> Covers{{
	{1.f, 0.f}, {.72f, 4500.f}, {OccludedGain, OccludedHz}, {OccludedGain, 900.f}
}};

// A voice of which only the ring of the room is left counts for this part of a voice.
inline constexpr float RingShare = .2f;
inline constexpr int RingLimit = 8;

// Supplied only after the authority has selected eligible recipients.
enum class ERecipient { Denied, Owner, Other };
enum class ERoute { Owner2D, Others3D, Public3D, Public2D };

constexpr bool CanRender(bool bLocal, bool bDedicated, int LocalPlayers)
{
	return bLocal && !bDedicated && LocalPlayers == 1;
}

constexpr bool IsSpatial(ERoute Route)
{
	return Route == ERoute::Others3D || Route == ERoute::Public3D;
}

constexpr bool CanHear(ERecipient Recipient, ERoute Route)
{
	switch (Route)
	{
	case ERoute::Owner2D: return Recipient == ERecipient::Owner;
	case ERoute::Others3D: return Recipient == ERecipient::Other;
	case ERoute::Public3D:
	case ERoute::Public2D: return Recipient == ERecipient::Owner || Recipient == ERecipient::Other;
	}
	return false;
}

struct FAudioEvent
{
	std::uint64_t Epoch;
	std::uint64_t Stream; // Stable source and layer, shared by prediction and confirmation.
	std::uint64_t Sequence;
};

// One instance per listener. Never evict history mid-round to make space for a new ID.
class FPlaybackGate
{
public:
	bool Reset(std::uint64_t NextEpoch)
	{
		if (NextEpoch <= Epoch) return false;
		Epoch = NextEpoch;
		Used = 0;
		return true;
	}

	bool Consume(FAudioEvent Event, bool bLoopChange)
	{
		if (!Epoch || Event.Epoch != Epoch || !Event.Stream || !Event.Sequence) return false;
		for (unsigned Index = 0; Index < Used; ++Index)
		{
			FHistory& Entry = History[Index];
			if (Entry.Stream != Event.Stream) continue;
			if (Event.Sequence > Entry.Latest)
			{
				const auto Gap = Event.Sequence - Entry.Latest;
				Entry.Seen = (Gap >= 64 ? 0 : Entry.Seen << Gap) | 1;
				Entry.Latest = Event.Sequence;
				return true;
			}
			// A late start must never revive a stopped loop. Allow reordered one-shots once.
			const auto Age = Entry.Latest - Event.Sequence;
			if (bLoopChange || Age >= 64) return false;
			const auto Bit = std::uint64_t{1} << Age;
			if (Entry.Seen & Bit) return false;
			Entry.Seen |= Bit;
			return true;
		}
		if (Used == History.size()) return false;
		History[Used++] = {Event.Stream, Event.Sequence, 1};
		return true;
	}

private:
	struct FHistory { std::uint64_t Stream, Latest, Seen; };
	std::array<FHistory, 128> History{};
	std::uint64_t Epoch = 0;
	unsigned Used = 0;
};
}
