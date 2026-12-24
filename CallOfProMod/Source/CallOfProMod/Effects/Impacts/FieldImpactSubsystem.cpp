#include "Effects/Impacts/FieldImpactSubsystem.h"

#include "Audio/GameAudio.h"
#include "Components/DecalComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/Breaking/FieldFragments.h"
#include "Effects/Impacts/FieldDebris.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Equipment/FieldFlash.h"
#include "EngineUtils.h"
#include "Equipment/FieldHealthComponent.h"
#include "GameFramework/Pawn.h"
#include "Materials/Material.h"
#include "Misc/PackageName.h"

namespace FieldImpacts
{
	static bool CanMark(const UStaticMeshComponent& Mesh)
	{
		return Mesh.IsRegistered() && Mesh.GetStaticMesh() && Mesh.bReceivesDecals && Mesh.IsVisible() &&
			!Mesh.bHiddenInGame && Mesh.bRenderInMainPass;
	}

	EFinish Finish(const FString& Name, const FString& Mesh, double NormalZ)
	{
		if (Name.Contains(TEXT("wood")) || Name.Contains(TEXT("pine")) || Name.Contains(TEXT("bark")) ||
			Name == TEXT("M_silt"))
			return EFinish::Wood;
		if (Name.Contains(TEXT("metal")) || Name.Contains(TEXT("steel")) || Name.Contains(TEXT("wire")) ||
			Name.Contains(TEXT("rust")) || Name.Contains(TEXT("tinplate")) || Mesh.Contains(TEXT("SteelSkip")) ||
			Name == TEXT("M_olive") || Name == TEXT("M_teal") || Name == TEXT("M_drumblue") || Name == TEXT("M_h_skin") ||
			Name == TEXT("M_brasspaint") || Name == TEXT("M_mintpaint") || Name == TEXT("M_maroonpaint") ||
			Name == TEXT("M_firpaint") || Name == TEXT("M_carbonised") || Name == TEXT("M_brightwork") ||
			Mesh == TEXT("SM_Fence"))
			return EFinish::Metal;
		// The map kit calls its sand-coloured plaster M_sand. Loose soil is M_ground.
		if (Name == TEXT("M_sand") && Mesh != TEXT("SM_Court")) return EFinish::Stone;
		if (Name.Contains(TEXT("sand")) || Name.Contains(TEXT("ground")) ||
			Name.Contains(TEXT("dirt")) || Name.Contains(TEXT("soil")) || Name.Contains(TEXT("earth")))
			return NormalZ > .5 ? EFinish::Earth : EFinish::Stone;
		if (Name.Contains(TEXT("stone")) || Name.Contains(TEXT("concrete")) || Name.Contains(TEXT("cement")) ||
			Name.Contains(TEXT("brick")) || Name.Contains(TEXT("plaster")) || Name.Contains(TEXT("stucco")) ||
			Name.Contains(TEXT("PrototypeGrid")) || Name == TEXT("M_chalk") ||
			Name == TEXT("M_basalt") || Name == TEXT("M_asphalt"))
			return EFinish::Stone;
		return EFinish::Other;
	}
}

bool UFieldImpactSubsystem::DoesSupportWorldType(EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UFieldImpactSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (GetWorld()->GetNetMode() != NM_DedicatedServer)
	{
		Material = LoadObject<UMaterialInterface>(nullptr,
			TEXT("/Game/ProMod/Weapons/Field/Impacts/M_FieldImpacts.M_FieldImpacts"));
		// Prime the decal at world start. In PIE an unfinished shader draws an opaque fallback.
		if (Material && FApp::CanEverRender())
		{
#if WITH_EDITOR
			Material->EnsureIsComplete();
#endif
			Material->SetForceMipLevelsToBeResident(false, false, 15.f);
		}
		// Loading this at the first shot stalls that frame. Holding it also keeps it through a garbage collection.
		if (FApp::CanEverRender() && FPackageName::DoesPackageExist(UFieldFlash::MaterialPackage))
		{
			Flame = LoadObject<UMaterialInterface>(nullptr, UFieldFlash::MaterialPackage);
#if WITH_EDITOR
			if (Flame) Flame->EnsureIsComplete();
#endif
		}
	}
}

void UFieldImpactSubsystem::Deinitialize()
{
	for (const auto& Entry : Marks)
	{
		if (auto* Mark = Entry.Get()) Mark->DestroyComponent();
	}
	Marks.Reset();
	Facades.Reset();
	Material = nullptr;
	Flame = nullptr;
	Super::Deinitialize();
}

