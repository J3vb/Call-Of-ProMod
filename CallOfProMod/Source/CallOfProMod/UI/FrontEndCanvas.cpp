#include "UI/ProModHUD.h"

#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"
#include "GlobalRenderResources.h"
#include "Servers/ProModLanServers.h"
#include "UI/HudLayout.h"

namespace
{
using ProMod::EFrontPage;
namespace C = ProMod::HudColor;

FLinearColor HudTint(unsigned Color)
{
	return FLinearColor::FromSRGBColor(FColor(uint8(Color >> 16), uint8(Color >> 8), uint8(Color),
		Color >> 24 ? uint8(Color >> 24) : 255));
}

// Measure with exactly the font and DPI scale used to draw. Small labels are
// rasterized at their final size instead of stretching a fixed bitmap font.
struct FDisplayText : FCanvasTextStringViewItem
{
	using FCanvasTextStringViewItem::FCanvasTextStringViewItem;
	using FCanvasTextStringViewItem::GetTextSize;
};

struct FHudPainter
{
	AHUD& Hud;
	UCanvas& Canvas;

	void Rect(float X, float Y, float W, float H, unsigned Color) const
	{
		Hud.DrawRect(HudTint(Color), X, Y, W, H);
	}

	void Line(float X1, float Y1, float X2, float Y2, float Thickness, unsigned Color) const
	{
		Hud.DrawLine(X1, Y1, X2, Y2, HudTint(Color), FMath::Max(1.f, Thickness));
	}

	void Fade(float X, float Y, float W, float H, unsigned Color, bool bUp = false) const
	{
		const FLinearColor Solid = HudTint(Color);
		const FLinearColor Clear(Solid.R, Solid.G, Solid.B, 0);
		FCanvasUVTri A;
		A.V0_Pos = {X, Y};
		A.V1_Pos = {X + W, Y};
		A.V2_Pos = {X, Y + H};
		A.V0_Color = bUp ? Clear : Solid;
		A.V1_Color = Clear;
		A.V2_Color = Solid;
		FCanvasUVTri B;
		B.V0_Pos = A.V1_Pos;
		B.V1_Pos = {X + W, Y + H};
		B.V2_Pos = A.V2_Pos;
		B.V0_Color = A.V1_Color;
		B.V1_Color = bUp ? Solid : Clear;
		B.V2_Color = Solid;
		FCanvasTriangleItem Gradient(A, GWhiteTexture);
		Gradient.TriangleList.Add(B);
		Gradient.BlendMode = SE_BLEND_Translucent;
		Canvas.DrawItem(Gradient);
	}

	void Label(float X, float Y, float MaxWidth, float Height, unsigned Color, std::string_view Text,
		bool bCenter = false, bool bBold = false, float Tracking = 0.f) const
	{
		if (Text.empty()) return;
		const FUTF8ToTCHAR Value(Text.data(), int32(Text.size()));
		const float Dpi = Canvas.GetDPIScale();
		// UE 5.9 Canvas requires a UFont even when a Slate typeface is specified.
		const UFont* Face = UEngine::GetLargeFont();
		if (!Face) return;
		const FSlateFontInfo Font(Face, FMath::Max(1.f, FMath::RoundToFloat(Height * 0.66f / Dpi)),
			bBold ? TEXT("Bold") : TEXT("Medium"));
		FDisplayText Item(FVector2D::ZeroVector, FStringView(Value.Get(), Value.Length()), Font, HudTint(Color));
		const FVector2D Extent = Item.GetTextSize(Dpi);
		const float Width = Extent.X + Tracking * (Value.Length() - 1);
		const float Fit = FMath::Min(1.f, MaxWidth / FMath::Max(1.f, Width));
		Item.HorizSpacingAdjust = Tracking;
		Item.Scale = FVector2D(Fit, Fit);
		Item.Position = FVector2D(FMath::RoundToFloat(X - (bCenter ? Width * Fit * 0.5f : 0.f)),
			FMath::RoundToFloat(Y - float(Extent.Y) * Fit * 0.5f)) / Dpi;
		Canvas.DrawItem(Item);
	}
};

// Drawing and mouse hit testing share one logical coordinate system.
struct FFrontLayout
{
	float S, W, H, Left, Top;

