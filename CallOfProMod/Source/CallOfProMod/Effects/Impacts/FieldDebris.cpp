#include "Effects/Impacts/FieldDebris.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

namespace FieldDebris
{
	// Colour, transparency, seed and the normal of the wall, read by tools/art/field_debris.py.
	constexpr int32 DataCount = 8;
	constexpr double Drag = 6.;
	constexpr double Rise = 14.;
	constexpr double Gravity = 980.;

	struct FStyle
	{
		FLinearColor Dust;
		FLinearColor Bits;
		int32 Puffs;
		int32 Chips;
		float Alpha;
		float Width;
		float ChipSize;
		float ChipLength;
	};

	FStyle Style(FieldImpacts::EFinish Finish)
	{
		using FieldImpacts::EFinish;
		switch (Finish)
		{
		case EFinish::Stone: return { {.66f, .62f, .55f}, {.2f, .18f, .16f}, 3, 8, .45f, 44.f, 2.2f, 1.f };
		case EFinish::Wood: return { {.66f, .52f, .36f}, {.5f, .34f, .19f}, 2, 8, .42f, 30.f, 1.f, 5.f };
		case EFinish::Metal: return { {.6f, .6f, .6f}, {.08f, .08f, .08f}, 2, 5, .36f, 22.f, .8f, 1.f };
		case EFinish::Earth: return { {.55f, .43f, .28f}, {.13f, .1f, .06f}, 3, 8, .45f, 46.f, 2.2f, 1.f };
		default: return { {.7f, .68f, .64f}, {.18f, .17f, .16f}, 2, 6, .42f, 34.f, 1.2f, 1.f };
		}
	}

	void Burst(FieldImpacts::EFinish Finish, const FVector& Point, const FVector& Normal, int32 Seed,
		TArray<FFieldSpeck>& Puffs, TArray<FFieldSpeck>& Chips)
	{
		const FStyle Look = Style(Finish);
		FRandomStream Random(Seed);
		for (int32 I = 0; I < Look.Puffs; ++I)
		{
			FFieldSpeck& Puff = Puffs.AddDefaulted_GetRef();
			// The first puff shoots out of the hole. The others stay near the wall.
			Puff.Velocity = Random.VRandCone(Normal, I ? .9f : .25f) * Random.FRandRange(70.f, 110.f) * (I ? .6f : 1.4f);
			Puff.Start = Point + Normal * 3.;
			Puff.Normal = Normal;
			// Fine dust is paler than the wall it comes from. The colour of the wall itself would not show.
			Puff.Color = Look.Dust * Random.FRandRange(.88f, 1.08f);
			Puff.To = FMath::Min(WidestPuff, Look.Width * Random.FRandRange(.8f, 1.1f));
			Puff.From = Puff.To * .22f;
			Puff.Alpha = FMath::Min(ThickestPuff, Look.Alpha * (I ? .6f : 1.f));
			Puff.Spin = Random.FRandRange(0.f, UE_TWO_PI);
			Puff.Seed = Random.FRandRange(0.f, 40.f);
			Puff.Life = Random.FRandRange(.7f, .95f);
		}
		for (int32 I = 0; I < Look.Chips; ++I)
		{
			FFieldSpeck& Chip = Chips.AddDefaulted_GetRef();
			Chip.Velocity = Random.VRandCone(Normal, 1.f) * Random.FRandRange(130.f, 330.f);
			Chip.Start = Point + Normal * 1.5;
			Chip.SpinAxis = Random.VRand();
			Chip.Spin = Random.FRandRange(8.f, 30.f);
			// Dark and pale bits together, so some stand out on any wall.
			Chip.Color = Look.Bits * Random.FRandRange(.6f, 2.2f);
			Chip.From = Look.ChipSize * Random.FRandRange(.5f, 1.2f);
			Chip.To = Chip.From * Look.ChipLength;
			Chip.Life = Random.FRandRange(.35f, .65f);
			Chip.Seed = Random.FRandRange(1.f, 40.f);
		}
	}

	float Share(int32 Nearby)
	{
		return 1.f / (1.f + .8f * FMath::Max(0, Nearby));
	}

