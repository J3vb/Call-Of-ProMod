#include "Audio/MixPolicy.h"

#include <cassert>
#include <iostream>

using namespace ProMod::FieldAudio;

int main()
{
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
	std::cout << OmniCm << ' ' << DirectionalCm << ' ' << OccludedGain << ' ' << OccludedHz << '\n';
	for (const auto& Profile : Profiles)
	{
		assert(Profile.Bus == EBus::Interface || Profile.OuterCm > Profile.InnerCm);
		const auto& Bus = Buses[int(Profile.Bus)];
		std::cout << int(Profile.Bus) << ' ' << Profile.InnerCm << ' ' << Profile.OuterCm
			<< ' ' << Bus.Gain << ' ' << Bus.Voices << ' ' << Bus.Peak << '\n';
	}
}
