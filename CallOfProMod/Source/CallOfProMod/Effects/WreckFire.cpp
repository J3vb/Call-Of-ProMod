#include "Effects/WreckFire.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "UObject/ConstructorHelpers.h"

namespace WreckFire
{
	// Low fires stay under a metre. The tall ones stand on the wreck, above the heads of players, or inside the closed nose.
	// Those on top hug the mast and the fin, so most of each flame has metal behind it instead of a sight line.
	static const FFlame FlameList[] = {
		{{8.5, -.95, 3.35}, 2.f, 2.3f, 3.1f, 14.f, 0.f}, // Fin, port side. The metal is pale, so its light is weak
		{{8.5, .9, 3.35}, 1.5f, 1.6f, 7.7f, 0.f, 0.f}, // Fin, starboard side
		{{-4.05, -.72, 2.55}, 1.8f, 1.7f, 11.3f, 16.f, 0.f}, // Mast on the nose, port side
		{{-4.38, 1.1, 2.25}, 1.6f, 1.5f, 41.9f, 0.f, 0.f}, // Mast, starboard side
		{{-5.41, .06, 2.39}, 1.6f, 1.7f, 37.3f, 0.f, 0.f}, // Mast, above the windscreen
		{{-2.83, .4, 2.51}, 1.1f, .9f, 53.1f, 0.f, 0.f}, // Air scoop behind the mast
		{{-4.63, -.14, .66}, 1.5f, 1.6f, 17.9f, 22.f, .8f}, // Cockpit
		{{5.9, -1.25, .58}, .8f, .75f, 23.5f, 7.f, 0.f}, // Bench in the hold
		{{-3.78, -2.98, .05}, 1.1f, .75f, 29.1f, 12.f, -5.f} // Coals on the street, where somebody can lie in the fire
	};
	static const FSmoke SmokeList[] = {
		{{8.2, -.6, 4.5}, 16.f, 16.f, 5.3f, 4.9f},
		{{-3.7, .2, 3.5}, 14.f, 13.f, 13.1f, 5.9f}
	};
	/** Lean of the smoke for every metre it rises, in the axes of the world. */
	static const FLinearColor Wind(.35f, .18f, 0.f, 0.f);

	TConstArrayView<FFlame> Flames() { return FlameList; }
	TConstArrayView<FSmoke> Columns() { return SmokeList; }

	float Flicker(double Time, float Seed)
	{
		const float Slow = FMath::PerlinNoise1D(float(Time * 2.7) + Seed);
		const float Fast = FMath::PerlinNoise1D(float(Time * 9.3) + Seed * 3.f);
		return FMath::Clamp(.82f + .2f * Slow + .16f * Fast, .6f, 1.f);
	}

	/** Loads each material once. A checkout without them compiles and keeps the old still flames. */
	template<int32 Number>
	static UMaterialInterface* FindLook(const TCHAR* Name)
	{
		static const FString Path = FString(TEXT("/Game/ProMod/Weapons/Field/Fire/")) + Name;
		static const bool bExists = FPackageName::DoesPackageExist(Path);
		if (!bExists) return nullptr;
		static ConstructorHelpers::FObjectFinder<UMaterialInterface> Found(*Path);
		return Found.Object;
	}

	static bool Shows(const AStaticMeshActor& Actor, const TCHAR* Mesh)
	{
		const UStaticMesh* Model = Actor.GetStaticMeshComponent()->GetStaticMesh();
		return Model && Model->GetPathName().StartsWith(FString(TEXT("/Game/ProMod/Maps/Crash/Meshes/")) + Mesh + TEXT("."));
	}
}

AWreckFire::AWreckFire()
{
	bReplicates = false;
	// A jump in a demo destroys every actor that is not in the map file, except these.
	bReplayRewindable = true;
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 1.f / 40.f;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	FlameMaterial = WreckFire::FindLook<0>(TEXT("M_WreckFlame"));
	SmokeMaterial = WreckFire::FindLook<1>(TEXT("M_WreckSmoke"));
	CoalMaterial = WreckFire::FindLook<2>(TEXT("M_WreckCoal"));
}

UStaticMeshComponent* AWreckFire::AddCube(UMaterialInterface* Material, const FVector& Foot, float Width, float Height, float Seed, int32 Order)
{
	auto* Cube = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
	Cube->SetupAttachment(GetRootComponent());
	Cube->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Cube->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Cube->SetGenerateOverlapEvents(false);
	Cube->SetCanEverAffectNavigation(false);
	Cube->SetCastShadow(false);
	Cube->SetReceivesDecals(false);
	Cube->SetVisibleInRayTracing(false);
	Cube->SetTranslucentSortPriority(Order);
	Cube->SetWorldTransform(FTransform(FQuat::Identity, Foot + FVector(0, 0, Height * 50.), FVector(Width, Width, Height)));
	auto* Look = Cube->CreateDynamicMaterialInstance(0, Material);
	Look->SetVectorParameterValue(TEXT("Metre"), FLinearColor(Width / 100.f, Width / 100.f, Height / 100.f, 0.f));
	Look->SetScalarParameterValue(TEXT("Seed"), Seed);
	Cube->RegisterComponent();
	return Cube;
}

