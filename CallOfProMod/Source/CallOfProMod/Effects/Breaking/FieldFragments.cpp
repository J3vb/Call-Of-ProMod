#include "Effects/Breaking/FieldFragments.h"

#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "Replays/Killcam.h"

namespace FieldFragments
{
	// Colour, seed and kind of surface, read by tools/art/field_breaking.py.
	constexpr int32 DataCount = 5;
	constexpr double Gravity = 980.;
	/** Seconds of the low hop after the first landing, and the part of the way that it adds. */
	constexpr float Hop = .24f;
	constexpr double Slide = .14;
	constexpr double HopHeight = 7.;
	constexpr float Shrink = .8f;

	struct FKind
	{
		const TCHAR* Mesh;
		const TCHAR* Look;
	};
	static const FKind Kinds[] = {
		{TEXT("/Engine/BasicShapes/Cube.Cube"), TEXT("/Game/ProMod/Weapons/Field/Breaking/M_FieldShard")},
		{TEXT("/Engine/BasicShapes/Cube.Cube"), TEXT("/Game/ProMod/Weapons/Field/Breaking/M_FieldBoard")},
		{TEXT("/Engine/BasicShapes/Cube.Cube"), TEXT("/Game/ProMod/Weapons/Field/Debris/M_FieldChip")},
		{TEXT("/Engine/BasicShapes/Sphere.Sphere"), TEXT("/Game/ProMod/Weapons/Field/Breaking/M_FieldBoard")}
	};
	static_assert(UE_ARRAY_COUNT(Kinds) == int32(EFieldFragment::Count));

	float Fall(const FFieldFragment& Piece)
	{
		const double Drop = FMath::Max(0., Piece.Start.Z - Piece.Land.Z);
		return float((Piece.Rise + FMath::Sqrt(FMath::Square(double(Piece.Rise)) + 2. * Gravity * Drop)) / Gravity);
	}

	float Settled(const FFieldFragment& Piece)
	{
		return Fall(Piece) + Hop;
	}

	FTransform At(const FFieldFragment& Piece)
	{
		const float Air = Fall(Piece);
		const float Age = FMath::Max(0.f, Piece.Age);
		const FVector Way = (Piece.Land - Piece.Start) * FVector(1, 1, 0);
		FVector Place;
		FQuat Turn;
		if (Age < Air)
		{
			Place = Piece.Start + Way * (Age / Air);
			Place.Z = Piece.Start.Z + Piece.Rise * Age - .5 * Gravity * Age * Age;
			Turn = FQuat(Piece.SpinAxis, Piece.Spin * Age) * Piece.Turn;
		}
		else
		{
			const float Part = FMath::Min(1.f, (Age - Air) / Hop);
			Place = Piece.Land + Way * (Slide * Part * (2.f - Part));
			Place.Z += HopHeight * 4. * Part * (1.f - Part) * FMath::Min(1., Air * 2.);
			Turn = FQuat::Slerp(FQuat(Piece.SpinAxis, Piece.Spin * Air) * Piece.Turn, Piece.Rest, FMath::Min(1.f, Part * 1.25f));
		}
		const float Scale = FMath::Clamp((Piece.Life - Piece.Age) / Shrink, 0.f, 1.f);
		return FTransform(Turn, Place, Piece.Size * (.01 * Scale));
	}
}

bool UFieldFragments::DoesSupportWorldType(EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UFieldFragments::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UFieldFragments, STATGROUP_Tickables);
}

void UFieldFragments::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	if (World.GetNetMode() == NM_DedicatedServer || !FApp::CanEverRender()) return;
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	Holder = World.SpawnActor<AActor>(Params);
	if (!Holder) return;
	// A jump in a demo removes other actors that this PC made itself.
	Holder->bReplayRewindable = true;
	for (int32 Kind = 0; Kind < int32(EFieldFragment::Count); ++Kind)
	{
		Fields.Add(nullptr);
		// A checkout without the generated materials plays without the pieces.
		if (!FPackageName::DoesPackageExist(FieldFragments::Kinds[Kind].Look)) continue;
		auto* Mesh = LoadObject<UStaticMesh>(nullptr, FieldFragments::Kinds[Kind].Mesh);
		auto* Material = LoadObject<UMaterialInterface>(nullptr, FieldFragments::Kinds[Kind].Look);
		if (!Mesh || !Material) continue;
#if WITH_EDITOR
		// In PIE an unfinished shader would draw an opaque fallback.
		Material->EnsureIsComplete();
#endif
		auto* Field = NewObject<UInstancedStaticMeshComponent>(Holder, NAME_None, RF_Transient);
		Field->SetMobility(EComponentMobility::Movable);
		Field->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Field->SetGenerateOverlapEvents(false);
		Field->SetCanEverAffectNavigation(false);
		Field->SetCastShadow(false);
		Field->SetReceivesDecals(false);
		Field->SetVisibleInRayTracing(false);
		Field->bAffectDynamicIndirectLighting = false;
		Field->bAffectDistanceFieldLighting = false;
		Field->SetStaticMesh(Mesh);
		Field->SetMaterial(0, Material);
		Field->SetNumCustomDataFloats(FieldFragments::DataCount);
		Field->SetTranslucentSortPriority(-2);
		Field->SetVisibility(false);
		Field->RegisterComponent();
		TArray<FTransform> Empty;
		Empty.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), FieldFragments::Limits[Kind]);
		Field->AddInstances(Empty, false, true);
		Fields[Kind] = Field;
	}
	const TCHAR* Scar = TEXT("/Game/ProMod/Weapons/Field/Breaking/M_FieldScar");
	if (FPackageName::DoesPackageExist(Scar)) ScarMaterial = LoadObject<UMaterialInterface>(nullptr, Scar);
