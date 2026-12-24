#include "Effects/Breaking/FieldBreakables.h"

#include "Audio/GameAudio.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/Breaking/FieldFragments.h"
#include "Engine/DemoNetDriver.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyGameMode.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

namespace FieldBreaking
{
	static const FPane Crash[] = {
#include "Effects/Breaking/CrashPanes.inl"
#include "Replays/Killcam.h"
	};
	static const FProp PropList[] = {
		{TEXT("SM_ProduceCrates"), 4, true},
		{TEXT("SM_Cartons"), 3, false}
	};
	constexpr const TCHAR* PropFolder = TEXT("/Game/ProMod/Maps/Crash/Meshes/");
	constexpr const TCHAR* PaneLook = TEXT("/Game/ProMod/Weapons/Field/Breaking/M_FieldPane");
	// State, hit across and up, half width and height in metres, seed. Read by tools/art/field_breaking.py.
	constexpr int32 PaneData = 6;
	constexpr double Thickness = .8;
	/** Solo practice has no rounds, so the glass comes back by itself. */
	constexpr double PracticeSeconds = 60.;

	TConstArrayView<FPane> Panes(const UWorld& World)
	{
		return UGameplayStatics::GetCurrentLevelName(&World, true) == TEXT("Lvl_Crash") ? MakeArrayView(Crash) : TConstArrayView<FPane>();
	}

	bool Crosses(const FPane& Pane, const FVector& From, const FVector& To, FVector2D& Place)
	{
		const FVector Normal = Pane.Normal();
		const double A = FVector::DotProduct(From - Pane.Middle, Normal);
		const double B = FVector::DotProduct(To - Pane.Middle, Normal);
		if ((A < 0.) == (B < 0.)) return false;
		const FVector At = From + (To - From) * (A / (A - B)) - Pane.Middle;
		Place = FVector2D(FVector::DotProduct(At, Pane.Along), At.Z);
		return FMath::Abs(Place.X) <= Pane.Width * .5 && FMath::Abs(Place.Y) <= Pane.Height * .5;
	}

	bool Touches(const FPane& Pane, const FVector& Before, const FVector& Now, double HalfHeight)
	{
		// The wall is 28 cm thick, so somebody who only leans against it stays further from the glass than this.
		constexpr double Near = 16.;
		const FVector Normal = Pane.Normal();
		const FVector Arm = Now - Pane.Middle;
		if (FMath::Abs(Arm.Z) > Pane.Height * .5 + HalfHeight - 10.) return false;
		if (FMath::Abs(FVector::DotProduct(Arm, Normal)) < Near)
			return FMath::Abs(FVector::DotProduct(Arm, Pane.Along)) <= Pane.Width * .5;
		// A teleport is no jump through the window.
		if (FVector::DistSquared(Before, Now) > FMath::Square(200.)) return false;
		const double A = FVector::DotProduct(Before - Pane.Middle, Normal);
		const double B = FVector::DotProduct(Arm, Normal);
		return (A < 0.) != (B < 0.) && FMath::Abs(FVector::DotProduct(Arm, Pane.Along)) <= Pane.Width * .5;
	}

	const FProp* FindProp(const UStaticMeshComponent* Mesh)
	{
		const UStaticMesh* Model = Mesh ? Mesh->GetStaticMesh() : nullptr;
		if (!Model) return nullptr;
		for (const FProp& Prop : PropList)
		{
			if (Model->GetFName() == Prop.Mesh && Model->GetPathName().StartsWith(PropFolder)) return &Prop;
		}
		return nullptr;
	}
}

AFieldBreakables::AFieldBreakables()
{
	bReplicates = true;
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(20.f);
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AFieldBreakables::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AFieldBreakables, Items);
}

AFieldBreakables* AFieldBreakables::Find(const UWorld* World)
{
	if (!World) return nullptr;
	for (TActorIterator<AFieldBreakables> It(World); It; ++It) return *It;
	return nullptr;
}