	FFrontLayout(float Width, float Height)
	{
		S = FMath::Max(0.01f, FMath::Min(Width / 1280.f, Height / 720.f));
		W = Width / S;
		H = Height / S;
		Left = W * 0.073f;
		Top = (H - 720) / 2;
	}

	FBox2D Row(EFrontPage Page, int32 I) const
	{
		float Y = Top + 258 + 51 * I;
		float Width = 328;
		float Height = 45;
		if (Page == EFrontPage::Settings) Y = Top + 270 + 51 * I + (I == 4 ? 15 : 0);
		if (Page == EFrontPage::Quit) Y = Top + 352 + 54 * I;
		if (Page == EFrontPage::Controls) Y = Top + 547;
		if (Page == EFrontPage::Loadout || Page == EFrontPage::Profile)
		{
			Width = 370;
			Y = Top + 270 + 54 * I + (I == 2 ? 99 : 0);
		}
		if (Page == EFrontPage::Servers)
		{
			Y = Top + 252 + 42 * I + (I >= 4 ? 18 : 0);
			Width = 370;
			Height = 38;
		}
		return FBox2D(FVector2D(Left, Y), FVector2D(Left + Width, Y + Height));
	}
};

void DrawBackdrop(AHUD& Hud, FHudPainter& P, const FFrontLayout& L, UTexture2D* Art, bool bRain)
{
	const float Width = L.W * L.S;
	const float Height = L.H * L.S;
	if (!Art)
	{
		P.Rect(0, 0, Width, Height, C::Panel);
		return;
	}
	const float Ratio = Width * Art->GetSizeY() / (Height * Art->GetSizeX());
	const float U = FMath::Min(1.f, Ratio);
	const float V = FMath::Min(1.f, 1.f / Ratio);
	Hud.DrawTexture(Art, 0, 0, Width, Height, (1 - U) * 0.55f, (1 - V) * 0.10f, U, V, FLinearColor::White, BLEND_Opaque);
	if (bRain)
	{
		// Nearer drops cross the scene faster and leave a longer streak.
		const double Seconds = FPlatformTime::Seconds();
		FCanvasTriangleItem Rain(FCanvasUVTri(), GWhiteTexture);
		Rain.TriangleList.Reset(128);
		Rain.BlendMode = SE_BLEND_Translucent;
		for (int32 I = 0; I < 128; ++I)
		{
			const float Speed = 290.f + (I * 83 % 392);
			const float Y = FMath::Fmod(Seconds * Speed + I * 181, L.H + 36.0) - 18;
			const float X = L.W * FMath::Frac(I * 0.618034f) - Y * 0.085f;
			const float Len = Speed / 44.f;
			auto& Drop = Rain.TriangleList.AddDefaulted_GetRef();
			Drop.V0_Pos = {X * L.S, Y * L.S};
			Drop.V1_Pos = {(X - Len * 0.085f) * L.S, (Y + Len) * L.S};
			Drop.V2_Pos = Drop.V1_Pos + FVector2D(1.2f * L.S, 0);
			Drop.V0_Color = FLinearColor::Transparent;
			Drop.V1_Color = Drop.V2_Color = HudTint(0x3497A9B9);
		}
		P.Canvas.DrawItem(Rain);
	}
	P.Fade(0, 0, (L.Left + 470) * L.S, Height, Ratio < 0.95f ? 0xF004090D : 0x7F04090D);
	P.Fade(0, Height - 180 * L.S, Width, 180 * L.S, 0xEA03070A, true);
}

void MenuIcon(const FHudPainter& P, float X, float Y, float Scale, int32 Index, unsigned Color)
{
	const auto Stroke = [&](float A, float B, float D, float E)
	{
		P.Line(X + A * Scale, Y + B * Scale, X + D * Scale, Y + E * Scale, 1.65f * Scale, Color);
	};
	switch (Index)
	{
	case 0:
		Stroke(-5, -8, 8, 0); Stroke(8, 0, -5, 8); Stroke(-5, 8, -5, -8);
		break;
	case 1:
		for (float Top : {-8.f, 2.f})
		{
			Stroke(-9, Top, 9, Top); Stroke(-9, Top + 6, 9, Top + 6);
			Stroke(-9, Top, -9, Top + 6); Stroke(9, Top, 9, Top + 6);
			Stroke(-6, Top + 3, -3, Top + 3);
		}
		break;
	case 2:
		Stroke(-10, -5, 10, -5); Stroke(-10, 7, 10, 7);
		Stroke(-10, -5, -10, 7); Stroke(10, -5, 10, 7);
		Stroke(-4, -5, -4, -8); Stroke(-4, -8, 4, -8); Stroke(4, -8, 4, -5);
		Stroke(-10, 0, 10, 0); Stroke(-5, -2, -5, 2); Stroke(5, -2, 5, 2);
		break;
	case 3:
		for (int32 I = 0; I < 16; ++I)
		{
			const float A = I * UE_PI / 8;
			Stroke(4 * FMath::Cos(A), 4 * FMath::Sin(A) - 5,
				4 * FMath::Cos(A + UE_PI / 8), 4 * FMath::Sin(A + UE_PI / 8) - 5);
		}
		Stroke(-8, 8, -8, 5); Stroke(-8, 5, -4, 2); Stroke(-4, 2, 4, 2);
		Stroke(4, 2, 8, 5); Stroke(8, 5, 8, 8); Stroke(-8, 8, 8, 8);
		break;
	case 4:
		for (int32 I = -1; I <= 1; ++I)
		{
			Stroke(-9, I * 6, 9, I * 6);
			const float Knob = I ? -4 : 4;
			Stroke(Knob, I * 6 - 2.5f, Knob, I * 6 + 2.5f);
		}
		break;
	case 5:
		Stroke(0, -9, 0, 1);
		for (int32 I = 0; I < 18; ++I)
		{
			const float A = 0.65f + I * 0.2768f;
			Stroke(FMath::Sin(A) * 8, -FMath::Cos(A) * 8, FMath::Sin(A + 0.277f) * 8, -FMath::Cos(A + 0.277f) * 8);
		}
		break;
	}
}
}

