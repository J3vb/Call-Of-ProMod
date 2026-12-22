#pragma once

#include "Audio/ListenerMix.h"

namespace ProMod::FieldAudio
{
// Game thread. Local listeners share immutable PCM but draw independently.
class FCueBank
{
public:
	// False when a clip or bank was skipped. Every valid clip still plays.
	bool Load();
	int32 Num() const { return Catalog ? Catalog->Num() : 0; }
	bool Has(const FString& Family) const { return Bags.Contains(Family) || (Catalog && Catalog->Contains(Family)); }

	// Pass an exact ID or omit the two-digit take. Hand the transient wave to Play immediately.
	// Skip leaves out the first seconds of a clip that starts late.
	FClip Draw(const FString& Family, EProfile Profile, float Skip = 0.f);

private:
	struct FTake
	{
		TSharedPtr<const TArray<uint8>> PCM;
		int32 Channels = 0;
		bool bSpatial = false;
		bool bLoop = false;
	};
	struct FBag
	{
		TArray<const FTake*> Takes;
		int32 Next = INDEX_NONE;
	};
	using FCatalog = TMap<FString, FTake>;
	static bool ReadBank(const FString& Name, FCatalog& Out, int64& RemainingBytes);

	TSharedPtr<const FCatalog> Catalog;
	TMap<FString, FBag> Bags;
	FRandomStream Random{int32(FPlatformTime::Cycles())};
};
}
