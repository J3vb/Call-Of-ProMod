#include "Audio/MixPolicy.h"
#include "Audio/RoomEcho.h"

#include <cassert>
#include <chrono>
#include <cstdlib>
#include <iostream>
#include <string>

using namespace ProMod::FieldAudio;

// Render one clip in a room. Reads the clip from standard input as text, for the offline preview.
static int Render(float Metres)
{
	std::vector<float> Clip;
	for (float Sample; std::cin >> Sample;) Clip.push_back(Sample);
	FRoomVoice Voice(Metres, int(Clip.size()), Buses[int(EBus::Movement)].Peak);
	for (int I = 0; I < Voice.Frames(); ++I) std::cout << Voice.Next(I < int(Clip.size()) ? Clip[I] : 0.f) << '\n';
	return 0;
}

static void CheckRooms()
{
	for (const float Metres : {0.f, 2.f, 5.f, 16.f, 500.f})
	{
		constexpr int Clip = 4800;
		FRoomVoice Voice(Metres, Clip, .5f);
		assert(Voice.Frames() > Clip + 9600 && Voice.Frames() < Clip + 38400);
		float Last = 0.f, Ring = 0.f, First = 0.f;
		// The worst case: a clip at full scale that changes sign with every few samples.
		for (int I = 0; I < Voice.Frames(); ++I)
		{
			Last = Voice.Next(I < Clip ? (I / 12 % 2 ? .5f : -.5f) : 0.f);
			assert(std::isfinite(Last) && std::abs(Last) <= .5f);
			if (I == 0) First = Last;
			if (I >= Clip)
			{
				Ring = std::max(Ring, std::abs(Last));
				assert(std::abs(Last) <= .5f * RingShare);
			}
		}
		assert(First == -.5f && Ring > .001f && std::abs(Last) < .0001f);
		assert(Voice.IsOver() && Voice.Next(1.f) == 0.f);
	}
	assert(Covers[int(ECover::Open)].Gain == 1.f && Covers[int(ECover::Open)].Hz == 0.f);
	assert(Covers[int(ECover::Wall)].Gain == .38f && Covers[int(ECover::Wall)].Hz == 1600.f);
	for (int I = 1; I < int(ECover::Count); ++I)
	{
		assert(Covers[I].Gain <= Covers[I - 1].Gain && Covers[I].Gain >= OccludedGain && Covers[I].Hz > 0);
		assert(I == 1 || Covers[I].Hz < Covers[I - 1].Hz);
	}
	assert(RingShare > 0 && RingShare < 1 && RingLimit > 0);
}

// Seconds of processor time for one second of one echoing voice.
static int Bench()
{
	FRoomVoice Voice(6.f, 48000 * 60, .5f);
	float Sum = 0.f;
	const auto Start = std::chrono::steady_clock::now();
	for (int I = 0; I < 48000 * 60; ++I) Sum += Voice.Next(float(I % 97) / 300.f);
	std::cout << std::chrono::duration<double>(std::chrono::steady_clock::now() - Start).count() / 60. << ' ' << Sum << '\n';
	return 0;
}

int main(int Count, char** Arguments)
{
	if (Count == 3 && std::string(Arguments[1]) == "room") return Render(float(std::atof(Arguments[2])));
	if (Count == 2 && std::string(Arguments[1]) == "bench") return Bench();
	CheckRooms();
	assert(CanRender(true, false, 1));
	assert(!CanRender(false, false, 1));
	assert(!CanRender(true, true, 1));
	assert(!CanRender(true, false, 0) && !CanRender(true, false, 2));
	for (const auto Route : {ERoute::Public2D, ERoute::Public3D, ERoute::Others3D, ERoute::Owner2D})
	{
		assert(!CanHear(ERecipient::Denied, Route));
	}
	assert(!CanHear(ERecipient::Other, ERoute::Owner2D));
	assert(!CanHear(ERecipient::Owner, ERoute::Others3D));
	assert(CanHear(ERecipient::Other, ERoute::Others3D));
	assert(IsSpatial(ERoute::Public3D) && !IsSpatial(ERoute::Public2D));

	FPlaybackGate Host, Remote;
	const FAudioEvent Shot{1, 10, 4};
	assert(!Host.Consume(Shot, false));
	assert(Host.Reset(1) && Remote.Reset(1));
	assert(CanHear(ERecipient::Owner, ERoute::Owner2D) && Host.Consume(Shot, false));
	assert(CanHear(ERecipient::Owner, ERoute::Public3D) && !Host.Consume(Shot, false));
	assert(CanHear(ERecipient::Other, ERoute::Public3D) && Remote.Consume(Shot, false));
	assert(!Remote.Consume(Shot, false));
	assert(Host.Consume({1, 11, 4}, false)); // Intentional second layer.
	assert(!Host.Consume({1, 0, 4}, false) && !Host.Consume({1, 10, 0}, false));
	assert(!Host.Reset(1) && !Host.Consume(Shot, false));
	assert(Host.Consume({1, 10, 3}, false) && !Host.Consume({1, 10, 3}, false));
	assert(Host.Consume({1, 10, 70}, false) && !Host.Consume(Shot, false));
	assert(Host.Consume({1, 10, 7}, false) && !Host.Consume({1, 10, 6}, false));
	assert(Host.Consume({1, 10, 200}, false) && !Host.Consume({1, 10, 70}, false));
	assert(Host.Consume({1, 12, 2}, true) && !Host.Consume({1, 12, 1}, true));
	assert(!Host.Consume({2, 10, 4}, false) && Host.Reset(2) && !Host.Reset(1));
	assert(!Host.Consume(Shot, false) && Host.Consume({2, 10, 4}, false));
	for (unsigned Id = 1; Id <= 128; ++Id) assert(Host.Consume({2, Id, 5}, false));
	assert(!Host.Consume({2, 129, 5}, false) && !Host.Consume({2, 1, 5}, false));

	float Peak = 0.f;
	for (const auto& Bus : Buses)
	{
		assert(Bus.Voices > 0 && Bus.Limit >= Bus.Voices && Bus.Priority > 0 && Bus.Gain > 0);
		assert(Bus.Peak > 0 && Bus.Peak < 1);
		Peak += Bus.Voices * Bus.Gain * Bus.Peak;
	}
	assert(Peak < 1.f);
	assert(DirectionalCm > OmniCm && OmniCm > 0);
	assert(OccludedGain > 0 && OccludedGain < 1 && OccludedHz > 0 && OccludedHz < 20000);

	// Export the same parameters for the offline reference render.
	std::cout << OmniCm << ' ' << DirectionalCm << ' ' << OccludedGain << ' ' << OccludedHz;
	for (const auto& Cover : Covers) std::cout << ' ' << Cover.Gain << ' ' << Cover.Hz;
	std::cout << '\n';
	for (const auto& Profile : Profiles)
	{
		assert(Profile.Bus == EBus::Interface || Profile.OuterCm > Profile.InnerCm);
		const auto& Bus = Buses[int(Profile.Bus)];
		std::cout << int(Profile.Bus) << ' ' << Profile.InnerCm << ' ' << Profile.OuterCm
			<< ' ' << Bus.Gain << ' ' << Bus.Voices << ' ' << Bus.Peak << '\n';
	}
}
