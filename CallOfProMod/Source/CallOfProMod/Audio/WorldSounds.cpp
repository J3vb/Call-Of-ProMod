#include "Audio/WorldSounds.h"

#include "CallOfProModCharacter.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyCombat.h"
#include "Movement/ClassicMovementComponent.h"

namespace ProMod::FieldAudio
{
namespace
{
	// The body reaches the ground this long after the last hit.
	constexpr double FallSeconds = .5;
	constexpr double GearPause = 1.;
	constexpr double PassRadius = 400.;
	// Closer than this the bullet hit the listener, and the damage cue tells it.
	constexpr double HitRadius = 35.;
	// Next to the muzzle the shot itself covers the bullet.
	constexpr double MuzzleGap = 500.;

	bool HasAny(const FString& Name, std::initializer_list<const TCHAR*> Words)
	{
		for (const TCHAR* Word : Words) if (Name.Contains(Word)) return true;
		return false;
	}

	bool InSight(const UWorld& World, FVector Ear, const APawn& Pawn)
	{
		FCollisionResponseParams Responses;
		Responses.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(BodyHitSound), false, &Pawn);
		return !World.LineTraceTestByChannel(Ear, Pawn.GetPawnViewLocation(), ECC_Visibility, Query, Responses) ||
			!World.LineTraceTestByChannel(Ear, Pawn.GetActorLocation(), ECC_Visibility, Query, Responses);
	}
}

const TCHAR* ImpactFamily(const FString& Material, FieldImpacts::EFinish Finish)
{
	using FieldImpacts::EFinish;
	if (Material.Contains(TEXT("glass")) || Material.EndsWith(TEXT("_pane"))) return TEXT("Environment.Glass.Impact");
	if (HasAny(Material, {TEXT("tarp"), TEXT("cloth"), TEXT("canvas"), TEXT("fabric"), TEXT("leather"), TEXT("burlap"),
		TEXT("sandbag"), TEXT("leaf"), TEXT("frond"), TEXT("foliage")})) return TEXT("Environment.Fabric.Impact");
	if (Material.Contains(TEXT("snow"))) return TEXT("Environment.Snow.Impact");
	switch (Finish)
	{
	case EFinish::Wood: return TEXT("Environment.Wood.Impact");
	case EFinish::Metal: return TEXT("Environment.Metal.Impact");
	case EFinish::Earth: return TEXT("Environment.Sand.Impact");
	default: return TEXT("Environment.Stone.Impact");
	}
}

bool PassesBy(FVector Eye, FVector End, FVector Ear, FVector& Point)
{
	if (Eye.ContainsNaN() || End.ContainsNaN() || Ear.ContainsNaN()) return false;
	Point = FMath::ClosestPointOnSegment(Ear, Eye, End);
	const double Miss = FVector::Dist(Point, Ear);
	// A bullet that stops short of the listener never passes. Its impact is heard instead.
	return Miss > HitRadius && Miss < PassRadius && FVector::Dist(Eye, Point) > MuzzleGap &&
		FVector::DistSquared(Point, End) > 1.;
}

void FWorldSounds::Reset()
{
	Tracks.Reset();
	NextDetail = -1.;
	bFlashed = false;
}

void FWorldSounds::Update(UWorld& World, APlayerController& Listener, bool bDetails, FEmit Emit)
{
	const double Now = World.GetTimeSeconds();
	const APawn* Own = Listener.GetPawn();
	FVector Ear, Front, Right;
	Listener.GetAudioListenerPosition(Ear, Front, Right);

	for (ACallOfProModCharacter* Pawn : TActorRange<ACallOfProModCharacter>(&World)) Observe(*Pawn, Own, Ear, Now, Emit);
	for (auto It = Tracks.CreateIterator(); It; ++It)
	{
		if (!It.Value().bObserved) It.RemoveCurrent();
		else It.Value().bObserved = false;
	}

	const auto* Kit = Own ? Own->FindComponentByClass<UFieldGrenadeComponent>() : nullptr;
	const float Flash = Kit ? Kit->GetFlashAlpha() : 0.f;
	if (!bFlashed && Flash > .6f)
	{
		bFlashed = true;
		Emit(TEXT("Environment.Flash.Ringing"), EProfile::Soft, Ear, Own);
	}
	else if (Flash < .2f) bFlashed = false;

	if (!bDetails || Detail.IsEmpty())
	{
		NextDetail = -1.;
		return;
	}
	if (NextDetail < 0.) NextDetail = Now + FMath::FRandRange(5., 12.);
	if (Now < NextDetail) return;
	NextDetail = Now + FMath::FRandRange(8., 20.);
	const FVector Side = FRotator(0., FMath::FRandRange(0., 360.), 0.).Vector();
	Emit(Detail, EProfile::Ambience, Ear + Side * FMath::FRandRange(1500., 2500.) + FVector(0, 0, 400), nullptr);
}

void FWorldSounds::Observe(ACallOfProModCharacter& Pawn, const APawn* Own, FVector Ear, double Now, FEmit Emit)
{
	const auto& Move = *Pawn.GetClassicMovement();
	if (!Pawn.HasActorBegunPlay() || Pawn.IsHidden() || !Move.bUseClassicMovement) return;
	const auto* Combat = Pawn.FindComponentByClass<USearchDestroyCombat>();
	const EStance Stance = Move.IsProne() ? EStance::Prone : Move.IsCrouching() ? EStance::Crouch : EStance::Stand;
	const bool bSprinting = Stance == EStance::Stand && Move.IsMovingOnGround() && Move.IsSprinting();
	const bool bEliminated = Combat && Combat->IsEliminated();
	const double WoundAt = Combat ? Combat->GetWoundAt() : -1.;

	// Whatever a pawn was doing when it was first seen started earlier and stays silent.
	FTrack* Known = Tracks.Find(&Pawn);
	FTrack& Track = Known ? *Known : Tracks.Add(&Pawn);
	const FTrack Previous = Track;
	Track.bObserved = true;
	Track.Stance = Stance;
	Track.bSprinting = bSprinting;
	Track.bEliminated = bEliminated;
	Track.WoundAt = WoundAt;
	if (!Known) return;

	const bool bOwn = &Pawn == Own;
	const FVector Feet = Move.GetActorFeetLocation() + FVector(0, 0, 6);
	// Without a line of sight this would tell the shooter about a hit through cover.
	if (WoundAt > Previous.WoundAt && !bOwn && InSight(*Pawn.GetWorld(), Ear, Pawn))
	{
		Emit(TEXT("Movement.Body.Hit"), EProfile::Body, Pawn.GetActorLocation(), &Pawn);
	}
	if (bEliminated)
	{
		if (!Previous.bEliminated) Track.FallAt = Now + FallSeconds;
		else if (Track.FallAt >= 0. && Now >= Track.FallAt)
		{
			Track.FallAt = -1.;
			Emit(TEXT("Movement.Body.Fall"), EProfile::Body, Feet, &Pawn);
		}
		return;
	}
	if (Stance != Previous.Stance)
	{
		Emit(Stance == EStance::Prone ? TEXT("Movement.Stance.Prone") : Stance > Previous.Stance ?
			TEXT("Movement.Stance.Crouch") : TEXT("Movement.Stance.Rise"), EProfile::Soft, Feet, &Pawn);
	}
	else if (bSprinting && !Previous.bSprinting && Now >= Track.GearAt)
	{
		Track.GearAt = Now + GearPause;
		Emit(TEXT("Movement.Gear.Shift"), EProfile::Soft, Pawn.GetActorLocation(), &Pawn);
	}
}
}
