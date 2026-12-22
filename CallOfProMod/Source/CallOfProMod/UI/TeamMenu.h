#pragma once

#include "CoreMinimal.h"
#include "Match/MatchSnapshot.h"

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

	// Same 1280 by 720 panel as the loadout and class pages.
	static FBox2D Row(int32 I)
	{
		const auto Box = [](int X, int Y, int Width, int Height)
		{
			return FBox2D(FVector2D(X, Y), FVector2D(X + Width, Y + Height));
		};
		if (I == Blue) return Box(106, 164, 523, 376);
		if (I == Orange) return Box(649, 164, 523, 376);
		return I == Automatic ? Box(649, 562, 523, 42) : Box(106, 562, 182, 42);
	}
};
}
