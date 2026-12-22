#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Audio/CueBank.h"
#include "Equipment/FieldTuning.h"
#include "Misc/Crc.h"
#include "Sound/SoundWave.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FProModBankTest, "CallOfProMod.Audio.Bank",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FProModBankTest::RunTest(const FString& Parameters)
{
	using namespace ProMod::FieldAudio;
	FCueBank Bank;
	if (!TestTrue(TEXT("All five staged manifests and PCM payloads load"), Bank.Load())) return false;
	TestEqual(TEXT("Distinct valid IDs"), Bank.Num(), 350);
	TestNull(TEXT("Missing cues stay silent"), Bank.Draw(TEXT("../missing"), EProfile::Menu).Wave);

	// Generate in memory. No mixer or output device is required.
	for (const TCHAR* Id : {TEXT("Environment.Training.Room"), TEXT("Environment.Rooftops.Traffic"),
		TEXT("Environment.Courtyard.Air")})
	{
		const FClip Bed = Bank.Draw(Id, EProfile::Ambience);
		if (!TestTrue(Id, Bed.Wave && Bed.bLoop && Bed.Wave->bLooping && !Bed.bSpatial &&
			Bed.Wave->NumChannels == 2 && Bed.Wave->GetSampleRateForCurrentPlatform() == 48000.f)) return false;
		const int32 Bytes = int32(Bed.Wave->GetNumFrames()) * 4;
		TArray<uint8> Data;
		Data.SetNumUninitialized(Bytes + 2048);
		const int32 Generated = Bed.Wave->GeneratePCMData(Data.GetData(), Data.Num() / 2);
		TestTrue(TEXT("Stereo loop wraps within a render block"), Generated == Data.Num() && Bytes > 2048 &&
			FMemory::Memcmp(Data.GetData(), Data.GetData() + Bytes, 2048) == 0);
	}

	const auto Key = Bank.Draw(TEXT("Match.Case.Key06"), EProfile::Objective);
	const auto Repeat = Bank.Draw(TEXT("Match.Case.Key06"), EProfile::Objective);
	if (!TestTrue(TEXT("Exact private pad has independent cursors"),
		Key.Wave && Repeat.Wave && Key.Wave != Repeat.Wave && !Key.bSpatial && !Key.bLoop &&
		Key.Wave->NumChannels == 1 && Key.Wave->GetNumFrames() > 1024)) return false;
	uint8 First[2048], Other[2048];
	const uint8 Silence[2048]{};
	TestTrue(TEXT("Overlapping voices start on the same samples"),
		Key.Wave->GeneratePCMData(First, 1024) == 2048 && Repeat.Wave->GeneratePCMData(Other, 1024) == 2048 &&
		FMemory::Memcmp(First, Other, 2048) == 0 && FMemory::Memcmp(First, Silence, 2048) != 0);
	TArray<uint8> Tail;
	Tail.Init(255, Key.Wave->GetNumFrames() * 2);
	TestTrue(TEXT("One-shot does not wrap"), Key.Wave->GeneratePCMData(Tail.GetData(), Tail.Num() / 2) == Tail.Num() &&
		FMemory::Memcmp(Tail.GetData() + Tail.Num() - 2048, Silence, 2048) == 0);

	uint32 Previous = 0;
	for (int32 Cycle = 0; Cycle < 3; ++Cycle)
	{
		TSet<uint32> Heard;
		for (int32 I = 0; I < 6; ++I)
		{
			const auto Step = Bank.Draw(TEXT("Movement.Concrete.Sprint"), EProfile::Heavy);
			if (!TestTrue(TEXT("Spatial sprint"), Step.Wave && Step.bSpatial && !Step.bLoop &&
				Step.Wave->NumChannels == 1 && Step.Wave->GeneratePCMData(First, 1024) == 2048)) return false;
			const uint32 Signature = FCrc::MemCrc32(First, 2048);
			if (Cycle || I) TestTrue(TEXT("No adjacent repeat across refills"), Signature != Previous);
			Heard.Add(Signature);
			Previous = Signature;
		}
		TestEqual(TEXT("All takes before refill"), Heard.Num(), 6);
	}
	TestNotNull(TEXT("Weapon group"), Bank.Draw(TEXT("Weapons.Kestrel.ShotWorld"), EProfile::Fire).Wave);
	const auto& Kestrel = FieldTuning::Spec(FieldWeapon::Kestrel);
	for (const float Duration : {Kestrel.Reload, Kestrel.EmptyReload})
	{
		const FClip Clip = Bank.Draw(TEXT("Weapons.Kestrel.Reload"), EProfile::Handling, Duration);
		if (!TestNotNull(TEXT("Timed reload"), Clip.Wave)) return false;
		TArray<int16> Samples;
		Samples.SetNumUninitialized(FMath::RoundToInt(Duration * 48000));
		Clip.Wave->GeneratePCMData(reinterpret_cast<uint8*>(Samples.GetData()), Samples.Num());
		auto Peak = [&](float Fraction)
		{
			int32 High = 0;
			const int32 Start = FMath::RoundToInt(Samples.Num() * Fraction);
			for (int32 I = Start; I < Start + 960; ++I) High = FMath::Max(High, FMath::Abs(int32(Samples[I])));
			return High;
		};
		TestTrue(TEXT("One release and seat with quiet gap"), Peak(.25f) > 2000 &&
			Peak(.5f) == 0 && Peak(.72f) > 2000);
	}
	TestNotNull(TEXT("Menu group"), Bank.Draw(TEXT("Interface.Menu.Select"), EProfile::Menu).Wave);
	return true;
}

#endif
