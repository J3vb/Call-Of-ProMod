#include "Effects/Physics/FieldPhysics.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/Physics/FieldCorpse.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldView.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyState.h"
#include "Misc/App.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Replays/Killcam.h"

const FName UFieldPhysics::LooseTag(TEXT("FieldLoose"));

UFieldPhysics* UFieldPhysics::Find(const UObject* Context)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(Context, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (!World || World->bIsTearingDown || World->GetNetMode() == NM_DedicatedServer || !FApp::CanEverRender()) return nullptr;
	const auto* Game = World->GetGameState<ASearchDestroyGameState>();
	return Game && Game->bProMod ? nullptr : World->GetSubsystem<UFieldPhysics>();
}

bool UFieldPhysics::DoesSupportWorldType(EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UFieldPhysics::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UFieldPhysics, STATGROUP_Tickables);
}

void UFieldPhysics::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	if (World.GetNetMode() != NM_DedicatedServer) Gather();
}

void UFieldPhysics::Deinitialize()
{
	bActive = false;
	Things.Reset();
	Corpses.Reset();
	Shapes.Reset();
	Super::Deinitialize();
}

void UFieldPhysics::Gather()
{
	Things.Reset();
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		auto* Mesh = It->GetStaticMeshComponent();
		if (!It->ActorHasTag(LooseTag) || !Mesh || Mesh->Mobility != EComponentMobility::Movable) continue;
		FLoose& Thing = Things.AddDefaulted_GetRef();
		Thing.Mesh = Mesh;
		Thing.Home = Mesh->GetComponentTransform();
	}
}

int32 UFieldPhysics::GetRound() const
{
	const auto* Game = GetWorld()->GetGameState<ASearchDestroyGameState>();
	return Game ? Game->GetRound() : 0;
}

int32 UFieldPhysics::CountMoving() const
{
	int32 Count = 0;
	for (const FLoose& Thing : Things) Count += Thing.bMoving;
	return Count;
}

int32 UFieldPhysics::CountCorpses() const
{
	int32 Count = 0;
	for (const auto& Corpse : Corpses) Count += Corpse.IsValid();
	return Count;
}

bool UFieldPhysics::Drop(const UFieldView& Body, const FFieldDeath& Death)
{
	auto* Driver = Body.GetDriver();
	auto* Mesh = Driver ? Driver->GetSkeletalMeshAsset() : nullptr;
	if (!Mesh) return false;
	const FVector At = Driver->GetComponentLocation();
	const auto* PC = GetWorld()->GetFirstPlayerController();
	if (PC && PC->PlayerCameraManager &&
		FVector::DistSquared(PC->PlayerCameraManager->GetCameraLocation(), At) > FMath::Square(Range)) return false;
	Corpses.RemoveAll([](const auto& Corpse) { return !Corpse.IsValid(); });
	if (Corpses.Num() >= MaxCorpses)
	{
		const int32 Oldest = Corpses.IndexOfByPredicate([](const auto& Corpse) { return !Corpse->IsMoving(); });
		if (Oldest == INDEX_NONE) return false;
		Corpses[Oldest]->Destroy();
		Corpses.RemoveAt(Oldest);
	}
	auto& Shape = Shapes.FindOrAdd(Mesh);
	if (!Shape) Shape = FieldCorpse::Build(*Mesh, *this);
	if (!Shape) return false;

	FVector Push = Death.Away.GetSafeNormal2D() * 190.;
	if (GetWorld()->GetTimeSeconds() - LastBlastAt < .5)
	{
		const FVector Thrown = FieldCorpse::Shove(LastBlast, At + FVector(0, 0, 90), 700., 650.);
		if (!Thrown.IsZero()) Push = Thrown;
	}
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	auto* Corpse = GetWorld()->SpawnActor<AFieldCorpse>(Params);
	if (!Corpse) return false;
	if (!Corpse->Begin(Body, *Shape, Death.Speed, Push, Death.bOwn))
	{
		Corpse->Destroy();
		return false;
	}
	Corpses.Add(Corpse);
	if (!bActive) Round = GetRound();
	bActive = true;
	return true;
}