void UFieldImpactSubsystem::Show(const FHitResult& Hit)
{
	if (!Hit.IsValidBlockingHit()) return;
	auto* Mesh = Cast<UStaticMeshComponent>(Hit.GetComponent());
	if (!IsValid(Mesh) || !FieldImpacts::CanMark(*Mesh)) return;
	auto* Owner = Mesh->GetOwner();
	if (!IsValid(Owner) || Owner->IsHidden() || Owner->IsA<APawn>() || Owner->ActorHasTag(TEXT("FieldTarget")) ||
		Owner->FindComponentByClass<UFieldHealthComponent>()) return;
	UWorld* World = Mesh->GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer || World->bIsTearingDown) return;
	auto* Layer = World->GetSubsystem<UFieldImpactSubsystem>();
	if (!Layer) return;

	// Refine the public contact once for both the decal and the positional cue.
	// Apart from a wall without collision, never query another object or infer a target beyond the first surface.
	constexpr double Tolerance = 24.;
	const FVector Direction = (Hit.ImpactPoint - Hit.TraceStart).GetSafeNormal();
	if (Direction.IsNearlyZero() || Direction.ContainsNaN()) return;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldImpactSurface), true);
	Query.bReturnFaceIndex = true;
	FHitResult Surface;
	// Chaos component traces use an overlap filter. Only the original world hit
	// must be blocking, the second result supplies geometry alone.
	const FVector Start = Hit.ImpactPoint - Direction * FMath::Min(32., FVector::Dist(Hit.ImpactPoint, Hit.TraceStart));
	if (!Mesh->LineTraceComponent(Surface, Start, Hit.ImpactPoint + Direction * Tolerance, Query) ||
		Surface.bStartPenetrating || Surface.GetComponent() != Mesh || Surface.FaceIndex == INDEX_NONE ||
		(Hit.Item != INDEX_NONE && Surface.Item != Hit.Item) ||
		FVector::DistSquared(Surface.ImpactPoint, Hit.ImpactPoint) > FMath::Square(Tolerance) ||
		FVector::DotProduct(Surface.ImpactNormal, Direction) >= -.05)
	{
		if (!Layer->FindFacade(Hit, Direction, Surface)) return;
	}
	Layer->Place(Surface);
}

bool UFieldImpactSubsystem::FindFacade(const FHitResult& Hit, const FVector& Direction, FHitResult& Surface)
{
	// Wawa stops shots with boxes of the floor mesh. Its walls stand up to 30 cm behind them, without collision.
	constexpr double Gap = 35.;
	if (!bFacadesListed)
	{
		bFacadesListed = true;
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
		{
			auto* Mesh = It->GetStaticMeshComponent();
			if (!Mesh || Mesh->Mobility != EComponentMobility::Static || It->IsHidden() ||
				Mesh->GetCollisionEnabled() != ECollisionEnabled::NoCollision || !FieldImpacts::CanMark(*Mesh)) continue;
			Facades.Add(Mesh);
		}
	}
	const double Facing = FMath::Max(.2, -FVector::DotProduct(Hit.ImpactNormal, Direction));
	const FVector Start = Hit.ImpactPoint - Direction;
	const FVector End = Hit.ImpactPoint + Direction * Gap / Facing;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldImpactFacade), true);
	Query.bReturnFaceIndex = true;
	double Nearest = TNumericLimits<double>::Max();
	for (const auto& Entry : Facades)
	{
		auto* Mesh = Entry.Get();
		if (!Mesh || !FMath::LineBoxIntersection(Mesh->Bounds.GetBox(), Start, End, End - Start)) continue;
		if (Mesh->GetCollisionEnabled() == ECollisionEnabled::NoCollision)
		{
			// A trace needs a physics body. This one has an unused type and ignores every channel, so nothing in the game touches it.
			Mesh->SetCollisionObjectType(ECC_Vehicle);
			Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);
			Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		}
		FHitResult Face;
		if (!Mesh->LineTraceComponent(Face, Start, End, Query) || Face.bStartPenetrating ||
			Face.FaceIndex == INDEX_NONE || FVector::DotProduct(Face.ImpactNormal, Direction) >= -.05) continue;
		const double Reach = FVector::DistSquared(Face.ImpactPoint, Start);
		if (Reach >= Nearest) continue;
		Nearest = Reach;
		Surface = Face;
	}
	return Nearest < TNumericLimits<double>::Max();
}

