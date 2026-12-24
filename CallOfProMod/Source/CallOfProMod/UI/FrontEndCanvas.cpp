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
#include "Match/MatchRules.h"
#include "Match/Weather.h"
#include "Replays/Killcam.h"
#include "Replays/ProModDemoController.h"
#include "Replays/ProModDemos.h"
#include "Servers/ProModLanServers.h"
#include "UI/DemoHud.h"
#include "UI/HudLayout.h"
#include "UI/FieldMatchHud.h"
#include "UI/FieldRadar.h"
#include "UI/MenuLayout.h"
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

// Projects the edge of the shot cone, so the result also fits an ultrawide view.
float ConeOnScreen(UCanvas& Canvas, const APlayerController& PC, float Degrees)
{
	FVector Eye;
	FRotator View;
	PC.GetPlayerViewPoint(Eye, View);
	const FVector Rim = Eye + 1000. * (View.Vector() +
		FRotationMatrix(View).GetUnitAxis(EAxis::Y) * FMath::Tan(FMath::DegreesToRadians(Degrees)));
	return FMath::Max(0.f, float(Canvas.Project(Rim).X) - Canvas.ClipX / 2);
}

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
		const double Now = PC.GetWorld()->GetTimeSeconds();
		for (const APlayerState* Other : Match->PlayerArray)
		{
			const auto* Enemy = Cast<ASearchDestroyPlayerState>(Other);
			if (!IsValid(Enemy) || Local == Enemy || !Enemy->Slot ||
				(Match->HasTeams() && Local->IsBlue() == Enemy->IsBlue())) continue;
			const float Alpha = ProMod::ShotDotAlpha(Now - Enemy->ShotSeen);
			const FVector2D At = Window.At(Enemy->ShotFrom);
			if (Alpha <= 0.f || !Window.Contains(At, 5.*Scale)) continue;
			const uint32 Opacity = uint32(FMath::Max(1, FMath::RoundToInt(Alpha * 255.f))) << 24;
			Dot(Corner + At, 5.2f, Opacity | 0x071014);
			Dot(Corner + At, 3.8f, Opacity | C::EnemyDot);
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

// These pages keep a picture in view, so their rows stay near the left edge of a wide screen.
bool IsScene(EFrontPage Page)
{
	return Page == EFrontPage::Home || Page == EFrontPage::Levels || Page == EFrontPage::SearchDestroy;
}

// Drawing and mouse hit testing share one logical coordinate system.
struct FFrontLayout : ProMod::FMenuLayout
{
	float W, H;
	bool bConnected; // The server page then lists the lobby in compact rows.

	FFrontLayout(float Width, float Height, EFrontPage Page, bool bInConnected)
		: FMenuLayout(Width, Height), W(Width / Scale), H(Height / Scale), bConnected(bInConnected)
	{
		if (IsScene(Page)) Origin.X = W * .0625 - 80;
	}

	FBox2D Row(EFrontPage Page, int32 I) const
	{
		switch (Page)
		{
		case EFrontPage::Home: return Box(80, 204 + 47 * I, 340, 44);
		case EFrontPage::Levels:
			return I == ProMod::PracticeLevelCount ? BackRow() : Box(80, 158 + 47 * I, 340, 44);
		case EFrontPage::SearchDestroy:
			if (I == ProMod::RulesShortcut) return Box(620, 161, 460, 38);
			if (I == ProMod::TeamsShortcut) return Box(620, 203, 460, 38);
			if (I == ProMod::BotsShortcut) return Box(620, 245, 460, 38);
			if (I == ProMod::KnifeShortcut || I == ProMod::WeatherShortcut) return Box(620, 287, 460, 38);
			if (I == ProMod::RainShortcut) return Box(620, 329, 460, 38);
			return I == UE_ARRAY_COUNT(ProMod::MatchDestinations) ? BackRow() : Box(80, 150 + 66 * I, 440, 60);
		case EFrontPage::Servers:
		{
			const int32 Fixed = bConnected ? 1 : 3;
			if (I == Fixed) return BackRow();
			if (I < Fixed) break;
			return bConnected ? Box(620, 210 + 33 * (I - 2), 560, 31) : Box(620, 206 + 44 * (I - 4), 580, 40);
		}
		case EFrontPage::Demos:
			return I == 0 ? Box(80, 146, 500, 40) : I == 1 ? BackRow() : Box(80, 196 + 36 * (I - 2), 1100, 34);
		case EFrontPage::Profile:
			if (I == 2) return BackRow();
			break;
		default: break;
		}
		return Box(80, 157 + 54 * I, 500, 46);
	}
};

// The parts that all menu pages share. Positions are units of the grid.
struct FMenuPage
{
	const FHudPainter& Painter;
	const ProMod::FMenuLayout& Layout;

	void Rect(double X, double Y, double W, double H, unsigned Color) const
	{
		const float S = Layout.Scale;
		Painter.Rect(float(X + Layout.Origin.X) * S, float(Y + Layout.Origin.Y) * S, float(W) * S, float(H) * S, Color);
	}
	float Text(double X, double Y, float W, float Size, unsigned Color, const FString& Value) const
	{
		return Ink().Left(float(X + Layout.Origin.X), float(Y + Layout.Origin.Y), W, Size, Color, TCHAR_TO_UTF8(*Value));
	}
	void Middle(double X, double Y, float W, float Size, unsigned Color, const FString& Value) const
	{
		Ink().Center(float(X + Layout.Origin.X), float(Y + Layout.Origin.Y), W, Size, Color, TCHAR_TO_UTF8(*Value));
	}
	void Right(double X, double Y, float W, float Size, unsigned Color, const FString& Value) const
	{
		Ink().Right(float(X + Layout.Origin.X), float(Y + Layout.Origin.Y), W, Size, Color, TCHAR_TO_UTF8(*Value));
	}
	/** Darkens the picture or the world behind a page. */
	void Dim() const { Painter.Rect(0, 0, Painter.Canvas.ClipX, Painter.Canvas.ClipY, 0xDE070B0E); }
	void Title(const FString& Name, const FString& Sub) const
	{
		Text(80, 82, 1100, 32, C::Ink, Name);
		Text(80, 117, 1100, 19, C::Muted, Sub);
	}
	void Underline(const FBox2D& Row) const { Rect(Row.Min.X, Row.Max.Y - 2, Row.GetSize().X, 2, C::Signal); }
	/** A numbered row. Returns the width of the line below the name. */
	float Item(const FBox2D& Row, int32 Number, const FString& Name, bool bFocus, const FString& Sub = FString(),
		unsigned Color = C::Ink) const
	{
		const double X = Row.Min.X, Y = Row.GetCenter().Y;
		const float Width = float(Row.GetSize().X) - 46;
		Text(X, Y, 40, bFocus ? 40.f : 30.f, bFocus ? C::Signal : Color, FString::FromInt(Number));
		Text(X + 46, Y - (Sub.IsEmpty() ? 0 : 9), Width, bFocus ? 30.f : 26.f, Color, Name);
		if (bFocus) Underline(Row);
		return Sub.IsEmpty() ? 0.f : Text(X + 46, Y + 14, Width, 16, C::Muted, Sub);
	}
	/** A value with an arrow on each side of it. */
	void Choice(const FBox2D& Row, float PreviousX, float NextX, const FString& Value, bool bFocus, bool bPrevious = true,
		unsigned Color = C::Ink) const
	{
		const double Y = Row.GetCenter().Y;
		const unsigned Arrow = bFocus ? C::Signal : C::Muted;
		if (bPrevious) Middle(Row.Min.X + PreviousX, Y, 20, 22, Arrow, TEXT("<"));
		Middle(Row.Min.X + (PreviousX + NextX) / 2, Y, NextX - PreviousX - 30, 20, Color, Value);
		Middle(Row.Min.X + NextX, Y, 20, 22, Arrow, TEXT(">"));
	}
	void Back(bool bFocus) const
	{
		const auto Row = ProMod::FMenuLayout::BackRow();
		Text(Row.Min.X, Row.GetCenter().Y, 140, 20, bFocus ? C::Signal : C::Muted, TEXT("<   Back"));
	}
	void Foot(const FString& Note, const FString& Help, unsigned Color = C::Muted) const
	{
		Text(80, 634, 1120, 19, Color, Note);
		Text(80, 664, 1120, 19, C::Ink, Help);
	}

private:
	ProMod::THudInk<const FHudPainter> Ink() const { return {Painter, Layout.Scale}; }
};

void DrawBackdrop(AHUD& Hud, FHudPainter& P, const FFrontLayout& L, UTexture2D* Art, bool bRain, float SourceHeight = 1.f)
{
	const float S = L.Scale;
	const float Width = L.W * S;
	const float Height = L.H * S;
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
			Drop.V0_Pos = {X * S, Y * S};
			Drop.V1_Pos = {(X - Len * 0.085f) * S, (Y + Len) * S};
			Drop.V2_Pos = Drop.V1_Pos + FVector2D(1.2f * S, 0);
			Drop.V0_Color = FLinearColor::Transparent;
			Drop.V1_Color = Drop.V2_Color = HudTint(0x3497A9B9);
		}
		P.Canvas.DrawItem(Rain);
	}
	// Two layers keep the dark side even below the text.
	const float Side = (float(L.Origin.X) + 794) * S;
	P.Fade(0, 0, Side, Height, 0xB004090D);
	P.Fade(0, 0, Side, Height, Ratio < 0.95f ? 0xD004090D : 0x9004090D);
	P.Fade(0, Height - 180 * S, Width, 180 * S, 0xEA03070A, true);
}

}