void AFieldBreakables::BeginPlay()
{
	Super::BeginPlay();
	UWorld* World = GetWorld();
	Panes = FieldBreaking::Panes(*World);
	TArray<AStaticMeshActor*> Found;
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		if (FieldBreaking::FindProp(It->GetStaticMeshComponent())) Found.Add(*It);
	}
	// The same order on every PC, whatever the order of loading.
	Found.Sort([](const AStaticMeshActor& A, const AStaticMeshActor& B)
	{
		const FIntVector P(A.GetActorLocation()), Q(B.GetActorLocation());
		return P.X != Q.X ? P.X < Q.X : P.Y != Q.Y ? P.Y < Q.Y : P.Z < Q.Z;
	});
	for (AStaticMeshActor* Prop : Found) Props.Add(Prop);
	if (HasAuthority())
	{
		Items.SetNum(Panes.Num() + Props.Num());
		Wear.SetNumZeroed(Props.Num());
		SetActorTickEnabled(true);
	}
	if (World->GetNetMode() != NM_DedicatedServer && FApp::CanEverRender() && !Panes.IsEmpty() &&
		FPackageName::DoesPackageExist(FieldBreaking::PaneLook))
	{
		auto* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
		auto* Material = LoadObject<UMaterialInterface>(nullptr, FieldBreaking::PaneLook);
		if (Mesh && Material)
		{
#if WITH_EDITOR
			// In PIE an unfinished shader would draw an opaque fallback.
			Material->EnsureIsComplete();
#endif
			Glass = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
			Glass->SetupAttachment(GetRootComponent());
			Glass->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Glass->SetGenerateOverlapEvents(false);
			Glass->SetCanEverAffectNavigation(false);
			Glass->SetCastShadow(false);
			Glass->SetReceivesDecals(false);
			Glass->SetVisibleInRayTracing(false);
			Glass->bAffectDynamicIndirectLighting = false;
			Glass->bAffectDistanceFieldLighting = false;
			Glass->SetStaticMesh(Mesh);
			Glass->SetMaterial(0, Material);
			Glass->SetNumCustomDataFloats(FieldBreaking::PaneData);
			// Under smoke, fire and dust, which draw over what lies inside them.
			Glass->SetTranslucentSortPriority(-3);
			// Further away nobody sees it, but it still costs time.
			Glass->SetCullDistances(4500, 5000);
			Glass->RegisterComponent();
			TArray<FTransform> Frames;
			for (const auto& Pane : Panes)
			{
				Frames.Add(FTransform(FRotationMatrix::MakeFromXZ(Pane.Along, FVector::UpVector).ToQuat(), Pane.Middle,
					FVector(Pane.Width, FieldBreaking::Thickness, Pane.Height) * .01));
			}
			Glass->AddInstances(Frames, false, true);
			for (int32 I = 0; I < Panes.Num(); ++I) DrawPane(I);
		}
	}
	Present();
}

void AFieldBreakables::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// Going back in a demo makes a new one of these. The props belong to the map and outlive it.
	if (EndPlayReason == EEndPlayReason::Destroyed)
	{
		for (int32 I = 0; I < Props.Num(); ++I) ShowProp(I, true);
	}
	Super::EndPlay(EndPlayReason);
}

void AFieldBreakables::Shot(const UWorld* World, const FHitResult& Contact)
{
	auto* Self = Find(World);
	if (!Self || !Self->HasAuthority()) return;
	const FVector From = Contact.TraceStart;
	const FVector End = Contact.bBlockingHit ? FVector(Contact.ImpactPoint) : FVector(Contact.TraceEnd);
	if (From.ContainsNaN() || End.ContainsNaN() || From.Equals(End)) return;
	for (int32 I = 0; I < Self->Panes.Num(); ++I)
	{
		FVector2D Place;
		if (Self->Items[I].Stage > 1 || !FieldBreaking::Crosses(Self->Panes[I], From, End, Place)) continue;
		Self->Hit(I, uint8(Self->Items[I].Stage + 1), Place, FVector::DotProduct(End - From, Self->Panes[I].Normal()) > 0.);
	}
	const AActor* Struck = Contact.bBlockingHit ? Contact.GetActor() : nullptr;
	const int32 Prop = Struck ? Self->Props.IndexOfByPredicate([Struck](const auto& Entry) { return Entry.Get() == Struck; }) : INDEX_NONE;
	if (Prop != INDEX_NONE) Self->HitProp(Prop, 1, End - From);
}