	FVector PuffAt(const FFieldSpeck& Speck)
	{
		return Speck.Start + Speck.Velocity * ((1. - FMath::Exp(-Drag * Speck.Age)) / Drag) + FVector(0, 0, Rise * Speck.Age);
	}

	FVector ChipAt(const FFieldSpeck& Speck)
	{
		return Speck.Start + Speck.Velocity * Speck.Age - FVector(0, 0, .5 * Gravity * Speck.Age * Speck.Age);
	}

	float PuffSize(const FFieldSpeck& Speck)
	{
		return FMath::Lerp(Speck.From, Speck.To, 1.f - FMath::Exp(-9.f * Speck.Age));
	}

	float PuffAlpha(const FFieldSpeck& Speck)
	{
		return Speck.IsLive() ? Speck.Alpha * (1.f - FMath::SmoothStep(.1f, 1.f, Speck.Age / Speck.Life)) : 0.f;
	}

	float ChipSize(const FFieldSpeck& Speck)
	{
		return Speck.IsLive() ? FMath::Min(1.f, 4.f * (1.f - Speck.Age / Speck.Life)) : 0.f;
	}
}

void UFieldDebris::FPool::Add(const FFieldSpeck& Speck, int32 Limit)
{
	if (Specks.Num() < Limit)
	{
		Specks.Add(Speck);
		return;
	}
	Specks[Next] = Speck;
	Next = (Next + 1) % Limit;
}

bool UFieldDebris::FPool::Advance(float DeltaSeconds)
{
	bool bLive = false;
	for (auto& Speck : Specks)
	{
		Speck.Age += DeltaSeconds;
		bLive |= Speck.IsLive();
	}
	if (!bLive)
	{
		Specks.Reset();
		Next = 0;
	}
	return bLive;
}

bool UFieldDebris::DoesSupportWorldType(EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UFieldDebris::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UFieldDebris, STATGROUP_Tickables);
}

void UFieldDebris::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	if (World.GetNetMode() == NM_DedicatedServer || !FApp::CanEverRender()) return;
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	auto* Holder = World.SpawnActor<AActor>(Params);
	if (!Holder) return;
	// A jump in a demo destroys every actor that is not in the map file, except these.
	Holder->bReplayRewindable = true;
	Puffs = Build(*Holder, TEXT("/Engine/BasicShapes/Plane.Plane"),
		TEXT("/Game/ProMod/Weapons/Field/Debris/M_FieldDust"), FieldDebris::MaxPuffs);
	Chips = Build(*Holder, TEXT("/Engine/BasicShapes/Cube.Cube"),
		TEXT("/Game/ProMod/Weapons/Field/Debris/M_FieldChip"), FieldDebris::MaxChips);
	// Under the cloud of a smoke grenade, which draws over everything inside it.
	if (Puffs) Puffs->SetTranslucentSortPriority(-1);
}

void UFieldDebris::Deinitialize()
{
	bActive = false;
	Puffs = nullptr;
	Chips = nullptr;
	Super::Deinitialize();
}

UInstancedStaticMeshComponent* UFieldDebris::Build(AActor& Holder, const TCHAR* Shape, const TCHAR* Look, int32 Count) const
{
	// A checkout without the generated materials plays without dust.
	if (!FPackageName::DoesPackageExist(Look)) return nullptr;
	auto* Mesh = LoadObject<UStaticMesh>(nullptr, Shape);
	auto* Material = LoadObject<UMaterialInterface>(nullptr, Look);
	if (!Mesh || !Material) return nullptr;
#if WITH_EDITOR
	// In PIE an unfinished shader would draw an opaque fallback.
	Material->EnsureIsComplete();
#endif
	auto* Field = NewObject<UInstancedStaticMeshComponent>(&Holder, NAME_None, RF_Transient);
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
	Field->SetNumCustomDataFloats(FieldDebris::DataCount);
	Field->SetVisibility(false);
	Field->RegisterComponent();
	TArray<FTransform> Empty;
	Empty.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), Count);
	Field->AddInstances(Empty, false, true);
	return Field;
}