bool AProModHUD::OffersKnife() const
{
	if (Page != EFrontPage::SearchDestroy || Selection < 0 || Selection >= BackItem() || !Preferences.bProModHost) return false;
	const TCHAR* Mode = ProMod::MatchDestinations[Selection].HostMode;
	return Mode && !FCString::Strcmp(Mode, TEXT("SD"));
}

bool AProModHUD::OffersWeather() const
{
	if (Page != EFrontPage::SearchDestroy || Selection < 0 || Selection >= BackItem() || Preferences.bProModHost) return false;
	const auto& Match = ProMod::MatchDestinations[Selection];
	return Match.HostMode && Match.Level == 1;
}

int32 AProModHUD::PointerItem(int32* Direction) const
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
			const auto Row = L::Row(Page == EFrontPage::Classes, I, ClassMenu.bOwn);
			if (!Row.IsInside(Local)) continue;
			if (Direction && Page == EFrontPage::Classes)
			{
				const bool bOwn = ClassMenu.bOwn && I == ProMod::FClassMenu::Own;
				*Direction = bOwn || ProMod::FClassMenu::Choices(I).Num() > 1 ? L::ArmsStep(I, Local, ClassMenu.bOwn) : 0;
			}
			else if (Direction && (I == L::Weapon || I == L::Outfit) &&
				FMath::Abs(Local.X - Row.Min.X - L::FieldPreviousX) <= 23) *Direction = -1;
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
	const FFrontLayout Layout(W, H, Page, GetNetMode() != NM_Standalone);
	const FVector2D Local = Layout.Local(Point);
	if (Page == EFrontPage::SearchDestroy && Selection != BackItem() && ProMod::MatchDestinations[Selection].HostMode)
	{
		for (const int32 Shortcut : { ProMod::RulesShortcut, ProMod::TeamsShortcut, ProMod::BotsShortcut,
			ProMod::KnifeShortcut, ProMod::WeatherShortcut, ProMod::RainShortcut })
		{
			if (Shortcut == ProMod::KnifeShortcut && !OffersKnife()) continue;
			if ((Shortcut == ProMod::WeatherShortcut || Shortcut == ProMod::RainShortcut) && !OffersWeather()) continue;
			const auto Row = Layout.Row(Page, Shortcut);
			if (!Row.IsInside(Local)) continue;
			if (Direction && FMath::Abs(Local.X - Row.Min.X - ProMod::HostPreviousX) <= 23) *Direction = -1;
			return Shortcut;
		}
	}
	for (int32 I = 0; I < ItemCount(); ++I)
	{
		const auto Row = Layout.Row(Page, I);
		if (!Row.IsInside(Local)) continue;
		if (Direction && Page == EFrontPage::Profile && I == 1 &&
			FMath::Abs(Local.X - Row.Min.X - Layout.PreviousX) <= 23) *Direction = -1;
		return I;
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
	const float S = ProMod::FMenuLayout(W, H).Scale;
	const auto* Range = bFieldRange ? PC->FindComponentByClass<UPracticeEquipment>() : nullptr;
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
					if (Flash > 0) DrawRect(FLinearColor(1.f,.995f,.97f,Flash),0,0,W,H);
				}
			}
			else if (const auto* Killcam = Match ? UKillcam::Showing(PC) : nullptr)
			{
				const float Radius = ProMod::ScopeRadius(Killcam->GetWeapon(), Killcam->GetAim(), W, H);
				if (Radius > 0) P.Scope(Radius);
			}
			else if (const auto* Watched = Match ? ProMod::WatchedCombat(*PC) : nullptr)
			{
				// A teammate's scope hides the weapon in the same way as the own one.
				const float Radius = ProMod::ScopeRadius(Watched->GetWeaponIndex(), Watched->GetAim(), W, H);
				if (Radius > 0) P.Scope(Radius);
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
			if (bArmed) ProMod::RenderHitMarker(P, W/2, H/2, S*Controls.Scale(), Action.HitFeedback, Action.bHitKill);
		}
		if (!Range || Range->GetCombat().Aim < .1f)
		{
			const auto* Weapon = !Match || UKillcam::Showing(PC) ? nullptr : PC->GetPawn() ?
				PC->GetPawn()->FindComponentByClass<USearchDestroyCombat>() : ProMod::WatchedCombat(*PC);
			ProMod::RenderCrosshair(P, Preferences.Crosshair, W / 2, H / 2, S,
				ConeOnScreen(*Canvas, *PC, Weapon ? Weapon->GetSpread() : Range ? Range->GetCombat().Cone : 0.f));
		}
		return;
	}

	if (Page == EFrontPage::Home && Support.IsOpen())
	{
		DrawSupport();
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
	if (Page == EFrontPage::Classes) DrawClasses();
	else if (Page == EFrontPage::Loadout || Page == EFrontPage::Team || ProMod::FSettingsLayout::IsSettings(Page))
	{
		// The title picture stays behind the page until play starts, the world after that.
		if (!bEnteredPlay) DrawBackdrop(*this, P, FFrontLayout(W, H, Page, false), Background, Preferences.bRain);
		if (Page == EFrontPage::Loadout) DrawLoadouts();
		else if (Page == EFrontPage::Team) DrawTeams();
		else DrawSettings();
	}
	else DrawFront();
}

void AProModHUD::DrawSupport()
{
	FHudPainter P{*this, *Canvas};
	const FFrontLayout Layout(Canvas->ClipX, Canvas->ClipY, Page, false);
	const FMenuPage Ink{P, Layout};
	DrawBackdrop(*this, P, Layout, Background, Preferences.bRain);
	Ink.Dim();
	Ink.Title(TEXT("SUPPORT"), TEXT("Local only. No data is sent."));
	Ink.Text(80, 210, 30, 30, C::Signal, TEXT(">"));
	Ink.Text(112, 210, 700, 30, C::Ink, Support.Prompt() + TEXT("_"));
	Ink.Rect(80, 234, 740, 2, C::Signal);
	Ink.Text(80, 280, 1100, 23, C::Blue, Support.Result());
	Ink.Foot(TEXT("Type a command, or choose one with Up and Down."),
		bGamepad ? TEXT("A runs the command. B closes.") : TEXT("Enter runs the command. F6 closes."));
}