void AFieldBreakables::Blast(const UWorld* World, const FVector& Origin, double GlassReach, double PropReach)
{
	auto* Self = Find(World);
	if (!Self || !Self->HasAuthority()) return;
	for (int32 I = 0; I < Self->Panes.Num(); ++I)
	{
		const auto& Pane = Self->Panes[I];
		if (Self->Items[I].Stage > 1 || FVector::DistSquared(Pane.Middle, Origin) > FMath::Square(GlassReach) ||
			!FieldGrenadeTuning::HasBlastPath(*Self->GetWorld(), Origin, Pane.Middle)) continue;
		Self->Hit(I, 2, FVector2D::ZeroVector, FVector::DotProduct(Pane.Middle - Origin, Pane.Normal()) > 0.);
	}
	for (int32 I = 0; I < Self->Props.Num(); ++I)
	{
		const AStaticMeshActor* Prop = Self->Props[I].Get();
		if (!Prop) continue;
		const FBox Box = Prop->GetStaticMeshComponent()->Bounds.GetBox();
		if (Box.ComputeSquaredDistanceToPoint(Origin) > FMath::Square(PropReach)) continue;
		// Just above the prop, so that it does not hide itself.
		FVector Top = Box.GetCenter();
		Top.Z = Box.Max.Z + 6.;
		if (FieldGrenadeTuning::HasBlastPath(*Self->GetWorld(), Origin, Top)) Self->HitProp(I, MAX_uint8, Box.GetCenter() - Origin);
	}
}

void AFieldBreakables::Restore(const UWorld* World)
{
	auto* Self = Find(World);
	if (!Self || !Self->HasAuthority()) return;
	for (auto& Item : Self->Items) Item = FFieldBreak{};
	for (auto& Hits : Self->Wear) Hits = 0;
	Self->Changed();
}

void AFieldBreakables::CatchUp(const UWorld* World)
{
	if (auto* Self = Find(World)) Self->Present(true);
}

void AFieldBreakables::Hit(int32 Index, uint8 Stage, const FVector2D& Place, bool bForward)
{
	auto& Item = Items[Index];
	if (!Item.Stage)
	{
		Item.Across = uint8(FMath::Clamp(FMath::RoundToInt((Place.X / Panes[Index].Width + .5) * 255.), 0, 255));
		Item.High = uint8(FMath::Clamp(FMath::RoundToInt((Place.Y / Panes[Index].Height + .5) * 255.), 0, 255));
	}
	Item.Stage = FMath::Min<uint8>(Stage, 2);
	Item.bForward = bForward;
	Changed();
}

void AFieldBreakables::HitProp(int32 Index, int32 Damage, const FVector& Direction)
{
	auto& Item = Items[Panes.Num() + Index];
	const auto* Kind = Props[Index].IsValid() ? FieldBreaking::FindProp(Props[Index]->GetStaticMeshComponent()) : nullptr;
	if (!Kind || Item.Stage) return;
	Wear[Index] = uint8(FMath::Min<int32>(Wear[Index] + Damage, MAX_uint8));
	if (Wear[Index] < Kind->Strength) return;
	// The way the pieces fly, as a part of the circle.
	Item.Across = uint8(FMath::RoundToInt(FMath::Frac(FMath::Atan2(Direction.Y, Direction.X) / UE_DOUBLE_TWO_PI + 1.) * 255.));
	Item.Stage = 2;
	Changed();
}

void AFieldBreakables::Changed()
{
	BrokenAt = GetWorld()->GetTimeSeconds();
	ForceNetUpdate();
	Present();
}

void AFieldBreakables::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!HasAuthority()) return;
	auto Pass = [this](AActor& Actor, double HalfHeight)
	{
		const FVector Now = Actor.GetActorLocation();
		const FVector* Last = Before.Find(&Actor);
		const FVector From = Last ? *Last : Now;
		for (int32 I = 0; I < Panes.Num(); ++I)
		{
			if (FVector::DistSquared(Panes[I].Middle, Now) > FMath::Square(450.)) continue;
			FVector2D Place;
			const FVector Arm = Now - Panes[I].Middle;
			if (HalfHeight > 0. ? !FieldBreaking::Touches(Panes[I], From, Now, HalfHeight) :
				!FieldBreaking::Crosses(Panes[I], From, Now, Place)) continue;
			if (Items[I].Stage > 1)
			{
				// Practice does not repair a window with somebody in it.
				BrokenAt = GetWorld()->GetTimeSeconds();
				continue;
			}
			if (HalfHeight > 0.) Place = FVector2D(FVector::DotProduct(Arm, Panes[I].Along), Arm.Z);
			const FVector Normal = Panes[I].Normal();
			Hit(I, 2, Place, FVector::DotProduct(Now - From, Normal) > 0.);
		}
		Before.Add(&Actor, Now);
	};
	for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
	{
		if (It->GetActorEnableCollision()) Pass(**It, It->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	}
	for (TActorIterator<AFieldGrenade> It(GetWorld()); It; ++It) Pass(**It, 0.);
	for (auto It = Before.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid()) It.RemoveCurrent();
	}
	if (!GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>() && GetWorld()->GetTimeSeconds() > BrokenAt + FieldBreaking::PracticeSeconds &&
		Items.ContainsByPredicate([](const FFieldBreak& Item) { return Item.Stage > 0; })) Restore(GetWorld());
}