void UFieldImpactSubsystem::Place(const FHitResult& Surface)
{
	using namespace FieldImpacts;
	auto* Mesh = CastChecked<UStaticMeshComponent>(Surface.GetComponent());
	int32 Section = INDEX_NONE;
	const auto* Face = Mesh->GetMaterialFromCollisionFaceIndex(Surface.FaceIndex, Section);
	if (!Face && Mesh->GetNumMaterials() == 1) Face = Mesh->GetMaterial(0);
	if (Face && Face->GetMaterial() && Face->GetMaterial()->bIsSky) return;
	const EFinish Kind = Finish(GetNameSafe(Face), Mesh->GetStaticMesh()->GetName(), Surface.ImpactNormal.Z);
	const FVector Point = Surface.ImpactPoint;
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
	{
		const FVector Path = (Surface.TraceEnd - Surface.TraceStart).GetSafeNormal();
		Audio->SceneryImpact(GetNameSafe(Face), Kind, Point + Surface.ImpactNormal * 2.,
			float(FMath::Abs(FVector::DotProduct(Path, Surface.ImpactNormal))));
	}
	if (auto* Debris = GetWorld()->GetSubsystem<UFieldDebris>()) Debris->Hit(Kind, Point, Surface.ImpactNormal);
	if (!Material) return;
	const FVector Axis = -Surface.ImpactNormal;
	// Hits close together knock the plaster off a wall.
	if (Kind == EFinish::Stone && FMath::Abs(Axis.Z) < .5 && Marks.ContainsByPredicate([&](const auto& Entry)
	{
		const auto* Old = Entry.Get();
		return Old && Old->GetAttachParent() == Mesh && FVector::DistSquared(Old->GetComponentLocation(), Point) < FMath::Square(20.) &&
			FVector::DotProduct(Old->GetForwardVector(), Axis) > .95;
	}))
	{
		if (auto* Pieces = GetWorld()->GetSubsystem<UFieldFragments>()) Pieces->Chip(*Mesh, Point, Surface.ImpactNormal);
	}

	// Ordered weak entries tolerate lifespan expiry and destruction of the entire prop.
	Marks.RemoveAll([&](const auto& Entry)
	{
		auto* Old = Entry.Get();
		if (!Old) return true;
		if (Old->GetAttachParent() != Mesh || !Old->GetComponentLocation().Equals(Point, .6) ||
			FVector::DotProduct(Old->GetForwardVector(), Axis) < .99) return false;
		Old->DestroyComponent();
		return true;
	});
	if (Marks.Num() >= MaxMarks)
	{
		Marks[0]->DestroyComponent();
		Marks.RemoveAt(0, 1, EAllowShrinking::No);
	}

	// Keep visual variation independent of simulation RNG. DecalColor.rg selects an
	// atlas tile without a separate material instance per shot.
	FRandomStream Random(GetTypeHash(FIntVector(Point * 10.)));
	const int32 Tile = int32(Kind) + Random.RandRange(0, Kind == EFinish::Stone ? 3 : 2);
	const float Radius = Random.FRandRange(5.3f, 6.4f) *
		(Kind == EFinish::Metal ? .77f : Kind == EFinish::Earth ? 1.18f : 1.f);
	FRotator Rotation = Axis.Rotation();
	// Local decal U runs along Z at zero roll. Keep the crate splits close to the planks.
	Rotation.Roll = Kind == EFinish::Wood && Mesh->GetStaticMesh()->GetFName() == TEXT("SM_PineCrate") ?
		Random.FRandRange(-6.f, 6.f) : Random.FRandRange(0.f, 360.f);
	auto* Mark = NewObject<UDecalComponent>(Mesh->GetOwner(), NAME_None, RF_Transient);
	Mark->SetDecalMaterial(Material);
	Mark->DecalColor = FLinearColor((Tile % 4) * .25f, (Tile / 4) * .25f, 0.f);
	Mark->DecalSize = FVector(.24, Radius, Radius);
	Mark->FadeScreenSize = .001f;
	Mark->bDestroyOwnerAfterFade = false;
	Mark->FadeInStartDelay = .035f;
	Mark->FadeInDuration = .055f;
	Mark->FadeStartDelay = 14.f;
	Mark->FadeDuration = 3.f;
	Mark->SetAbsolute(false, false, true);
	Mark->SetupAttachment(Mesh);
	Mark->SetWorldLocationAndRotation(Point, Rotation);
	Mark->RegisterComponent();
	Marks.Add(Mark);
}
