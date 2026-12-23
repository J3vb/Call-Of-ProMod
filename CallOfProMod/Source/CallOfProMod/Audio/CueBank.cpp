#include "Audio/CueBank.h"

#include "Algo/RandomShuffle.h"
#include "Audio/BankWave.h"
#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonSerializer.h"

int32 UProModBankWave::GeneratePCMData(uint8* PCMData, int32 SamplesNeeded)
{
	if (!Samples || Samples->IsEmpty() || SamplesNeeded <= 0 || SamplesNeeded > MAX_int32 / 2) return 0;
	const int32 Bytes = SamplesNeeded * 2;
	int32 Written = 0;
	if (Room)
	{
		const auto* In = reinterpret_cast<const int16*>(Samples->GetData());
		auto* Out = reinterpret_cast<int16*>(PCMData);
		const int32 Count = Samples->Num() / 2;
		int32 Read = Cursor / 2;
		for (int32 I = 0; I < SamplesNeeded; ++I)
		{
			const float Dry = Read < Count ? In[Read++] / 32768.f : 0.f;
			Out[I] = int16(Room->Next(Dry) * 32767.f);
		}
		Cursor = Read * 2;
		// The wave itself waits for garbage collection. Hand the memory of the room back at once.
		if (Room->IsOver())
		{
			Cursor = Samples->Num();
			Room.Reset();
		}
		return Bytes;
	}
	while (Written < Bytes && Cursor < Samples->Num())
	{
		const int32 Block = FMath::Min(Bytes - Written, Samples->Num() - Cursor);
		FMemory::Memcpy(PCMData + Written, Samples->GetData() + Cursor, Block);
		Written += Block;
		Cursor += Block;
		if (bLooping && Cursor == Samples->Num()) Cursor = 0;
	}
	// One-shots are stopped by the mixer. Pad the final callback rather than replay the attack.
	if (Written < Bytes) FMemory::Memzero(PCMData + Written, Bytes - Written);
	return Bytes;
}

float UProModBankWave::RingIn(float Metres, float BusPeak)
{
	if (Room || bLooping || NumChannels != 1 || !Samples) return 0.f;
	const int32 Dry = (Samples->Num() - Cursor) / 2;
	Room = MakeUnique<ProMod::FieldAudio::FRoomVoice>(Metres, Dry, BusPeak);
	SetNumFrames(Room->Frames());
	Duration = float(Room->Frames()) / 48000.f;
	return float(Room->Frames() - Dry) / 48000.f;
}

namespace ProMod::FieldAudio
{
namespace
{
	constexpr int32 BankRate = 48000;

	// All five generators emit this canonical PCM layout, with no optional RIFF chunks.
	struct FBankHeader
	{
		uint8 Riff[4];
		uint32 RiffBytes;
		uint8 WaveFormat[8];
		uint32 FormatBytes;
		uint16 Codec, Channels;
		uint32 Rate, ByteRate;
		uint16 FrameBytes, Bits;
		uint8 Data[4];
		uint32 DataBytes;
	};
	static_assert(sizeof(FBankHeader) == 44 && PLATFORM_LITTLE_ENDIAN);

	bool ReadPCM(const FString& Path, bool bSpatial, int64& RemainingBytes,
		TSharedPtr<const TArray<uint8>>& PCM, int32& Channels)
	{
		TUniquePtr<FArchive> File(IFileManager::Get().CreateFileReader(*Path));
		FBankHeader H{};
		if (!File || File->TotalSize() <= 44 || File->TotalSize() - 44 > RemainingBytes) return false;
		File->Serialize(&H, sizeof(H));
		if (File->IsError() || FMemory::Memcmp(H.Riff, "RIFF", 4) || H.RiffBytes != File->TotalSize() - 8 ||
			FMemory::Memcmp(H.WaveFormat, "WAVEfmt ", 8) || H.FormatBytes != 16 || H.Codec != 1 ||
			(H.Channels != 1 && (bSpatial || H.Channels != 2)) || H.Bits != 16 || H.Rate != BankRate ||
			H.FrameBytes != 2 * H.Channels || H.ByteRate != H.Rate * H.FrameBytes ||
			FMemory::Memcmp(H.Data, "data", 4) || H.DataBytes != File->TotalSize() - 44 ||
			H.DataBytes % H.FrameBytes != 0) return false;

		auto Bytes = MakeShared<TArray<uint8>>();
		Bytes->SetNumUninitialized(H.DataBytes);
		File->Serialize(Bytes->GetData(), H.DataBytes);
		if (File->IsError()) return false;
		RemainingBytes -= H.DataBytes;
		PCM = Bytes;
		Channels = H.Channels;
		return true;
	}

