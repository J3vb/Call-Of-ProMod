#pragma once

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldSmoke.h"
#include "Equipment/FieldTuning.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Input/DesktopControls.h"
#include "Match/MatchRules.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyState.h"
#include "Replays/Killcam.h"
#include "UI/HudLayout.h"

namespace ProMod
{
// Screen pixels, independent of the player's HUD scale and aspect ratio.
inline float ScopeRadius(int32 Slot, float Aim, float Width, float Height)
{
	return FieldTuning::HasScope(Slot) && Aim >= .95f ? .44f * FMath::Min(Width, Height) : 0.f;
}

/** The weapon of the teammate whose eyes a dead player looks through, or null. */
inline const USearchDestroyCombat* WatchedCombat(const APlayerController& PC)
{
	const AActor* Seen = PC.GetPawn() ? nullptr : PC.GetViewTarget();
	const auto* Combat = Seen ? Seen->FindComponentByClass<USearchDestroyCombat>() : nullptr;
	return Combat && Combat->IsWatched() ? Combat : nullptr;
}

inline void AddGrenades(FHudGear& Gear, const UFieldGrenadeComponent* Grenades, const FDesktopControls& Keys)
{
	if (!Grenades) return;
	const auto Key = [&Keys](FKey Slot) { return std::string(TCHAR_TO_UTF8(*Keys.KeyLabel(Keys.KeyForAction(Slot)))); };
	Gear.Grenades.push_back({EHudGrenade::Frag, Key(EKeys::Four), Grenades->GetFragCount()});
	Gear.Grenades.push_back({Grenades->CarriesSmoke() ? EHudGrenade::Smoke : EHudGrenade::Flash, Key(EKeys::Five), Grenades->GetFlashCount()});
}

// Only show the synchronized clock and a server-confirmed hold near the
// screen edges. The objective actor and its local camera own the centre.
template<class TPainter>
void RenderCaseView(TPainter& P, APlayerController& PC, const FHudModel& Model,
	const FDesktopControls& Keys, bool bGamepad, float Scale, float Width, float Height)
{
	namespace C = HudColor;
	const float Mid = Width * .5f;
	const THudInk<TPainter> Ink{P, Scale};
	Ink.Center(Mid/Scale, 42, 200, 44, HurryColor(Model.Hurry), Model.PlayClock);

	const auto* Local = PC.GetPlayerState<ASearchDestroyPlayerState>();
	if (!IsValid(Local) || !Local->bHolding) return;
	const FString Use = bGamepad ? TEXT("X") : Keys.KeyLabel(Keys.KeyForAction(EKeys::F));
	const FString Prompt = FString::Printf(TEXT("%s    /    RELEASE  %s  TO CANCEL"),
		Local->bCarrier ? TEXT("PLANTING") : TEXT("DEFUSING"), *Use);
	const float Progress = Local->HoldProgress();
	const float Top = Height - 73*Scale;
	Ink.Center(Mid/Scale, Top/Scale+21, 382, 18, C::Ink, TCHAR_TO_UTF8(*Prompt));
	P.Rect(Mid-204*Scale, Top+43*Scale, 408*Scale, 5*Scale, 0xA0060A0D);
	if (Progress > 0) P.Rect(Mid-204*Scale, Top+43*Scale, 408*Scale*Progress, 5*Scale, C::Signal);
}

// Supplement the shared score strip and roster. All timing, identities and
// eligibility come from the server. Local traces affect presentation only.
// Returns whether the crosshair shows.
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
	const THudInk<TPainter> Ink{P, Scale};
	const auto Text = [&](float X, float Y, float Span, float Size, unsigned Color, std::string_view Label)
	{
		return Ink.Outline(X, Y, Span, Size, Color, Label);
	};
	const auto Banner = [&](std::string_view Label, unsigned Color = C::Ink)
	{
		Text(Mid, H-146, 460, 21, Color, Label);
	};

