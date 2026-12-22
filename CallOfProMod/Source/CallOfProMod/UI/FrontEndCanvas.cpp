#include "UI/ProModHUD.h"

#include "CanvasItem.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Texture2D.h"
#include "ImageUtils.h"
#include "Misc/Paths.h"
#include "Equipment/PracticeEquipment.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/FieldFeedback.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldHealthComponent.h"
#include "GameFramework/PlayerController.h"
#include "GlobalRenderResources.h"
#include "Servers/ProModLanServers.h"
#include "UI/HudLayout.h"
#include "UI/FieldMatchHud.h"
#include "UI/FieldRadar.h"
#include "UI/PracticeLevels.h"
#include "UI/SettingsLayout.h"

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
	UTexture2D* Marks = nullptr;

	void Scope(float Radius) const
	{
		const float X = Canvas.ClipX * .5f, Y = Canvas.ClipY * .5f;
		const FVector2D Mid(X, Y);
		// A single batch covers every corner, with a clear lens, a feathered
		// glass edge and a narrow steel lip. The aperture stays circular.
		const float Radii[] = { Radius*.83f, Radius*.977f, Radius, Radius*1.011f,
			Radius*1.015f, Radius*1.019f, float(Mid.Size())*1.02f };
		const FLinearColor Tints[] = { FLinearColor::Transparent, {.001f,.002f,.003f,.30f},
			FLinearColor::Black, FLinearColor::Black, HudTint(0x48525A), FLinearColor::Black, FLinearColor::Black };
		constexpr int32 Sides = 160;
		FCanvasUVTri Tri{};
		FCanvasTriangleItem Mask(Tri, GWhiteTexture);
		Mask.TriangleList.Reset(2 * Sides * (UE_ARRAY_COUNT(Radii) - 1));
		FVector2D From(1, 0);
		for (int32 I = 1; I <= Sides; ++I)
		{
			const float Angle = I * (2.f * UE_PI / Sides);
			const FVector2D To = I == Sides ? FVector2D(1, 0) : FVector2D(FMath::Cos(Angle), FMath::Sin(Angle));
			for (int32 J = 1; J < UE_ARRAY_COUNT(Radii); ++J)
			{
				Tri.V0_Pos = Mid + From * Radii[J];
				Tri.V1_Pos = Mid + To * Radii[J];
				Tri.V2_Pos = Mid + From * Radii[J-1];
				Tri.V0_Color = Tri.V1_Color = Tints[J];
				Tri.V2_Color = Tints[J-1];
				Mask.TriangleList.Add(Tri);
				Tri.V0_Pos = Mid + To * Radii[J-1];
				Tri.V0_Color = Tints[J-1];
				Mask.TriangleList.Add(Tri);
			}
			From = To;
		}
		Mask.BlendMode = SE_BLEND_Translucent;
		Canvas.DrawItem(Mask);

		// Fine centre hairs with a faint backing for dark surfaces. Keep the
		// point of impact clear and place the heavier posts outside the ticks.
		const float Fine = FMath::Max(1.f, Radius / 370.f);
		for (const float Sign : {-1.f, 1.f})
		{
			const float R = Sign * Radius;
			Line(X + .32f*R, Y, X + R, Y, 4*Fine, 0x050608);
			Line(X, Y + .32f*R, X, Y + R, 4*Fine, 0x050608);
			for (const bool bBacking : {true, false})
			{
				const float Width = bBacking ? 3*Fine : Fine;
				const unsigned Color = bBacking ? 0x32FFFFFF : 0x050608;
				Line(X + Sign*2*Fine, Y, X + .32f*R, Y, Width, Color);
				Line(X, Y + Sign*2*Fine, X, Y + .32f*R, Width, Color);
			}
			for (int32 I = 1; I <= 4; ++I)
			{
				const float Offset = I * .06f*R;
				const float Tick = (I % 2 ? .009f : .016f) * Radius;
				Line(X + Offset, Y - Tick, X + Offset, Y + Tick, Fine, 0x050608);
				Line(X - Tick, Y + Offset, X + Tick, Y + Offset, Fine, 0x050608);
			}
		}
	}

	void Injury(const UFieldHealthComponent& Health, float ViewYaw, float S) const
	{
		const float Age = Health.GetDamageAge();
		const float Edge = FieldFeedback::EdgeOpacity(Health.GetHealth(), Age);
		if (Edge <= 0.f) return;
		const FVector2D Mid(Canvas.ClipX * .5, Canvas.ClipY * .5);
		// One batched mesh, feathered towards a clear central window. The
		// irregular inner radius is fixed in screen space, even during a pulse.
		const auto Ring = [&](int32 I, int32 Layer)
		{
			const float Angle = I * (2.f * UE_PI / 96.f);
			const FVector2D Ray(FMath::Cos(Angle), FMath::Sin(Angle));
			const double Square = Ray.GetAbsMax();
			const double Scale = Layer == 0 ? Square : Layer == 1 ? .63*Square + .37 : 1.;
			const float Ripple = .034f * FMath::Sin(Angle*13) + .025f * FMath::Sin(Angle*5);
			const float Radius = Layer == 0 ? 1.f : Layer == 1 ? .86f + Ripple*.4f : .56f + Ripple;
			return Mid + Mid * Ray * (Radius / Scale);
		};
		FCanvasUVTri Tri{};
		FCanvasTriangleItem Border(Tri, GWhiteTexture);
		Border.TriangleList.Reset(384);
		const FLinearColor Red[] = { {.31f,.001f,.002f,Edge}, {.42f,.004f,.003f,.32f*Edge}, {.36f,0,0,0} };
		for (int32 I = 0; I < 96; ++I)
		{
			for (int32 L = 0; L < 2; ++L)
			{
				Tri.V0_Pos = Ring(I,L); Tri.V1_Pos = Ring(I+1,L); Tri.V2_Pos = Ring(I,L+1);
				Tri.V0_Color = Tri.V1_Color = Red[L];
				Tri.V2_Color = Red[L+1];
				Border.TriangleList.Add(Tri);
				Tri.V0_Pos = Ring(I+1,L+1);
				Tri.V0_Color = Red[L+1];
				Border.TriangleList.Add(Tri);
			}
		}
		Border.BlendMode = SE_BLEND_Translucent;
		Canvas.DrawItem(Border);

		const float Alpha = FieldFeedback::DirectionOpacity(Age);
		if (Alpha <= 0.f) return;
		const float Bearing = FMath::DegreesToRadians(Health.GetDamageYaw() - ViewYaw);
		const auto Arc = [&](float Offset)
		{
			const float Angle = Bearing + Offset * .046f;
			return Mid + FVector2D(FMath::Sin(Angle), -FMath::Cos(Angle)) * (112.f * S);
		};
		for (int32 I = -10; I < 10; ++I)
		{
			const FVector2D A = Arc(I), B = Arc(I + 1);
			const float Weight = 1.f - FMath::Abs(I + .5f) * .1f;
			const int32 Opacity = FMath::RoundToInt(255.f * Alpha * FMath::Sqrt(Weight));
			if (Opacity) Line(A.X, A.Y, B.X, B.Y, (1.f+Weight*5.f)*S, (uint32(Opacity)<<24) | 0xFF4637);
		}
	}

	void Rect(float X, float Y, float W, float H, unsigned Color) const
	{
		Hud.DrawRect(HudTint(Color), X, Y, W, H);
	}

	void WeaponMark(float X, float Y, float Scale, int32 Id, unsigned Color) const
	{
		using Sheet = ProMod::FWeaponSheet;
		if (!Marks || !ProMod::HasWeaponMark(Id)) return;
		constexpr float U = 1.f / Sheet::Columns, V = 1.f / Sheet::Rows;
		Hud.DrawTexture(Marks, X, Y, Sheet::MarkWidth * Scale, Sheet::MarkHeight * Scale,
			U * (Id % Sheet::Columns), V * (Id / Sheet::Columns), U, V, HudTint(Color));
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

	// Darkens one corner of the screen. Negative radii point left and up.
	void Shade(float X, float Y, float RadiusX, float RadiusY, unsigned Color) const
	{
		constexpr int32 Steps = 16;
		const FLinearColor Solid = HudTint(Color);
		const auto Tint = [&](float Weight) { return FLinearColor(Solid.R, Solid.G, Solid.B, Solid.A * Weight); };
		// Two rings approximate a soft falloff. A single one leaves a visible cone.
		const float Reach[] = { 0.f, .5f, 1.f }, Weights[] = { 1.f, .38f, 0.f };
		const auto Point = [&](int32 I, int32 Ring)
		{
			const float Angle = I * (.5f * UE_PI / Steps);
			return FVector2D(X + RadiusX * Reach[Ring] * FMath::Cos(Angle), Y + RadiusY * Reach[Ring] * FMath::Sin(Angle));
		};
		FCanvasUVTri Tri{};
		FCanvasTriangleItem Corner(Tri, GWhiteTexture);
		Corner.TriangleList.Reset(3 * Steps);
		for (int32 I = 0; I < Steps; ++I)
		{
			for (int32 Ring = 1; Ring < UE_ARRAY_COUNT(Reach); ++Ring)
			{
				Tri.V0_Pos = Point(I, Ring); Tri.V1_Pos = Point(I + 1, Ring); Tri.V2_Pos = Point(I, Ring - 1);
				Tri.V0_Color = Tri.V1_Color = Tint(Weights[Ring]);
				Tri.V2_Color = Tint(Weights[Ring - 1]);
				Corner.TriangleList.Add(Tri);
				if (Ring == 1) continue;
				Tri.V0_Pos = Point(I + 1, Ring - 1);
				Tri.V0_Color = Tint(Weights[Ring - 1]);
				Corner.TriangleList.Add(Tri);
			}
		}
		Corner.BlendMode = SE_BLEND_Translucent;
		Canvas.DrawItem(Corner);
	}

	float Label(float X, float Y, float MaxWidth, float Height, unsigned Color, std::string_view Text,
		bool bCenter = false, bool bBold = false, float Tracking = 0.f) const
	{
		return Write(X, Y, MaxWidth, Height, Color, Text, bCenter ? .5f : 0.f, bBold, Tracking);
	}

	float LabelRight(float X, float Y, float MaxWidth, float Height, unsigned Color, std::string_view Text) const
	{
		return Write(X, Y, MaxWidth, Height, Color, Text, 1.f, true, 0.f);
	}

private:
	// Pivot is the share of the text to the left of X. Returns the drawn width.
	float Write(float X, float Y, float MaxWidth, float Height, unsigned Color, std::string_view Text,
		float Pivot, bool bBold, float Tracking) const
	{
		if (Text.empty()) return 0.f;
		const FUTF8ToTCHAR Value(Text.data(), int32(Text.size()));
		const float Dpi = Canvas.GetDPIScale();
		// UE 5.9 Canvas requires a UFont even when a Slate typeface is specified.
		const UFont* Face = UEngine::GetLargeFont();
		if (!Face) return 0.f;
		const FSlateFontInfo Font(Face, FMath::Max(1.f, FMath::RoundToFloat(Height * 0.66f / Dpi)),
			bBold ? TEXT("Bold") : TEXT("Medium"));
		FDisplayText Item(FVector2D::ZeroVector, FStringView(Value.Get(), Value.Length()), Font, HudTint(Color));
		const FVector2D Extent = Item.GetTextSize(Dpi);
		const float Width = Extent.X + Tracking * (Value.Length() - 1);
		const float Fit = FMath::Min(1.f, MaxWidth / FMath::Max(1.f, Width));
		Item.HorizSpacingAdjust = Tracking;
		Item.Scale = FVector2D(Fit, Fit);
		Item.Position = FVector2D(FMath::RoundToFloat(X - Width * Fit * Pivot),
			FMath::RoundToFloat(Y - float(Extent.Y) * Fit * 0.5f)) / Dpi;
		Canvas.DrawItem(Item);
		return Width * Fit;
	}
};