#if WITH_EDITOR
	if (ScarMaterial) ScarMaterial->EnsureIsComplete();
#endif
}

void UFieldFragments::Deinitialize()
{
	bActive = false;
	Fields.Reset();
	Scars.Reset();
	ScarMaterial = nullptr;
	Holder = nullptr;
	Super::Deinitialize();
}

void UFieldFragments::Throw(EFieldFragment Kind, FFieldFragment Piece, const FVector& Way)
{
	const int32 Index = int32(Kind);
	if (!Fields.IsValidIndex(Index) || !Fields[Index]) return;
	const UWorld* World = GetWorld();
	const FCollisionObjectQueryParams Scenery(ECC_WorldStatic);
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldFragment), false);
	FVector Flat = Way * FVector(1, 1, 0);
	const double Reach = Flat.Size();
	FHitResult Hit;
	if (Reach > 1. && World->LineTraceSingleByObjectType(Hit, Piece.Start, Piece.Start + Flat * (1. + FieldFragments::Slide), Scenery, Query))
	{
		// Stop short of the wall, also after the slide.
		Flat *= FMath::Max(0., Hit.Distance - 4.) / (Reach * (1. + FieldFragments::Slide));
	}
	Piece.Land = Piece.Start + Flat;
	// From a little higher, because a piece can start on the very floor it lies on.
	if (!World->LineTraceSingleByObjectType(Hit, Piece.Land + FVector(0, 0, 6), Piece.Land - FVector(0, 0, 1200), Scenery, Query) ||
		Hit.bStartPenetrating) return;
	Piece.Land.Z = Hit.ImpactPoint.Z + (Kind == EFieldFragment::Ball ? Piece.Size.Z * .5 : FMath::Max(.3, Piece.Size.Z * .5));
	Piece.Start.Z = FMath::Max(Piece.Start.Z, Piece.Land.Z);
	Piece.Life = FMath::Max(Piece.Life, FieldFragments::Settled(Piece) + FieldFragments::Shrink);
	FPool& Pool = Pools[Index];
	if (Pool.Pieces.Num() < FieldFragments::Limits[Index]) Pool.Pieces.Add(Piece);
	else
	{
		Pool.Pieces[Pool.Next] = Piece;
		Pool.Next = (Pool.Next + 1) % Pool.Pieces.Num();
	}
	Pool.bDirty = true;
	bActive = true;
}

void UFieldFragments::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	bActive = false;
	for (int32 Kind = 0; Kind < Fields.Num(); ++Kind)
	{
		FPool& Pool = Pools[Kind];
		auto* Field = Fields[Kind].Get();
		if (!Field || Pool.Pieces.IsEmpty()) continue;
		const FFieldFragment* Anchor = nullptr;
		for (auto& Piece : Pool.Pieces)
		{
			// Pieces at rest cost nothing until they shrink away.
			const bool bWasMoving = Piece.IsLive() && (Piece.Age < FieldFragments::Settled(Piece) || Piece.Age > Piece.Life - FieldFragments::Shrink);
			Piece.Age += DeltaSeconds;
			Pool.bDirty |= bWasMoving || (Piece.IsLive() && Piece.Age > Piece.Life - FieldFragments::Shrink);
			if (Piece.IsLive()) Anchor = &Piece;
		}
		if (!Anchor)
		{
			Pool = FPool{};
			Field->SetVisibility(false);
			continue;
		}
		bActive = true;
		if (!Pool.bDirty) continue;
		Pool.bDirty = false;
		// Spare instances have no size. They wait beside a live one to keep the bounds small.
		TArray<FTransform> Frames;
		Frames.Init(FTransform(FQuat::Identity, Anchor->Start, FVector::ZeroVector), FieldFragments::Limits[Kind]);
		for (int32 I = 0; I < Pool.Pieces.Num(); ++I)
		{
			const auto& Piece = Pool.Pieces[I];
			if (!Piece.IsLive()) continue;
			Frames[I] = FieldFragments::At(Piece);
			const float Data[FieldFragments::DataCount] = { Piece.Color.R, Piece.Color.G, Piece.Color.B, Piece.Color.A, Piece.Seed };
			Field->SetCustomData(I, MakeArrayView(Data, FieldFragments::DataCount), false);
		}
		Field->BatchUpdateInstancesTransforms(0, Frames, true, true, true);
		Field->SetVisibility(true);
	}
}

