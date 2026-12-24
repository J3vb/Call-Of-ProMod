#include "Equipment/FieldFlash.h"

#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Equipment/FieldTuning.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "Replays/Killcam.h"

namespace FieldFlash
{
	const FName Muzzle(TEXT("muzzle"));
	// Length, width and height in metres. The flame fills the middle of this box.
	const FVector Box(.26, .16, .16);
	constexpr float LightCandela = 5.f;
	/** Closer to a wall than this the light gets weaker, so the wall is never lit brighter than from here.
		That is just over 1 lux. A shaded street turned white at 14. */
	constexpr double FullLight = 200.;
	constexpr double WallGap = 35.;
}

UFieldFlash::UFieldFlash()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	bAffectDynamicIndirectLighting = false;
	bAffectDistanceFieldLighting = false;
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetGenerateOverlapEvents(false);
	SetCanEverAffectNavigation(false);
	SetCastShadow(false);
	SetVisibleInRayTracing(false);
}

UFieldFlash* UFieldFlash::Build(USkeletalMeshComponent* Gun, bool bFirstPerson, bool bOnlyOwner)
{
	if (!IsValid(Gun) || !FApp::CanEverRender() || !Gun->DoesSocketExist(FieldFlash::Muzzle) ||
		!FPackageName::DoesPackageExist(MaterialPackage)) return nullptr;
	auto* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	auto* Material = LoadObject<UMaterialInterface>(nullptr, MaterialPackage);
	if (!Cube || !Material) return nullptr;
#if WITH_EDITOR
	// In PIE an unfinished shader would draw an opaque box.
	Material->EnsureIsComplete();
#endif
	auto* Flash = NewObject<UFieldFlash>(Gun->GetOwner(), NAME_None, RF_Transient);
	Flash->SetMobility(EComponentMobility::Movable);
	Flash->SetStaticMesh(Cube);
	Flash->Look = UMaterialInstanceDynamic::Create(Material, Flash);
	Flash->SetMaterial(0, Flash->Look);
	Flash->SetOnlyOwnerSee(bOnlyOwner);
	if (bFirstPerson) Flash->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	// The cloud of a smoke grenade draws over the flash of somebody else, never over your own.
	Flash->SetTranslucentSortPriority(bFirstPerson ? 1 : -1);
	Flash->SetupAttachment(Gun, FieldFlash::Muzzle);
	Flash->SetVisibility(Gun->GetVisibleFlag());
	Flash->SetHiddenInGame(Gun->bHiddenInGame);
	Flash->RegisterComponent();

	auto* Glow = NewObject<UPointLightComponent>(Gun->GetOwner(), NAME_None, RF_Transient);
	Glow->SetMobility(EComponentMobility::Movable);
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(0.f);
	Glow->SetLightColor(FLinearColor(1.f, .6f, .28f));
	Glow->SetAttenuationRadius(LightReach);
	Glow->SetCastShadows(false);
	// Bounced light would spread to the rest of the room and linger there.
	Glow->SetIndirectLightingIntensity(0.f);
	Glow->SetVolumetricScatteringIntensity(0.f);
	Glow->SetupAttachment(Gun, FieldFlash::Muzzle);
	Glow->RegisterComponent();
	Flash->Light = Glow;
	Flash->Stop();
	return Flash;
}

void UFieldFlash::Fire(int32 Slot, float Aim)
{
	const auto* Gun = Cast<USkeletalMeshComponent>(GetAttachParent());
	if (!Gun) return;
	// The bone has no fixed direction in the older models. The barrel runs from the grip to the muzzle.
	const FTransform Frame = Gun->GetSocketTransform(FieldFlash::Muzzle, RTS_Component);
	const FQuat Barrel = FQuat::FindBetweenNormals(FVector::ForwardVector, Frame.GetLocation().GetSafeNormal2D());
	const FQuat Local = Frame.GetRotation().Inverse() * Barrel;
	const double Size = (FieldTuning::Weapon(Slot).Action == FieldTuning::EAction::Pistol ? .7 : 1.) *
		FMath::FRandRange(.85, 1.1) * (1. - .35 * Aim);
	SetRelativeScale3D(FieldFlash::Box * Size);
	SetRelativeLocationAndRotation(Local.RotateVector(FVector(FieldFlash::Box.X * 50. * Size, 0, 0)), Local);
	Look->SetScalarParameterValue(TEXT("Seed"), FMath::FRandRange(0.f, 30.f));
	Age = 0.f;
	bFresh = true;
	PlaceLight();
	Show(1.f);
	SetComponentTickEnabled(true);
}

void UFieldFlash::Stop()
{
	Show(0.f);
	SetComponentTickEnabled(false);
}

void UFieldFlash::Show(float Amount)
{
	// The view passes hiding and showing on to everything on the weapon, also behind a scope.
	// So the flash never uses those switches. Without strength it is black, and too small to cost anything.
	Strength = Amount;
	Look->SetScalarParameterValue(TEXT("Strength"), Strength);
	if (Strength <= 0.f) SetRelativeScale3D(FVector(.001));
	// A killcam hides the live soldiers, but not their lights.
	if (Light) Light->SetIntensity(UKillcam::Showing(this) ? 0.f : FieldFlash::LightCandela * Strength * Dim);
}

void UFieldFlash::PlaceLight()
{
	Dim = 1.f;
	if (!Light) return;
	Light->SetRelativeLocation(FVector::ZeroVector);
	const auto* Pawn = Cast<APawn>(GetOwner());
	const auto* World = GetWorld();
	if (!Pawn || !World) return;
	// Right against a wall the muzzle sticks into it. A light in there leaves the wall dark and lights the edges around it.
	const FVector Eye = Pawn->GetPawnViewLocation();
	const FVector Muzzle = Light->GetComponentLocation();
	const FVector Line = (Muzzle - Eye).GetSafeNormal();
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldFlash), false, Pawn);
	FHitResult Wall;
	if (!World->LineTraceSingleByChannel(Wall, Eye, Muzzle + Line * FieldFlash::FullLight, ECC_Visibility, Query)) return;
	const double Reach = FMath::Clamp(Wall.Distance - FieldFlash::WallGap, 0., FVector::Dist(Eye, Muzzle));
	Light->SetWorldLocation(Eye + Line * Reach);
	Dim = float(FMath::Clamp(FMath::Square((Wall.Distance - Reach) / FieldFlash::FullLight), 0., 1.));
}

void UFieldFlash::TickComponent(float DeltaSeconds, ELevelTick TickType, FActorComponentTickFunction* Tick)
{
	Super::TickComponent(DeltaSeconds, TickType, Tick);
	// One whole frame at least, also when a slow frame lasts longer than the flash.
	if (bFresh)
	{
		bFresh = false;
		return;
	}
	Age += DeltaSeconds;
	if (Age >= Seconds) Stop();
	else Show(1.f - .6f * Age / Seconds);
}

void UFieldFlash::OnComponentDestroyed(bool bDestroyingHierarchy)
{
	if (IsValid(Light)) Light->DestroyComponent();
	Light = nullptr;
	Super::OnComponentDestroyed(bDestroyingHierarchy);
}
