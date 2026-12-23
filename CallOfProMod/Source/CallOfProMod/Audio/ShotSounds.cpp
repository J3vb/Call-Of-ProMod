#include "Audio/ShotSounds.h"

#include "Audio/CueBank.h"
#include "Algo/Find.h"
#include "Equipment/FieldTuning.h"

namespace ProMod::FieldAudio
{
FShotSounds ShotSounds(const FCueBank& Bank, int32 Slot)
{
	struct FTail { const TCHAR* Model; const TCHAR* Kind; };
	static const FTail Tails[] = {
#include "Audio/ShotTails.inl"
	};
	const auto& Row = FieldTuning::Weapon(Slot);
	const FString Own(Row.Model);
	const FString Model = Bank.Has(TEXT("Shots.") + Own + TEXT(".World")) ? Own :
		FString(FieldTuning::Weapon(Row.StandIn).Model);
	const FString Prefix = TEXT("Shots.") + Model;
	const FTail* Tail = Algo::FindByPredicate(Tails, [&](const FTail& Entry) { return Model == Entry.Model; });
	return { Prefix + TEXT(".World"), Prefix + TEXT(".Local"), Prefix + TEXT(".Far"), Prefix + TEXT(".Dry"),
		Tail ? FString(TEXT("Shots.Tail")) + Tail->Kind + TEXT(".") : FString() };
}
}