void UFieldFragments::Clear()
{
	for (int32 Kind = 0; Kind < Fields.Num(); ++Kind)
	{
		Pools[Kind] = FPool{};
		if (Fields[Kind]) Fields[Kind]->SetVisibility(false);
	}
	for (const auto& Entry : Scars)
	{
		if (auto* Scar = Entry.Get()) Scar->DestroyComponent();
	}
	Scars.Reset();
	bActive = false;
}

int32 UFieldFragments::CountLive(EFieldFragment Kind) const
{
	int32 Total = 0;
	for (const auto& Piece : Pools[int32(Kind)].Pieces) Total += Piece.IsLive();
	return Total;
}

int32 UFieldFragments::CountScars() const
{
	int32 Total = 0;
	for (const auto& Entry : Scars) Total += Entry.IsValid();
	return Total;
}

void UFieldFragments::Chip(UStaticMeshComponent& Wall, const FVector& Point, const FVector& Normal)
{
	if (!Holder || !ScarMaterial || UKillcam::Showing(this)) return;
	Scars.RemoveAll([](const auto& Entry) { return !Entry.IsValid(); });
	for (const auto& Entry : Scars)
	{
		if (FVector::DistSquared(Entry->GetComponentLocation(), Point) < FMath::Square(ScarGap)) return;
	}
	if (Scars.Num() >= MaxScars)
	{
		Scars[0]->DestroyComponent();
		Scars.RemoveAt(0, 1, EAllowShrinking::No);
	}
	FRandomStream Random(GetTypeHash(FIntVector(Point * 10.)));
	const float Radius = Random.FRandRange(13.f, 18.f);
	auto* Scar = NewObject<UDecalComponent>(Holder, NAME_None, RF_Transient);
	Scar->SetDecalMaterial(ScarMaterial);
	Scar->DecalColor = FLinearColor(Random.FRand(), Random.FRand(), Radius * .01f);
	// Thin, so a spot at a corner does not run on over the other side.
	Scar->DecalSize = FVector(1., Radius, Radius);
	// Bullet marks lie over it.
	Scar->SortOrder = -1;
	Scar->FadeScreenSize = .001f;
	Scar->bDestroyOwnerAfterFade = false;
	Scar->FadeStartDelay = 45.f;
	Scar->FadeDuration = 4.f;
	Scar->SetAbsolute(false, false, true);
	Scar->SetupAttachment(&Wall);
	Scar->SetWorldLocationAndRotation(Point, (-Normal).Rotation());
	Scar->RegisterComponent();
	Scars.Add(Scar);

	FVector Right, Up;
	Normal.FindBestAxisVectors(Right, Up);
	const FQuat Flat = FRotationMatrix::MakeFromZ(Normal).ToQuat();
	for (int32 I = 0; I < 9; ++I)
	{
		const float Angle = Random.FRandRange(0.f, UE_TWO_PI);
		const FVector Side = Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle);
		FFieldFragment Piece;
		Piece.Start = Point + Normal * 2.5 + Side * Random.FRandRange(2.f, Radius * .8f);
		Piece.Turn = FQuat(Normal, Random.FRandRange(0.f, UE_TWO_PI)) * Flat;
		Piece.Rest = FQuat(FVector::UpVector, Random.FRandRange(0.f, UE_TWO_PI));
		Piece.SpinAxis = Random.VRand();
		Piece.Spin = Random.FRandRange(4.f, 12.f);
		Piece.Size = FVector(Random.FRandRange(5.f, 12.f), Random.FRandRange(4.f, 9.f), Random.FRandRange(1.4f, 2.6f));
		Piece.Color = FLinearColor(.4f, .37f, .32f) * Random.FRandRange(.7f, 1.2f);
		Piece.Rise = Random.FRandRange(0.f, 120.f);
		Piece.Seed = Random.FRandRange(1.f, 40.f);
		Piece.Life = Random.FRandRange(9.f, 13.f);
		Throw(EFieldFragment::Lump, Piece, Normal * Random.FRandRange(12.f, 75.f) + Side * Random.FRandRange(4.f, 35.f));
	}
}
