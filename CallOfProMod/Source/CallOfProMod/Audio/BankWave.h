#pragma once

#include "Audio/RoomEcho.h"
#include "Sound/SoundWaveProcedural.h"
#include "BankWave.generated.h"

namespace ProMod::FieldAudio { class FCueBank; }

// Each playing voice owns its render cursor. The backing samples outlive map travel.
UCLASS(Transient)
class UProModBankWave final : public USoundWaveProcedural
{
	GENERATED_BODY()

public:
	virtual int32 GeneratePCMData(uint8* PCMData, int32 SamplesNeeded) override;
	/** Let this clip ring in a room of so many metres. Call it before the clip plays.
	 *  Returns the seconds that it lasts longer, or zero for a clip that can't ring. */
	float RingIn(float Metres, float BusPeak);

private:
	friend class ProMod::FieldAudio::FCueBank;
	TSharedPtr<const TArray<uint8>> Samples;
	int32 Cursor = 0;
	TUniquePtr<ProMod::FieldAudio::FRoomVoice> Room;
};