void AProModHUD::DrawFront()
{
	FHudPainter P{*this, *Canvas};
	const bool bConnected = GetNetMode() != NM_Standalone;
	const FFrontLayout Layout(Canvas->ClipX, Canvas->ClipY, Page, bConnected);
	const FMenuPage Ink{P, Layout};
	const float S = Layout.Scale;
	const int32 Count = ItemCount(), BackIndex = BackItem();
	const bool bNotice = !Notice.IsEmpty() && FPlatformTime::Seconds() < NoticeUntil;
	const TCHAR* Return = bGamepad ? TEXT(" B goes back.") : TEXT(" Esc goes back.");

	if (Page == EFrontPage::Levels || Page == EFrontPage::SearchDestroy)
	{
		const bool bSearch = Page == EFrontPage::SearchDestroy;
		const int32 Preview = bSearch ? ProMod::MatchDestinations[Selection == BackIndex ? 0 : Selection].Level :
			Selection < ProMod::PracticeLevelCount ? Selection : FMath::Max(0, CurrentLevel);
		// The Training capture includes an ammo display below the usable area.
		DrawBackdrop(*this, P, Layout, LevelPreviews.IsValidIndex(Preview) ? LevelPreviews[Preview].Get() : nullptr,
			false, ProMod::PracticeLevels[Preview].PreviewHeight);
		if (bSearch) P.Rect(0, 0, Canvas->ClipX, Canvas->ClipY, 0xB4070B0E);
	}
	else DrawBackdrop(*this, P, Layout, Background, Preferences.bRain);

	if (Page == EFrontPage::Home)
	{
		if (Wordmark)
		{
			const float Width = 350 * S;
			DrawTexture(Wordmark, (66 + Layout.Origin.X) * S, (44 + Layout.Origin.Y) * S, Width,
				Width * Wordmark->GetSizeY() / Wordmark->GetSizeX(), 0, 0, 1, 1);
		}
		else Ink.Text(80, 100, 500, 42, C::Ink, TEXT("CALL OF PROMOD"));
		for (int32 I = 0; I < Count; ++I)
		{
			const auto Row = Layout.Row(Page, I);
			const auto& Item = ProMod::HomeItem(I, CanChooseLevel(), !bEnteredPlay);
			const bool bFocus = Selection == I;
			FString Label = UTF8_TO_TCHAR(Item.Label), Hint = UTF8_TO_TCHAR(Item.Hint);
			if (I == 0 && bEnteredPlay)
			{
				Label = TEXT("Resume");
				Hint = TEXT("Back to the game");
			}
			else if (Item.Page == EFrontPage::Levels && IsFieldMatch())
			{
				Label = TEXT("Play solo");
				Hint = TEXT("Practice alone against targets");
			}
			else if (Item.Page == EFrontPage::Loadout && bClassRules)
			{
				Label = TEXT("Choose class");
				Hint = TEXT("Your class and weapons");
			}
			else if (Item.Page == EFrontPage::Leave && GetNetMode() == NM_Standalone)
			{
				Label = TEXT("Quit to menu");
			}
			else if (Item.Page == EFrontPage::Leave && GetNetMode() == NM_ListenServer)
			{
				Hint = TEXT("You are the host, so this ends the match for everyone");
			}
			if (I == 0 && CurrentLevel != INDEX_NONE && CanChooseLevel() && !IsFieldMatch())
			{
				Hint = UTF8_TO_TCHAR(ProMod::PracticeLevels[CurrentLevel].Name) + FString(TEXT(", alone against targets"));
			}
			Ink.Item(Row, I + 1, Label, bFocus);
			if (bFocus) Ink.Text(440, Row.GetCenter().Y, 500, 18, C::Muted, Hint);
		}
		const auto* Service = CanChooseLevel() ? Servers() : nullptr;
		const FString Error = Service ? Service->GetLastError() : FString();
		Ink.Foot(bNotice ? Notice : Error, bGamepad ? TEXT("D-pad and A choose. Y opens support.") :
			*FString::Printf(TEXT("Press 1 to %d, or use the arrows and Enter. F6 opens support."), Count), C::Warning);
		return;
	}

	if (Page == EFrontPage::Levels)
	{
		Ink.Title(TEXT("SELECT MAP"), TEXT("Practice alone"));
		for (int32 I = 0; I < BackIndex; ++I)
		{
			const auto Row = Layout.Row(Page, I);
			Ink.Item(Row, I + 1, UTF8_TO_TCHAR(ProMod::PracticeLevels[I].Name), Selection == I);
			if (CurrentLevel == I && !IsFieldMatch()) Ink.Text(440, Row.GetCenter().Y, 200, 18, C::Muted, TEXT("You are here"));
		}
		Ink.Back(Selection == BackIndex);
		FString Note;
		if (Selection != BackIndex) Note = UTF8_TO_TCHAR(ProMod::PracticeLevels[Selection].Description);
		Ink.Foot(bNotice ? Notice : Note, FString(bGamepad ? TEXT("D-pad and A choose.") : TEXT("Press 1 to 3 to play a map.")) + Return,
			bNotice ? C::Warning : C::Muted);
		return;
	}

	if (Page == EFrontPage::SearchDestroy)
	{
		Ink.Title(TEXT("MULTIPLAYER"), TEXT("Start a match on this PC, or practice the objective"));
		for (int32 I = 0; I < BackIndex; ++I)
		{
			const auto& Route = ProMod::MatchDestinations[I];
			Ink.Item(Layout.Row(Page, I), I + 1, UTF8_TO_TCHAR(Route.Mode), Selection == I, UTF8_TO_TCHAR(Route.Setting));
		}
		Ink.Back(Selection == BackIndex);
		FString Note;
		const bool bHost = Selection != BackIndex && ProMod::MatchDestinations[Selection].HostMode;
		if (Selection != BackIndex)
		{
			const auto& Route = ProMod::MatchDestinations[Selection];
			Note = UTF8_TO_TCHAR(Route.Description);
			if (bHost && FCString::Strcmp(Route.HostMode, TEXT("SD")) == 0)
			{
				const ProMod::FMatchFormat Format = Preferences.bProModHost ? ProMod::CompetitiveFormat : ProMod::FMatchFormat();
				Note += FString::Printf(TEXT(" First to %d."), int32(Format.RoundsPerHalf) + 1);
			}
			Note += bHost ? Preferences.HostBots ? TEXT(" Bots take the empty places. Others can still join.") :
				TEXT(" Others join with the server browser.") : TEXT(" There are no opponents.");
		}
		if (bHost)
		{
			const int32 Pointer = bGamepad ? INDEX_NONE : PointerItem();
			const auto Rules = Layout.Row(Page, ProMod::RulesShortcut), Teams = Layout.Row(Page, ProMod::TeamsShortcut);
			Ink.Text(Rules.Min.X, Rules.GetCenter().Y, 130, 20, C::Muted, TEXT("ProMod rules"));
			Ink.Choice(Rules, ProMod::HostPreviousX, ProMod::HostNextX, Preferences.bProModHost ? TEXT("ON") : TEXT("OFF"), Pointer == ProMod::RulesShortcut);
			Ink.Text(Teams.Min.X, Teams.GetCenter().Y, 130, 20, C::Muted, TEXT("Teams"));
			Ink.Choice(Teams, ProMod::HostPreviousX, ProMod::HostNextX, FieldFaction::Label(Preferences.HostTeams), Pointer == ProMod::TeamsShortcut);
			const TCHAR* Levels[] = { TEXT("OFF"), TEXT("EASY"), TEXT("NORMAL"), TEXT("HARD") };
			static_assert(UE_ARRAY_COUNT(Levels) == ProMod::FPlayerPreferences::BotLevels + 1);
			const auto Bots = Layout.Row(Page, ProMod::BotsShortcut);
			Ink.Text(Bots.Min.X, Bots.GetCenter().Y, 130, 20, C::Muted, TEXT("Bots"));
			Ink.Choice(Bots, ProMod::HostPreviousX, ProMod::HostNextX, Levels[Preferences.HostBots], Pointer == ProMod::BotsShortcut);
			if (OffersKnife())
			{
				const auto Knife = Layout.Row(Page, ProMod::KnifeShortcut);
				Ink.Text(Knife.Min.X, Knife.GetCenter().Y, 130, 20, C::Muted, TEXT("Knife round"));
				Ink.Choice(Knife, ProMod::HostPreviousX, ProMod::HostNextX, Preferences.bKnifeHost ? TEXT("ON") : TEXT("OFF"), Pointer == ProMod::KnifeShortcut);
			}
			if (OffersWeather())
			{
				const auto Weather = Layout.Row(Page, ProMod::WeatherShortcut);
				Ink.Text(Weather.Min.X, Weather.GetCenter().Y, 130, 20, C::Muted, TEXT("Time of day"));
				Ink.Choice(Weather, ProMod::HostPreviousX, ProMod::HostNextX, FieldWeather::TimeLabel(Preferences.HostWeather), Pointer == ProMod::WeatherShortcut);
				const auto Rain = Layout.Row(Page, ProMod::RainShortcut);
				Ink.Text(Rain.Min.X, Rain.GetCenter().Y, 130, 20, C::Muted, TEXT("Rain"));
				Ink.Choice(Rain, ProMod::HostPreviousX, ProMod::HostNextX, FieldWeather::IsRain(Preferences.HostWeather) ? TEXT("ON") : TEXT("OFF"),
					Pointer == ProMod::RainShortcut);
			}
		}
		FString Help = bGamepad ? TEXT("D-pad and A choose.") : TEXT("Press 1 to 6 to start.");
		if (bHost) Help += bGamepad ? TEXT(" D-pad left and right switch ProMod. X changes the teams, Y the bots") :
			TEXT(" Left and right switch ProMod. T changes the teams, B the bots");
		if (OffersKnife()) Help += bGamepad ? TEXT(", RB the knife round") : TEXT(", K the knife round");
		if (OffersWeather()) Help += bGamepad ? TEXT(", RB the time, LB the rain") : TEXT(", W the time, R the rain");
		if (bHost) Help += bGamepad ? TEXT(". With LT they go the other way.") : TEXT(". With Shift they go the other way.");
		Ink.Foot(bNotice ? Notice : Note, Help + Return, bNotice ? C::Warning : C::Muted);
		return;
	}

	Ink.Dim();
	if (Page == EFrontPage::Leave)
	{
		Ink.Title(TEXT("DISCONNECT?"), GetNetMode() == NM_ListenServer ? TEXT("You are the host. The match ends for everyone.") :
			TEXT("You leave the match and return to the main menu."));
		for (int32 I = 0; I < Count; ++I) Ink.Item(Layout.Row(Page, I), I + 1, I ? TEXT("Disconnect") : TEXT("Cancel"), Selection == I);
		Ink.Foot(FString(), FString(bGamepad ? TEXT("D-pad and A choose.") : TEXT("Press 1 or 2.")) + Return);
		return;
	}
	if (Page == EFrontPage::Quit)
	{
		Ink.Title(TEXT("QUIT THE GAME?"), FString());
		for (int32 I = 0; I < Count; ++I) Ink.Item(Layout.Row(Page, I), I + 1, I ? TEXT("Quit game") : TEXT("Cancel"), Selection == I);
		Ink.Foot(FString(), FString(bGamepad ? TEXT("D-pad and A choose.") : TEXT("Press 1 or 2.")) + Return);
		return;
	}

	if (Page == EFrontPage::Demos)
	{
		const auto* List = Demos();
		Ink.Title(TEXT("DEMOS"), TEXT("Your online matches, saved on this PC only"));
		const auto Toggle = Layout.Row(Page, 0);
		Ink.Item(Toggle, 1, TEXT("Record matches"), Selection == 0);
		Ink.Choice(Toggle, Layout.PreviousX, Layout.NextX, Preferences.bRecordDemos ? TEXT("ON") : TEXT("OFF"), Selection == 0);
		FString Note = FString::Printf(TEXT("The game keeps the newest %d demos."), UProModDemos::KeepFiles);
		for (int32 I = BackIndex + 1; I < Count; ++I)
		{
			const auto Row = Layout.Row(Page, I);
			const auto& Demo = List->GetEntries()[I - BackIndex - 1];
			const double Y = Row.GetCenter().Y;
			const bool bFocus = Selection == I;
			const unsigned Color = Demo.IsPlayable() ? C::Ink : C::Muted;
			if (I <= 9) Ink.Text(80, Y, 30, 24, bFocus ? C::Signal : C::Ink, FString::FromInt(I));
			Ink.Text(116, Y, 190, 20, Color, Demo.Taken.ToString(TEXT("%Y-%m-%d  %H:%M")));
			Ink.Text(316, Y, 120, 20, Color, Demo.Info.MapLabel());
			Ink.Text(446, Y, 330, 20, Color, Demo.Info.ModeLabel());
			Ink.Right(880, Y, 90, 20, Color, ProMod::DemoClock(Demo.Seconds));
			Ink.Right(1000, Y, 100, 20, C::Muted, FString::Printf(TEXT("%.0f MB"), FMath::Max(1., double(Demo.Bytes) / (1024. * 1024.))));
			if (bFocus)
			{
				Ink.Underline(Row);
				if (!Demo.IsPlayable()) Note = FString::Printf(TEXT("Recorded with game version %s. It only plays in that version."), *Demo.Info.Version);
			}
		}
		if (Count == BackIndex + 1)
		{
			Ink.Text(80, 220, 900, 20, C::Muted, List && List->IsListing() ? TEXT("Looking for demos...") :
				Preferences.bRecordDemos ? TEXT("No demos yet. The game records your next online match.") :
				TEXT("No demos yet. Recording is off."));
		}
		Ink.Back(Selection == BackIndex);
		Ink.Foot(bNotice ? Notice : Note, FString(bGamepad ? TEXT("D-pad and A choose.") :
			TEXT("Press a number, or use the arrows and Enter.")) + Return, bNotice ? C::Warning : C::Muted);
		return;
	}

	const FString Field = Draft + TEXT("_");
	const unsigned Tone = !EditError.IsEmpty() && bEditing ? C::Warning : C::Muted;
	const FString Edit = bGamepad ? TEXT("D-pad edits. A confirms. B cancels.") : TEXT("Enter confirms. Right click cancels.");
	if (Page == EFrontPage::Profile)
	{
		const TCHAR* Highlights[] = { TEXT("AMBER"), TEXT("ICE"), TEXT("MINT") };
		const FString Callsign = Preferences.Callsign.IsEmpty() ? FString(TEXT("PLAYER")) : Preferences.Callsign;
		const unsigned Swatch = Preferences.HighlightColor();
		Ink.Title(TEXT("PLAYER PROFILE"), TEXT("Saved on this PC"));
		for (int32 I = 0; I < BackIndex; ++I)
		{
			const auto Row = Layout.Row(Page, I);
			Ink.Item(Row, I + 1, I ? TEXT("Highlight") : TEXT("Name"), Selection == I);
			Ink.Choice(Row, Layout.PreviousX, Layout.NextX, I ? FString(Highlights[Preferences.Highlight]) : bEditing ? Field : Callsign,
				Selection == I, I == 1, I ? Swatch : C::Ink);
		}
		Ink.Text(700, 180, 460, 26, C::Ink, TEXT("Your row on the scoreboard"));
		Ink.Rect(700, 211, 4, 26, Swatch);
		Ink.Text(718, 224, 440, 23, Swatch, Callsign);
		Ink.Back(Selection == BackIndex);
		Ink.Foot(!bEditing ? TEXT("Other players see your name.") : EditError.IsEmpty() ? TEXT("1 to 16 characters: letters, digits, - and _.") : *EditError,
			bEditing ? Edit : (bGamepad ? TEXT("D-pad and A change a row.") : TEXT("Press 1 to type a name. Left and right change the highlight.")) + FString(Return), Tone);
		return;
	}

	const auto* Browser = Servers();
	Ink.Title(TEXT("SERVER BROWSER"), Browser ? Browser->GetStatus() : TEXT("LAN unavailable."));
	const TCHAR* Actions[] = { TEXT("Refresh LAN"), TEXT("Host a game"), TEXT("Direct connect") };
	for (int32 I = 0; I < Count; ++I)
	{
		if (I == BackIndex) continue;
		const auto Row = Layout.Row(Page, I);
		const bool bFocus = Selection == I;
		if (I < BackIndex)
		{
			const FString Leave = GetNetMode() == NM_ListenServer ? TEXT("Stop hosting") : TEXT("Leave server");
			Ink.Item(Row, I + 1, bEditing && bFocus ? Field : bConnected ? Leave : FString(Actions[I]), bFocus);
			continue;
		}
		// Back has no number, so the first of these rows takes the next one.
		const double Y = Row.GetCenter().Y;
		if (I <= 9) Ink.Text(Row.Min.X, Y, 30, 24, bFocus ? C::Signal : C::Ink, FString::FromInt(I));
		Ink.Text(Row.Min.X + 36, Y, float(Row.GetSize().X) - 36, 20, C::Ink,
			bConnected ? LobbyLabel(I - BackIndex - 1) : Browser ? Browser->ServerLabel(I - BackIndex - 1) : FString());
		if (bFocus) Ink.Underline(Row);
	}
	if (Count > BackIndex + 1) Ink.Text(620, 180, 560, 26, C::Ink, bConnected ? TEXT("This match") : TEXT("Found on your network"));
	Ink.Back(Selection == BackIndex);
	const TCHAR* Note = bConnected ? TEXT("") : TEXT("Playing over the internet? Ask the host for the address and use Direct connect.");
	if (bEditing) Note = EditError.IsEmpty() ? TEXT("Type an address, with or without a port. Ctrl+V pastes.") : *EditError;
	Ink.Foot(Note, bEditing ? Edit : FString(bGamepad ? TEXT("D-pad and A choose.") : TEXT("Press a number, or use the arrows and Enter.")) + Return, Tone);
}

