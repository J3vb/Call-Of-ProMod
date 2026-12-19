#pragma once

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

private:
	friend class ProMod::FieldAudio::FCueBank;
	TSharedPtr<const TArray<uint8>> Samples;
	int32 Cursor = 0;
};