void UFieldDebris::Hit(FieldImpacts::EFinish Finish, const FVector& Point, const FVector& Normal)
{
	++Hits;
	if (!Puffs && !Chips) return;
	const auto* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager) return;
	const FVector Eye = PC->PlayerCameraManager->GetCameraLocation();
	TArray<FFieldSpeck> Dust;
	TArray<FFieldSpeck> Bits;
	FieldDebris::Burst(Finish, Point, Normal, HashCombine(GetTypeHash(FIntVector(Point * 10.)), Hits), Dust, Bits);
	int32 Nearby = 0;
	for (const auto& Speck : PuffPool.Specks)
	{
		if (Speck.IsLive() && FVector::DistSquared(Speck.Start, Point) < FMath::Square(FieldDebris::WidestPuff * 2.)) ++Nearby;
	}
	for (auto& Speck : Dust)
	{
		Speck.Alpha *= FieldDebris::Share(Nearby);
		PuffPool.Add(Speck, FieldDebris::MaxPuffs);
	}
	if (FVector::DistSquared(Eye, Point) < FMath::Square(FieldDebris::ChipRange))
	{
		for (const auto& Speck : Bits) ChipPool.Add(Speck, FieldDebris::MaxChips);
	}
	bActive = true;
}

void UFieldDebris::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const bool bDust = PuffPool.Advance(DeltaSeconds);
	const bool bBits = ChipPool.Advance(DeltaSeconds);
	bActive = bDust || bBits;
	if (Puffs) Puffs->SetVisibility(bDust);
	if (Chips) Chips->SetVisibility(bBits);
	const auto* PC = GetWorld()->GetFirstPlayerController();
	if (bActive && PC && PC->PlayerCameraManager) Draw(PC->PlayerCameraManager->GetCameraLocation());
}

void UFieldDebris::Draw(const FVector& Eye)
{
	using namespace FieldDebris;
	auto Fill = [](UInstancedStaticMeshComponent* Field, const FPool& Pool, int32 Limit, auto&& Place, auto&& Fade)
	{
		if (!Field || Pool.Specks.IsEmpty()) return;
		// Spare instances have no size. They wait beside a live one to keep the bounds small.
		const auto* Anchor = Pool.Specks.FindByPredicate([](const FFieldSpeck& Speck) { return Speck.IsLive(); });
		TArray<FTransform> Frames;
		Frames.Init(FTransform(FQuat::Identity, Anchor ? Anchor->Start : FVector::ZeroVector, FVector::ZeroVector), Limit);
		for (int32 I = 0; I < Pool.Specks.Num(); ++I)
		{
			const auto& Speck = Pool.Specks[I];
			if (!Speck.IsLive()) continue;
			Frames[I] = Place(Speck);
			const float Data[DataCount] = { Speck.Color.R, Speck.Color.G, Speck.Color.B, Fade(Speck), Speck.Seed,
				float(Speck.Normal.X), float(Speck.Normal.Y), float(Speck.Normal.Z) };
			Field->SetCustomData(I, MakeArrayView(Data, DataCount), false);
		}
		Field->BatchUpdateInstancesTransforms(0, Frames, true, true, true);
	};
	Fill(Puffs, PuffPool, MaxPuffs, [&Eye](const FFieldSpeck& Speck)
	{
		const FVector At = PuffAt(Speck);
		const FQuat Facing = FRotationMatrix::MakeFromZ((Eye - At).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector)).ToQuat();
		return FTransform(Facing * FQuat(FVector::UpVector, Speck.Spin), At, FVector(PuffSize(Speck) * .01));
	}, [](const FFieldSpeck& Speck) { return PuffAlpha(Speck); });
	Fill(Chips, ChipPool, MaxChips, [](const FFieldSpeck& Speck)
	{
		const double Size = Speck.From * ChipSize(Speck) * .01;
		const double Length = Speck.To * ChipSize(Speck) * .01;
		return FTransform(FQuat(Speck.SpinAxis, Speck.Spin * Speck.Age), ChipAt(Speck), FVector(Length, Size, Size * .7));
	}, [](const FFieldSpeck&) { return 1.f; });
}