void UFieldPhysics::Shot(const FVector& From, const FVector& To)
{
	const FVector Way = (To - From).GetSafeNormal();
	if (Way.IsZero()) return;
	for (FLoose& Thing : Things)
	{
		const auto* Mesh = Thing.Mesh.Get();
		if (!Mesh) continue;
		const FVector Centre = Mesh->Bounds.Origin;
		if (FMath::PointDistToSegment(Centre, From, To) < 6.)
		{
			Kick(Thing, Way * 430. + FVector(0, 0, 190));
		}
		else if (FVector::DistSquared(Centre, To) < FMath::Square(30.))
		{
			// A hit right beside it makes it hop.
			Kick(Thing, (Centre - To).GetSafeNormal2D() * 60. + FVector(0, 0, 110));
		}
	}
}

void UFieldPhysics::Blast(const FVector& At)
{
	LastBlast = At;
	LastBlastAt = GetWorld()->GetTimeSeconds();
	for (const auto& Corpse : Corpses) if (Corpse.IsValid()) Corpse->Shove(At);

	constexpr double Reach = 500.;
	TArray<TPair<double, FLoose*>> Near;
	for (FLoose& Thing : Things)
	{
		const auto* Mesh = Thing.Mesh.Get();
		const double Distance = Mesh ? FVector::Dist(Mesh->Bounds.Origin, At) : Reach;
		if (Distance < Reach) Near.Emplace(Distance, &Thing);
	}
	Near.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; });
	FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldPhysicsBlast), false);
	for (int32 I = 0; I < FMath::Min(Near.Num(), MaxLoose); ++I)
	{
		FLoose& Thing = *Near[I].Value;
		const FVector Centre = Thing.Mesh->Bounds.Origin;
		if (GetWorld()->LineTraceTestByChannel(At + FVector(0, 0, 25), Centre, ECC_Visibility, Query)) continue;
		Kick(Thing, FieldCorpse::Shove(At, Centre, Reach, 1000.));
	}
}

void UFieldPhysics::Kick(FLoose& Thing, const FVector& Speed)
{
	auto* Mesh = Thing.Mesh.Get();
	// A can that flies off would tell somebody who watches a killcam where the fight is now.
	if (!Mesh || UKillcam::Showing(this)) return;
	const double Now = GetWorld()->GetTimeSeconds();
	if (!Thing.bMoving)
	{
		if (CountMoving() >= MaxLoose)
		{
			FLoose* Oldest = nullptr;
			for (FLoose& Other : Things)
			{
				if (Other.bMoving && (!Oldest || Other.MovedAt < Oldest->MovedAt)) Oldest = &Other;
			}
			// One that just started may still be in the air.
			if (!Oldest || Now - Oldest->MovedAt < 2.) return;
			Rest(*Oldest);
		}
		FieldCorpse::Loosen(*Mesh);
		Mesh->SetMassOverrideInKg(NAME_None, .3f);
		Mesh->SetAngularDamping(.8f);
		Mesh->SetSimulatePhysics(true);
	}
	Mesh->SetPhysicsLinearVelocity(Speed);
	// It tumbles forward over the way it goes.
	Mesh->SetPhysicsAngularVelocityInDegrees((FVector::UpVector ^ Speed.GetSafeNormal2D()) * Speed.Size() * 2.2);
	Thing.MovedAt = Now;
	Thing.bMoving = Thing.bAway = true;
	if (!bActive) Round = GetRound();
	bActive = true;
}

void UFieldPhysics::Rest(FLoose& Thing)
{
	Thing.bMoving = false;
	auto* Mesh = Thing.Mesh.Get();
	if (!Mesh) return;
	Mesh->SetSimulatePhysics(false);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void UFieldPhysics::Reset()
{
	for (FLoose& Thing : Things)
	{
		if (!Thing.bAway) continue;
		Rest(Thing);
		if (auto* Mesh = Thing.Mesh.Get()) Mesh->SetWorldTransform(Thing.Home, false, nullptr, ETeleportType::ResetPhysics);
		Thing.bAway = false;
	}
	for (const auto& Corpse : Corpses) if (Corpse.IsValid()) Corpse->Destroy();
	Corpses.Reset();
	bActive = false;
}

void UFieldPhysics::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (GetRound() != Round)
	{
		Reset();
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	for (FLoose& Thing : Things)
	{
		if (!Thing.bMoving) continue;
		auto* Mesh = Thing.Mesh.Get();
		const double Age = Now - Thing.MovedAt;
		if (!Mesh || Age > 6. || (Age > .3 && !Mesh->IsAnyRigidBodyAwake())) Rest(Thing);
	}
}