void AProModHUD::DrawSettings()
{
	using ProMod::FSettingsLayout;
	FHudPainter P{*this, *Canvas};
	const FSettingsLayout L(Canvas->ClipX, Canvas->ClipY);
	const FMenuPage Ink{P, L};
	const auto Percent = [](int32 Value) { return FString::Printf(TEXT("%d%%"), Value); };
	const bool bVideo = Page == EFrontPage::Video;
	const bool bKeys = Page == EFrontPage::Controls;
	const bool bMouse = Page == EFrontPage::Mouse;
	const bool bCross = Page == EFrontPage::Crosshair;
	const auto& Cross = Preferences.Crosshair;
	const auto& Keys = Preferences.Desktop;
	const int32 Count = ItemCount();
	const double Now = FPlatformTime::Seconds();
	const bool bNotice = !Notice.IsEmpty() && Now < NoticeUntil;
	const TCHAR* Return = bGamepad ? TEXT(" B goes back.") : TEXT(" Esc goes back.");

	Ink.Dim();
	if (bBinding)
	{
		Ink.Title(L.Plain(Keys.Label(BindingIndex(Selection))), TEXT("Press a key or mouse button"));
		Ink.Foot(bNotice ? Notice : TEXT("A key that is in use swaps the two actions."), TEXT("Backspace cancels."),
			bNotice ? C::Warning : C::Muted);
		return;
	}
	if (FSettingsLayout::IsModal(Page))
	{
		const bool bConfirm = Page == EFrontPage::ConfirmVideo;
		Ink.Title(bConfirm ? TEXT("KEEP THESE DISPLAY SETTINGS?") : TEXT("RESET ALL KEYS?"), bConfirm ?
			FString::Printf(TEXT("The old settings return in %d seconds"), FMath::Max(0, FMath::CeilToInt32(VideoDeadline - Now))) :
			FString(TEXT("Every key and mouse button goes back to its default")));
		const TCHAR* Choices[] = { bConfirm ? TEXT("Go back to the old settings") : TEXT("Cancel"), bConfirm ? TEXT("Keep") : TEXT("Reset") };
		for (int32 I = 0; I < Count; ++I) Ink.Item(L.Row(Page, I, Count), I + 1, Choices[I], Selection == I);
		Ink.Foot(FString(), bGamepad ? TEXT("D-pad and A choose.") : TEXT("Press 1 or 2."));
		return;
	}

	if (bVideo) Ink.Title(TEXT("GRAPHICS"), !Video.CanApply() ? TEXT("Preview only") : Video.IsDirty() ? TEXT("Changes not applied yet") : TEXT("Saved on this PC"));
	else Ink.Title(bKeys ? TEXT("KEY BINDINGS") : bMouse ? TEXT("MOUSE") : bCross ? TEXT("CROSSHAIR") : TEXT("SETTINGS"), TEXT("Saved on this PC"));

	const TCHAR* General[] = { TEXT("HUD scale"), TEXT("Crosshair"), TEXT("Menu rain"), TEXT("Key bindings"),
		TEXT("Mouse"), TEXT("Graphics"), TEXT("Master volume") };
	const TCHAR* MouseRows[] = { TEXT("Sensitivity"), TEXT("Aim multiplier"), TEXT("Scope multiplier"), TEXT("Invert Y-axis"), TEXT("Reset mouse") };
	const TCHAR* Styles[] = { TEXT("OFF"), TEXT("DOT"), TEXT("CROSS"), TEXT("CROSS + DOT") };
	const int32 Speeds[] = { Keys.Sensitivity, Keys.AdsSensitivity, Keys.ScopeSensitivity };
	for (int32 I = 0; I < Count - 1; ++I)
	{
		const auto Row = L.Row(Page, I, Count);
		const double X = Row.Min.X, Y = Row.GetCenter().Y;
		const bool bFocus = Selection == I;
		if (bVideo || bKeys || (bCross && I == Count - 2))
		{
			// These lists are too long for numbers. So is the reset below the crosshair.
			const bool bButton = I == Count - 2;
			const unsigned Tint = bFocus ? C::Signal : C::Ink;
			const FString Name = bButton ? FString(bKeys ? TEXT("Reset all keys") : bCross ? TEXT("Reset crosshair") : TEXT("Apply changes")) :
				L.Plain(bKeys ? Keys.Label(BindingIndex(I)) : Video.Label(I));
			Ink.Text(X, Y, bKeys ? 330 : 250, 20, Tint, Name);
			if (bButton) Ink.Middle(X + 200, Y, 20, 22, bFocus ? C::Signal : C::Muted, TEXT(">"));
			else if (bKeys) Ink.Right(Row.Max.X, Y, 160, 20, Tint, Keys.KeyLabel(Keys.Key(BindingIndex(I))));
			else Ink.Choice(Row, L.PreviousX, L.NextX, Video.Value(I), bFocus);
			if (bFocus) Ink.Underline(Row);
			continue;
		}
		FString Value;
		if (bMouse)
		{
			if (I < 3) Value = Percent(Speeds[I]);
			if (I == 3) Value = Keys.bInvertY ? TEXT("ON") : TEXT("OFF");
		}
		else if (bCross)
		{
			const int32 Number = Cross.Values[I];
			if (I == Cross.Style) Value = Styles[Number];
			else if (I == Cross.Spread) Value = Number ? TEXT("ON") : TEXT("OFF");
			else if (I == Cross.Color) Value = ANSI_TO_TCHAR(Cross.Tints[Number].Name);
			else if (I == Cross.Opacity) Value = Percent(Number);
			else if (I == Cross.Outline && !Number) Value = TEXT("OFF");
			else Value = FString::Printf(TEXT("%.2f"), Number * .25f);
		}
		else
		{
			if (I == 0) Value = Percent(100 + 15 * Controls.ScaleIndex);
			if (I == 2) Value = Preferences.bRain ? TEXT("ON") : TEXT("OFF");
			if (I == 6) Value = Percent(Preferences.Volume);
		}
		// A row that the chosen style does not use stays readable but steps back.
		const unsigned Tone = bCross && !Cross.Uses(I) ? C::Muted : C::Ink;
		Ink.Item(Row, I + 1, bMouse ? MouseRows[I] : bCross ? ANSI_TO_TCHAR(Cross.Rows[I].Label) : General[I], bFocus, FString(), Tone);
		if (L.HasSlider(Page, I))
		{
			const float Fraction = bCross ? Cross.Fraction(I) : !bMouse ? Preferences.Volume / 100.f :
				(Speeds[I] - 5) / (I == 1 ? 195.f : 395.f);
			const float Track = L.SliderEnd - L.SliderStart;
			Ink.Rect(L.SliderStart, Y - 2, Track, 4, 0x59C6D0D6);
			Ink.Rect(L.SliderStart, Y - 2, Track * Fraction, 4, bFocus ? C::Signal : C::Ink);
			Ink.Rect(L.SliderStart + Track * Fraction - 2, Y - 8, 4, 16, C::Ink);
			Ink.Middle(545, Y, 66, 20, Tone, Value);
		}
		else if (L.Adjustable(Page, I, Count)) Ink.Choice(Row, L.PreviousX, L.NextX, Value, bFocus, true,
			bCross && I == Cross.Color && Cross.Uses(I) ? Cross.Tint() : Tone);
		else Ink.Middle(X + L.NextX, Y, 20, 22, bFocus ? C::Signal : C::Muted, TEXT(">"));
	}
	Ink.Back(Selection == Count - 1);

	if (bMouse)
	{
		const float Base = Keys.Sensitivity / 100.f;
		// Every scope zooms about as far as this one.
		const float Factors[] = { Base, Base * Keys.AimGain(false, 1.f),
			Base * Keys.AimGain(true, FieldTuning::Spec(FieldWeapon::AlderScoped).Zoom) };
		const TCHAR* Names[] = { TEXT("Normal"), TEXT("While aiming"), TEXT("In a scope") };
		const float Scale = 400 / FMath::Max(1.f, FMath::Max3(Factors[0], Factors[1], Factors[2]));
		Ink.Text(700, 180, 400, 26, C::Ink, TEXT("Turn speed"));
		for (int32 I = 0; I < 3; ++I)
		{
			const float Y = 226.f + I * 66;
			const float Factor = Factors[I];
			Ink.Text(700, Y, 250, 20, C::Muted, Names[I]);
			Ink.Right(1100, Y, 130, 20, C::Ink, FString::Printf(TEXT("%.2f x"), Factor));
			Ink.Rect(700, Y + 20, 400, 4, 0x59C6D0D6);
			Ink.Rect(700, Y + 20, Factor * Scale, 4, C::Ink);
		}
	}
	else if (bCross)
	{
		// The same drawing at the same size as in play, on a dark, a middle and a bright background.
		const auto* Match = GetWorld()->GetGameState<ASearchDestroyGameState>();
		const auto& Rifle = FieldTuning::Spread(FieldWeapon::Kestrel, Match && Match->bProMod);
		const unsigned Backgrounds[] = { 0x1B2126, 0x77746A, 0xC9DAE4 };
		const auto Show = [&](const FBox2D& Area, unsigned Behind, float Degrees)
		{
			Ink.Rect(Area.Min.X, Area.Min.Y, Area.GetSize().X, Area.GetSize().Y, Behind);
			const FVector2D At = (Area.GetCenter() + L.Origin) * L.Scale;
			// Keep a very wide spread inside its picture.
			const float Room = (float(Area.GetSize().Y) / 2 - 3 - (Cross.Values[Cross.Length] + Cross.Values[Cross.Outline]) * .25f) * L.Scale;
			ProMod::RenderCrosshair(P, Cross, float(At.X), float(At.Y), L.Scale,
				FMath::Min(Room, ConeOnScreen(*Canvas, *GetOwningPlayerController(), Degrees)));
		};
		Ink.Text(660, 168, 504, 20, C::Muted, TEXT("Standing still with a rifle"));
		for (int32 I = 0; I < 3; ++I) Show(L.Box(660 + 172 * I, 184, 160, 134), Backgrounds[I], Rifle.Rest[0]);
		Ink.Text(660, 340, 504, 20, C::Muted, Cross.FollowsSpread() ? TEXT("After running or firing from the hip") : TEXT("After running or firing: stays the same"));
		Show(L.Box(660, 356, 504, 200), Backgrounds[1], Rifle.Full[0]);
	}
	else if (!bVideo && !bKeys)
	{
		Ink.Text(700, 180, 400, 26, C::Ink, TEXT("Your keys"));
		const auto Key = [&](int32 I) { return Keys.KeyLabel(Keys.Key(I)); };
		const TCHAR* Names[] = { TEXT("Move"), TEXT("Jump"), TEXT("Reload"), TEXT("Use, plant and defuse"),
			TEXT("Knife"), TEXT("Frag"), TEXT("Flash or smoke"), TEXT("Scoreboard") };
		const int32 Actions[] = { 0, 4, 12, 19, 27, 21, 22, 17 };
		for (int32 I = 0; I < UE_ARRAY_COUNT(Actions); ++I)
		{
			const float Y = 226.f + I * 38;
			Ink.Text(700, Y, 240, 20, C::Muted, Names[I]);
			Ink.Right(1100, Y, 200, 20, C::Ink, I ? Key(Actions[I]) :
				Key(0) + TEXT("  ") + Key(2) + TEXT("  ") + Key(1) + TEXT("  ") + Key(3));
		}
	}

	FString Note, Help;
	if (bKeys)
	{
		Note = TEXT("A key that is in use swaps the two actions.");
		Help = bGamepad ? TEXT("D-pad and A choose an action.") : TEXT("Choose an action and press Enter, then press the new key.");
	}
	else if (bVideo)
	{
		Note = Selection < Video.Count() ? Video.Hint(Selection) : FString(Video.CanApply() ? TEXT("Back drops changes that are not applied.") :
			TEXT("Start the game outside the editor to apply graphics settings."));
		Help = bGamepad ? TEXT("D-pad changes a value.") : TEXT("Left and right change a value. Apply saves it.");
	}
	else if (bCross)
	{
		const TCHAR* Notes[] = { TEXT("The crosshair disappears while you aim, whatever you choose."),
			TEXT("On: the lines show where your next shot can land. Off: they stay still, but your shots spread just as much."),
			TEXT("Pick a color that stands out on the map."), TEXT("How long each line is."), TEXT("How thick each line is."),
			TEXT("The space in the middle. With Follow spread on, this is the smallest gap."), TEXT("Only for the styles with a dot."),
			TEXT("The dark edge keeps the crosshair visible against a bright sky."), TEXT("Lower lets you see through the crosshair."),
			TEXT("Puts the whole crosshair back to its default.") };
		if (Selection < Count - 1) Note = Notes[Selection];
		Help = bGamepad ? TEXT("D-pad and A change a row.") : TEXT("Press 1 to 9 to go to a row. Left and right change it.");
	}
	else
	{
		const TCHAR* Notes[] = { TEXT("The size of the HUD and the scoreboard."), TEXT("Choose the style, color and size of your crosshair."),
			TEXT("Rain on the title screen."), TEXT("Choose your own keys."), TEXT("Mouse speed and direction."),
			TEXT("Picture quality and display."), TEXT("The volume of all game sound.") };
		const TCHAR* MouseNotes[] = { TEXT("How fast you turn."), TEXT("At 100% you turn at the same speed while aiming."),
			TEXT("Only for weapons with a scope. At 100% the zoomed picture moves as fast as the normal view."),
			TEXT("Moving the mouse up looks down."), TEXT("Puts these four back to their defaults.") };
		if (Selection < Count - 1) Note = bMouse ? MouseNotes[Selection] : Notes[Selection];
		Help = bGamepad ? TEXT("D-pad and A change a row.") : bMouse ? TEXT("Press 1 to 5 to go to a row. Left and right change it.") :
			TEXT("Press 1 to 7 to go to a row. Left and right change it.");
	}
	Ink.Foot(bNotice ? Notice : Note, Help + Return, bNotice ? C::Signal : C::Muted);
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
	const FMenuPage Ink{P, Layout};
	const float S = Layout.Scale;
	const auto& Slots = Preferences.Loadouts;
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

	Ink.Dim();
	Ink.Title(TEXT("LOADOUTS"), TEXT("Standard rules, saved on this PC"));
	for (int32 I = 0; I < Slots.Count; ++I)
	{
		const auto R = L::Row(false, I);
		const auto& Slot = Slots.Presets[I];
		const float Width = Ink.Item(R, I + 1, Layout.Plain(Slot.Name, true), Selection == I,
			Layout.Plain(WeaponName(Slot.Choice.Weapon), true) + TEXT(", ") + Layout.Plain(Outfits[Slot.Choice.Outfit], true));
		if (I == Slots.Active) Ink.Text(R.Min.X + 60 + Width, R.GetCenter().Y + 14, 80, 16, C::Signal, TEXT("In use"));
	}

	const auto& Active = Slots.Current();
	const int32 Weapon = GetActiveLoadout().Weapon;
	if (FieldTuning::IsWeapon(Weapon))
	{
		DrawWeapon(Weapon, FBox2D((FVector2D(620, 160) + Layout.Origin)*S, (FVector2D(1180, 362) + Layout.Origin)*S));
		Ink.Text(620, 392, 560, 44, C::Ink, WeaponName(Weapon));
		Ink.Text(620, 430, 560, 20, C::Muted, FString::Printf(TEXT("%s, %d rounds"),
			*Layout.Plain(UTF8_TO_TCHAR(FieldTuning::Weapon(Weapon).Type)), FieldTuning::Spec(Weapon).Capacity));
	}
	for (int32 I = L::Weapon; I < L::Back; ++I)
	{
		const auto R = L::Row(false, I);
		const bool bFocus = Selection == I;
		Ink.Text(R.Min.X, R.GetCenter().Y, 140, 20, bFocus ? C::Ink : C::Muted,
			I == L::Weapon ? TEXT("Weapon") : I == L::Outfit ? TEXT("Outfit") : TEXT("Name"));
		Ink.Choice(R, L::FieldPreviousX, L::FieldNextX, I == L::Weapon ? WeaponName(Active.Choice.Weapon) :
			I == L::Outfit ? FString(Outfits[Active.Choice.Outfit]) : bEditing ? Draft + TEXT("_") : Active.Name, bFocus, I != L::Name);
		if (bFocus) Ink.Underline(R);
	}
	Ink.Back(Selection == L::Back);

	const bool bNotice = !Notice.IsEmpty() && FPlatformTime::Seconds() < NoticeUntil;
	FString Status, Help;
	if (bEditing)
	{
		Status = EditError.IsEmpty() ? TEXT("1 to 16 characters: letters, digits, space, - and _.") : EditError;
		Help = bGamepad ? TEXT("D-pad edits. A saves. B cancels.") : TEXT("Enter saves. Right click cancels.");
	}
	else
	{
		Status = bClassRules && ClassMenu.Confirmed != ProMod::FClassMenu::Own ?
			TEXT("Go back and choose Own loadout to play with the one in use.") : TEXT("Counts from your next spawn. Team modes and Crash solo choose the uniform.");
		Help = bGamepad ? TEXT("A chooses. D-pad right opens the weapon, outfit and name. B goes back.") :
			TEXT("Press 1 to 6 to choose. Right opens the weapon, outfit and name. Esc goes back.");
	}
	Ink.Foot(bNotice ? Notice : Status, Help, bNotice || (bEditing && !EditError.IsEmpty()) ? C::Warning : C::Muted);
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

	// Five rows are a little lower than four.
	const float Tall = L::Row(true, 0, ClassMenu.bOwn).GetSize().Y / 86.f;
	for (int32 I = 0; I < FClassMenu::Count; ++I)
	{
		const auto R = L::Row(true, I, ClassMenu.bOwn);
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
		Text(X, Y + 39 * Tall, 46, (bFocus ? 54.f : 40.f) * Tall, bFocus ? C::Signal : Tint, FString::FromInt(I + 1));
		Text(X + 56, Y + 28 * Tall, 196, (bFocus ? 36.f : 31.f) * Tall, Tint, Classes[I]);
		Text(X + 56, Y + 60 * Tall, 196, 17, bReady ? C::Muted : Tint, Status);
		const bool bChoice = FClassMenu::Choices(I).Num() > 1;
		if (bChoice)
		{
			Middle(X + L::ClassPreviousX, Y + 41 * Tall, 20, 22, bFocus ? C::Signal : C::Muted, TEXT("<"));
			Middle(X + L::ClassNextX, Y + 41 * Tall, 20, 22, bFocus ? C::Signal : C::Muted, TEXT(">"));
		}
		Middle(X + (L::ClassPreviousX + L::ClassNextX) / 2, Y + 41 * Tall, 140, 19, bReady ? C::Ink : Tint,
			UTF8_TO_TCHAR(FieldTuning::Label(FClassMenu::Weapon(Arms, I))));
		if (bFocus) P.Rect((X + DX)*S, (R.Max.Y - 2 + DY)*S, R.GetSize().X*S, 2*S, C::Signal);
	}
	if (ClassMenu.bOwn)
	{
		const auto R = L::Row(true, FClassMenu::Own, true);
		const float X = R.Min.X, Y = R.Min.Y;
		const bool bFocus = Selection == FClassMenu::Own;
		Text(X, Y + 39 * Tall, 46, (bFocus ? 54.f : 40.f) * Tall, bFocus ? C::Signal : C::Ink, FString::FromInt(FClassMenu::Count + 1));
		Text(X + 56, Y + 28 * Tall, 210, (bFocus ? 36.f : 31.f) * Tall, C::Ink, TEXT("Own loadout"));
		Text(X + 56, Y + 60 * Tall, 196, 17, C::Muted, PendingClass == FClassMenu::Own ? TEXT("Waiting for the server") :
			ClassMenu.Confirmed == FClassMenu::Own ? TEXT("Your choice") : TEXT("Any weapon"));
		Middle(X + (L::ClassPreviousX + L::ClassNextX) / 2, Y + 41 * Tall, 140, 19, C::Ink, Layout.Plain(Preferences.Loadouts.Current().Name, true));
		Middle(X + L::ClassNextX, Y + 41 * Tall, 20, 22, bFocus ? C::Signal : C::Muted, TEXT(">"));
		if (bFocus) P.Rect((X + DX)*S, (R.Max.Y - 2 + DY)*S, R.GetSize().X*S, 2*S, C::Signal);
	}

	const int32 Focus = Selection < FClassMenu::Count || (ClassMenu.bOwn && Selection == FClassMenu::Own) ? Selection : ClassMenu.Confirmed;
	const bool bOwnFocus = ClassMenu.bOwn && Focus == FClassMenu::Own;
	const int32 Weapon = bOwnFocus ? int32(GetActiveLoadout().Weapon) : FClassMenu::Weapon(Arms, FMath::Max(0, Focus));
	if (FieldTuning::IsWeapon(Weapon))
	{
		const auto& Row = FieldTuning::Weapon(Weapon);
		DrawWeapon(Weapon, FBox2D(FVector2D(620 + DX, 184 + DY)*S, FVector2D(1180 + DX, 396 + DY)*S));
		Text(620, 428, 560, 44, C::Ink, UTF8_TO_TCHAR(Row.Label));
		Text(620, 466, 560, 20, C::Muted, FString::Printf(TEXT("%d rounds, %d spare"),
			FieldTuning::Spec(Weapon, !ClassMenu.bOwn).Capacity, FieldTuning::Reserve(Weapon, !ClassMenu.bOwn)));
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
		const auto R = L::BackRow();
		Text(R.Min.X, R.GetCenter().Y, 140, 20, Selection == BackItem() ? C::Signal : C::Muted, TEXT("<   Back"));
	}
	const bool bNotice = !Notice.IsEmpty() && FPlatformTime::Seconds() < NoticeUntil;
	Text(80, 634, 1100, 19, bNotice ? C::Warning : C::Muted, bNotice ? Notice :
		ClassMenu.Confirmed == INDEX_NONE ? TEXT("Choose a class to join the match.") :
		TEXT("Another class or weapon counts from your next spawn."));
	FString Help = bGamepad ? TEXT("A chooses and closes. D-pad left and right change the weapon.") :
		ClassMenu.bOwn ? TEXT("Press 1 to 5 to choose and close. Left and right change the weapon. Right on Own loadout opens your list.") :
		TEXT("Press 1 to 4 to choose and close. Left and right change the weapon.");
	if (BackItem() != INDEX_NONE) Help += bGamepad ? TEXT(" B goes back.") : TEXT(" Esc goes back.");
	Text(80, 664, 1100, 19, C::Ink, Help);
}