void AFieldBreakables::OnRep_Items()
{
	if (HasActorBegunPlay()) Present();
}

void AFieldBreakables::Present(bool bQuiet)
{
	// Another number of things means another map or version. Leave the map as it is.
	if (GetNetMode() == NM_DedicatedServer && Items.Num() == Panes.Num() + Props.Num())
	{
		for (int32 I = 0; I < Props.Num(); ++I) ShowProp(I, Items[Panes.Num() + I].Stage == 0);
		return;
	}
	if (Items.IsEmpty() || Items.Num() != Panes.Num() + Props.Num()) return;
	if (UKillcam::Showing(this))
	{
		// The picture is about the past. Only the way for bodies and bullets, which the host decides, changes now.
		for (int32 I = 0; I < Props.Num(); ++I) BlockProp(I, Items[Panes.Num() + I].Stage == 0);
		return;
	}
	const auto* Demo = GetWorld()->GetDemoNetDriver();
	const bool bLive = Shown.Num() == Items.Num() && !(Demo && Demo->IsFastForwarding());
	if (!bLive)
	{
		Shown.SetNum(Items.Num());
		// Pieces from before a jump in a demo belong to another moment.
		if (auto* Pieces = GetWorld()->GetSubsystem<UFieldFragments>()) Pieces->Clear();
	}
	bool bWhole = true;
	bool bFresh = false;
	for (int32 I = 0; I < Items.Num(); ++I)
	{
		const FFieldBreak Old = Shown[I];
		const FFieldBreak& New = Items[I];
		bWhole &= New.Stage == 0;
		if (Old.Stage == New.Stage) continue;
		bFresh |= New.Stage < Old.Stage;
		Shown[I] = New;
		const bool bBreaks = bLive && !bQuiet && New.Stage > Old.Stage;
		if (I < Panes.Num())
		{
			DrawPane(I);
			if (!bBreaks) continue;
			if (New.Stage == 2) BurstPane(Panes[I], New);
			else if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
				Audio->WorldSound(TEXT("Environment.Glass.Impact"), ProMod::FieldAudio::EProfile::Impact, Panes[I].Middle);
			continue;
		}
		const int32 Prop = I - Panes.Num();
		ShowProp(Prop, New.Stage == 0);
		if (bBreaks && Props[Prop].IsValid()) BurstProp(*Props[Prop], New);
	}
	// What broke in the last round leaves nothing behind.
	if (bWhole && bFresh)
	{
		if (auto* Pieces = GetWorld()->GetSubsystem<UFieldFragments>()) Pieces->Clear();
	}
}

void AFieldBreakables::DrawPane(int32 Index)
{
	if (!Glass) return;
	const FFieldBreak State = Shown.IsValidIndex(Index) ? Shown[Index] : FFieldBreak{};
	const auto& Pane = Panes[Index];
	const float Data[FieldBreaking::PaneData] = { float(State.Stage), (State.Across / 255.f - .5f) * Pane.Width * .01f,
		(State.High / 255.f - .5f) * Pane.Height * .01f, Pane.Width * .005f, Pane.Height * .005f, float(Index % 32) + .5f };
	Glass->SetCustomData(Index, MakeArrayView(Data, FieldBreaking::PaneData), true);
}

void AFieldBreakables::ShowProp(int32 Index, bool bWhole)
{
	auto* Prop = Props[Index].Get();
	if (Prop && Prop->IsHidden() == bWhole) Prop->SetActorHiddenInGame(!bWhole);
	BlockProp(Index, bWhole);
}

void AFieldBreakables::BlockProp(int32 Index, bool bWhole)
{
	auto* Prop = Props[Index].Get();
	if (Prop && Prop->GetActorEnableCollision() != bWhole) Prop->SetActorEnableCollision(bWhole);
}

