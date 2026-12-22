#pragma once

#include "CoreMinimal.h"

namespace ProMod
{
/** Characters and paste rules for the single-line menu fields. */
struct FTextEntry
{
	static constexpr int32 AddressLimit = 21;
	static const TCHAR* AddressCharacters() { return TEXT("0123456789.:"); }
	static const TCHAR* CallsignCharacters() { return TEXT("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"); }
	static const TCHAR* LoadoutCharacters() { return TEXT("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_ "); }

	/** Take the first run of address characters, so a pasted sentence or link still works. */
	static FString Address(const FString& Text)
	{
		int32 Start = 0;
		while (Start < Text.Len() && !FChar::IsDigit(Text[Start])) ++Start;
		int32 End = Start;
		while (End < Text.Len() && End - Start < AddressLimit && FCString::Strchr(AddressCharacters(), Text[End])) ++End;
		// A sentence can end directly after the address.
		while (End > Start && !FChar::IsDigit(Text[End - 1])) --End;
		return Text.Mid(Start, End - Start);
	}

	/** Keep the usable characters of the first line. Callsigns turn spaces into underscores, as typing does. */
	static FString Name(const FString& Text, const TCHAR* Allowed)
	{
		FString Result;
		for (TCHAR Ch : Text.TrimStartAndEnd())
		{
			if (Ch == '\r' || Ch == '\n') break;
			Ch = FChar::ToUpper(Ch);
			if (Ch == ' ' && !FCString::Strchr(Allowed, Ch)) Ch = '_';
			if (Ch && FCString::Strchr(Allowed, Ch)) Result.AppendChar(Ch);
		}
		return Result;
	}
};
}
