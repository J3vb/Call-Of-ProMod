#include "Match/FieldScore.h"

#include "Match/SearchDestroyState.h"

namespace ProMod
{
FFieldPoints FieldPoints(EFieldMode Mode, bool bProMod, EFieldAward Award)
{
	const bool bSearch = Mode == EFieldMode::SearchDestroy;
	const bool bTeam = bSearch || Mode == EFieldMode::TeamDeathmatch;
	int32 Points = 0;
	switch (Award)
	{
	case EFieldAward::Kill:
		Points = !bProMod && Mode == EFieldMode::TeamDeathmatch ? 10 : 5;
		break;
	case EFieldAward::Assist:
		if (bTeam) Points = bProMod ? 3 : 2;
		break;
	case EFieldAward::Plant:
	case EFieldAward::Defuse:
		if (bSearch) Points = bProMod ? 3 : 10;
		break;
	}
	// Standard one-life feedback uses a different scale from the standings.
	return {Points, bSearch && !bProMod ? Points * 10 : Points};
}

void FFieldWounds::Record(uint32 Victim, uint32 Shooter)
{
	if (!Victim || Victim > Slots || !Shooter || Shooter > Slots ||
		(Victim <= PlayersPerTeam) == (Shooter <= PlayersPerTeam)) return;
	Contributors[Victim - 1] |= 1u << (Shooter - 1);
}

void FFieldWounds::Clear(uint32 Victim)
{
	if (Victim && Victim <= Slots) Contributors[Victim - 1] = 0;
}

void FFieldWounds::Leave(uint32 Slot)
{
	if (!Slot || Slot > Slots) return;
	Clear(Slot);
	for (uint16& Mask : Contributors) Mask &= ~(1u << (Slot - 1));
}

uint16 FFieldWounds::TakeAssists(uint32 Victim, uint32 Killer)
{
	if (!Victim || Victim > Slots) return 0;
	const uint16 Mask = Contributors[Victim - 1];
	Clear(Victim);
	if (!Killer || Killer > Slots || (Victim <= PlayersPerTeam) == (Killer <= PlayersPerTeam)) return 0;
	return uint16(Mask & ~(1u << (Killer - 1)));
}
}
