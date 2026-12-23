#include "Audio/Footsteps.h"

#include "CallOfProModCharacter.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldHealthComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "Materials/MaterialInterface.h"
#include "Movement/ClassicMovementComponent.h"

namespace ProMod::FieldAudio
{
const TCHAR* StepSurface(const FHitResult& Hit)
{
	const auto* Component = Hit.GetComponent();
	if (!Component) return TEXT("Concrete");

	// The current maps have named materials but no physical surface table.
	// A simple box on a multi-material mesh has no meaningful material slot zero.
	int32 Section = INDEX_NONE;
	const auto* Material = Hit.FaceIndex >= 0 ? Component->GetMaterialFromCollisionFaceIndex(Hit.FaceIndex, Section)
		: Component->GetNumMaterials() == 1 ? Component->GetMaterial(0) : nullptr;
	const auto* Static = Cast<UStaticMeshComponent>(Component);
	const FName Mesh = Static && Static->GetStaticMesh() ? Static->GetStaticMesh()->GetFName() : NAME_None;
	// The court is a sand floor, although its material is called M_ground.
	const bool bSandFloor = Hit.ImpactNormal.Z > .5 && (Mesh == TEXT("SM_Court") || Mesh == TEXT("SM_SandBasket"));
	if (Material)
	{
		using FieldImpacts::EFinish;
		const FString Name = Material->GetName();
		if (Name.Contains(TEXT("snow"))) return TEXT("Snow");
		if (Name.Contains(TEXT("gravel")) || Name.Contains(TEXT("rubble"))) return TEXT("Gravel");
		switch (FieldImpacts::Finish(Name, Mesh.ToString(), Hit.ImpactNormal.Z))
		{
		case EFinish::Wood: return TEXT("Wood");
		case EFinish::Metal: return TEXT("Metal");
		case EFinish::Earth: return bSandFloor || Name.Contains(TEXT("sand")) ? TEXT("Sand") : TEXT("Dirt");
		case EFinish::Stone: return TEXT("Concrete");
		default: break;
		}
	}

	// Only footfalls can use the movement floor's simple collision as a fallback.
	if (Mesh.IsNone()) return TEXT("Concrete");
	static const TSet<FName> Wood{
		TEXT("SM_PineStep"), TEXT("SM_CoveredPallet"), TEXT("SM_PineCrate"), TEXT("SM_FreightBox"), TEXT("SM_Pallets")};
	static const TSet<FName> Metal{
		TEXT("SM_Tail"), TEXT("SM_Nose"), TEXT("SM_Dumpster"), TEXT("SM_GoldSedan"), TEXT("SM_GreenSedan"),
		TEXT("SM_RedSedan"), TEXT("SM_BurntWreck"), TEXT("SM_GreenWreck"), TEXT("SM_BlueDrum"), TEXT("SM_WhiteDrum"),
		TEXT("SM_TallCage"), TEXT("SM_WireCage"), TEXT("SM_SlattedCage"), TEXT("SM_CoveredCage"), TEXT("SM_DrapedStack"),
		TEXT("SM_OpenBin"), TEXT("SM_CoveredBin"), TEXT("SM_SteelBin"), TEXT("SM_SteelSkip")};
	if (Wood.Contains(Mesh)) return TEXT("Wood");
	if (Metal.Contains(Mesh)) return TEXT("Metal");
	if (bSandFloor) return TEXT("Sand");
	return TEXT("Concrete");
}

namespace
{
// A foot takes every other rung.
constexpr double RungCm = 62.;
// Falls hurt from this height.
constexpr double HardDropCm = 355.6;

void Contact(ACallOfProModCharacter& Pawn, FVector Feet, const TCHAR* Action, EProfile Profile, FFootsteps::FEmit Emit)
{
	// Resolve the face only on a real contact. Keep a little clearance for the occlusion ray.
	FCollisionQueryParams Params(SCENE_QUERY_STAT(Footstep), true, &Pawn);
	Params.bReturnFaceIndex = true;
	FHitResult Hit;
	const bool bHit = Pawn.GetWorld()->LineTraceSingleByChannel(Hit, Feet + FVector(0,0,20),
		Feet - FVector(0,0,40), ECC_Pawn, Params);
	const TCHAR* Surface = StepSurface(bHit ? Hit : Pawn.GetClassicMovement()->CurrentFloor.HitResult);
	Emit(Pawn, FString::Printf(TEXT("Movement.%s.%s"), Surface, Action), Profile, Feet + FVector(0,0,6));
}
}

void FFootsteps::Update(UWorld& World, float DeltaTime, FEmit Emit)
{
	if (World.GetNetMode() == NM_DedicatedServer || !FMath::IsFinite(DeltaTime) || DeltaTime <= 0.f || DeltaTime > .25f)
	{
		Reset();
		return;
	}

	auto Observe = [&](ACallOfProModCharacter& Pawn)
	{
		if (!Pawn.HasActorBegunPlay() || Pawn.IsHidden() || !Pawn.GetActorEnableCollision()) return;
		const auto& Move = *Pawn.GetClassicMovement();
		if (!Move.bUseClassicMovement || !Move.IsActive() ||
			(!Move.IsMovingOnGround() && !Move.IsFalling() && !Move.IsClimbing() && !Move.IsMantling())) return;
		const auto* Health = Pawn.FindComponentByClass<UFieldHealthComponent>();
		if (Health && !Health->IsAlive()) return;

		FTrack& Track = Tracks.FindOrAdd(&Pawn);
		const FVector Feet = Move.GetActorFeetLocation();
		if (Move.IsMantling())
		{
			// Hands on the edge, then the body over it. The end of the climb sounds like a landing.
			// A climb that was already going when the player came into view starts silently.
			if (!Track.bMantling)
			{
				Track.bOverEdge = !Track.bGrounded && Track.AirSeconds == 0.f;
				if (!Track.bOverEdge) Emit(Pawn, TEXT("Movement.Climb.Grab"), EProfile::Step, Feet + FVector(0,0,6));
			}
			else if (!Track.bOverEdge && Feet.Z >= Move.GetMantleEdge() - 2.)
			{
				Track.bOverEdge = true;
				Emit(Pawn, TEXT("Movement.Climb.Over"), EProfile::Step, Feet + FVector(0,0,6));
			}
			Track.bObserved = true;
			Track.bMantling = true;
			Track.bGrounded = Track.bClimbing = false;
			Track.AirSeconds = .12f;
			Track.Feet = Feet;
			Track.Top = Feet.Z;
			return;
		}
		Track.bMantling = false;
		const FVector Previous = Track.Feet;
		const FVector Delta = Feet - Previous;
		const bool bClimbing = Move.IsClimbing();
		const bool bGrounded = Move.IsMovingOnGround() || bClimbing;
		const bool bWasGrounded = Track.bGrounded;
		const bool bNew = !bWasGrounded && Track.AirSeconds == 0.f;
		// New listeners, spawn drops and discontinuities must first establish ground.
		if (bNew || Delta.SizeSquared() > FMath::Square(1000.f * FMath::Max(.15f, DeltaTime)))
		{
			Track = FTrack{};
			Track.bObserved = true;
			Track.bGrounded = bGrounded;
			Track.bClimbing = bClimbing;
			Track.Feet = Feet;
			Track.Top = Feet.Z;
			return;
		}
		Track.bObserved = true;
		Track.bGrounded = bGrounded;
		Track.Feet = Feet;
		const bool bMounts = bClimbing && !Track.bClimbing;
		Track.bClimbing = bClimbing;
		if (bClimbing)
		{
			// Hands and feet on the rungs, up and down alike. Hanging still is silent.
			Track.AirSeconds = Track.PendingSeconds = Track.Phase = 0.f;
			Track.Rung = bMounts ? 0. : Track.Rung + FMath::Abs(Delta.Z);
			if (bMounts) Emit(Pawn, TEXT("Movement.Ladder.Mount"), EProfile::Step, Feet + FVector(0,0,6));
			else if (Track.Rung >= RungCm)
			{
				Track.Rung = FMath::Fmod(Track.Rung, RungCm);
				Emit(Pawn, TEXT("Movement.Ladder.Rung"), EProfile::Step, Feet + FVector(0,0,6));
			}
			return;
		}
		if (bGrounded) Track.Top = FMath::Max(Track.Top, Feet.Z);
		else Track.Top = bWasGrounded ? FMath::Max(Previous.Z, Feet.Z) : FMath::Max(Track.Top, Feet.Z);
		if (!bGrounded)
		{
			Track.AirSeconds += DeltaTime;
			if (bWasGrounded && Move.Velocity.Z > 100 && Delta.Z > 0)
				Contact(Pawn, Previous, TEXT("Jump"), EProfile::Step, Emit);
			return;
		}
		if (!bWasGrounded)
		{
			if (Track.AirSeconds >= .12f) Contact(Pawn, Feet, TEXT("Land"), EProfile::Heavy, Emit);
			if (Track.Top - Feet.Z >= HardDropCm)
				Emit(Pawn, TEXT("Movement.Body.HardLand"), EProfile::Heavy, Feet + FVector(0,0,6));
			Track.AirSeconds = Track.PendingSeconds = Track.Phase = 0.f;
			return;
		}

		// A listen host may see several frames between moves. Bound the observed
		// travel by elapsed time and velocity, ignoring backward corrections.
		const double Speed = Move.Velocity.Size2D();
		if (Speed < 2.)
		{
			Track.PendingSeconds = 0.f;
			return;
		}
		Track.PendingSeconds = FMath::Min(.15f, Track.PendingSeconds + DeltaTime);
		if (Delta.SizeSquared2D() < UE_SMALL_NUMBER) return;
		const double Travel = FMath::Min(Speed * Track.PendingSeconds, Delta | Move.Velocity.GetSafeNormal2D());
		Track.PendingSeconds = 0.f;
		if (Travel <= 0.) return;

		const bool bCrawl = Move.IsProne();
		const bool bSoft = Move.IsCrouching();
		const bool bSprint = !bSoft && Move.IsSprinting();
		const float Stride = bCrawl ? 62.f : bSoft ? 106.f : bSprint ? 695.f / 3.75f : 490.f / 3.f;
		Track.Phase += float(Travel) / Stride;
		if (Track.Phase < 1.f) return;
		Track.Phase = FMath::Frac(Track.Phase);
		if (bCrawl) Emit(Pawn, TEXT("Movement.Stance.Crawl"), EProfile::Soft, Feet + FVector(0,0,6));
		else if (bSoft) Contact(Pawn, Feet, TEXT("Soft"), EProfile::Soft, Emit);
		else if (bSprint) Contact(Pawn, Feet, TEXT("Sprint"), EProfile::Heavy, Emit);
		else Contact(Pawn, Feet, TEXT("Walk"), EProfile::Step, Emit);
	};

	if (World.GetNetMode() == NM_Standalone)
	{
		for (ACallOfProModCharacter* Pawn : TActorRange<ACallOfProModCharacter>(&World)) Observe(*Pawn);
	}
	else if (const auto* Game = World.GetGameState())
	{
		for (const APlayerState* State : Game->PlayerArray)
		{
			if (!IsValid(State) || State->IsInactive() || State->IsSpectator() || State->IsOnlyASpectator()) continue;
			auto* Pawn = State->GetPawn<ACallOfProModCharacter>();
			if (IsValid(Pawn) && Pawn->GetPlayerState() == State) Observe(*Pawn);
		}
	}
	for (auto It = Tracks.CreateIterator(); It; ++It)
	{
		if (!It.Value().bObserved) It.RemoveCurrent();
		else It.Value().bObserved = false;
	}
}
}
