#include "Equipment/PracticeEquipment.h"

#include "Animation/AnimSequence.h"
#include "CallOfProModCharacter.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/PlayerController.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	USkeletalMeshComponent* CreateViewMesh(ACallOfProModCharacter* Character, USkeletalMesh* Mesh)
	{
		auto* Component = NewObject<USkeletalMeshComponent>(Character, NAME_None, RF_Transient);
		Component->SetCollisionProfileName(TEXT("NoCollision"));
		Component->SetGenerateOverlapEvents(false);
		Component->SetCanEverAffectNavigation(false);
		Component->SetOnlyOwnerSee(true);
		Component->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		Component->SetCastShadow(false);
		Component->SetVisibleInRayTracing(false);
		Component->SetSkeletalMesh(Mesh);
		return Component;
	}
}

UPracticeEquipment::UPracticeEquipment()
{
	PrimaryComponentTick.bCanEverTick = false;
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Rifle(TEXT("/Game/Weapons/Rifle/Meshes/SKM_Rifle.SKM_Rifle"));
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Launcher(TEXT("/Game/Weapons/GrenadeLauncher/Meshes/SKM_GrenadeLauncher.SKM_GrenadeLauncher"));
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Pistol(TEXT("/Game/Weapons/Pistol/Meshes/SKM_Pistol.SKM_Pistol"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> RifleIdle(TEXT("/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS.MF_Rifle_Idle_ADS"));
	static ConstructorHelpers::FObjectFinder<UAnimSequence> PistolIdle(TEXT("/Game/Characters/Mannequins/Anims/Pistol/MF_Pistol_Idle_ADS.MF_Pistol_Idle_ADS"));
	WeaponMeshes = { Rifle.Object, Launcher.Object, Pistol.Object };
	RiflePose = RifleIdle.Object;
	PistolPose = PistolIdle.Object;
}

void UPracticeEquipment::BeginPlay()
{
	Super::BeginPlay();
	if (auto* PC = Cast<APlayerController>(GetOwner()))
	{
		PC->OnPossessedPawnChanged.AddDynamic(this, &UPracticeEquipment::OnPawnChanged);
		OnPawnChanged(nullptr, PC->GetPawn());
	}
}

void UPracticeEquipment::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (auto* PC = Cast<APlayerController>(GetOwner()))
	{
		PC->OnPossessedPawnChanged.RemoveDynamic(this, &UPracticeEquipment::OnPawnChanged);
	}
	ClearVisuals();
	Super::EndPlay(EndPlayReason);
}

void UPracticeEquipment::Equip(int32 WeaponIndex)
{
	if (WeaponIndex < 0 || WeaponIndex > 3 || (EquippedIndex == WeaponIndex && IsValid(Weapon)))
	{
		return;
	}
	EquippedIndex = WeaponIndex;
	if (const auto* PC = Cast<APlayerController>(GetOwner()); PC && HasBegunPlay())
	{
		OnPawnChanged(nullptr, PC->GetPawn());
	}
}

void UPracticeEquipment::OnPawnChanged(APawn* OldPawn, APawn* NewPawn)
{
	ClearVisuals();
	const auto* PC = Cast<APlayerController>(GetOwner());
	auto* Character = Cast<ACallOfProModCharacter>(NewPawn);
	if (!Character || !PC || !PC->IsLocalPlayerController() || !PC->PlayerCameraManager
		|| !WeaponMeshes.IsValidIndex(EquippedIndex) || !WeaponMeshes[EquippedIndex])
	{
		return;
	}

	USkeletalMeshComponent* Body = Character->GetFirstPersonMesh();
	UAnimSequence* Pose = EquippedIndex == 2 ? PistolPose.Get() : RiflePose.Get();
	static const FName GripName(TEXT("HandGrip_R"));
	if (!Body || !Body->GetSkeletalMeshAsset() || !Body->DoesSocketExist(GripName) || !Pose)
	{
		return;
	}

	// Follow the final camera transform, including the movement prototype's lean and stance offsets.
	Arms = CreateViewMesh(Character, Body->GetSkeletalMeshAsset());
	Arms->SetupAttachment(PC->PlayerCameraManager->GetRootComponent());
	Arms->RegisterComponent();
	Arms->HideBoneByName(TEXT("neck_01"), PBO_None);
	Arms->PlayAnimation(Pose, true);
	Arms->TickAnimation(0.f, false);
	Arms->RefreshBoneTransforms();

	// Align the animated socket once, leaving the idle motion intact. The barrels point along local +Y.
	static const FVector GripOffsets[] = { FVector(23, 13, -21.5), FVector(23, 14, -24), FVector(44, 9, -19) };
	const bool bPistol = EquippedIndex == 2;
	const FTransform Grip = Arms->GetSocketTransform(GripName, RTS_Component);
	const FRotator Stance = bPistol ? FRotator(5, -6, 0) : FRotator(11, 2, 0);
	const FQuat Aim = Stance.Quaternion() * FRotator(0, -90, 0).Quaternion();
	const FTransform Target(Aim, GripOffsets[EquippedIndex], Grip.GetScale3D());
	Arms->SetRelativeTransform(Grip.Inverse() * Target);

	Weapon = CreateViewMesh(Character, WeaponMeshes[EquippedIndex]);
	Weapon->SetupAttachment(Arms, GripName);
	// Fit the fore-end to the support palm in the mannequin's two-handed idle.
	if (bPistol)
	{
		Arms->HideBoneByName(TEXT("upperarm_l"), PBO_None);
	}
	else
	{
		Weapon->SetRelativeLocationAndRotation(FVector(1.25, 0, -0.5), FRotator(0, -11, 7));
	}
	Weapon->RegisterComponent();
	if (Body->IsVisible())
	{
		Body->SetVisibility(false);
		HiddenMesh = Body;
	}
}

void UPracticeEquipment::ClearVisuals()
{
	if (IsValid(Weapon))
	{
		Weapon->DestroyComponent();
	}
	Weapon = nullptr;
	if (IsValid(Arms))
	{
		Arms->DestroyComponent();
	}
	Arms = nullptr;
	if (USkeletalMeshComponent* Mesh = HiddenMesh.Get())
	{
		Mesh->SetVisibility(true);
	}
	HiddenMesh.Reset();
}