int32 AProModHUD::PointerItem() const
{
	const auto* PC = GetOwningPlayerController();
	FVector2D Point;
	if (!PC->GetMousePosition(Point.X, Point.Y)) return INDEX_NONE;
	int32 W, H;
	PC->GetViewportSize(W, H);
	const FFrontLayout Layout(W, H);
	for (int32 I = 0; I < ItemCount(); ++I)
	{
		if (Layout.Row(Page, I).IsInside(Point / Layout.S)) return I;
	}
	return INDEX_NONE;
}

void AProModHUD::DrawHUD()
{
	Super::DrawHUD();
	auto* PC = GetOwningPlayerController();
	if (!Canvas || !PC || !PC->IsLocalPlayerController() || Canvas->ClipX <= 0 || Canvas->ClipY <= 0) return;

	const float W = Canvas->ClipX;
	const float H = Canvas->ClipY;
	FHudPainter P{*this, *Canvas};
	const FFrontLayout Layout(W, H);
	const float S = Layout.S;
	const float X = Layout.Left;
	const float T = Layout.Top;
	const auto Text = [&](float Left, float CenterY, float Width, float Size, unsigned Color,
		std::string_view Label, bool bBold = false, float Tracking = 0.f, bool bCenter = false)
	{
		P.Label(Left * S, CenterY * S, Width * S, Size * S, Color, Label, bCenter, bBold, Tracking * S);
	};

	if (IsBoardVisible() && !bMatch && FPlatformTime::Seconds() >= NextPracticeUpdate)
	{
		RefreshPractice();
	}
	if (Page == EFrontPage::Play)
	{
		if (bMatch || IsBoardVisible())
		{
			ProMod::RenderHud(P, W, H, Model, Controls, IsBoardVisible());
		}
		if (!IsBoardVisible() && Preferences.Crosshair)
		{
			if (Preferences.Crosshair == 1) P.Rect(W / 2 - S, H / 2 - S, S * 2, S * 2, C::Ink);
			else for (float Sign : {-1.f, 1.f})
			{
				P.Line(W / 2 + Sign * S * 3, H / 2, W / 2 + Sign * S * 8, H / 2, S * 1.5f, C::Ink);
				P.Line(W / 2, H / 2 + Sign * S * 3, W / 2, H / 2 + Sign * S * 8, S * 1.5f, C::Ink);
			}
		}
		return;
	}

	FVector2D Mouse;
	if (!bEditing && PC->GetMousePosition(Mouse.X, Mouse.Y) && !Mouse.Equals(PreviousPointer, 1.0))
	{
		PreviousPointer = Mouse;
		bGamepad = false;
		const int32 Item = PointerItem();
		if (Item != INDEX_NONE) Selection = Item;
	}

	DrawBackdrop(*this, P, Layout, Background, Preferences.bRain);
	Selection = FMath::Clamp(Selection, 0, ItemCount() - 1);
	const bool bHome = Page == EFrontPage::Home;
	if (Wordmark)
	{
		const float Width = (bHome ? 336.f : 245.f) * S;
		DrawTexture(Wordmark, X * S, (T + (bHome ? 99 : 82)) * S, Width,
			Width * Wordmark->GetSizeY() / Wordmark->GetSizeX(), 0, 0, 1, 1);
	}
	else
	{
		Text(X, T + 137, 338, 42, C::Ink, "CALL OF PROMOD", true);
	}

	const char* Home[] = { bEnteredPlay ? "RESUME" : "PLAY", "SERVER BROWSER", "LOADOUT",
		"PLAYER PROFILE", "SETTINGS", "QUIT GAME" };
	const char* Options[] = { "HUD SCALE", "CROSSHAIR", "MENU RAIN", "CONTROLS", "BACK" };
	const char* Scales[] = { "100%", "115%", "130%" };
	const char* Reticles[] = { "OFF", "DOT", "CROSS" };
	const char* Values[] = { Scales[Controls.ScaleIndex], Reticles[Preferences.Crosshair], Preferences.bRain ? "ON" : "OFF" };
	const char* Weapons[] = { "RIFLE", "LAUNCHER", "PISTOL", "UNARMED" };
	const char* Highlights[] = { "AMBER", "ICE", "MINT" };
	const bool bServers = Page == EFrontPage::Servers;
	const bool bConnected = GetNetMode() != NM_Standalone;
	const auto* Browser = bServers ? Servers() : nullptr;
	const FString Callsign = Preferences.Callsign.IsEmpty() ? TEXT("PLAYER") : Preferences.Callsign;
	const auto Heading = [&](const char* Title, float Offset = 225)
	{
		Text(X, T + Offset, 360, 26, C::Accent, Title, true, 2);
	};
	if (bServers)
	{
		Heading("SERVER BROWSER", 194);
		FString Message = Browser ? Browser->GetStatus() : TEXT("LAN unavailable.");
		if (bEditing) Message = EditError.IsEmpty() ? TEXT("Enter IPv4 or IPv4:port. Default port 7777.") : EditError;
		Text(X, T + 227, 385, 17, C::Ink, TCHAR_TO_UTF8(*Message));
	}
	else if (Page == EFrontPage::Loadout)
	{
		Heading("LOADOUT");
		P.Fade(X * S, (T + 391) * S, 355 * S, 1, 0x68D5DDE5);
		Text(X + 17, T + 417, 346, 17, C::Ink, "1   Primary      /      2   Pistol      /      3   Unarmed");
		Text(X + 17, T + 444, 346, 16, C::Muted, "Practice equipment only. Firing unavailable.");
	}
	else if (Page == EFrontPage::Profile)
	{
		Heading("PLAYER PROFILE");
		P.Fade(X * S, (T + 391) * S, 355 * S, 1, 0x68D5DDE5);
		const unsigned Swatch = Preferences.HighlightColor();
		P.Rect((X + 17) * S, (T + 409) * S, 4 * S, 18 * S, Swatch);
		Text(X + 33, T + 418, 235, 20, Swatch, TCHAR_TO_UTF8(*Callsign), true, 1.4f);
		Text(X + 288, T + 418, 52, 16, Swatch, "YOU", true, 1.6f);
		const FString Tip = bEditing ? (EditError.IsEmpty() ? TEXT("1-16 characters    /    A-Z    0-9    -    _") : EditError)
			: TEXT("Your callsign is visible to other players.");
		Text(X + 17, T + 447, 346, 16, C::Muted, TCHAR_TO_UTF8(*Tip));
	}
	else if (Page == EFrontPage::Controls)
	{
		Heading("CONTROLS", 207);
		const char* Keys[] = { "W A S D", "SHIFT", "SPACE", "Q / E", "C / X", "1 / 2 / 3", "TAB", "M" };
		const char* Actions[] = { "Move", "Sprint forward", "Jump / stand up", "Lean left / right",
			"Crouch / prone", "Primary / pistol / unarmed", "Hold scoreboard", "Menu" };
		for (int32 I = 0; I < UE_ARRAY_COUNT(Keys); ++I)
		{
			const float Y = T + 254 + I * 33;
			P.Fade(X * S, (Y - 16) * S, 353 * S, 1, 0x47D5DDE5);
			Text(X + 4, Y, 108, 16, C::Accent, Keys[I], true, 1);
			Text(X + 124, Y, 248, 19, C::Ink, Actions[I]);
		}
	}
	else if (Page == EFrontPage::Settings)
	{
		Heading("SETTINGS");
	}
	else if (Page == EFrontPage::Quit)
	{
		Text(X, T + 282, 325, 29, C::Ink, "QUIT THE GAME?", true, 1.8f);
	}

	const int32 Count = ItemCount();
	const int32 BackIndex = BackItem();
	if (bServers && Count > BackIndex + 1)
	{
		P.Fade(X * S, (T + 427) * S, 355 * S, 1, 0x68D5DDE5);
	}
	for (int32 I = 0; I < Count; ++I)
	{
		const FBox2D Row = Layout.Row(Page, I);
		const float Y = Row.GetCenter().Y;
		const bool bFocus = Selection == I;
		const unsigned Tint = bFocus ? C::Accent : 0xE2E4E2;
		const bool bBack = I == BackIndex;
		if (bFocus)
		{
			P.Fade(X * S, Row.Min.Y * S, Row.GetSize().X * S, Row.GetSize().Y * S, 0x50FFAB4B);
			P.Rect(X * S, Row.Min.Y * S, 3 * S, Row.GetSize().Y * S, C::Accent);
			const float End = Row.Max.X - 16;
			for (float Sign : {-1.f, 1.f})
			{
				P.Line((End - (bBack ? 0 : 5)) * S, (Y + Sign * 5) * S,
					(End - (bBack ? 5 : 0)) * S, Y * S, 1.8f * S, C::Accent);
			}
		}
		if (bHome)
		{
			MenuIcon(P, (X + 29) * S, Y * S, S, I, bFocus ? C::Accent : C::Muted);
			Text(X + 59, Y, 240, 24, Tint, Home[I], true, 1.6f);
		}
		else if (Page == EFrontPage::Quit || bBack)
		{
			const char* Label = Page == EFrontPage::Quit ? (I ? "QUIT GAME" : "CANCEL") : "BACK";
			Text(X + 18, Y, 250, 20, Tint, Label, true, 1.2f);
		}
		else if (bEditing && bFocus)
		{
			const FString Field = Draft + TEXT("_");
			Text(X + 18, Y, 315, 21, Tint, TCHAR_TO_UTF8(*Field), true, 1.1f);
		}
		else if (bServers)
		{
			const char* Actions[] = { "REFRESH LAN", "HOST LAN GAME", "DIRECT CONNECT" };
			if (bConnected || I < 3)
			{
				const char* Leave = GetNetMode() == NM_ListenServer ? "STOP HOSTING" : "LEAVE SERVER";
				Text(X + 18, Y, 314, 20, Tint, bConnected ? Leave : Actions[I], true, 1.2f);
			}
			else if (Browser)
			{
				Text(X + 18, Y, 314, 18, Tint, TCHAR_TO_UTF8(*Browser->ServerLabel(I - BackIndex - 1)), true, 0.6f);
			}
		}
		else if (Page == EFrontPage::Settings)
		{
			Text(X + 18, Y, 205, 20, Tint, Options[I], true, 1.2f);
			if (I < 3) Text(X + 261, Y, 76, 19, Tint, Values[I], true, 0.6f, true);
		}
		else if (Page == EFrontPage::Loadout)
		{
			Text(X + 18, Y, 158, 20, Tint, I ? "START WITH" : "PRIMARY", true, 1.2f);
			Text(X + 271, Y, 134, 19, Tint, Weapons[I ? Preferences.StartingWeapon() : Preferences.Primary], true, 0.6f, true);
		}
		else if (Page == EFrontPage::Profile)
		{
			Text(X + 18, Y, 146, 20, Tint, I ? "HIGHLIGHT" : "CALLSIGN", true, 1.2f);
			Text(X + 251, Y, 176, 19, I ? Preferences.HighlightColor() : Tint,
				I ? Highlights[Preferences.Highlight] : TCHAR_TO_UTF8(*Callsign), true, 0.6f, true);
		}
	}

	const float Footer = Layout.H - 48;
	const auto Hint = [&](float Start, float Width, const char* Key, const char* Action)
	{
		P.Rect(Start * S, (Footer - 10) * S, Width * S, 20 * S, 0xD325323D);
		P.Rect(Start * S, (Footer + 10) * S, Width * S, S, 0xAA8C9AA5);
		Text(Start + Width / 2, Footer, Width - 6, 13, C::Ink, Key, true, 0.4f, true);
		Text(Start + Width + 9, Footer, 79, 16, C::Muted, Action);
	};
	if (bEditing)
	{
		Hint(X, bGamepad ? 62 : 54, bGamepad ? "D-PAD" : "KEYS", "Edit");
		Hint(X + 123, bGamepad ? 23 : 53, bGamepad ? "A" : "ENTER", bServers ? "Join" : "Save");
		Hint(X + 249, bGamepad ? 23 : 62, bGamepad ? "B" : "RMB", "Cancel");
	}
	else
	{
		Hint(X, 62, bGamepad ? "D-PAD" : "ARROWS", "Navigate");
		Hint(X + 153, bGamepad ? 23 : 53, bGamepad ? "A" : "ENTER", "Select");
		if (!bHome || bEnteredPlay)
		{
			Hint(X + (bGamepad ? 250 : 280), bGamepad ? 23 : 86, bGamepad ? "B" : "BACKSPACE", "Back");
		}
	}
	const float Right = Layout.W - X;
	for (int32 I = 0; I < 3; ++I)
	{
		const float Start = Right - 223 + I * 6;
		P.Line(Start * S, (Footer + 7) * S, (Start + 5) * S, (Footer - 7) * S, 2.5f * S, C::Accent);
	}
	Text(Right - 190, Footer, 106, 17, C::Ink, "LOCKYARD", true, 1.5f);
	P.Rect((Right - 85) * S, (Footer - 7) * S, 1, 14 * S, 0x90FFFFFF);
	Text(Right - 72, Footer, 78, 16, C::Muted, "BELGIUM", false, 1.1f);
}
