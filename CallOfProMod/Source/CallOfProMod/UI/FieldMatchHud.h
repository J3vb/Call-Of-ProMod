#pragma once

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Input/DesktopControls.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyState.h"
#include "UI/HudLayout.h"

namespace ProMod
{
// Supplement the shared score strip and roster. All timing, identities and
// eligibility come from the server. Local traces affect presentation only.
template<class TPainter>
bool RenderFieldMatch(TPainter& P, APlayerController& PC, const ASearchDestroyGameState& State,
	const FHudModel& Model, const FDesktopControls& Keys, bool bGamepad, float Scale, float Width, float Height)
{
	namespace C = HudColor;
	const float W = Width / Scale;
	const float H = Height / Scale;
	const float Mid = W * .5f;
	const auto Box = [&](float X, float Y, float SizeX, float SizeY, unsigned Color)
	{
		P.Rect(X*Scale, Y*Scale, SizeX*Scale, SizeY*Scale, Color);
	};
	const auto Text = [&](float X, float Y, float Span, float Size, unsigned Color, std::string_view Label)
	{
		P.Label(X*Scale, Y*Scale, Span*Scale, Size*Scale, Color, Label, true, true);
	};
	const auto Banner = [&](std::string_view Label, unsigned Color = C::Ink)
	{
		Box(Mid-192, H-164, 384, 36, 0xEA0C1218);
		Text(Mid, H-146, 354, 18, Color, Label);
	};

	if (State.bPractice)
	{
		Box(Mid-124, H-59, 204, 36, C::Panel);
		Text(Mid-22, H-41, 186, 15, C::Accent, "DRILL   /   TEST SLOTS");
	}
	const auto* Local = PC.GetPlayerState<ASearchDestroyPlayerState>();
#if !__has_include("UI/Loadouts.h")
	// Minimal keyboard/controller picker until the dedicated loadout UI is present.
	if (State.bProMod && Local && Local->Slot && Local->SelectedClass == 255 && Model.Phase != EHudPhase::MatchOver)
	{
		const float Top = H/2 - 100;
		Box(Mid-258, Top, 516, 200, 0xF6090F15);
		Box(Mid-258, Top, 516, 3, C::Accent);
		Text(Mid, Top+29, 462, 22, Local->bClassRejected ? C::Warning : C::Ink,
			Local->bClassRejected ? "CLASS UNAVAILABLE   /   CHOOSE AGAIN" : "PROMOD   /   CHOOSE A CLASS");
		Box(Mid-239, Top+53, 478, 40, C::Tile);
		Text(Mid-168, Top+73, 121, 17, C::Accent, bGamepad ? "D-PAD UP" : "1");
		Text(Mid+7, Top+73, 224, 18, C::Ink, "ASSAULT   /   KESTREL");
		Text(Mid+180, Top+73, 100, 15, 0x9FE5C3, "OPEN");
		Text(Mid, Top+122, 460, 16, C::Muted, "SPEC OPS    /    DEMOLITIONS    /    UNAVAILABLE");
		Text(Mid, Top+163, 460, 16, C::Muted, "SNIPER IN DEVELOPMENT   /   SCOPE PENDING");
		return false;
	}
	if (State.bProMod && Local && Local->SelectedClass != 255 && !State.bPractice)
	{
		Box(Mid-124, H-59, 204, 36, C::Panel);
		Text(Mid-22, H-41, 186, 15, C::Accent, "PROMOD   /   ASSAULT");
	}
#endif
	if (!Model.Announcement.empty())
	{
		Banner(Model.Announcement);
		return false;
	}
	const APawn* Pawn = PC.GetPawn();
	const auto View = State.Snapshot();
	const auto Alive = [&](const ASearchDestroyPlayerState* Player)
	{
		return IsValid(Player) && Player->Slot && Player->Slot <= View.Players.size() &&
			View.Players[Player->Slot - 1].bAlive;
	};
	const bool bSearch = State.Mode == EFieldMode::SearchDestroy;
	const bool bFree = State.Mode == EFieldMode::FreeForAll;
	if (View.Phase != EMatchPhase::Live && View.Phase != EMatchPhase::Planted) return false;
	if (!IsValid(Pawn) || !Alive(Local))
	{
		Banner(bSearch ? "OUT   /   WAIT FOR NEXT ROUND" : "RESPAWNING");
		return false;
	}

	const bool bAttacking = Local->IsBlue() == (View.Attackers == ETeam::Blue);
	const unsigned TeamColor = bFree ? C::Accent : Local->IsBlue() ? C::Blue : C::Orange;
	const std::string Team = bFree ? "FREE FOR ALL" : Local->IsBlue() ? "BLUE" : "ORANGE";
	Box(22, H-102, 314, 36, 0xE50C1218);
	Text(119, H-84, 175, 16, TeamColor, Team + (bSearch ? bAttacking ? "   /   ATTACK" : "   /   DEFEND" : ""));

	const auto* Weapon = Pawn->FindComponentByClass<USearchDestroyCombat>();
	if (Weapon)
	{
		const int32 HP = Weapon->GetHealth();
		Text(276, H-84, 108, 18, HP <= 30 ? C::Warning : C::Ink, std::to_string(HP) + " HP");
		Box(W-388, H-102, 366, 36, 0xE50C1218);
		Text(W-326, H-84, 100, 16, TeamColor, Weapon->GetWeaponIndex() ? "ALDER" : "KESTREL");
		if (Weapon->IsReloading()) Text(W-211,H-84,116,15,C::Muted,"RELOADING");
		else if (!Weapon->GetAmmo())
		{
			const FString Key = bGamepad ? TEXT("RB") : Keys.KeyLabel(Keys.KeyForAction(EKeys::R));
			Text(W-211,H-84,116,15,C::Warning,Weapon->GetReserve() ?
				TCHAR_TO_UTF8(*(Key + TEXT("   RELOAD"))) : "EMPTY");
		}
		Text(W-92,H-84,124,21,C::Ink,std::to_string(Weapon->GetAmmo()) + " / " + std::to_string(Weapon->GetReserve()));
		if (Weapon->GetHitFeedback() > 0)
		{
			for (float DX : {-1.f,1.f}) for (float DY : {-1.f,1.f})
				P.Line(Width/2+DX*5*Scale,Height/2+DY*5*Scale,Width/2+DX*11*Scale,Height/2+DY*11*Scale,2*Scale,C::Accent);
		}
	}

	FVector Eye;
	FRotator Look;
	PC.GetPlayerViewPoint(Eye, Look);
	const auto Project = [&](const FVector& Point, FVector2D& Screen)
	{
		if (!PC.ProjectWorldLocationToScreen(Point, Screen, true)) return false;
		Screen /= Scale;
		return Screen.X > 0 && Screen.X < W && Screen.Y > 0 && Screen.Y < H;
	};
	const auto Visible = [&](const FVector& Point, const AActor* Ignore = nullptr)
	{
		FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldRecognition), true, Pawn);
		if (Ignore) Query.AddIgnoredActor(Ignore);
		return !State.GetWorld()->LineTraceTestByChannel(Eye, Point, ECC_Visibility, Query);
	};

	if (bSearch)
	{
		const bool bPlanted = View.Phase == EMatchPhase::Planted;
		// Static site bearings remain available for navigation. The movable
		// dropped case and all player markers require direct line of sight.
		for (int I = 0; I < 2; ++I)
		{
			if (bPlanted && View.ActiveSite != (I ? ESite::B : ESite::A)) continue;
			const FVector Floor = I ? State.SiteB : State.SiteA;
			const FVector Anchor = Floor + FVector(0,0,95);
			const FVector Offset = Floor - Pawn->GetActorLocation();
			const int32 Distance = FMath::RoundToInt(Offset.Size2D() / 100.);
			std::string Label = (I ? "B   " : "A   ") + std::to_string(Distance) + " m";
			FVector2D Pos;
			if (!Project(Anchor, Pos) || !Visible(Anchor))
			{
				const bool bRight = FRotator::NormalizeAxis(Offset.Rotation().Yaw - Look.Yaw) > 0.;
				Pos = FVector2D(bRight ? W-72 : 72, H/2 - 20 + 40*I);
				Label = bRight ? Label + "   >" : "<   " + Label;
			}
			const float X = FMath::Clamp(float(Pos.X), 66.f, W-66);
			float Y = FMath::Clamp(float(Pos.Y), 136.f, H-190);
			if (FMath::Abs(X-Mid) < 70 && FMath::Abs(Y-H/2) < 35) Y = H/2 - 55;
			Box(X-53,Y-15,106,30,0xDC0C1218);
			Text(X,Y,96,17,bPlanted ? C::Warning : C::Accent,Label);
		}
		if (State.bDropped)
		{
			const FVector Anchor = State.CaseLocation + FVector(0,0,35);
			FVector2D Pos;
			if (Project(Anchor, Pos) && Visible(Anchor))
			{
				Box(Pos.X-32,Pos.Y-14,64,28,C::Panel);
				Text(Pos.X,Pos.Y,58,16,C::Accent,"CASE");
			}
		}

		const FString Use = bGamepad ? TEXT("X") : Keys.KeyLabel(Keys.KeyForAction(EKeys::F));
		FString Prompt;
		if (Local->bHolding)
		{
			Prompt = bPlanted ? TEXT("DEFUSING") : TEXT("PLANTING");
			const float Progress = Local->HoldProgress();
			Box(Mid-192,H-128,384,5,C::Line);
			if (Progress > 0) Box(Mid-192,H-128,384*Progress,5,C::Accent);
		}
		else if (bPlanted && !bAttacking && State.CanReach(Pawn, State.CaseLocation, 180.f))
		{
			Prompt = FString::Printf(TEXT("HOLD  %s   /   DEFUSE   7 s"), *Use);
		}
		else if (!bPlanted && Local->bCarrier)
		{
			const bool bAtA = State.CanReach(Pawn, State.SiteA, 220.f);
			if (bAtA || State.CanReach(Pawn, State.SiteB, 220.f))
			{
				Prompt = FString::Printf(TEXT("HOLD  %s   /   PLANT  %s   5 s"), *Use, bAtA ? TEXT("A") : TEXT("B"));
			}
			else
			{
				const FString Drop = bGamepad ? TEXT("Y") : Keys.KeyLabel(Keys.KeyForAction(EKeys::G));
				Prompt = FString::Printf(TEXT("CARRYING CASE   /   %s   DROP"), *Drop);
			}
		}
		else if (State.bDropped && bAttacking && State.CanReach(Pawn, State.CaseLocation, 180.f))
		{
			Prompt = Use + TEXT("   /   PICK UP CASE");
		}
		if (!Prompt.IsEmpty()) Banner(TCHAR_TO_UTF8(*Prompt), C::Accent);
	}

	// Never cache a visibility result across frames. Both torso and head must
	// be unobstructed. A plus or cross and explicit role work without color.
	for (const APlayerState* Player : State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Player);
		if (Other == Local || !Alive(Other)) continue;
		const auto* Target = Cast<ACharacter>(Other->GetPawn());
		if (!IsValid(Target) || Target == Pawn || Target->IsHidden()) continue;
		const FVector Torso = Target->GetActorLocation();
		const FVector Head = Torso + FVector(0,0,Target->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * .75);
		FVector2D Pos;
		if (!Project(Head, Pos) || !Visible(Torso, Target) || !Visible(Head, Target)) continue;
		const bool bAlly = !bFree && Local->IsBlue() == Other->IsBlue();
		const unsigned Tint = bAlly ? 0x9FE5C3 : C::Warning;
		const float X = Pos.X, Y = Pos.Y - 27;
		const auto Name = HudName(TCHAR_TO_UTF8(*Other->GetPlayerName()), Other->Slot);
		Box(X-94,Y-13,188,26,0xEE0C1218);
		const float Icon = X-80;
		if (bAlly)
		{
			Box(Icon-6,Y-1,12,2,Tint);
			Box(Icon-1,Y-6,2,12,Tint);
		}
		else
		{
			for (int Sign : {-1,1})
				P.Line((Icon-5)*Scale,(Y+Sign*5)*Scale,(Icon+5)*Scale,(Y-Sign*5)*Scale,2*Scale,Tint);
		}
		Text(X-48,Y,43,14,Tint,bAlly ? "ALLY" : "FOE");
		Text(X+34,Y,108,15,C::Ink,Name);
	}
	return Weapon && Weapon->GetAim() < .1f && !Local->bHolding;
}
}