	if (State.bPractice)
	{
		Text(Mid, H-24, 186, 15, C::Signal, "DRILL   /   TEST SLOTS");
	}
	const auto* Killcam = UKillcam::Showing(&PC);
	if (Killcam)
	{
		const auto* Victim = PC.GetPlayerState<ASearchDestroyPlayerState>();
		const bool bMate = State.HasTeams() && IsValid(Victim) &&
			Victim->IsBlue() == (Killcam->GetKillerSlot() <= uint32(PlayersPerTeam));
		const FString Skip = bGamepad ? TEXT("A") : Keys.KeyLabel(Keys.KeyForAction(EKeys::SpaceBar));
		Text(Mid, 150, 300, 25, C::Signal, "KILLCAM");
		Text(Mid, 176, 300, 15, C::Ink, TCHAR_TO_UTF8(*(Skip + TEXT("   SKIP"))));
		Text(Mid, H-116, 340, 25, bMate ? C::Friend : C::Enemy, HudName(TCHAR_TO_UTF8(*Killcam->GetKiller()), Killcam->GetKillerSlot()));
		Text(Mid, H-91, 300, 17, C::Ink, Killcam->GetCause() == FFieldKill::Knife ? "KNIFE" : FieldTuning::Label(Killcam->GetWeapon()));
		if (!Model.Announcement.empty()) Banner(Model.Announcement);
		return Killcam->GetAim() < .1f;
	}
	const auto* Watched = WatchedCombat(PC);
	if (Watched)
	{
		// The magazine is private to the teammate, so there is no ammo here.
		const auto* Mate = CastChecked<APawn>(Watched->GetOwner())->GetPlayerState<ASearchDestroyPlayerState>();
		RenderWatched(P, Width, Height, Scale,
			IsValid(Mate) ? HudName(TCHAR_TO_UTF8(*Mate->GetPlayerName()), Mate->Slot) : std::string(),
			State.IsKnifeRound() ? "KNIFE" : FieldTuning::Label(Watched->GetWeaponIndex()));
	}
	// Before the announcement, so that the hit that ends a round shows as well.
	if (const auto* Own = PC.GetPawn() ? PC.GetPawn()->FindComponentByClass<USearchDestroyCombat>() : nullptr)
		RenderHitMarker(P, Width/2, Height/2, Scale, Own->GetHitFeedback(), Own->IsHitKill());
	const auto* Local = PC.GetPlayerState<ASearchDestroyPlayerState>();
	const auto View = State.Snapshot();
	const bool bWarmUp = View.Phase == EMatchPhase::WarmUp;
	const bool bKnife = View.Phase == EMatchPhase::Knife;
	if (!Model.Announcement.empty())
	{
		Banner(Model.Announcement);
		if (!bWarmUp) return false;
	}
	const APawn* Pawn = PC.GetPawn();
	const auto Alive = [&](const ASearchDestroyPlayerState* Player)
	{
		return IsValid(Player) && Player->Slot && Player->Slot <= View.Players.size() &&
			View.Players[Player->Slot - 1].bAlive;
	};
	const bool bSearch = State.Mode == EFieldMode::SearchDestroy;
	const bool bFree = State.Mode == EFieldMode::FreeForAll;
	if (!IsFighting(View.Phase)) return false;
	if (!IsValid(Pawn) || !Alive(Local))
	{
		// Someone who watches a demo has no seat.
		if (IsValid(Local) && !bWarmUp) Banner(bSearch ? "OUT   /   WAIT FOR NEXT ROUND" : "RESPAWNING");
		return Watched && Watched->GetAim() < .1f;
	}

	const bool bAttacking = Local->IsBlue() == (View.Attackers == ETeam::Blue);
	const auto* Thrown = Pawn->FindComponentByClass<UFieldGrenadeComponent>();
	const auto* Weapon = Pawn->FindComponentByClass<USearchDestroyCombat>();
	if (Weapon)
	{
		FHudGear Gear;
		Gear.Weapon = FieldTuning::Label(Weapon->GetWeaponIndex());
		Gear.Ammo = Weapon->GetAmmo();
		Gear.Capacity = FieldTuning::Spec(Weapon->GetWeaponIndex(), State.bProMod).Capacity;
		Gear.Reserve = Weapon->GetReserve();
		if (Weapon->IsReloading()) Gear.Note = "RELOADING";
		else if (!Gear.Ammo)
		{
			const FString Key = bGamepad ? TEXT("RB") : Keys.KeyLabel(Keys.KeyForAction(EKeys::R));
			Gear.Note = Gear.Reserve ? TCHAR_TO_UTF8(*(Key + TEXT("   RELOAD"))) : "EMPTY";
			Gear.bWarning = true;
		}
		AddGrenades(Gear, Thrown, Keys);
		// The sidearm in hand has no use, so its rounds stay out of sight.
		if (bKnife) Ink.Right(W - 28, H - 63, 190, 22, C::Ink, "KNIFE");
		else RenderGear(P, Width, Height, Scale, Gear);
	}