void DrawRadar(FHudPainter& P, const ProMod::FFieldRadar& Projection, UTexture2D& Plate,
	const APlayerController& PC, const APawn& Body, const ASearchDestroyGameState* Match, float Scale)
{
	constexpr float Left = 24, Top = 42, Width = 196, Height = 176;
	const FVector2D Corner(Left * Scale, Top * Scale);
	const ProMod::THudInk<FHudPainter> Ink{P, Scale};
	P.Shade(0, 0, 420*Scale, 330*Scale, C::Shade);
	const ProMod::FRadarWindow Window(Projection, Body.GetActorLocation(), FVector2D(Width, Height), Scale);
	if (const FBox2D Part = Window.Visible(); Part.bIsValid)
	{
		const FVector2D UV = (Part.Min - Window.Origin) / Window.Plate, Span = Part.GetSize() / Window.Plate;
		P.Hud.DrawTexture(&Plate, Corner.X + Part.Min.X, Corner.Y + Part.Min.Y, Part.GetSize().X, Part.GetSize().Y,
			UV.X, UV.Y, Span.X, Span.Y, FLinearColor(1, 1, 1, .92f));
	}

	// The compass slides under a fixed mark. The view covers 140 degrees.
	const double Yaw = PC.PlayerCameraManager ? PC.PlayerCameraManager->GetCameraRotation().Yaw : PC.GetControlRotation().Yaw;
	const float Mid = Left + Width/2;
	Ink.Box(Left, 38, Width, 1.5f, 0xC0F6F5EE);
	const char* Points[] = { "N", "NE", "E", "SE", "S", "SW", "W", "NW" };
	for (int32 I = 0; I < UE_ARRAY_COUNT(Points); ++I)
	{
		const float Offset = float(FRotator::NormalizeAxis(I*45. - ProMod::FFieldRadar::Bearing(Yaw))) * 1.4f;
		if (FMath::Abs(Offset) > Width/2 - 8) continue;
		Ink.Center(Mid + Offset, 22, 30, 15, C::Ink, Points[I]);
		Ink.Box(Mid + Offset - .75f, 34, 1.5f, 4, 0xC0F6F5EE);
	}
	Ink.Box(Mid - 1, 32, 2, 12, C::Signal);

	FCanvasTriangleItem Icons(FCanvasUVTri{}, GWhiteTexture);
	Icons.TriangleList.Reset(160);
	const auto Triangle = [&](FVector2D A, FVector2D B, FVector2D C0, uint32 Tint)
	{
		FCanvasUVTri& T = Icons.TriangleList.AddDefaulted_GetRef();
		T.V0_Pos = A;
		T.V1_Pos = B;
		T.V2_Pos = C0;
		T.V0_UV = T.V1_UV = T.V2_UV = FVector2D::ZeroVector;
		T.V0_Color = T.V1_Color = T.V2_Color = HudTint(Tint);
	};
	const auto Dot = [&](FVector2D At, float Radius, uint32 Color)
	{
		FVector2D Prev(Radius*Scale, 0);
		for (int32 I = 1; I <= 12; ++I)
		{
			const FVector2D Next = FVector2D(Radius*Scale, 0).GetRotated(30.*I);
			Triangle(At, At+Prev, At+Next, Color);
			Prev = Next;
		}
	};
	const auto* Local = PC.GetPlayerState<ASearchDestroyPlayerState>();
	if (Match && Local && Local->Slot)
	{
		const auto View = Match->Snapshot();
		if (Match->Mode == EFieldMode::SearchDestroy)
		{
			for (int32 I = 0; I < 2; ++I)
			{
				if (View.Phase == ProMod::EMatchPhase::Planted &&
					View.ActiveSite != (I ? ProMod::ESite::B : ProMod::ESite::A)) continue;
				// A site beyond the window waits at its edge.
				const FVector2D Site = Corner + Window.Clamp(Window.At(I ? Match->SiteB : Match->SiteA), 7.*Scale);
				P.Rect(Site.X-7*Scale, Site.Y-7*Scale, 14*Scale, 14*Scale, 0xF5FFD077);
				P.Label(Site.X, Site.Y, 12*Scale, 14*Scale, 0x121A20, I ? "B" : "A", true, true);
			}
		}
		if (Match->Mode == EFieldMode::SearchDestroy || Match->Mode == EFieldMode::TeamDeathmatch)
		{
			for (const APlayerState* Other : Match->PlayerArray)
			{
				const auto* Ally = Cast<ASearchDestroyPlayerState>(Other);
				if (!IsValid(Ally) || Local == Ally || !Ally->Slot || Ally->Slot > View.Players.size() ||
					!View.Players[Ally->Slot-1].bAlive || Local->IsBlue() != Ally->IsBlue()) continue;
				const auto* Pawn = Ally->GetPawn();
				if (!IsValid(Pawn) || Pawn->IsHidden()) continue;
				const FVector2D At = Window.At(Pawn->GetActorLocation());
				if (!Window.Contains(At, 5.*Scale)) continue;
				Dot(Corner + At, 5.2f, 0x071014);
				Dot(Corner + At, 3.8f, Local->IsBlue() ? C::Blue : C::Orange);
			}
		}
	}
	const FVector2D Here = Corner + Window.Size * .5;
	const FVector2D Forward = ProMod::FFieldRadar::Heading(Yaw) * Scale;
	const FVector2D Side(-Forward.Y, Forward.X);
	const auto Arrow = [&](double Grow, uint32 Tint)
	{
		const FVector2D Tip = Here + Forward*(8+Grow*1.8), Notch = Here - Forward*(3+Grow*.6);
		for (const double Sign : {-1., 1.})
			Triangle(Tip, Notch, Here - Forward*(6+Grow) + Side*Sign*(5.5+Grow*1.1), Tint);
	};
	Arrow(1.8, 0x071014);
	Arrow(0., C::Signal);
	Icons.BlendMode = SE_BLEND_Translucent;
	P.Canvas.DrawItem(Icons);
}

// Drawing and mouse hit testing share one logical coordinate system.
struct FFrontLayout
{
	float S, W, H, Left, Top;
	bool bConnected; // The server page then lists the lobby in compact rows.

	FFrontLayout(float Width, float Height, bool bInConnected) : bConnected(bInConnected)
	{
		S = FMath::Max(0.01f, FMath::Min(Width / 1280.f, Height / 720.f));
		W = Width / S;
		H = Height / S;
		Left = W * 0.073f;
		Top = (H - 720) / 2;
	}

	FBox2D Row(EFrontPage Page, int32 I) const
	{
		if (Page == EFrontPage::Home && I == ProMod::MatchShortcut)
		{
			return FBox2D(FVector2D(Left + 340, Top + 258), FVector2D(Left + 668, Top + 303));
		}
		float Y = Top + 258 + 51 * I;
		float Width = 328;
		float Height = 45;
		if (Page == EFrontPage::Levels)
		{
			Height = 53;
			Y = Top + 258 + 60 * I + (I == ProMod::PracticeLevelCount ? 35 : 0);
		}
		if (Page == EFrontPage::SearchDestroy)
		{
			if (I == ProMod::RulesShortcut)
			{
				return FBox2D(FVector2D(Left + 246, Top + 174), FVector2D(Left + 424, Top + 212));
			}
			if (I == ProMod::TeamsShortcut)
			{
				return FBox2D(FVector2D(Left + 434, Top + 174), FVector2D(Left + 760, Top + 212));
			}
			Width = 424;
			Y = Top + 249 + I * 41 + (I >= 4 ? 12 : 0) + (I == UE_ARRAY_COUNT(ProMod::MatchDestinations) ? 8 : 0);
			Height = 37;
		}
		if (Page == EFrontPage::Quit) Y = Top + 352 + 54 * I;
		if (Page == EFrontPage::Profile)
		{
			Width = 370;
			Y = Top + 270 + 54 * I + (I == 2 ? 99 : 0);
		}
		if (Page == EFrontPage::Servers)
		{
			Y = Top + 252 + 42 * I + (I >= 4 ? 18 : 0);
			Width = 370;
			Height = 38;
			if (bConnected && I >= 2)
			{
				Y = Top + 352 + 30 * (I - 2);
				Height = 27;
			}
		}
		return FBox2D(FVector2D(Left, Y), FVector2D(Left + Width, Y + Height));
	}
};