	bool IsBankPath(const FString& File)
	{
		if (!File.EndsWith(TEXT(".wav"), ESearchCase::CaseSensitive)) return false;
		bool bSegment = false;
		for (TCHAR C : File.LeftChop(4))
		{
			if (FChar::IsAlnum(C) || C == TEXT('_')) bSegment = true;
			else if (C == TEXT('/') && bSegment) bSegment = false;
			else return false;
		}
		return bSegment;
	}
}

bool FCueBank::ReadBank(const FString& Name, FCatalog& Out, int64& RemainingBytes)
{
	const FString Root = FPaths::ProjectDir() / TEXT("Binaries/ProModAudio") / Name;
	const FString Manifest = Root / TEXT("manifest.json");
	FString Text;
	TSharedPtr<FJsonObject> Document;
	const TArray<TSharedPtr<FJsonValue>>* Entries = nullptr;
	if (IFileManager::Get().FileSize(*Manifest) > 1024 * 1024 ||
		!FFileHelper::LoadFileToString(Text, *Manifest) ||
		!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Document) || !Document ||
		!Document->TryGetArrayField(TEXT("cues"), Entries) || Entries->IsEmpty())
	{
		UE_LOG(LogTemp, Warning, TEXT("Missing or invalid ProMod audio bank: %s"), *Name);
		return false;
	}

	// Skip a damaged or missing clip. The rest of the bank stays usable.
	int32 Skipped = 0;
	for (const auto& Entry : *Entries)
	{
		const TSharedPtr<FJsonObject>* Object = nullptr;
		if (!Entry || !Entry->TryGetObject(Object) || !*Object)
		{
			++Skipped;
			continue;
		}
		const FJsonObject& Item = **Object;
		FString Id, File;
		FTake Take;
		if (!Item.TryGetStringField(TEXT("id"), Id) || !Id.StartsWith(Name + TEXT("."), ESearchCase::CaseSensitive) ||
			Out.Contains(Id) || !Item.TryGetStringField(TEXT("file"), File) || !IsBankPath(File) ||
			!Item.HasTypedField<EJson::Boolean>(TEXT("spatial")) || !Item.TryGetBoolField(TEXT("spatial"), Take.bSpatial) ||
			!Item.HasTypedField<EJson::Boolean>(TEXT("loop")) || !Item.TryGetBoolField(TEXT("loop"), Take.bLoop) ||
			!ReadPCM(Root / File, Take.bSpatial, RemainingBytes, Take.PCM, Take.Channels))
		{
			++Skipped;
			continue;
		}
		Out.Add(Id, MoveTemp(Take));
	}
	if (Skipped)
	{
		UE_LOG(LogTemp, Warning, TEXT("ProMod audio bank %s: skipped %d of %d clips"), *Name, Skipped, Entries->Num());
	}
	return Skipped == 0;
}

bool FCueBank::Load()
{
	if (Catalog) return true;
	static TWeakPtr<const FCatalog> Shared;
	Catalog = Shared.Pin();
	bool bComplete = true;
	if (!Catalog)
	{
		auto Data = MakeShared<FCatalog>();
		int64 RemainingBytes = 128 * 1024 * 1024;
		for (const TCHAR* Name : {TEXT("Movement"), TEXT("Weapons"), TEXT("Shots"), TEXT("Match"), TEXT("Environment"), TEXT("Interface")})
		{
			if (!ReadBank(Name, *Data, RemainingBytes)) bComplete = false;
		}
		Catalog = Data;
		// Share only a complete library, so the next map retries a failed clip.
		if (bComplete)
		{
			Shared = Catalog;
#if !WITH_EDITOR
			// Keep the immutable PCM across map changes instead of reading every bank file again.
			// The editor still releases it so rebuilt banks load in the next session.
			static TSharedPtr<const FCatalog> Resident;
			Resident = Catalog;
#endif
		}
	}
	for (const auto& Pair : *Catalog)
	{
		const FString& Id = Pair.Key;
		if (FChar::IsDigit(Id[Id.Len() - 1]) && FChar::IsDigit(Id[Id.Len() - 2]))
		{
			Bags.FindOrAdd(Id.LeftChop(2)).Takes.Add(&Pair.Value);
		}
	}
	return bComplete;
}

FClip FCueBank::Draw(const FString& Family, EProfile Profile, float Skip)
{
	const FTake* Take = Catalog ? Catalog->Find(Family) : nullptr;
	if (!Take)
	{
		FBag* Bag = Bags.Find(Family);
		if (!Bag) return {nullptr, Profile, false, false};
		if (!Bag->Takes.IsValidIndex(Bag->Next))
		{
			const FTake* Last = Bag->Next == INDEX_NONE ? nullptr : Bag->Takes.Last();
			Algo::RandomShuffle(Bag->Takes, Random);
			if (Bag->Takes.Num() > 1 && Bag->Takes[0] == Last) Bag->Takes.Swap(0, 1);
			Bag->Next = 0;
		}
		Take = Bag->Takes[Bag->Next++];
	}
	auto* Wave = NewObject<UProModBankWave>();
	Wave->Samples = Take->PCM;
	Wave->SetSampleRate(BankRate);
	Wave->NumChannels = Take->Channels;
	const int32 FrameBytes = 2 * Take->Channels;
	const int32 Frames = Wave->Samples->Num() / FrameBytes;
	const int32 First = Take->bLoop ? 0 : FMath::Clamp(FMath::RoundToInt32(Skip * BankRate), 0, Frames - 1);
	Wave->Cursor = First * FrameBytes;
	Wave->SetNumFrames(Frames - First);
	Wave->Duration = float(Wave->GetNumFrames()) / BankRate;
	Wave->bLooping = Take->bLoop;
	return {Wave, Profile, Take->bSpatial, Take->bLoop};
}
}