	// World-space labels would otherwise track opponents through the flash.
	if (Thrown && Thrown->GetFlashAlpha() > .02f) return false;
	FVector Eye;
	FRotator Look;
	PC.GetPlayerViewPoint(Eye, Look);
	const float Lens = Weapon ? ScopeRadius(Weapon->GetWeaponIndex(), Weapon->GetAim(), Width, Height) / Scale : 0.f;
	const auto Project = [&](const FVector& Point, FVector2D& Screen)
	{
		if (!PC.ProjectWorldLocationToScreen(Point, Screen, true)) return false;
		Screen /= Scale;
		// Never reveal players or the dropped case through the opaque mask.
		if (Lens > 0) return (Screen - FVector2D(Mid, H/2)).SizeSquared() < Lens*Lens;
		return Screen.X > 0 && Screen.X < W && Screen.Y > 0 && Screen.Y < H;
	};
	const auto Visible = [&](const FVector& Point, const AActor* Ignore = nullptr)
	{
		FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldRecognition), true, Pawn);
		if (Ignore) Query.AddIgnoredActor(Ignore);
		return !State.GetWorld()->LineTraceTestByChannel(Eye, Point, ECC_Visibility, Query) &&
			!FieldSmoke::Hides(*State.GetWorld(), Eye, Point);
	};

	if (bKnife && View.RemainingMs + 6000 > FMatchRules::RoundMs) Banner("KNIVES ONLY   /   WINNERS PICK THEIR SIDE", C::Signal);
	if (bSearch && !bWarmUp && !bKnife)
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
			Text(X,Y,106,18,bPlanted ? C::Final : C::Signal,Label);
		}
		if (State.bDropped)
		{
			const FVector Anchor = State.CaseLocation + FVector(0,0,35);
			FVector2D Pos;
			if (Project(Anchor, Pos) && Visible(Anchor))
			{
				Text(Pos.X,Pos.Y,58,17,C::Signal,"CASE");
			}
		}

		const FString Use = bGamepad ? TEXT("X") : Keys.KeyLabel(Keys.KeyForAction(EKeys::F));
		FString Prompt;
		if (Local->bHolding)
		{
			Prompt = FString::Printf(TEXT("%s    /    RELEASE  %s  TO CANCEL"),
				Local->bCarrier ? TEXT("PLANTING") : TEXT("DEFUSING"), *Use);
			const float Progress = Local->HoldProgress();
			Box(Mid-192,H-128,384,5,0xA0060A0D);
			if (Progress > 0) Box(Mid-192,H-128,384*Progress,5,C::Signal);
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
		if (!Prompt.IsEmpty()) Banner(TCHAR_TO_UTF8(*Prompt), C::Signal);
	}

	// Never cache a visibility result across frames. Both torso and head must
	// be unobstructed. A plus or cross and explicit role work without color.
	// Teammates always carry their name. An opponent is named only under the
	// crosshair, so a label never points out someone the player has not found.
	const auto Aimed = [&](const ACharacter& Target)
	{
		const auto* Capsule = Target.GetCapsuleComponent();
		const FVector Half(0, 0, Capsule->GetScaledCapsuleHalfHeight());
		FVector OnView, OnTarget;
		FMath::SegmentDistToSegmentSafe(Eye, Eye + Look.Vector() * 30000., Target.GetActorLocation() - Half,
			Target.GetActorLocation() + Half, OnView, OnTarget);
		return FVector::DistSquared(OnView, OnTarget) < FMath::Square(Capsule->GetScaledCapsuleRadius());
	};
	for (const APlayerState* Player : State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Player);
		if (Other == Local || !Alive(Other)) continue;
		const auto* Target = Cast<ACharacter>(Other->GetPawn());
		if (!IsValid(Target) || Target == Pawn || Target->IsHidden()) continue;
		const bool bAlly = !bFree && Local->IsBlue() == Other->IsBlue();
		if (!bAlly && !Aimed(*Target)) continue;
		const FVector Torso = Target->GetActorLocation();
		const FVector Head = Torso + FVector(0,0,Target->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * .75);
		FVector2D Pos;
		if (!Project(Head, Pos) || !Visible(Torso, Target) || !Visible(Head, Target)) continue;
		const unsigned Tint = bAlly ? C::Friend : C::Enemy;
		const float X = Pos.X, Y = Pos.Y - 27;
		const auto Name = HudName(TCHAR_TO_UTF8(*Other->GetPlayerName()), Other->Slot);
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
		Text(X+34,Y,108,15,Tint,Name);
	}
	return Weapon && Weapon->GetAim() < .1f && !Local->bHolding;
}
}