void DrawBackdrop(AHUD& Hud, FHudPainter& P, const FFrontLayout& L, UTexture2D* Art, bool bRain, float SourceHeight = 1.f)
{
	const float Width = L.W * L.S;
	const float Height = L.H * L.S;
	if (!Art)
	{
		P.Rect(0, 0, Width, Height, C::Panel);
		return;
	}
	const float Ratio = Width * Art->GetSizeY() * SourceHeight / (Height * Art->GetSizeX());
	const float U = FMath::Min(1.f, Ratio);
	const float V = FMath::Min(1.f, 1.f / Ratio);
	Hud.DrawTexture(Art, 0, 0, Width, Height, (1 - U) * 0.55f, (1 - V) * 0.10f * SourceHeight,
		U, V * SourceHeight, FLinearColor::White, BLEND_Opaque);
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

void MenuIcon(const FHudPainter& P, float X, float Y, float Scale, EFrontPage Action, unsigned Color)
{
	const auto Stroke = [&](float A, float B, float D, float E)
	{
		P.Line(X + A * Scale, Y + B * Scale, X + D * Scale, Y + E * Scale, 1.65f * Scale, Color);
	};
	switch (Action)
	{
	case EFrontPage::Play:
		Stroke(-5, -8, 8, 0); Stroke(8, 0, -5, 8); Stroke(-5, 8, -5, -8);
		break;
	case EFrontPage::Levels:
		for (float Offset : {-7.f, 7.f})
		{
			Stroke(-9, Offset + 2, -3, Offset - 2);
			Stroke(-3, Offset - 2, 3, Offset + 2);
			Stroke(3, Offset + 2, 9, Offset - 2);
		}
		Stroke(-9, -5, -9, 9); Stroke(-3, -9, -3, 5);
		Stroke(3, -5, 3, 9); Stroke(9, -9, 9, 5);
		break;
	case EFrontPage::Servers:
		for (float Top : {-8.f, 2.f})
		{
			Stroke(-9, Top, 9, Top); Stroke(-9, Top + 6, 9, Top + 6);
			Stroke(-9, Top, -9, Top + 6); Stroke(9, Top, 9, Top + 6);
			Stroke(-6, Top + 3, -3, Top + 3);
		}
		break;
	case EFrontPage::Loadout:
		Stroke(-10, -5, 10, -5); Stroke(-10, 7, 10, 7);
		Stroke(-10, -5, -10, 7); Stroke(10, -5, 10, 7);
		Stroke(-4, -5, -4, -8); Stroke(-4, -8, 4, -8); Stroke(4, -8, 4, -5);
		Stroke(-10, 0, 10, 0); Stroke(-5, -2, -5, 2); Stroke(5, -2, 5, 2);
		break;
	case EFrontPage::Profile:
		for (int32 I = 0; I < 16; ++I)
		{
			const float A = I * UE_PI / 8;
			Stroke(4 * FMath::Cos(A), 4 * FMath::Sin(A) - 5,
				4 * FMath::Cos(A + UE_PI / 8), 4 * FMath::Sin(A + UE_PI / 8) - 5);
		}
		Stroke(-8, 8, -8, 5); Stroke(-8, 5, -4, 2); Stroke(-4, 2, 4, 2);
		Stroke(4, 2, 8, 5); Stroke(8, 5, 8, 8); Stroke(-8, 8, 8, 8);
		break;
	case EFrontPage::Settings:
		for (int32 I = -1; I <= 1; ++I)
		{
			Stroke(-9, I * 6, 9, I * 6);
			const float Knob = I ? -4 : 4;
			Stroke(Knob, I * 6 - 2.5f, Knob, I * 6 + 2.5f);
		}
		break;
	case EFrontPage::Quit:
		Stroke(0, -9, 0, 1);
		for (int32 I = 0; I < 18; ++I)
		{
			const float A = 0.65f + I * 0.2768f;
			Stroke(FMath::Sin(A) * 8, -FMath::Cos(A) * 8, FMath::Sin(A + 0.277f) * 8, -FMath::Cos(A + 0.277f) * 8);
		}
		break;
	default: break;
	}
}
}