void AProModHUD::DrawTeams()
{
	using T = ProMod::FTeamMenu;
	FHudPainter P{*this, *Canvas};
	const ProMod::FMenuLayout Layout(Canvas->ClipX, Canvas->ClipY);
	const FMenuPage Ink{P, Layout};
	const TCHAR* Sides[] = { TEXT("blue team"), TEXT("orange team") };
	const unsigned Colors[] = { C::Blue, C::Orange };

	Ink.Dim();
	Ink.Title(TEXT("CHOOSE TEAM"), TEXT("Each team keeps its uniform for the whole match"));
	for (const int32 I : { T::Blue, T::Orange })
	{
		const auto R = T::Row(I);
		const double X = R.Min.X;
		const bool bFocus = Selection == I;
		const auto& Names = TeamMenu.Names[I];
		const bool bMine = T::Request(I) == TeamMenu.Current;
		const bool bFull = TeamMenu.IsFull(I) && !bMine;
		FString Status = FString::Printf(TEXT("%d of %d, %s"), Names.Num(), ProMod::PlayersPerTeam, Sides[I]);
		if (I == PendingTeam) Status += TEXT(", waiting for the server");
		else if (bMine) Status += TEXT(", your team");
		else if (bFull) Status += TEXT(", full");
		Ink.Text(X, 196, 50, bFocus ? 54.f : 40.f, bFocus ? C::Signal : C::Ink, FString::FromInt(I + 1));
		Ink.Text(X + 56, 186, 440, bFocus ? 44.f : 40.f, Colors[I], FieldFaction::Spec(FieldFaction::Side(TeamMenu.Pairing, I == T::Blue)).Label);
		Ink.Text(X + 56, 220, 440, 18, bFull ? C::Warning : C::Muted, Status);
		if (bFocus) Ink.Rect(X, 246, 500, 2, C::Signal);
		for (int32 Seat = 0; Seat < ProMod::PlayersPerTeam; ++Seat)
		{
			const bool bTaken = Names.IsValidIndex(Seat);
			const float Y = 284.f + 46 * Seat;
			Ink.Rect(X + 56, Y - 5, 10, 10, bTaken ? Colors[I] : 0x61C6D0D6);
			const std::string Name = bTaken ? ProMod::HudName(TCHAR_TO_UTF8(*Names[Seat]), uint32(Seat + 1)) : std::string("Open");
			Ink.Text(X + 84, Y, 410, bTaken ? 23.f : 19.f, bTaken ? C::Ink : C::Muted, UTF8_TO_TCHAR(Name.c_str()));
		}
	}
	const auto R = T::Row(T::Automatic);
	const bool bOpen = TeamMenu.CanRequest(T::Automatic);
	Ink.Item(R, 3, TEXT("Automatic"), Selection == T::Automatic, FString(), bOpen ? C::Ink : 0x9AA3A8);
	Ink.Text(300, R.GetCenter().Y + 1, 280, 18, C::Muted, PendingTeam == T::Automatic ? TEXT("Waiting for the server") :
		bOpen ? TEXT("puts you in the smallest team") : TEXT("Not available"));
	Ink.Back(Selection == T::Back);

	const bool bNotice = !Notice.IsEmpty() && FPlatformTime::Seconds() < NoticeUntil;
	Ink.Foot(bNotice ? Notice : TeamMenu.Current ? TEXT("Another team during play costs your current life.") : TEXT("Choose a team to join the match."),
		bGamepad ? TEXT("D-pad and A choose. B goes back.") : TEXT("Press 1 to 3 to choose and close. Esc goes back."), bNotice ? C::Warning : C::Muted);
}

