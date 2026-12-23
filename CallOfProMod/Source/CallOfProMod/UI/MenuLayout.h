#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

namespace ProMod
{
// Every menu page shares one 1280 x 720 grid, for drawing and for hit tests.
struct FMenuLayout
{
	// Arrow positions within a row with a value.
	static constexpr float PreviousX = 272;
	static constexpr float NextX = 480;

	float Scale;
	FVector2D Origin;

	FMenuLayout(float Width, float Height)
	{
		Scale = FMath::Max(.01f, FMath::Min(Width / 1280.f, Height / 720.f));
		Origin = FVector2D(Width / Scale - 1280, Height / Scale - 720) * .5;
	}

	FVector2D Local(FVector2D Point) const { return Point / Scale - Origin; }

	static FBox2D Box(double X, double Y, double Width, double Height)
	{
		return FBox2D(FVector2D(X, Y), FVector2D(X + Width, Y + Height));
	}
	static FBox2D BackRow() { return Box(80, 566, 150, 40); }

	/** The row behind a number key, counted from zero, or INDEX_NONE. */
	static int32 Digit(const FKey& Key)
	{
		const FKey Digits[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five,
			EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
		for (int32 I = 0; I < UE_ARRAY_COUNT(Digits); ++I) if (Key == Digits[I]) return I;
		return INDEX_NONE;
	}

	/** Turns the capitals of a table label into plain text. Every word starts with a capital in a title. */
	static FString Plain(const FString& Label, bool bTitle = false)
	{
		static const TCHAR* Fixed[] = { TEXT("OpFor"), TEXT("US"), TEXT("USSR"), TEXT("ProMod"), TEXT("(ProMod)"), TEXT("V-Sync"), TEXT("S") };
		TArray<FString> Words;
		Label.ParseIntoArrayWS(Words);
		FString Result;
		for (const FString& Word : Words)
		{
			FString Text = Word.ToLower();
			if (Result.IsEmpty() || bTitle) Text[0] = FChar::ToUpper(Text[0]);
			for (const TCHAR* Name : Fixed) if (Word.Equals(Name, ESearchCase::IgnoreCase)) Text = Name;
			Result += (Result.IsEmpty() ? TEXT("") : TEXT(" ")) + Text;
		}
		return Result;
	}
};
}