int32 AProModHUD::PointerItem(int32* LoadoutDirection) const
{
	const auto* PC = GetOwningPlayerController();
	FVector2D Point;
	if (!PC->GetMousePosition(Point.X, Point.Y)) return INDEX_NONE;
	int32 W, H;
	PC->GetViewportSize(W, H);
	if (Page == EFrontPage::Loadout || Page == EFrontPage::Classes)
	{
		using L = ProMod::FLoadoutLayout;
		const FVector2D Local = L(W, H).Local(Point);
		for (int32 I = 0; I < ItemCount(); ++I)
		{
			const auto Row = L::Row(Page == EFrontPage::Classes, I);
			if (!Row.IsInside(Local)) continue;
			if (LoadoutDirection && Page == EFrontPage::Classes)
			{
				*LoadoutDirection = ProMod::FClassMenu::Choices(I).Num() > 1 ? L::ArmsStep(I, Local) : 0;
			}
			else if (LoadoutDirection && (I == L::Weapon || I == L::Outfit) &&
				FMath::Abs(Local.X - Row.Min.X - L::PreviousX) <= 23) *LoadoutDirection = -1;
			return I;
		}
		return INDEX_NONE;
	}
	if (Page == EFrontPage::Team)
	{
		const FVector2D Local = ProMod::FLoadoutLayout(W, H).Local(Point);
		for (int32 I = 0; I < ItemCount(); ++I)
		{
			if (ProMod::FTeamMenu::Row(I).IsInside(Local)) return I;
		}
		return INDEX_NONE;
	}
	if (ProMod::FSettingsLayout::IsSettings(Page))
	{
		const ProMod::FSettingsLayout Options(W, H);
		for (int32 I = 0; I < ItemCount(); ++I)
		{
			if (Options.Row(Page, I, ItemCount()).IsInside(Options.Local(Point))) return I;
		}
		return INDEX_NONE;
	}
	const FFrontLayout Layout(W, H, GetNetMode() != NM_Standalone);
	if (Page == EFrontPage::Home && CanChooseLevel() && Layout.Row(Page, ProMod::MatchShortcut).IsInside(Point / Layout.S))
	{
		return ProMod::MatchShortcut;
	}
	if (Page == EFrontPage::SearchDestroy && Layout.Row(Page, ProMod::RulesShortcut).IsInside(Point / Layout.S))
	{
		return ProMod::RulesShortcut;
	}
	if (Page == EFrontPage::SearchDestroy && Layout.Row(Page, ProMod::TeamsShortcut).IsInside(Point / Layout.S))
	{
		return ProMod::TeamsShortcut;
	}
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
	FHudPainter P{*this, *Canvas, WeaponMarks};
	const FFrontLayout Layout(W, H, GetNetMode() != NM_Standalone);
	const float S = Layout.S;
	const float X = Layout.Left;
	const float T = Layout.Top;
	const auto* Range = bFieldRange ? PC->FindComponentByClass<UPracticeEquipment>() : nullptr;
	const auto Text = [&](float Left, float CenterY, float Width, float Size, unsigned Color,
		std::string_view Label, bool bBold = false, float Tracking = 0.f, bool bCenter = false)
	{
		P.Label(Left * S, CenterY * S, Width * S, Size * S, Color, Label, bCenter, bBold, Tracking * S);
	};

	if (Page == EFrontPage::Play)
	{
		const auto* Match = GetWorld()->GetGameState<ASearchDestroyGameState>();
		if (FPlatformTime::Seconds() >= NextRosterUpdate)
		{
			if (Match) RefreshMatch(*Match);
			else if (IsBoardVisible() && !bMatch) RefreshPractice();
		}
		if (Match || Range)
		{
			const APawn* Body = PC->GetPawn();
			const auto* Health = Body ? Body->FindComponentByClass<UFieldHealthComponent>() : nullptr;
			const auto* Grenades = Body ? Body->FindComponentByClass<UFieldGrenadeComponent>() : nullptr;
			const bool bActive = Health && Health->IsAlive() && (!Match || !Match->IsBetweenRounds());
			if (bActive)
			{
				const auto* Weapon = Match ? Body->FindComponentByClass<USearchDestroyCombat>() : nullptr;
				const float Radius = Weapon ? ProMod::ScopeRadius(Weapon->GetWeaponIndex(), Weapon->GetAim(), W, H) :
					Range ? ProMod::ScopeRadius(Range->GetEquippedIndex(), Range->GetCombat().Aim, W, H) : 0.f;
				if (Radius > 0 && !(Match && Match->IsCaseViewActive())) P.Scope(Radius);
				if (const auto* Radar = ProMod::RadarFor(CurrentLevel); Radar && RadarPlate && Radius <= 0 &&
					!IsBoardVisible() && !(Match && Match->IsCaseViewActive()))
				{
					DrawRadar(P, *Radar, *RadarPlate, *PC, *Body, Match, S*Controls.Scale());
				}
				P.Injury(*Health, PC->GetControlRotation().Yaw, S);
				if (Grenades)
				{
					const float Flash = Grenades->GetFlashAlpha();
					if (Flash > 0) DrawRect(FLinearColor(.94f,.92f,.86f,Flash),0,0,W,H);
				}
			}
			if (!IsBoardVisible() && !(Match && Match->IsCaseViewActive()))
			{
				if (const auto* Player = PC->GetPlayerState<ASearchDestroyPlayerState>())
				{
					float Alpha = 0.f;
					const int32 Value = Player->ScorePopup(Alpha);
					const uint32 Opacity = FMath::RoundToInt(255.f * FMath::Clamp(Alpha,0.f,1.f));
					if (Value > 0 && Opacity)
					{
						const std::string Label = "+" + std::to_string(Value);
						const float Y = H*.5f - (73.f-Alpha*15.f)*S;
						P.Label(W*.5f+S,Y+2*S,148*S,32*S,(Opacity<<24)|0x05080A,Label,true,true);
						P.Label(W*.5f,Y,148*S,32*S,(Opacity<<24)|C::Signal,Label,true,true);
					}
				}
			}
		}
		// Explicit menus and the held scoreboard take precedence. During the
		// case close-up skip the score strip, world markers, gun and reticle.
		if (Match && Match->IsCaseViewActive() && !IsBoardVisible())
		{
			ProMod::RenderCaseView(P, *PC, Model, Preferences.Desktop, bGamepad, S*Controls.Scale(), W, H);
			return;
		}
		if (bMatch || IsBoardVisible())
		{
			ProMod::RenderHud(P, W, H, Model, Controls, IsBoardVisible());
		}
		if (IsBoardVisible()) return;
		if (Match && !ProMod::RenderFieldMatch(P, *PC, *Match, Model, Preferences.Desktop, bGamepad, S*Controls.Scale(), W, H)) return;
		const APawn* Shooter = !Match && Range ? PC->GetPawn() : nullptr;
		if (Shooter)
		{
			const bool bArmed = FieldTuning::IsWeapon(Range->GetEquippedIndex());
			const auto& Action = Range->GetCombat();
			const unsigned Accent = Preferences.HighlightColor();
			ProMod::FHudGear Gear;
			if (bArmed) Gear.Weapon = FieldTuning::Label(Range->GetEquippedIndex());
			Gear.Ammo = Action.Ammo;
			Gear.Capacity = FieldTuning::Spec(Range->GetEquippedIndex()).Capacity;
			Gear.Reserve = Action.Reserve;
			Gear.bWarning = Action.Ammo == 0 && Action.Reload <= 0;
			const FString Note = Action.Reload > 0 ? FString(Action.bCycling ? TEXT("CYCLING") : TEXT("RELOADING")) :
				Action.Ammo ? FString::Printf(TEXT("%d HIT%s"), Action.HitCount, Action.HitCount == 1 ? TEXT("") : TEXT("S")) :
				Action.Reserve ? Preferences.Desktop.KeyLabel(Preferences.Desktop.Key(12)) + TEXT("   RELOAD") : FString(TEXT("EMPTY"));
			Gear.Note = TCHAR_TO_UTF8(*Note);
			ProMod::AddGrenades(Gear, Shooter->FindComponentByClass<UFieldGrenadeComponent>(), Preferences.Desktop);
			ProMod::RenderGear(P, W, H, S*Controls.Scale(), Gear);
			if (bArmed && Action.HitFeedback > 0)
			{
				for (float DX : {-1.f,1.f}) for (float DY : {-1.f,1.f})
				{
					P.Line(W/2+DX*5*S,H/2+DY*5*S,W/2+DX*11*S,H/2+DY*11*S,2.2f*S,Accent);
				}
			}
		}
		if (Preferences.Crosshair && (!Range || Range->GetCombat().Aim < .1f))
		{
			// The dark edge keeps it visible against a bright sky.
			constexpr unsigned Edge = 0xA005080A;
			if (Preferences.Crosshair == 1)
			{
				P.Rect(W / 2 - S * 1.75f, H / 2 - S * 1.75f, S * 3.5f, S * 3.5f, Edge);
				P.Rect(W / 2 - S, H / 2 - S, S * 2, S * 2, C::Ink);
			}
			else
			{
				float Gap = 3 * S;
				if (const auto* Weapon = Match ? PC->GetPawn()->FindComponentByClass<USearchDestroyCombat>() : nullptr)
				{
					// Project the edge of the shot cone, so the cross also fits an ultrawide view.
					FVector Eye;
					FRotator View;
					PC->GetPlayerViewPoint(Eye, View);
					const FVector Rim = Eye + 1000. * (View.Vector() +
						FRotationMatrix(View).GetUnitAxis(EAxis::Y) * FMath::Tan(FMath::DegreesToRadians(Weapon->GetSpread())));
					Gap = FMath::Max(Gap, float(Canvas->Project(Rim).X) - W / 2);
				}
				for (float Sign : {-1.f, 1.f})
				{
					const float Near = Sign * (Gap - .75f * S), Far = Sign * (Gap + 5.75f * S);
					P.Line(W / 2 + Near, H / 2, W / 2 + Far, H / 2, S * 3, Edge);
					P.Line(W / 2, H / 2 + Near, W / 2, H / 2 + Far, S * 3, Edge);
					P.Line(W / 2 + Sign * Gap, H / 2, W / 2 + Sign * (Gap + 5 * S), H / 2, S * 1.5f, C::Ink);
					P.Line(W / 2, H / 2 + Sign * Gap, W / 2, H / 2 + Sign * (Gap + 5 * S), S * 1.5f, C::Ink);
				}
			}
		}
		return;
	}

	if (Page == EFrontPage::Home && Support.IsOpen())
	{
		DrawBackdrop(*this, P, Layout, Background, Preferences.bRain);
		P.Rect(0, 0, W, H, 0xA804080C);
		const float Left = (Layout.W - 850) * 0.5f;
		P.Rect(Left * S, (T + 205) * S, 850 * S, 310 * S, 0xF40C1218);
		P.Rect(Left * S, (T + 205) * S, 5 * S, 310 * S, C::Accent);
		Text(Left + 38, T + 250, 400, 28, C::Ink, "SUPPORT CONSOLE", true, 2);
		Text(Left + 660, T + 250, 155, 16, C::Accent, "LOCAL ONLY", true, 1.8f);
		P.Rect((Left + 38) * S, (T + 286) * S, 774 * S, 58 * S, C::Tile);
		Text(Left + 56, T + 315, 28, 24, C::Accent, ">", true);
		Text(Left + 86, T + 315, 690, 24, C::Ink, TCHAR_TO_UTF8(*(Support.Prompt() + TEXT("_"))));
		Text(Left + 38, T + 387, 774, 23, C::Blue, TCHAR_TO_UTF8(*Support.Result()));
		Text(Left + 38, T + 444, 774, 17, C::Muted, "Type a command or choose with Up / Down. No data is sent.");
		Text(Left + 38, T + 481, 774, 17, C::Ink, "ENTER / A   Run             F6 / B   Close", true, 0.5f);
		return;
	}

	FVector2D Mouse;
	if (!bEditing && !bBinding && PC->GetMousePosition(Mouse.X, Mouse.Y) && !Mouse.Equals(PreviousPointer, 1.0))
	{
		PreviousPointer = Mouse;
		bGamepad = false;
		if (bDragging) SetSlider(ProMod::FSettingsLayout(W, H).Local(Mouse), true);
		else
		{
			const int32 Item = PointerItem();
			if (Item >= 0) Selection = Item;
		}
	}

	Selection = FMath::Clamp(Selection, 0, ItemCount() - 1);
	const bool bSearch = Page == EFrontPage::SearchDestroy;
	const bool bLevels = Page == EFrontPage::Levels || bSearch;
	const bool bHost = bSearch && Selection != BackItem() && ProMod::MatchDestinations[Selection].HostMode;
	const int32 Preview = bSearch ? ProMod::MatchDestinations[Selection == BackItem() ? 0 : Selection].Level :
		Selection < ProMod::PracticeLevelCount ? Selection : FMath::Max(0, CurrentLevel);
	if (Page == EFrontPage::Classes)
	{
		DrawClasses();
		return;
	}
	if (bLevels)
	{
		// The Training capture includes an ammo display below the usable area.
		DrawBackdrop(*this, P, Layout, LevelPreviews.IsValidIndex(Preview) ? LevelPreviews[Preview].Get() : nullptr,
			false, ProMod::PracticeLevels[Preview].PreviewHeight);
		P.Fade(0, 0, (X + 610) * S, H, 0xFB04090D);
		P.Fade(0, 0, (X + 408) * S, H, 0xD704090D);
	}
	else
	{
		DrawBackdrop(*this, P, Layout, Background, Preferences.bRain);
	}
	if (Page == EFrontPage::Loadout)
	{
		DrawLoadouts();
		return;
	}
	if (Page == EFrontPage::Team)
	{
		DrawTeams();
		return;
	}
	if (ProMod::FSettingsLayout::IsSettings(Page))
	{
		DrawSettings();
		return;
	}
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

	const char* Highlights[] = { "AMBER", "ICE", "MINT" };
	const bool bServers = Page == EFrontPage::Servers;
	const bool bConnected = GetNetMode() != NM_Standalone;
	const auto* Browser = bServers ? Servers() : nullptr;
	const FString Callsign = Preferences.Callsign.IsEmpty() ? TEXT("PLAYER") : Preferences.Callsign;
	const auto Heading = [&](const char* Title, float Offset = 225)
	{
		Text(X, T + Offset, 360, 26, C::Accent, Title, true, 2);
	};
	if (bHome && CanChooseLevel())
	{
		const FBox2D Button = Layout.Row(Page, ProMod::MatchShortcut);
		const float Left = Button.Min.X;
		const float Y = Button.GetCenter().Y;
		const bool bHover = !bGamepad && PointerItem() == ProMod::MatchShortcut;
		const unsigned Tint = bHover ? C::Panel : C::Accent;
		P.Rect(Left*S, Button.Min.Y*S, Button.GetSize().X*S, Button.GetSize().Y*S, bHover ? C::Accent : 0xEC101B23);
		P.Rect(Left*S, Button.Min.Y*S, 3*S, Button.GetSize().Y*S, C::Accent);
		Text(Left+18,Y,221,22,bHover ? C::Panel : C::Ink,"MULTIPLAYER",true,1.3f);
		Text(Left+275,Y,49,14,Tint,bGamepad ? "D-PAD" : "RIGHT",true,.5f,true);
		for (float Sign : {-1.f, 1.f}) P.Line((Left+307)*S,(Y+Sign*5)*S,(Left+312)*S,Y*S,1.8f*S,Tint);
		if (const auto* Service = Servers())
		{
			const FString& Error = Service->GetLastError();
			if (!Error.IsEmpty()) Text(X,T+635,550,17,C::Warning,TCHAR_TO_UTF8(*Error));
		}
	}
	if (bSearch)
	{
		Heading("MULTIPLAYER", 193);
		if (bHost)
		{
			const auto Toggle = Layout.Row(Page, ProMod::RulesShortcut);
			const bool bHover = !bGamepad && PointerItem() == ProMod::RulesShortcut;
			const unsigned Tint = bHover ? C::Panel : Preferences.bProModHost ? C::Accent : C::Ink;
			P.Rect(Toggle.Min.X*S,Toggle.Min.Y*S,Toggle.GetSize().X*S,Toggle.GetSize().Y*S,bHover ? C::Accent : C::Tile);
			Text(Toggle.GetCenter().X,T+193,134,17,Tint,Preferences.bProModHost ? "PROMOD   ON" : "PROMOD   OFF",true,1,true);
			for (float Sign : {-1.f,1.f}) for (float DY : {-5.f,5.f})
			{
				P.Line((Toggle.GetCenter().X+Sign*70)*S,(T+193+DY)*S,(Toggle.GetCenter().X+Sign*75)*S,(T+193)*S,2*S,Tint);
			}
			const auto Teams = Layout.Row(Page, ProMod::TeamsShortcut);
			const bool bTeams = !bGamepad && PointerItem() == ProMod::TeamsShortcut;
			P.Rect(Teams.Min.X*S,Teams.Min.Y*S,Teams.GetSize().X*S,Teams.GetSize().Y*S,bTeams ? C::Accent : C::Tile);
			Text(Teams.GetCenter().X,T+193,300,17,bTeams ? C::Panel : C::Ink,
				TCHAR_TO_UTF8(*FieldFaction::Label(Preferences.HostTeams)),true,1,true);
		}
		Text(X,T+226,420,17,C::Ink,!bHost ? "Host a LAN match or practice the objective." :
			bGamepad ? "D-pad left or right: ProMod rules   /   X: teams" : "Left or right: ProMod rules   /   T: teams");
		P.Fade(X*S,(T+242)*S,424*S,1,0x96D5DDE5);
		P.Fade(X*S,(T+417)*S,424*S,1,0x96D5DDE5);
		if (!Notice.IsEmpty() && FPlatformTime::Seconds() < NoticeUntil)
		{
			Text(X,T+590,460,18,C::Accent,TCHAR_TO_UTF8(*Notice));
		}
		else if (Selection != BackItem())
		{
			Text(X,T+582,460,18,C::Ink,ProMod::MatchDestinations[Selection].Description);
			Text(X,T+609,460,17,C::Muted,bHost ? "Join via Refresh LAN or Direct Connect." :
				"Test slots fill the roster. No bots.");
		}
	}
	else if (bLevels)
	{
		Heading("SOLO   /   SELECT MAP", 213);
		P.Fade(X * S, (T + 242) * S, 343 * S, 1, 0x96D5DDE5);
		P.Fade(X * S, (T + 452) * S, 343 * S, 1, 0x96D5DDE5);
		const bool bNotice = !Notice.IsEmpty() && FPlatformTime::Seconds() < NoticeUntil;
		if (bNotice || Selection != BackItem())
		{
			Text(X, T + 576, 406, 18, bNotice ? C::Accent : C::Ink,
				bNotice ? TCHAR_TO_UTF8(*Notice) : ProMod::PracticeLevels[Preview].Description);
		}
	}
	else if (bServers)
	{
		Heading("SERVER BROWSER", 194);
		FString Message = Browser ? Browser->GetStatus() : TEXT("LAN unavailable.");
		if (bEditing) Message = EditError.IsEmpty() ? TEXT("Enter IPv4 or IPv4:port. Ctrl+V pastes.") : EditError;
		Text(X, T + 227, 385, 17, C::Ink, TCHAR_TO_UTF8(*Message));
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
	else if (Page == EFrontPage::Quit)
	{
		Text(X, T + 282, 325, 29, C::Ink, "QUIT THE GAME?", true, 1.8f);
	}

	const int32 Count = ItemCount();
	const int32 BackIndex = BackItem();
	if (bServers && Count > BackIndex + 1)
	{
		P.Fade(X * S, (T + (bConnected ? 343 : 427)) * S, 355 * S, 1, 0x68D5DDE5);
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
			const auto& Item = ProMod::HomeItem(I, CanChooseLevel());
			MenuIcon(P, (X + 29) * S, Y * S, S, Item.Page, bFocus ? C::Accent : C::Muted);
			const char* Label = I == 0 && bEnteredPlay ? "RESUME" :
				Item.Page == EFrontPage::Levels && IsFieldMatch() ? "PLAY SOLO" :
				Item.Page == EFrontPage::Loadout && bClassRules ? "CHOOSE CLASS" : Item.Label;
			Text(X + 59, Y, I == 0 ? 138 : 240, 24, Tint, Label, true, 1.6f);
			if (I == 0 && CurrentLevel != INDEX_NONE && CanChooseLevel())
			{
				Text(X + 248, Y, 100, 15, Tint, ProMod::PracticeLevels[CurrentLevel].Name, true, 1, true);
			}
		}
		else if (Page == EFrontPage::Quit || bBack)
		{
			const char* Label = Page == EFrontPage::Quit ? (I ? "QUIT GAME" : "CANCEL") : "BACK";
			Text(X + 18, Y, 250, 20, Tint, Label, true, 1.2f);
		}
		else if (bSearch)
		{
			const auto& Route = ProMod::MatchDestinations[I];
			Text(X+18,Y,116,19,Tint,ProMod::PracticeLevels[Route.Level].Name,true,1.4f);
			Text(X+155,Y,235,17,bFocus ? Tint : C::Muted,Route.Mode,true,1);
		}
		else if (bLevels)
		{
			const FString Number = FString::Printf(TEXT("%02d"), I + 1);
			Text(X + 18, Y, 29, 16, bFocus ? Tint : C::Muted, TCHAR_TO_UTF8(*Number), true, 1);
			Text(X + 59, Y, 150, 23, Tint, ProMod::PracticeLevels[I].Name, true, 1.6f);
			if (CurrentLevel == I && !IsFieldMatch()) Text(X + 249, Y, 86, 14, Tint, "CURRENT", true, 1, true);
		}
		else if (bEditing && bFocus)
		{
			const FString Field = Draft + TEXT("_");
			Text(X + 18, Y, 315, 21, Tint, TCHAR_TO_UTF8(*Field), true, 1.1f);
		}
		else if (bServers)
		{
			const char* Actions[] = { "REFRESH LAN", "HOST LAN GAME", "DIRECT CONNECT" };
			if (bConnected && I > BackIndex)
			{
				Text(X + 18, Y, 314, 17, Tint, TCHAR_TO_UTF8(*LobbyLabel(I - BackIndex - 1)), true, 0.6f);
			}
			else if (bConnected || I < 3)
			{
				const char* Leave = GetNetMode() == NM_ListenServer ? "STOP HOSTING" : "LEAVE SERVER";
				Text(X + 18, Y, 314, 20, Tint, bConnected ? Leave : Actions[I], true, 1.2f);
			}
			else if (Browser)
			{
				Text(X + 18, Y, 314, 18, Tint, TCHAR_TO_UTF8(*Browser->ServerLabel(I - BackIndex - 1)), true, 0.6f);
			}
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
		const char* Action = bLevels && Selection != BackIndex ? (bHost ? "Host" :
			!bSearch && !IsFieldMatch() && Selection == CurrentLevel && bEnteredPlay ? "Resume" : "Play") : "Select";
		Hint(X + 153, bGamepad ? 23 : 53, bGamepad ? "A" : "ENTER", Action);
		if (bHome) Hint(X + 460, 32, bGamepad ? "Y" : "F6", "Support");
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
	Text(Right - 190, Footer, 101, 17, C::Ink, bLevels ? ProMod::PracticeLevels[Preview].Name : "LOCKYARD", true, 1.5f);
	P.Rect((Right - 85) * S, (Footer - 7) * S, 1, 14 * S, 0x90FFFFFF);
	Text(Right - 72, Footer, 78, 16, C::Muted, bHost ? "LAN" : bLevels ? "SOLO" : "BELGIUM", false, 1.1f);
}

void AProModHUD::DrawSettings()
{
	using ProMod::FSettingsLayout;
	FHudPainter P{*this, *Canvas};
	const FSettingsLayout L(Canvas->ClipX, Canvas->ClipY);
	const float S = L.Scale;
	const auto Box = [&](float X, float Y, float W, float H, unsigned Color)
	{
		P.Rect((X + L.Origin.X) * S, (Y + L.Origin.Y) * S, W*S, H*S, Color);
	};
	const auto Text = [&](float X, float Y, float W, float Size, unsigned Color, const FString& Value,
		bool bCenter = false, bool bBold = true, float Spacing = .6f)
	{
		P.Label((X + L.Origin.X) * S, (Y + L.Origin.Y) * S, W*S, Size*S, Color,
			TCHAR_TO_UTF8(*Value), bCenter, bBold, Spacing*S);
	};
	const auto Chevron = [&](float X, float Y, int Sign, unsigned Color)
	{
		for (int Side : {-1, 1})
		{
			P.Line((L.Origin.X + X - 3*Sign)*S, (L.Origin.Y + Y + Side*5)*S,
				(L.Origin.X + X + 2*Sign)*S, (L.Origin.Y + Y)*S, 1.8f*S, Color);
		}
	};
	const auto Percent = [](int32 Value) { return FString::Printf(TEXT("%d%%"), Value); };
	const bool bVideo = Page == EFrontPage::Video;
	const bool bKeys = Page == EFrontPage::Controls;
	const bool bMouse = Page == EFrontPage::Mouse;
	const bool bConfirm = Page == EFrontPage::ConfirmVideo;
	const bool bModal = FSettingsLayout::IsModal(Page);
	const auto& Keys = Preferences.Desktop;
	const int32 Count = ItemCount();
	const double Now = FPlatformTime::Seconds();
	const bool bNotice = !Notice.IsEmpty() && Now < NoticeUntil;

	P.Rect(0, 0, Canvas->ClipX, Canvas->ClipY, 0x7B070D13);
	if (bModal)
	{
		Box(320, 236, 640, 236, 0xFA101B23);
		Box(320, 236, 640, 3, C::Accent);
		Text(640, 284, 550, 29, C::Ink, bConfirm ? TEXT("KEEP DISPLAY SETTINGS?") : TEXT("RESET KEY BINDINGS?"), true);
		const FString Info = bConfirm ? FString::Printf(TEXT("Reverting in %d seconds."), FMath::Max(0, FMath::CeilToInt32(VideoDeadline - Now))) :
			TEXT("All keyboard and mouse bindings will return to their defaults.");
		Text(640, 332, 560, 19, C::Muted, Info, true, false);
		for (int32 I = 0; I < Count; ++I)
		{
			const auto R = L.Row(Page,I,Count);
			Box(R.Min.X, R.Min.Y, R.GetSize().X, R.GetSize().Y, I == Selection ? C::Accent : C::Tile);
			Text(R.GetCenter().X, R.GetCenter().Y, 245, 19, I == Selection ? C::Panel : C::Ink,
				bConfirm ? (I ? TEXT("KEEP") : TEXT("REVERT")) : (I ? TEXT("RESET") : TEXT("CANCEL")), true);
		}
		return;
	}

	Box(84, 55, 1112, 602, 0xEA0C141C);
	Box(84, 55, 1112, 2, 0x77445560);
	Box(84, 55, 82, 3, C::Accent);
	const TCHAR* Title = bKeys ? TEXT("KEY BINDINGS") : bMouse ? TEXT("MOUSE") : bVideo ? TEXT("GRAPHICS") : TEXT("SETTINGS");
	Text(108, 94, 530, 34, C::Ink, Title, false, true, 1.8f);
	const TCHAR* Status = bVideo ? (!Video.CanApply() ? TEXT("PREVIEW ONLY") :
		Video.IsDirty() ? TEXT("UNAPPLIED CHANGES") : TEXT("CURRENT SETTINGS")) : TEXT("LOCAL PROFILE");
	Text(1064, 94, 218, 16, C::Accent, Status, true, true, 1.4f);
	Box(108, 121, 1064, 1, C::Line);
	Text(110, 142, 480, 15, C::Muted, bKeys ? TEXT("MOVEMENT  /  FIRE") : bVideo ? TEXT("DISPLAY  /  QUALITY") :
		bMouse ? TEXT("LOOK CONTROLS") : TEXT("PLAYER OPTIONS"), false, true, 1.5f);
	Text(bKeys || bVideo ? 656 : 707, 142, 410, 15, C::Muted, bKeys ? TEXT("EQUIPMENT  /  INTERFACE") :
		bVideo ? TEXT("DETAIL LEVELS") : bMouse ? TEXT("RELATIVE TURN SPEED") : TEXT("CURRENT CONTROLS"), false, true, 1.5f);

	const TCHAR* General[] = { TEXT("HUD SCALE"), TEXT("CROSSHAIR"), TEXT("MENU RAIN"), TEXT("KEY BINDINGS"),
		TEXT("MOUSE"), TEXT("GRAPHICS"), TEXT("MASTER VOLUME"), TEXT("BACK") };
	const TCHAR* MouseRows[] = { TEXT("SENSITIVITY"), TEXT("AIM MULTIPLIER"), TEXT("INVERT Y-AXIS"), TEXT("RESET MOUSE"), TEXT("BACK") };
	const TCHAR* Reticles[] = { TEXT("OFF"), TEXT("DOT"), TEXT("CROSS") };
	for (int32 I = 0; I < Count; ++I)
	{
		const auto Row = L.Row(Page,I,Count);
		const float X = Row.Min.X, End = Row.Max.X, Y = Row.GetCenter().Y;
		const bool bFocus = Selection == I;
		const bool bBack = I == Count - 1;
		const bool bButton = (bVideo || bKeys) && I >= Count - 2;
		const bool bAdjust = L.Adjustable(Page, I, Count);
		const unsigned Tint = bFocus ? C::Accent : C::Ink;
		Box(X, Row.Min.Y, Row.GetSize().X, Row.GetSize().Y, bFocus ? 0xFF3B3530 : bButton ? 0xFF253743 : 0xCF192731);
		if (bFocus)
		{
			Box(X, Row.Min.Y, 3, Row.GetSize().Y, C::Accent);
			P.Fade((X + L.Origin.X)*S, (Row.Min.Y + L.Origin.Y)*S, 300*S, Row.GetSize().Y*S, 0x32FFB662);
		}
		FString Name, Value;
		if (bBack) Name = TEXT("BACK");
		else if (bKeys)
		{
			Name = bButton ? TEXT("RESET BINDINGS") : Keys.Label(BindingIndex(I));
			if (!bButton) Value = Keys.KeyLabel(Keys.Key(BindingIndex(I)));
		}
		else if (bVideo)
		{
			Name = bButton ? TEXT("APPLY CHANGES") : Video.Label(I);
			if (!bButton) Value = Video.Value(I);
		}
		else if (bMouse)
		{
			Name = MouseRows[I];
			if (I < 2) Value = Percent(I ? Keys.AdsSensitivity : Keys.Sensitivity);
			if (I == 2) Value = Keys.bInvertY ? TEXT("ON") : TEXT("OFF");
		}
		else
		{
			Name = General[I];
			if (I == 0) Value = Percent(100 + 15 * Controls.ScaleIndex);
			if (I == 1) Value = Reticles[Preferences.Crosshair];
			if (I == 2) Value = Preferences.bRain ? TEXT("ON") : TEXT("OFF");
			if (I == 6) Value = Percent(Preferences.Volume);
		}
		Text(X+17, Y, bButton ? 217 : 262, bKeys || bVideo ? 17 : 19, Tint, Name);
		if (bKeys && !bButton)
		{
			Box(End-164, Y-12, 149, 24, bFocus ? C::Accent : 0xFF101A22);
			Text(End-90, Y, 138, 16, bFocus ? C::Panel : C::Ink, Value, true);
		}
		else if (bAdjust)
		{
			Chevron(L.DecrementX(Page,I,Row), Y, -1, bFocus ? C::Accent : C::Muted);
			Chevron(End-21, Y, 1, bFocus ? C::Accent : C::Muted);
			const bool bSlider = L.HasSlider(Page, I);
			if (bSlider)
			{
				const float Fraction = bMouse ? (I ? (Keys.AdsSensitivity-5)/195.f : (Keys.Sensitivity-5)/395.f) : Preferences.Volume/100.f;
				const float Track = L.SliderEnd-L.SliderStart;
				Box(L.SliderStart, Y-2, Track, 4, C::Line);
				Box(L.SliderStart, Y-2, Track*Fraction, 4, C::Accent);
				Box(L.SliderStart+Track*Fraction-2, Y-8, 4, 16, C::Ink);
			}
			Text(bSlider ? End-68 : End-114, Y, bSlider ? 67 : 153, 17, bFocus ? Tint : C::Blue, Value, true);
		}
		else Chevron(End-21, Y, bBack ? -1 : 1, Tint);
	}

	if (bMouse)
	{
		const float Base = Keys.Sensitivity / 100.f;
		const float Aim = Base * Keys.AdsSensitivity / 100.f;
		const float Scale = 425 / FMath::Max3(1.f, Base, Aim);
		for (int I = 0; I < 2; ++I)
		{
			const float Y = 211 + I * 107;
			const float Factor = I ? Aim : Base;
			Text(708,Y,230,18,C::Ink,I ? TEXT("AIMING") : TEXT("NORMAL LOOK"));
			Text(1086,Y,100,24,I ? C::Accent : C::Blue,FString::Printf(TEXT("%.2f x"), Factor),true);
			Box(708,Y+26,425,8,C::Line);
			Box(708,Y+26,Factor*Scale,8,I ? C::Accent : C::Blue);
		}
		Box(708,400,425,1,C::Line);
		Text(708,433,436,18,C::Ink,TEXT("100% keeps the same turn angle while aiming."),false,false,0);
		Text(708,466,436,18,C::Muted,TEXT("Lower it for smaller corrections through the sight."),false,false,0);
	}
	else if (!bVideo && !bKeys)
	{
		const auto Keycap = [&](float X, float Y, int I)
		{
			Box(X,Y,77,50,0xFF2A3A46);
			Box(X,Y+48,77,2,0xFF59717F);
			Text(X+38,Y+24,69,21,C::Ink,Keys.KeyLabel(Keys.Key(I)),true);
		};
		Keycap(790,184,0);
		Keycap(707,241,2);
		Keycap(790,241,1);
		Keycap(873,241,3);
		const int32 Actions[] = { 10, 11, 12, 4, 18 };
		for (int I = 0; I < UE_ARRAY_COUNT(Actions); ++I)
		{
			const float Y = 348 + I * 48;
			Box(708,Y-23,441,1,C::Line);
			Text(708,Y,249,17,C::Muted,Keys.Label(Actions[I]));
			Text(1078,Y,145,17,C::Blue,Keys.KeyLabel(Keys.Key(Actions[I])),true);
		}
	}

	FString Help;
	if (bNotice) Help = Notice;
	else if (bKeys) Help = TEXT("Select an action, then press a key or mouse button. An occupied key swaps the two actions.");
	else if (bVideo) Help = Selection < Video.Count() ? Video.Hint(Selection) :
		(Video.CanApply() ? TEXT("Apply to save. Back discards pending changes.") : TEXT("Launch standalone to apply graphics settings."));
	else if (bMouse) Help = TEXT("Drag a slider for fine control. The aim multiplier scales your normal sensitivity.");
	else Help = TEXT("Mouse, keyboard and interface changes save automatically on this device.");
	Box(108,610,1064,1,C::Line);
	Text(108,632,810,17,bNotice ? C::Accent : C::Muted,Help,false,false,0);
	Text(1066,632,212,15,C::Ink,bGamepad ? TEXT("A   SELECT      B   BACK") : TEXT("ENTER   SELECT      RMB   BACK"),true);
	if (bBinding)
	{
		P.Rect(0,0,Canvas->ClipX,Canvas->ClipY,0xBB050A0F);
		Box(300,238,680,239,0xFF13202A);
		Box(300,238,680,3,C::Accent);
		Text(640,281,580,17,C::Accent,TEXT("CHANGE BINDING"),true,true,2);
		Text(640,326,615,32,C::Ink,Keys.Label(BindingIndex(Selection)),true);
		Text(640,379,625,20,bNotice ? C::Warning : C::Ink,
			bNotice ? Notice : TEXT("Press a key or mouse button"),true,false);
		Text(640,435,600,16,C::Muted,TEXT("BACKSPACE   CANCEL"),true);
	}
}

FString AProModHUD::WeaponArtFile(int32 Weapon)
{
	const auto& Row = FieldTuning::Weapon(Weapon);
	return FPaths::ProjectDir() / TEXT("Resources/FrontEnd/Weapons") /
		FString(Row.ScopePart ? Row.ScopePart : Row.Model) + TEXT(".png");
}

// The largest size that fits the area, in its middle.
void AProModHUD::DrawWeapon(int32 Weapon, const FBox2D& Area)
{
	if (WeaponArtId != Weapon)
	{
		WeaponArtId = Weapon;
		WeaponArt = FImageUtils::ImportFileAsTexture2D(WeaponArtFile(Weapon));
	}
	if (!WeaponArt) return;
	const FVector2D Size(WeaponArt->GetSizeX(), WeaponArt->GetSizeY());
	const FVector2D Drawn = Size * (Area.GetSize() / Size).GetMin();
	const FVector2D At = Area.GetCenter() - Drawn / 2;
	DrawTexture(WeaponArt, At.X, At.Y, Drawn.X, Drawn.Y, 0, 0, 1, 1);
}

// The large drawing would flicker at this size, so a sheet holds small ones.
void AProModHUD::DrawSmallWeapon(int32 Weapon, FVector2D Middle, float Scale)
{
	using Sheet = ProMod::FWeaponSheet;
	if (!WeaponSmall) WeaponSmall = FImageUtils::ImportFileAsTexture2D(FPaths::ProjectDir() / TEXT("Resources/FrontEnd/WeaponSmall.png"));
	if (!WeaponSmall || !ProMod::HasWeaponMark(Weapon)) return;
	constexpr float U = 1.f / Sheet::Columns, V = 1.f / Sheet::Rows;
	const FVector2D Size = FVector2D(Sheet::SmallWidth, Sheet::SmallHeight) * Scale;
	DrawTexture(WeaponSmall, Middle.X - Size.X / 2, Middle.Y - Size.Y / 2, Size.X, Size.Y,
		U * (Weapon % Sheet::Columns), V * (Weapon / Sheet::Columns), U, V);
}

void AProModHUD::DrawLoadouts()
{
	using L = ProMod::FLoadoutLayout;
	FHudPainter P{*this, *Canvas};
	const L Layout(Canvas->ClipX, Canvas->ClipY);
	const float S = Layout.Scale;
	const auto& Slots = Preferences.Loadouts;
	const auto Box = [&](float X, float Y, float W, float H, unsigned Color)
	{
		P.Rect((X + Layout.Origin.X) * S, (Y + Layout.Origin.Y) * S, W*S, H*S, Color);
	};
	const auto Text = [&](float X, float Y, float W, float Size, unsigned Color, const FString& Value,
		bool bBold = true, float Spacing = .6f, bool bCenter = false)
	{
		P.Label((X + Layout.Origin.X) * S, (Y + Layout.Origin.Y) * S, W*S, Size*S, Color,
			TCHAR_TO_UTF8(*Value), bCenter, bBold, Spacing*S);
	};
	const auto WeaponName = [](int32 Id) -> FString
	{
		return Id == FieldWeapon::AlderScoped ? TEXT("ALDER SCOPE") : UTF8_TO_TCHAR(FieldTuning::Label(Id));
	};
	// A match without teams dresses each player in the uniform of one side.
	const auto* Match = GetWorld()->GetGameState<ASearchDestroyGameState>();
	const TCHAR* Outfits[] = {
		Match ? FieldFaction::Spec(FieldFaction::Side(Match->Pairing, true)).Label : TEXT("MODERN"),
		Match ? FieldFaction::Spec(FieldFaction::Side(Match->Pairing, false)).Label : TEXT("HERITAGE")
	};

	P.Rect(0, 0, Canvas->ClipX, Canvas->ClipY, 0x66070D13);
	Box(82, 54, 1114, 612, 0xEA0C141C);
	Box(82, 54, 1114, 2, C::Line);
	Box(82, 54, 90, 3, C::Accent);
	Text(106, 94, 530, 34, C::Ink, TEXT("LOADOUTS"), true, 1.8f);
	Text(1040, 94, 258, 16, C::Accent, TEXT("STANDARD   /   LOCAL PROFILE"), true, 1.4f, true);
	Box(106, 121, 1066, 1, C::Line);
	Text(106, 144, 280, 15, C::Muted, TEXT("SAVED PRESETS"), true, 1.5f);
	Text(632, 144, 530, 15, C::Muted, FString::Printf(TEXT("EDIT ACTIVE PRESET    /    %02d"), Slots.Active + 1), true, 1.5f);

	const int32 Weapon = GetActiveLoadout().Weapon;
	Box(632, 164, 540, 212, 0xF113212B);
	for (int I = 1; I < 18; ++I) Box(632 + I*30, 164, 1, 212, 0x11497489);
	for (int I = 1; I < 7; ++I) Box(632, 165 + I*30, 540, 1, 0x11497489);
	if (FieldTuning::IsWeapon(Weapon))
	{
		DrawWeapon(Weapon, FBox2D((FVector2D(662, 176) + Layout.Origin)*S, (FVector2D(1142, 326) + Layout.Origin)*S));
		Text(654, 349, 236, 23, C::Ink, WeaponName(Weapon), true, 1.8f);
		Text(1034, 349, 222, 15, C::Blue, FString::Printf(TEXT("%s   /   %d ROUNDS"), UTF8_TO_TCHAR(FieldTuning::Weapon(Weapon).Type),
			FieldTuning::Spec(Weapon).Capacity), true, 1, true);
	}
	for (int32 I = 0; I < ItemCount(); ++I)
	{
		const auto R = L::Row(false, I);
		const float X = R.Min.X, Y = R.GetCenter().Y;
		const bool bFocus = Selection == I;
		const unsigned Tint = bFocus ? C::Accent : C::Ink;
		Box(X, R.Min.Y, R.GetSize().X, R.GetSize().Y, bFocus ? 0xFF3B3530 : 0xDD192731);
		if (bFocus)
		{
			Box(X, R.Min.Y, 3, R.GetSize().Y, C::Accent);
			P.Fade((X + Layout.Origin.X)*S, (R.Min.Y + Layout.Origin.Y)*S, R.GetSize().X*S, R.GetSize().Y*S, 0x30FFB662);
		}
		if (I == BackItem())
		{
			Text(X + 17, Y, 148, 18, Tint, TEXT("<   BACK"));
		}
		else if (I < L::Name)
		{
			const auto& Slot = Slots.Presets[I];
			Text(X + 18, Y, 36, 18, bFocus ? Tint : C::Muted, FString::Printf(TEXT("%02d"), I + 1));
			Text(X + 70, Y - 11, 280, 21, Tint, Slot.Name, true, 1.1f);
			Text(X + 70, Y + 12, 280, 14, C::Muted, FString::Printf(TEXT("%s   /   %s"),
				*WeaponName(Slot.Choice.Weapon), Outfits[Slot.Choice.Outfit]), true, 1);
			if (I == Slots.Active)
			{
				Box(X + 370, Y - 12, 92, 24, C::Accent);
				Text(X + 416, Y, 80, 14, C::Panel, TEXT("ACTIVE"), true, 1.1f, true);
			}
		}
		else
		{
			const auto& Active = Slots.Current();
			const FString Value = I == L::Name ? (bEditing ? Draft + TEXT("_") : Active.Name) :
				I == L::Weapon ? WeaponName(Active.Choice.Weapon) : Outfits[Active.Choice.Outfit];
			Text(X + 18, Y, 208, 18, Tint, I == L::Name ? TEXT("RENAME") :
				I == L::Weapon ? TEXT("STARTING WEAPON") : TEXT("OUTFIT"));
			Text(X + 373, Y, 246, 19, bFocus ? Tint : C::Blue, Value, true, .7f, true);
			Text(X + 510, Y, 20, 19, Tint, TEXT(">"));
			if (I != L::Name) Text(X + L::PreviousX, Y, 20, 19, Tint, TEXT("<"), true, .7f, true);
		}
	}

	const bool bNotice = !Notice.IsEmpty() && FPlatformTime::Seconds() < NoticeUntil;
	FString Status;
	if (bEditing) Status = EditError.IsEmpty() ? TEXT("1-16 characters    /    A-Z    0-9    space    -    _") : EditError;
	else if (IsFieldMatch() && !LoadoutOwner.IsValid()) Status = TEXT("Waiting for your server slot. Your active preset will be sent automatically.");
	else Status = bEnteredPlay ? TEXT("Saved for next spawn. Crash solo and team modes set uniforms.") :
		TEXT("Preset applies at spawn. Crash solo and team modes set uniforms.");
	Text(632, 583, 540, 17, bNotice ? C::Warning : C::Ink, bNotice ? Notice : Status, false, .1f);
	Box(106, 619, 1066, 1, C::Line);
	const TCHAR* Help = bGamepad ? TEXT("D-PAD   Navigate       A   Select       RIGHT   Edit preset       B   Back") :
		TEXT("ARROWS   Navigate       ENTER   Select       RIGHT   Edit preset       BACKSPACE   Back");
	if (bEditing) Help = bGamepad ? TEXT("D-PAD   Edit       A   Save       B   Cancel") :
		TEXT("ENTER   Save       BACKSPACE   Erase       RMB   Cancel");
	Text(106, 641, 950, 16, C::Muted, Help);
}

void AProModHUD::DrawClasses()
{
	using L = ProMod::FLoadoutLayout;
	using ProMod::FClassMenu;
	FHudPainter P{*this, *Canvas};
	const L Layout(Canvas->ClipX, Canvas->ClipY);
	const float S = Layout.Scale;
	const ProMod::THudInk<FHudPainter> Ink{P, S};
	const float DX = Layout.Origin.X, DY = Layout.Origin.Y;
	const auto Text = [&](float X, float Y, float W, float Size, unsigned Color, const FString& Value)
	{
		return Ink.Left(X + DX, Y + DY, W, Size, Color, TCHAR_TO_UTF8(*Value));
	};
	const auto Middle = [&](float X, float Y, float W, float Size, unsigned Color, const FString& Value)
	{
		Ink.Center(X + DX, Y + DY, W, Size, Color, TCHAR_TO_UTF8(*Value));
	};
	const TCHAR* Classes[] = { TEXT("Assault"), TEXT("Spec Ops"), TEXT("Demolitions"), TEXT("Sniper") };
	const auto& Arms = Preferences.Loadouts.Arms;

	// The world stays visible behind the page, as in play.
	P.Rect(0, 0, Canvas->ClipX, Canvas->ClipY, 0xDE070B0E);
	Text(80, 82, 400, 32, C::Ink, TEXT("CHOOSE CLASS"));
	FString Side = ClassMenu.bTeam ? TEXT("Limits count per team") : TEXT("Every class is open to everybody");
	const auto* Match = GetWorld()->GetGameState<ASearchDestroyGameState>();
	const auto* Local = GetOwningPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
	if (Match && Local && Local->Slot && Match->HasTeams())
	{
		const auto View = Match->Snapshot();
		Side = Local->IsBlue() ? TEXT("Blue team") : TEXT("Orange team");
		if (Match->Mode == EFieldMode::SearchDestroy && View.Round)
		{
			const bool bAttacking = Local->IsBlue() == (View.Attackers == ProMod::ETeam::Blue);
			Side += FString::Printf(TEXT(", %s, round %d"), bAttacking ? TEXT("attacking") : TEXT("defending"), int32(View.Round));
		}
	}
	Text(80, 117, 460, 19, C::Muted, Side);

	for (int32 I = 0; I < FClassMenu::Count; ++I)
	{
		const auto R = L::Row(true, I);
		const float X = R.Min.X, Y = R.Min.Y;
		const bool bFocus = Selection == I;
		const bool bReady = ClassMenu.CanRequest(I) || I == ClassMenu.Confirmed;
		const unsigned Tint = bReady ? C::Ink : 0x9AA3A8;
		const int32 Limit = ClassMenu.bTeam ? ClassMenu.Limits[I] : 0;
		const int32 Taken = ClassMenu.Taken[I];
		FString Status = I == PendingClass ? TEXT("Waiting for the server") : I == ClassMenu.Confirmed ? TEXT("Your class") :
			!bReady ? TEXT("Not available") : !Limit ? TEXT("Open") : Taken ? FString::Printf(TEXT("%d of %d taken"), Taken, Limit) :
			FString(TEXT("Free"));
		if (Limit && Taken >= Limit && I != ClassMenu.Confirmed && I != PendingClass)
		{
			Status = ClassMenu.Holders[I].IsEmpty() ? FString(TEXT("Full")) : TEXT("Full: ") + ClassMenu.Holders[I];
		}
		Text(X, Y + 39, 46, bFocus ? 54.f : 40.f, bFocus ? C::Signal : Tint, FString::FromInt(I + 1));
		Text(X + 56, Y + 28, 196, bFocus ? 36.f : 31.f, Tint, Classes[I]);
		Text(X + 56, Y + 60, 196, 17, bReady ? C::Muted : Tint, Status);
		const bool bChoice = FClassMenu::Choices(I).Num() > 1;
		if (bChoice)
		{
			Middle(X + L::ClassPreviousX, Y + 41, 20, 22, bFocus ? C::Signal : C::Muted, TEXT("<"));
			Middle(X + L::ClassNextX, Y + 41, 20, 22, bFocus ? C::Signal : C::Muted, TEXT(">"));
		}
		Middle(X + (L::ClassPreviousX + L::ClassNextX) / 2, Y + 41, 140, 19, bReady ? C::Ink : Tint,
			UTF8_TO_TCHAR(FieldTuning::Label(FClassMenu::Weapon(Arms, I))));
		if (bFocus) P.Rect((X + DX)*S, (R.Max.Y - 2 + DY)*S, R.GetSize().X*S, 2*S, C::Signal);
	}

	const int32 Preview = Selection < FClassMenu::Count ? Selection : FMath::Max(0, ClassMenu.Confirmed);
	const int32 Weapon = FClassMenu::Weapon(Arms, Preview);
	if (FieldTuning::IsWeapon(Weapon))
	{
		const auto& Row = FieldTuning::Weapon(Weapon);
		DrawWeapon(Weapon, FBox2D(FVector2D(620 + DX, 184 + DY)*S, FVector2D(1180 + DX, 396 + DY)*S));
		Text(620, 428, 560, 44, C::Ink, UTF8_TO_TCHAR(Row.Label));
		Text(620, 466, 560, 20, C::Muted, FString::Printf(TEXT("%d rounds, %d spare"),
			FieldTuning::Spec(Weapon, true).Capacity, FieldTuning::Reserve(Weapon, true)));
	}

	const auto Slide = L::Row(true, FClassMenu::Sidearm);
	const int32 Sidearm = FClassMenu::Weapon(Arms, FClassMenu::Sidearm);
	const bool bSidearm = Selection == FClassMenu::Sidearm;
	const float SX = Slide.Min.X, SY = Slide.GetCenter().Y;
	if (FieldTuning::IsWeapon(Sidearm))
	{
		DrawSmallWeapon(Sidearm, FVector2D(SX + 44 + DX, SY + DY)*S, S);
		Middle(SX + (L::SidearmPreviousX + L::SidearmNextX) / 2, SY, 126, 20, C::Ink, UTF8_TO_TCHAR(FieldTuning::Label(Sidearm)));
	}
	if (FClassMenu::Choices(FClassMenu::Sidearm).Num() > 1)
	{
		Middle(SX + L::SidearmPreviousX, SY, 20, 22, bSidearm ? C::Signal : C::Muted, TEXT("<"));
		Middle(SX + L::SidearmNextX, SY, 20, 22, bSidearm ? C::Signal : C::Muted, TEXT(">"));
	}
	if (bSidearm) P.Rect((SX + DX)*S, (Slide.Max.Y - 2 + DY)*S, Slide.GetSize().X*S, 2*S, C::Signal);
	ProMod::DrawGrenadeIcon(P, (968 + DX)*S, (SY + DY)*S, S, ProMod::EHudGrenade::Frag, C::Ink);
	Text(988, SY, 80, 20, C::Ink, TEXT("1 frag"));
	const auto Special = L::Row(true, FClassMenu::Special);
	const bool bSmoke = Preferences.Loadouts.bSmoke;
	const bool bSpecial = Selection == FClassMenu::Special;
	const float PX = Special.Min.X;
	ProMod::DrawGrenadeIcon(P, (PX + 18 + DX)*S, (SY + DY)*S, S, bSmoke ? ProMod::EHudGrenade::Smoke : ProMod::EHudGrenade::Flash, C::Ink);
	Text(PX + 38, SY, 76, 20, C::Ink, bSmoke ? TEXT("1 smoke") : TEXT("1 flash"));
	Middle(PX + 126, SY, 20, 22, bSpecial ? C::Signal : C::Muted, TEXT(">"));
	if (bSpecial) P.Rect((PX + DX)*S, (Special.Max.Y - 2 + DY)*S, Special.GetSize().X*S, 2*S, C::Signal);

	if (BackItem() != INDEX_NONE)
	{
		const auto R = L::Row(true, BackItem());
		Text(R.Min.X, R.GetCenter().Y, 140, 20, Selection == BackItem() ? C::Signal : C::Muted, TEXT("<   Back"));
	}
	const bool bNotice = !Notice.IsEmpty() && FPlatformTime::Seconds() < NoticeUntil;
	Text(80, 634, 1100, 19, bNotice ? C::Warning : C::Muted, bNotice ? Notice :
		ClassMenu.Confirmed == INDEX_NONE ? TEXT("Choose a class to join the match.") :
		TEXT("Another class or weapon counts from your next spawn."));
	FString Help = bGamepad ? TEXT("A chooses and closes. D-pad left and right change the weapon.") :
		TEXT("Press 1 to 4 to choose and close. Left and right change the weapon.");
	if (BackItem() != INDEX_NONE) Help += bGamepad ? TEXT(" B goes back.") : TEXT(" Esc goes back.");
	Text(80, 664, 1100, 19, C::Ink, Help);
}

void AProModHUD::DrawTeams()
{
	using T = ProMod::FTeamMenu;
	FHudPainter P{*this, *Canvas};
	const ProMod::FLoadoutLayout Layout(Canvas->ClipX, Canvas->ClipY);
	const float S = Layout.Scale;
	const auto Box = [&](float X, float Y, float W, float H, unsigned Color)
	{
		P.Rect((X + Layout.Origin.X) * S, (Y + Layout.Origin.Y) * S, W*S, H*S, Color);
	};
	const auto Text = [&](float X, float Y, float W, float Size, unsigned Color, const FString& Value,
		bool bBold = true, float Spacing = .6f, bool bCenter = false)
	{
		P.Label((X + Layout.Origin.X) * S, (Y + Layout.Origin.Y) * S, W*S, Size*S, Color,
			TCHAR_TO_UTF8(*Value), bCenter, bBold, Spacing*S);
	};
	const TCHAR* Factions[] = { FieldFaction::Spec(FieldFaction::Side(TeamMenu.Pairing, true)).Label,
		FieldFaction::Spec(FieldFaction::Side(TeamMenu.Pairing, false)).Label };
	const TCHAR* Sides[] = { TEXT("BLUE TEAM"), TEXT("ORANGE TEAM") };
	const unsigned Colors[] = { C::Blue, C::Orange };

	P.Rect(0, 0, Canvas->ClipX, Canvas->ClipY, 0x66070D13);
	Box(82, 54, 1114, 612, 0xEA0C141C);
	Box(82, 54, 1114, 2, C::Line);
	Box(82, 54, 90, 3, C::Accent);
	Text(106, 94, 530, 34, C::Ink, TEXT("CHOOSE TEAM"), true, 1.8f);
	Box(106, 121, 1066, 1, C::Line);
	Text(106, 144, 1000, 15, C::Muted,
		TeamMenu.Current ? TEXT("A CHANGE DURING PLAY COSTS YOUR CURRENT LIFE") : TEXT("EACH TEAM KEEPS ITS UNIFORM FOR THE WHOLE MATCH"), true, 1.5f);

	for (int32 I = 0; I < T::Count; ++I)
	{
		const auto R = T::Row(I);
		const float X = R.Min.X, Y = R.Min.Y;
		const float W = R.GetSize().X, H = R.GetSize().Y;
		const bool bFocus = Selection == I;
		const unsigned Tint = bFocus ? C::Accent : C::Ink;
		Box(X, Y, W, H, bFocus ? 0xFF3B3530 : 0xDD192731);
		if (I == T::Back)
		{
			Text(X + 17, Y + H/2, 148, 18, Tint, TEXT("<   BACK"));
			continue;
		}
		if (I == T::Automatic)
		{
			Text(X + W/2, Y + H/2, W - 30, 18, TeamMenu.CanRequest(I) ? Tint : C::Muted,
				I == PendingTeam ? TEXT("WAITING FOR SERVER") : TEXT("AUTOMATIC   /   SMALLEST TEAM"), true, 1, true);
			continue;
		}
		const auto& Names = TeamMenu.Names[I];
		const bool bMine = T::Request(I) == TeamMenu.Current;
		Box(X, Y, W, 4, Colors[I]);
		if (bFocus) Box(X, Y + H - 3, W, 3, C::Accent);
		Text(X + 24, Y + 45, 300, 34, Colors[I], Factions[I], true, 1.8f);
		Text(X + 24, Y + 78, 300, 15, C::Muted, Sides[I], true, 1.2f);
		Text(X + W - 75, Y + 45, 110, 24, C::Ink,
			FString::Printf(TEXT("%d / %d"), Names.Num(), ProMod::PlayersPerTeam), true, .6f, true);
		const TCHAR* Status = I == PendingTeam ? TEXT("PENDING") : bMine ? TEXT("YOUR TEAM") :
			TeamMenu.IsFull(I) ? TEXT("FULL") : TEXT("JOIN");
		Text(X + W - 75, Y + 78, 120, 15, TeamMenu.IsFull(I) && !bMine ? C::Warning : Tint, Status, true, 1, true);
		Box(X + 24, Y + 104, W - 48, 1, C::Line);
		for (int32 Seat = 0; Seat < ProMod::PlayersPerTeam; ++Seat)
		{
			const bool bTaken = Names.IsValidIndex(Seat);
			const float Line = Y + 134 + 48 * Seat;
			Text(X + 24, Line, 36, 16, C::Muted, FString::Printf(TEXT("%02d"), Seat + 1));
			if (bTaken)
			{
				const std::string Name = ProMod::HudName(TCHAR_TO_UTF8(*Names[Seat]), uint32(Seat + 1));
				Text(X + 72, Line, W - 100, 19, C::Ink, UTF8_TO_TCHAR(Name.c_str()));
			}
			else Text(X + 72, Line, W - 100, 17, C::Muted, TEXT("OPEN"), false);
		}
	}

	const bool bNotice = !Notice.IsEmpty() && FPlatformTime::Seconds() < NoticeUntil;
	Box(106, 619, 1066, 1, C::Line);
	Text(106, 641, 1050, 16, bNotice ? C::Warning : C::Muted, bNotice ? Notice :
		bGamepad ? TEXT("D-PAD   Navigate       A   Select       B   Back") :
		TEXT("ARROWS   Navigate       ENTER   Select       BACKSPACE   Back"));
}