void AProModDemoHUD::DrawHUD()
{
	Super::DrawHUD();
	const auto* PC = Cast<AProModDemoController>(GetOwningPlayerController());
	if (!Canvas || !PC || Canvas->ClipX <= 0 || Canvas->ClipY <= 0 || IsBoardVisible()) return;
	const FHudPainter P{*this, *Canvas};
	const float S = ProMod::FMenuLayout(Canvas->ClipX, Canvas->ClipY).Scale;
	const ProMod::THudInk<const FHudPainter> Ink{P, S};
	const float Mid = Canvas->ClipX / S * .5f;
	constexpr float Span = 640;
	const float Total = PC->GetLength();
	const float Share = Total > 0 ? FMath::Clamp(PC->GetPosition() / Total, 0.f, 1.f) : 0.f;

	Ink.Box(Mid - Span/2, 44, Span, 4, 0x70F6F5EE);
	Ink.Box(Mid - Span/2, 44, Span * Share, 4, C::Signal);
	const FString Clock = ProMod::DemoClock(PC->GetPosition()) + TEXT("  /  ") + ProMod::DemoClock(Total);
	Ink.Left(Mid - Span/2, 28, 220, 20, C::Ink, TCHAR_TO_UTF8(*Clock));
	const FString Mode = PC->IsJumping() ? TEXT("SEARCHING") : PC->IsHeld() ? TEXT("PAUSED") :
		PC->GetSpeed() == 1.f ? TEXT("DEMO") : FString::Printf(TEXT("SPEED  %gx"), PC->GetSpeed());
	Ink.Center(Mid, 28, 180, 20, C::Signal, TCHAR_TO_UTF8(*Mode));
	Ink.Right(Mid + Span/2, 28, 220, 20, C::Ink, PC->IsFree() ? "FREE CAMERA" : "PLAYER VIEW");
	const auto& Keys = GetDesktopControls();
	const auto Name = [&Keys](FKey Action) { return Keys.KeyLabel(Keys.KeyForAction(Action)); };
	const FString Help = PC->IsLeaving() ? FString(TEXT("Press Esc again to leave the demo. Any other key goes on.")) :
		TEXT("Space  pause     Left / Right  10 seconds     Up / Down  speed     ") + (PC->IsFree() ?
		FString::Printf(TEXT("%s %s %s %s  fly     %s / %s  down, up     Enter  player view     Esc  leave"), *Name(EKeys::W), *Name(EKeys::A),
			*Name(EKeys::S), *Name(EKeys::D), *Name(EKeys::Q), *Name(EKeys::E)) :
		FString(TEXT("Click  next player     Right click  previous     Enter  free camera     Esc  leave")));
	Ink.Center(Mid, 64, 1160, 15, PC->IsLeaving() ? C::Warning : C::Muted, TCHAR_TO_UTF8(*Help));
}
