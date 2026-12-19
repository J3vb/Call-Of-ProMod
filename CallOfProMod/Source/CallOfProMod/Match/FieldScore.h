#pragma once

#include "CoreMinimal.h"
#include "Match/MatchSnapshot.h"

enum class EFieldMode : uint8;

namespace ProMod
{
enum class EFieldAward : uint8 { Kill, Assist, Plant, Defuse };

struct FFieldPoints
{
	int32 Score = 0;
	int32 Popup = 0;
};

FFieldPoints FieldPoints(EFieldMode Mode, bool bProMod, EFieldAward Award);

// Server only. One bit per contributing seat, irrespective of how many rounds hit.
class FFieldWounds
{
public:
	void Record(uint32 Victim, uint32 Shooter);
	void Clear(uint32 Victim);
	void Leave(uint32 Slot);
	uint16 TakeAssists(uint32 Victim, uint32 Killer);

private:
	static constexpr uint32 Slots = 2 * PlayersPerTeam;
	uint16 Contributors[Slots] = {};
};
}
