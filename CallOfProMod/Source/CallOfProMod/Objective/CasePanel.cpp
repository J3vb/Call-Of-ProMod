#include "Objective/CasePanel.h"
#include "Engine/Texture2D.h"
#include "RHITypes.h"

namespace CasePanel
{
	// Five vertical strips per character, low bit at the top.
	static constexpr uint8 Digits[][5] = {
		{62,65,65,65,62}, {0,66,127,64,0}, {98,81,73,73,70}, {34,65,73,73,54},
		{24,20,18,127,16}, {39,69,69,69,57}, {62,73,73,73,48}, {1,1,113,9,7},
		{54,73,73,73,54}, {6,73,73,73,62}
	};

	static constexpr uint8 Letters[][5] = {
		{126,9,9,9,126}, {127,73,73,73,54}, {62,65,65,65,34}, {127,65,65,65,62},
		{127,73,73,73,65}, {127,9,9,9,1}, {62,65,73,73,122}, {127,8,8,8,127},
		{0,65,127,65,0}, {32,64,65,63,1}, {127,8,20,34,65}, {127,64,64,64,64},
		{127,2,12,2,127}, {127,2,12,16,127}, {62,65,65,65,62}, {127,9,9,9,6},
		{62,65,81,33,94}, {127,9,25,41,70}, {38,73,73,73,50}, {1,1,127,1,1},
		{63,64,64,64,63}, {31,32,64,32,31}, {127,32,24,32,127}, {99,20,8,20,99},
		{3,4,120,4,3}, {97,81,73,69,67}
	};

	static const uint8* Glyph(TCHAR C)
	{
		static constexpr uint8 Percent[] = {99,19,8,100,99};
		static constexpr uint8 Colon[] = {0,54,54,0,0};
		if (C >= '0' && C <= '9') return Digits[C-'0'];
		if (C >= 'A' && C <= 'Z') return Letters[C-'A'];
		if (C == '%') return Percent;
		if (C == ':') return Colon;
		return nullptr;
	}

	void Draw(UTexture2D& Panel, const TCHAR* Label, FColor Accent, int32 Percent, int32 Seconds)
	{
		if (!Panel.GetResource()) return;
		// The render command retains the pixel storage until the upload completes.
		auto Pixels = MakeShared<TArray<FColor>, ESPMode::ThreadSafe>();
		Pixels->Init(FColor(6,19,26), Width*Height);
		auto Rect = [&](int32 X, int32 Y, int32 W, int32 H, FColor Color)
		{
			for (int32 Row = FMath::Max(Y,0); Row < FMath::Min(Y+H,Height); ++Row)
				for (int32 Col = FMath::Max(X,0); Col < FMath::Min(X+W,Width); ++Col)
					(*Pixels)[Row*Width+Col] = Color;
		};
		auto Text = [&](int32 X, int32 Y, int32 Scale, const TCHAR* String, FColor Color)
		{
			for (; *String; ++String, X += 6*Scale)
			{
				if (const uint8* Bits = Glyph(*String))
					for (int32 Col = 0; Col < 5; ++Col)
						for (int32 Row = 0; Row < 7; ++Row)
							if (Bits[Col] & (1<<Row))
								Rect(X+Col*Scale, Y+Row*Scale, Scale, Scale, Color);
			}
		};

		const FColor White(216,239,244), Dim(35,63,74);
		for (int32 I=0; I<3; ++I)
			for (int32 J=0; J<14; ++J)
				Rect(17+I*10-J/3,12+J,6,1,Accent);
		Text(54,12,2,TEXT("KITE  07"),White);
		Rect(14,36,356,2,Dim);
		if (Seconds >= 0)
			Text(282,8,3,*FString::Printf(TEXT("%02d:%02d"), Seconds/60, Seconds%60),White);
		else
			for (int32 I=0; I<5; ++I) Rect(322+I*10,23-I*3,6,4+I*3,Accent);
		Text(15,57,5,Label,Accent);
		const FString Readout = FString::Printf(TEXT("%d%%"), Percent);
		Text(378-Readout.Len()*42,50,7,*Readout,White);
		for (int32 I=0; I<20; ++I)
		{
			Rect(14+I*18,111,14,19,Dim);
			Rect(14+I*18,111,FMath::Clamp((Percent-I*5)*3,0,14),19,Accent);
		}
		static const FUpdateTextureRegion2D Region(0,0,0,0,Width,Height);
		Panel.UpdateTextureRegions(0,1,&Region,Width*sizeof(FColor),sizeof(FColor),
			reinterpret_cast<uint8*>(Pixels->GetData()), [Pixels](uint8*,const FUpdateTextureRegion2D*) {});
	}
}
