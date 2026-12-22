#include "Audio/HandlingPlan.h"

#include "Audio/CueBank.h"
#include "Equipment/FieldTuning.h"

namespace ProMod::FieldAudio
{
namespace
{
	enum class EHandlingClip : uint8 { Reload, ReloadEmpty, ReloadStart, ReloadRound, ReloadEnd, Cycle, FireLast };

	struct FSoundMoment
	{
		EContact Sound = EContact::Count;
		float Share = 0.f;
	};

	struct FClipMoments
	{
		const TCHAR* Model;
		EHandlingClip Clip;
		FSoundMoment Moments[8];
	};

	constexpr FClipMoments ClipMoments[] = {
		// The first animations and every weapon without clips of its own.
		{ TEXT("Magazine"), EHandlingClip::Reload, { { EContact::MagazineOut, .25f }, { EContact::MagazineIn, .72f } } },
		{ TEXT("Magazine"), EHandlingClip::ReloadEmpty, { { EContact::MagazineOut, .25f }, { EContact::MagazineIn, .72f }, { EContact::BoltClosed, .88f } } },
		{ TEXT("Bolt"), EHandlingClip::Reload, { { EContact::BoltOpen, .38f }, { EContact::RoundsIn, .53f }, { EContact::BoltClosed, .79f } } },
		{ TEXT("Bolt"), EHandlingClip::ReloadStart, { { EContact::BoltOpen, .42f }, { EContact::RoundIn, .85f } } },
		{ TEXT("Bolt"), EHandlingClip::ReloadRound, { { EContact::RoundIn, .62f } } },
		{ TEXT("Bolt"), EHandlingClip::ReloadEnd, { { EContact::BoltClosed, .53f } } },
		{ TEXT("Bolt"), EHandlingClip::Cycle, { { EContact::BoltOpen, .38f }, { EContact::BoltClosed, .79f } } },
		{ TEXT("Pump"), EHandlingClip::Reload, { { EContact::RoundIn, .12f }, { EContact::RoundIn, .32f }, { EContact::RoundIn, .52f }, { EContact::RoundIn, .72f }, { EContact::RoundIn, .92f } } },
		{ TEXT("Pump"), EHandlingClip::ReloadStart, { { EContact::RoundIn, .6f } } },
		{ TEXT("Pump"), EHandlingClip::ReloadRound, { { EContact::RoundIn, .44f } } },
		{ TEXT("Pump"), EHandlingClip::Cycle, { { EContact::BoltOpen, .41f }, { EContact::BoltClosed, .84f } } },
#include "Audio/HandlingMoments.inl"
	};

	const FClipMoments* FindClip(const TCHAR* Model, EHandlingClip Clip)
	{
		for (const auto& Row : ClipMoments)
		{
			if (Row.Clip == Clip && FCString::Strcmp(Row.Model, Model) == 0) return &Row;
		}
		return nullptr;
	}

	const TCHAR* Plain(FieldTuning::EAction Action)
	{
		return Action == FieldTuning::EAction::Bolt ? TEXT("Bolt") : Action == FieldTuning::EAction::Pump ? TEXT("Pump") : TEXT("Magazine");
	}
}

TArray<FContact> PlanHandling(const FHandling& Action)
{
	TArray<FContact> Plan;
	if (!FieldTuning::IsWeapon(Action.Slot) || !(Action.Seconds > 0.f)) return Plan;
	const auto& Weapon = FieldTuning::Weapon(Action.Slot);
	const auto& Rounds = FieldTuning::Spec(Action.Slot, Action.bProMod).Rounds;
	const TCHAR* First = Plain(Weapon.Action);
	auto Add = [&](EHandlingClip Clip, float Start, float Seconds)
	{
		const auto* Row = FindClip(Weapon.Model, Clip);
		if (!Row) Row = FindClip(First, Clip);
		if (!Row) return;
		for (const FSoundMoment& Moment : Row->Moments)
		{
			if (Moment.Share > 0.f) Plan.Add({ Moment.Sound, Start + Moment.Share * Seconds });
		}
	};
	if (Action.bCycle)
	{
		Add(EHandlingClip::Cycle, 0.f, Action.Seconds);
	}
	else if (Rounds.Each > 0.f)
	{
		// A shot can end the loading early. The length of the action tells how many rounds go in.
		const int32 Turns = FMath::Max(0, FMath::RoundToInt32((Action.Seconds - Rounds.Open - Rounds.Close) / Rounds.Each));
		Add(EHandlingClip::ReloadStart, 0.f, Rounds.Open);
		for (int32 Turn = 0; Turn < Turns; ++Turn) Add(EHandlingClip::ReloadRound, Rounds.Open + Turn * Rounds.Each, Rounds.Each);
		Add(EHandlingClip::ReloadEnd, Rounds.Open + Turns * Rounds.Each, Rounds.Close);
	}
	else
	{
		// Some weapons reload the same way with and without rounds left.
		const TCHAR* Model = FindClip(Weapon.Model, EHandlingClip::Reload) ? Weapon.Model : First;
		const bool bEmpty = Action.bEmpty && FindClip(Model, EHandlingClip::ReloadEmpty);
		Add(bEmpty ? EHandlingClip::ReloadEmpty : EHandlingClip::Reload, 0.f, Action.Seconds);
	}
	return Plan;
}

TArray<FContact> PlanDraw(bool bSwitch)
{
	constexpr float Handover = 7.f / 30.f;
	TArray<FContact> Plan;
	if (bSwitch) Plan.Add({ EContact::Holster, ContactLead });
	Plan.Add({ EContact::Draw, ContactLead + (bSwitch ? Handover : 0.f) });
	return Plan;
}

bool ThrowsClip(int32 Slot)
{
	const auto* Row = FieldTuning::IsWeapon(Slot) ? FindClip(FieldTuning::Weapon(Slot).Model, EHandlingClip::FireLast) : nullptr;
	return Row && Row->Moments[0].Sound == EContact::ClipOut;
}

FString ContactFamily(const FCueBank& Bank, int32 Slot, EContact Sound)
{
	static const TCHAR* Names[] = { TEXT("MagazineOut"), TEXT("MagazineIn"), TEXT("BoltOpen"), TEXT("BoltClosed"),
		TEXT("ClipIn"), TEXT("ClipOut"), TEXT("RoundIn"), TEXT("RoundsIn"), TEXT("BoxOut"), TEXT("BoxIn"),
		TEXT("CoverOpen"), TEXT("CoverShut"), TEXT("BarrelOpen"), TEXT("CasesOut"), TEXT("BarrelShut"),
		TEXT("Draw"), TEXT("Holster") };
	static_assert(UE_ARRAY_COUNT(Names) == int32(EContact::Count));
	const TCHAR* Name = Names[int32(Sound)];
	const auto& Weapon = FieldTuning::Weapon(Slot);
	// Without clips of its own a weapon moves like its stand-in and can need a sound that it does not have.
	for (const TCHAR* Voice : { Weapon.Model, FieldTuning::Weapon(Weapon.StandIn).Model })
	{
		const FString Own = FString::Printf(TEXT("Weapons.%s.%s"), Voice, Name);
		if (Bank.Has(Own)) return Own;
	}
	return FString::Printf(TEXT("Weapons.Common.%s"), Name);
}
}