void AWreckFire::Light(const FTransform& Wreck)
{
	Heart = Wreck.TransformPosition(WreckFire::ToMesh(WreckFire::Heart));
	if (!IsReady() || !Lights.IsEmpty()) return;
#if WITH_EDITOR
	// In PIE an unfinished shader would draw an opaque fallback.
	if (FApp::CanEverRender())
	{
		for (UMaterialInterface* Material : { FlameMaterial.Get(), SmokeMaterial.Get(), CoalMaterial.Get() }) Material->EnsureIsComplete();
	}
#endif
	// Behind the frag burst at 90 and the smoke grenade at 100.
	for (const auto& Column : WreckFire::Columns())
	{
		const FVector Foot = Wreck.TransformPosition(WreckFire::ToMesh(Column.Foot));
		auto* Cube = AddCube(SmokeMaterial, Foot, Column.Width, Column.Height, Column.Seed, 70);
		auto* Look = CastChecked<UMaterialInstanceDynamic>(Cube->GetMaterial(0));
		Look->SetVectorParameterValue(TEXT("Wind"), WreckFire::Wind);
		Look->SetScalarParameterValue(TEXT("Roof"), Column.Roof);
	}
	for (const auto& Flame : WreckFire::Flames())
	{
		const FVector Foot = Wreck.TransformPosition(WreckFire::ToMesh(Flame.Foot));
		auto* Look = CastChecked<UMaterialInstanceDynamic>(AddCube(FlameMaterial, Foot, Flame.Width, Flame.Height, Flame.Seed, 75)->GetMaterial(0));
		Look->SetScalarParameterValue(TEXT("Room"), Flame.Room);
		// Only low fires burn bright in front of the street. Behind the tall ones that would cut off at the foot of each wall.
		Look->SetScalarParameterValue(TEXT("Floor"), Flame.Foot.Z < 1. && Flame.Height < 1.f ? float(Flame.Foot.Z) : 100.f);
		if (Flame.Light <= 0.f) continue;
		auto* Glow = NewObject<UPointLightComponent>(this, NAME_None, RF_Transient);
		Glow->SetupAttachment(GetRootComponent());
		Glow->SetMobility(EComponentMobility::Movable);
		Glow->SetIntensityUnits(ELightUnits::Candelas);
		Glow->SetIntensity(Flame.Light * .8f);
		Glow->SetLightColor(FLinearColor(1.f, .5f, .18f));
		Glow->SetAttenuationRadius(650.f);
		Glow->SetSourceRadius(20.f);
		// No shadows, no bounces and no rays: a flickering light would redraw all of them the whole time.
		Glow->SetCastShadows(false);
		Glow->SetIndirectLightingIntensity(0.f);
		Glow->SetVolumetricScatteringIntensity(0.f);
		Glow->SetWorldLocation(Foot + FVector(0, 0, Flame.Height * 40.));
		Glow->RegisterComponent();
		Lights.Add(Glow);
		Sources.Add(&Flame);
	}
	// The coals of the model stay. Its still flames go.
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		if (!WreckFire::Shows(**It, TEXT("SM_Embers"))) continue;
		UStaticMeshComponent* Coals = It->GetStaticMeshComponent();
		for (const TCHAR* Slot : { TEXT("coal"), TEXT("glow") })
		{
			const int32 Index = Coals->GetMaterialIndex(Slot);
			if (Index != INDEX_NONE) Coals->SetMaterial(Index, CoalMaterial);
		}
	}
}

void AWreckFire::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Now = GetWorld()->GetTimeSeconds();
	for (int32 I = 0; I < Lights.Num(); ++I)
	{
		Lights[I]->SetIntensity(Sources[I]->Light * WreckFire::Flicker(Now, Sources[I]->Seed));
	}
}

bool UWreckFireStarter::DoesSupportWorldType(EWorldType::Type Type) const
{
	return Type == EWorldType::Game || Type == EWorldType::PIE;
}

void UWreckFireStarter::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	if (World.GetNetMode() == NM_DedicatedServer) return;
	for (TActorIterator<AStaticMeshActor> It(&World); It; ++It)
	{
		if (!WreckFire::Shows(**It, TEXT("SM_Tail"))) continue;
		FActorSpawnParameters Spawn;
		Spawn.ObjectFlags |= RF_Transient;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Fire = World.SpawnActor<AWreckFire>(FVector::ZeroVector, FRotator::ZeroRotator, Spawn);
		if (!Fire) return;
		Fire->Light(It->GetActorTransform());
		if (!Fire->IsReady()) UE_LOG(LogTemp, Warning, TEXT("The wreck does not burn without the materials of tools/art/field_fire.py"));
		return;
	}
}