void AFieldBreakables::BurstPane(const FieldBreaking::FPane& Pane, const FFieldBreak& State)
{
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
	{
		using ProMod::FieldAudio::EProfile;
		Audio->WorldSound(TEXT("Environment.Glass.Impact"), EProfile::Impact, Pane.Middle);
		// The pieces reach the floor one after the other.
		const FVector Foot = Pane.Middle - FVector(0, 0, Pane.Height * .5);
		for (const float Delay : { .09f, .42f, .6f })
		{
			FTimerHandle Later;
			GetWorldTimerManager().SetTimer(Later, FTimerDelegate::CreateWeakLambda(this, [this, Foot]()
			{
				if (auto* Sounds = GetWorld()->GetSubsystem<UGameAudio>())
					Sounds->WorldSound(TEXT("Environment.Glass.Impact"), EProfile::Bounce, Foot);
			}), Delay, false);
		}
	}
	auto* Pieces = GetWorld()->GetSubsystem<UFieldFragments>();
	if (!Pieces) return;
	FRandomStream Random(GetTypeHash(FIntVector(Pane.Middle)) + State.Across * 256 + State.High);
	const FVector Normal = Pane.Normal() * (State.bForward ? 1. : -1.);
	const FVector2D Struck((State.Across / 255. - .5) * Pane.Width, (State.High / 255. - .5) * Pane.Height);
	const FQuat Flat = FRotationMatrix::MakeFromXY(Pane.Along, FVector::UpVector).ToQuat();
	const int32 Columns = FMath::Clamp(FMath::RoundToInt(Pane.Width / 24.f), 3, 11);
	const int32 Rows = FMath::Clamp(FMath::RoundToInt(Pane.Height / 24.f), 3, 7);
	const FVector2D Cell(Pane.Width / Columns, Pane.Height / Rows);
	for (int32 I = 0; I < Columns * Rows; ++I)
	{
		const FVector2D Place((I % Columns + .5 + Random.FRandRange(-.25f, .25f)) * Cell.X - Pane.Width * .5,
			(I / Columns + .5 + Random.FRandRange(-.25f, .25f)) * Cell.Y - Pane.Height * .5);
		const double Away = FVector2D::Distance(Place, Struck);
		const double Push = FMath::Exp(-Away / 70.);
		FFieldFragment Piece;
		Piece.Start = Pane.Middle + Pane.Along * Place.X + FVector(0, 0, Place.Y);
		Piece.Turn = Flat;
		Piece.Rest = FQuat(FVector::UpVector, Random.FRandRange(0.f, UE_TWO_PI));
		Piece.SpinAxis = Random.VRand();
		Piece.Spin = Random.FRandRange(1.5f, 7.f);
		// Larger than its cell, because the material cuts the corners off.
		Piece.Size = FVector(Cell.X * Random.FRandRange(1.f, 1.5f), Cell.Y * Random.FRandRange(1.f, 1.5f), .5f);
		Piece.Seed = Random.FRandRange(1.f, 40.f);
		Piece.Rise = float(Push * Random.FRandRange(0.f, 130.f));
		Piece.Life = FieldFragments::Life + Random.FRandRange(-3.f, 3.f);
		// The pane lets go from the hit outwards.
		Piece.Age = -float(Away * .0009) - Random.FRandRange(0.f, .05f);
		Pieces->Throw(EFieldFragment::Glass, Piece, Normal * (Random.FRandRange(4.f, 45.f) + Push * 110.) +
			Pane.Along * Random.FRandRange(-22.f, 22.f));
	}
}

