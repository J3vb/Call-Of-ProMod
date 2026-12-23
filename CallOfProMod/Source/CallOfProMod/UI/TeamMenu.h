#pragma once

#include "CoreMinimal.h"
#include "Match/MatchSnapshot.h"
#include "UI/MenuLayout.h"

namespace ProMod
{
// A projection of replicated seats. The server decides every request.
struct FTeamMenu
{
	enum : int32 { Blue, Orange, Automatic, Back, Count };

	bool bPick = false; // The server still waits for a choice.
	uint8 Current = 0;
	uint8 Refused = 0;
	uint8 Pairing = 0;
	TArray<FString> Names[2];

	// Server values: 0 lets the server choose, 1 is Blue, 2 is Orange.
	static uint8 Request(int32 Row) { return Row == Blue ? 1 : Row == Orange ? 2 : 0; }
	bool IsFull(int32 Row) const { return (Row == Blue || Row == Orange) && Names[Row].Num() >= PlayersPerTeam; }
	bool CanRequest(int32 Row) const
	{
		if (Row == Automatic) return bPick && !(IsFull(Blue) && IsFull(Orange));
		return (Row == Blue || Row == Orange) && Request(Row) != Current && !IsFull(Row);
	}

	static FBox2D Row(int32 I)
	{
		if (I == Blue || I == Orange) return FMenuLayout::Box(I == Blue ? 80 : 660, 152, 500, 366);
		return I == Automatic ? FMenuLayout::Box(80, 521, 500, 38) : FMenuLayout::BackRow();
	}
};
}