void AFieldBreakables::BurstProp(const AStaticMeshActor& Prop, const FFieldBreak& State)
{
	const auto* Kind = FieldBreaking::FindProp(Prop.GetStaticMeshComponent());
	const UStaticMesh* Model = Prop.GetStaticMeshComponent()->GetStaticMesh();
	if (!Kind || !Model) return;
	const FTransform Frame = Prop.GetStaticMeshComponent()->GetComponentTransform();
	const FBox Box = Model->GetBoundingBox();
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
	{
		Audio->WorldSound(Kind->bWood ? TEXT("Environment.Wood.Impact") : TEXT("Environment.Fabric.Impact"),
			ProMod::FieldAudio::EProfile::Impact, Frame.TransformPosition(Box.GetCenter()));
	}
	auto* Pieces = GetWorld()->GetSubsystem<UFieldFragments>();
	if (!Pieces) return;
	FRandomStream Random(GetTypeHash(FIntVector(Frame.GetLocation())));
	const double Angle = State.Across / 255. * UE_DOUBLE_TWO_PI;
	const FVector Away(FMath::Cos(Angle), FMath::Sin(Angle), 0.);
	auto Add = [&](EFieldFragment Shape, const FVector& Size, const FLinearColor& Color, float Reach, bool bGrainAlong)
	{
		FFieldFragment Piece;
		Piece.Start = Frame.TransformPosition(FVector(Random.FRandRange(Box.Min.X, Box.Max.X) * .85,
			Random.FRandRange(Box.Min.Y, Box.Max.Y) * .85, FMath::Lerp(Box.Min.Z + 3., Box.Max.Z, double(Random.FRand()))));
		// Boards start along one of the sides, like in the crate.
		Piece.Turn = Frame.GetRotation() * FQuat(FVector::UpVector, bGrainAlong && Random.FRand() < .4f ? UE_HALF_PI : 0.f) *
			FQuat(FVector::ForwardVector, bGrainAlong ? UE_HALF_PI : 0.f);
		Piece.Rest = FQuat(FVector::UpVector, Random.FRandRange(0.f, UE_TWO_PI));
		Piece.SpinAxis = Random.VRand();
		Piece.Spin = Random.FRandRange(3.f, 11.f);
		Piece.Size = Size;
		Piece.Color = Color;
		Piece.Seed = Random.FRandRange(1.f, 40.f);
		Piece.Rise = Random.FRandRange(40.f, 260.f);
		Piece.Life = FieldFragments::Life + Random.FRandRange(-3.f, 3.f);
		const FVector Side = FRotator(0., Random.FRandRange(0.f, 360.f), 0.).Vector();
		Pieces->Throw(Shape, Piece, (Side + Away * .7) * (Reach * Random.FRandRange(.25f, 1.f)));
	};
	if (Kind->bWood)
	{
		for (int32 I = 0; I < 30; ++I)
		{
			Add(EFieldFragment::Board, FVector(Random.FRandRange(18.f, 42.f), Random.FRandRange(6.5f, 8.f), 1.6f),
				FLinearColor(1.f, 1.f, 1.f, 1.f) * Random.FRandRange(.8f, 1.1f), 90.f, true);
		}
		for (int32 I = 0; I < 24; ++I)
		{
			Add(EFieldFragment::Lump, FVector(Random.FRandRange(5.f, 13.f), Random.FRandRange(.8f, 1.6f), .8f),
				FLinearColor(.3f, .2f, .12f) * Random.FRandRange(.7f, 1.3f), 150.f, false);
		}
		static const FLinearColor Harvest[] = { {.37f, .24f, .08f, 0.f}, {.17f, .17f, .05f, 0.f}, {.36f, .1f, .06f, 0.f} };
		for (int32 I = 0; I < 36; ++I) Add(EFieldFragment::Ball, FVector(8.6), Harvest[I % 3], 130.f, false);
		return;
	}
	for (int32 I = 0; I < 12; ++I)
	{
		Add(EFieldFragment::Lump, FVector(Random.FRandRange(26.f, 48.f), Random.FRandRange(20.f, 36.f), .7f),
			FLinearColor(.33f, .23f, .15f) * Random.FRandRange(.8f, 1.15f), 70.f, true);
	}
	for (int32 I = 0; I < 18; ++I)
	{
		Add(EFieldFragment::Lump, FVector(Random.FRandRange(5.f, 12.f), Random.FRandRange(4.f, 9.f), .6f),
			FLinearColor(.4f, .29f, .19f) * Random.FRandRange(.8f, 1.2f), 120.f, false);
	}
}

bool UFieldBreakingStarter::DoesSupportWorldType(EWorldType::Type Type) const
{
	return Type == EWorldType::Game || Type == EWorldType::PIE;
}

void UFieldBreakingStarter::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	// Clients and demos receive the one of the host.
	if (World.GetNetMode() == NM_Client || World.IsPlayingReplay() || !World.GetAuthGameMode() ||
		FieldBreaking::Panes(World).IsEmpty()) return;
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	World.SpawnActor<AFieldBreakables>(FVector::ZeroVector, FRotator::ZeroRotator, Spawn);
}
