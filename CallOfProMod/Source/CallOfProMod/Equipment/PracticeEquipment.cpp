#include "Equipment/PracticeEquipment.h"

#include "Animation/AnimSequence.h"
#include "CallOfProModCharacter.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldPracticeTarget.h"
#include "Equipment/FieldView.h"
#include "Movement/ClassicMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "UI/ProModHUD.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	// Try a distant lane first, moving in when a wall or platform cuts it short.
	bool FindTargetFloor(const ACallOfProModCharacter& Player, const FVector& Eye, const FVector& Direction, FVector& Floor)
	{
		const UWorld* World = Player.GetWorld();
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldTargetPlacement), false, &Player);
		for (const float Distance : {1000.f, 750.f, 500.f, 390.f, 195.f})
		{
			const FVector Start = Player.GetActorLocation() + Direction * Distance;
			FHitResult Hit;
			if (!World->LineTraceSingleByObjectType(Hit, Start, Start - FVector(0, 0, 230),
				FCollisionObjectQueryParams(ECC_WorldStatic), Query) ||
				Hit.bStartPenetrating || Hit.ImpactNormal.Z < .99f) continue;

			// Leave room for the full operator and a clear shot to the chest from the spawn.
			if (World->OverlapBlockingTestByChannel(Hit.ImpactPoint + FVector(0, 0, 92), FQuat::Identity,
				ECC_Pawn, FCollisionShape::MakeCapsule(45.f, 90.f), Query)) continue;
			if (World->SweepTestByChannel(Eye, Hit.ImpactPoint + FVector(0, 0, 130), FQuat::Identity,
				ECC_Visibility, FCollisionShape::MakeSphere(12.f), Query)) continue;
			// Reserve the full landing area behind the boots, including the dropped rifle.
			const FVector Landing = Hit.ImpactPoint + Direction * 55.;
			if (World->OverlapBlockingTestByChannel(Landing + FVector(0,0,50), Direction.ToOrientationQuat(),
				ECC_Pawn, FCollisionShape::MakeBox(FVector(94,66,47)), Query)) continue;
			FHitResult Support;
			const FVector Head = Hit.ImpactPoint + Direction * 110.;
			if (!World->LineTraceSingleByChannel(Support, Head + FVector(0,0,10), Head - FVector(0,0,10),
				ECC_Pawn, Query) || FMath::Abs(Support.ImpactPoint.Z - Hit.ImpactPoint.Z) > 2.) continue;
			Floor = Hit.ImpactPoint;
			return true;
		}
		return false;
	}

	// The two teams of Crash start at opposite ends of the X axis.
	TArray<FTransform> FindOpposingStarts(const ACallOfProModCharacter& Player)
	{
		TArray<FTransform> Starts;
		const UWorld* World = Player.GetWorld();
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldOpponentPlacement), false, &Player);
		for (int32 I = 1; I <= 10; ++I)
		{
			const FName Tag(*FString::Printf(TEXT("Quarter%d"), I));
			for (TActorIterator<APlayerStart> It(World); It; ++It)
			{
				const FVector Start = It->GetActorLocation();
				if (It->PlayerStartTag != Tag || (Start.X > 0.) == (Player.GetActorLocation().X > 0.)) continue;
				FHitResult Hit;
				if (World->LineTraceSingleByObjectType(Hit, Start, Start - FVector(0,0,180),
					FCollisionObjectQueryParams(ECC_WorldStatic), Query) && !Hit.bStartPenetrating)
				{
					Starts.Emplace(FRotator(0., It->GetActorRotation().Yaw, 0.), Hit.ImpactPoint);
				}
				break;
			}
		}
		return Starts;
	}

	// Reserve the left and right flanks first, then fill a third opening. The narrower
	// apartment starts may need to stagger an operator just behind the player.
	bool FindAllyFloor(const ACallOfProModCharacter& Player, const FVector& Forward, int32 Flank,
		const TArray<TObjectPtr<AFieldPracticeTarget>>& Operators, FVector& Floor)
	{
		const FVector Origin = Player.GetActorLocation();
		const FVector Right(-Forward.Y, Forward.X, 0.);
		const UWorld* World = Player.GetWorld();
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldAllyPlacement), false, &Player);
		static const FVector2D Offsets[] = {
			{205,158}, {175,80}, {180,135}, {320,68}, {100,116},
			{55,150}, {-95,75}, {-70,118}, {-140,170}, {55,245}
		};
		for (const FVector2D& Offset : Offsets)
		{
			for (int32 Side : {-1, 1})
			{
				if (Flank && Flank != Side) continue;
				const FVector Start = Origin + Forward * Offset.X + Right * (Offset.Y * Side);
				const bool bOccupied = Operators.ContainsByPredicate([&](const AFieldPracticeTarget* Other)
				{
					FVector End = Other->GetActorLocation();
					End.Z = Origin.Z;
					return FVector::Dist(Start, End) < 110. || (Other->ActorHasTag(TEXT("FieldTarget")) &&
						FMath::PointDistToSegment(Start, Origin, End) < 54.);
				});
				if (bOccupied) continue;
				FHitResult Hit;
				if (!World->LineTraceSingleByObjectType(Hit, Start, Start - FVector(0,0,180),
					FCollisionObjectQueryParams(ECC_WorldStatic), Query) ||
					Hit.bStartPenetrating || Hit.ImpactNormal.Z < .99f) continue;
				const FVector Chest = Hit.ImpactPoint + FVector(0,0,130);
				if (World->OverlapBlockingTestByChannel(Hit.ImpactPoint + FVector(0,0,92), FQuat::Identity,
					ECC_Pawn, FCollisionShape::MakeCapsule(45.f,90.f), Query) ||
					World->SweepTestByChannel(Chest, Chest + Forward * 90., FQuat::Identity,
						ECC_Pawn, FCollisionShape::MakeSphere(17.f), Query) ||
					World->LineTraceTestByChannel(Player.GetPawnViewLocation(), Chest, ECC_Visibility, Query)) continue;
				Floor = Hit.ImpactPoint;
				return true;
			}
		}
		return false;
	}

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
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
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
	ClearRange();
	Super::EndPlay(EndPlayReason);
}

void UPracticeEquipment::Equip(int32 WeaponIndex)
{
	if (IsFieldRange())
	{
		if (!FieldTuning::IsWeapon(WeaponIndex) && WeaponIndex != FieldTuning::Unarmed) return;
		EquippedIndex = WeaponIndex;
		auto* PC = Cast<APlayerController>(GetOwner());
		auto* Character = Cast<ACallOfProModCharacter>(PC->GetPawn());
		if (!HasBegunPlay() || !Character || !PC->PlayerCameraManager) return;
		if (!Feet)
		{
			StartRange(PC, Character);
			return;
		}
		if (EquippedIndex == FieldTuning::Unarmed) ClearOperator();
		else if (!View) DressOperator(PC, Character);
		return;
	}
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
	ClearRange();
	auto* PC = Cast<APlayerController>(GetOwner());
	auto* Character = Cast<ACallOfProModCharacter>(NewPawn);
	if (IsFieldRange())
	{
		if (Character && PC->PlayerCameraManager) StartRange(PC, Character);
		return;
	}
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

bool UPracticeEquipment::IsFieldRange() const
{
	const auto* PC = Cast<APlayerController>(GetOwner());
	if (!PC || !PC->IsLocalPlayerController() || PC->GetNetMode() != NM_Standalone ||
		!PC->GetGameInstance() || PC->GetGameInstance()->GetNumLocalPlayers() != 1) return false;
	const FString Level = UGameplayStatics::GetCurrentLevelName(PC, true);
	return Level == TEXT("Lvl_FirstPerson") || Level == TEXT("Lvl_Wawa") || Level == TEXT("Lvl_Crash");
}

void UPracticeEquipment::StartRange(APlayerController* PC, ACallOfProModCharacter* Character)
{
	if (!Character->FindComponentByClass<UFieldHealthComponent>())
	{
		NewObject<UFieldHealthComponent>(Character, NAME_None, RF_Transient)->RegisterComponent();
	}
	Feet = NewObject<USceneComponent>(Character, NAME_None, RF_Transient);
	Feet->SetupAttachment(Character->GetCapsuleComponent());
	Feet->SetRelativeLocation(FVector(0,0,-Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
	Feet->RegisterComponent();
	// Preserve the original mesh hierarchy for the character's camera and movement logic.
	if (Character->GetFirstPersonMesh()->IsVisible())
	{
		HiddenMesh = Character->GetFirstPersonMesh();
		HiddenMesh->SetVisibility(false);
	}
	if (Character->GetMesh()->IsVisible())
	{
		HiddenBody = Character->GetMesh();
		HiddenBody->SetVisibility(false);
	}
	const FString Level = UGameplayStatics::GetCurrentLevelName(PC, true);
	bCrashRange = Level == TEXT("Lvl_Crash");
	if (FieldTuning::IsWeapon(EquippedIndex)) DressOperator(PC,Character);
	const auto SpawnTarget = [this](const FVector& Floor, const FRotator& Facing, bool bAlly = false)
	{
		const int32 I = Targets.Num();
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		auto* Target = GetWorld()->SpawnActor<AFieldPracticeTarget>(Floor, Facing, Params);
		if (!Target) return;
		if (!Target->Setup(!bAlly && (bCrashRange || I == 1), I % 2, bAlly, I % 4))
		{
			Target->Destroy();
			return;
		}
		Targets.Add(Target);
	};

	if (Level == TEXT("Lvl_Wawa"))
	{
		// Keep the court's diagonals open and the three shooting lanes reproducible.
		SpawnTarget(FVector(-250, -1090, 0), FRotator(0, 90, 0));
		SpawnTarget(FVector(140, -1090, 0), FRotator(0, 90, 0));
		SpawnTarget(FVector(0, 1140, 0), FRotator(0, -90, 0));
	}
	else if (bCrashRange)
	{
		// The opposing team waits at its own end of the map, as in a match.
		for (const FTransform& Start : FindOpposingStarts(*Character))
		{
			if (Targets.Num() == 3) break;
			SpawnTarget(Start.GetLocation(), Start.Rotator());
		}
		const FRotator Facing(0., Character->GetActorRotation().Yaw, 0.);
		for (int32 Flank : {-1, 1, 0})
		{
			FVector Floor;
			if (FindAllyFloor(*Character, Facing.Vector(), Flank, Targets, Floor)) SpawnTarget(Floor, Facing, true);
		}
	}
	else
	{
		// Find clear lanes from the player start on Training.
		const FVector Eye = Character->GetPawnViewLocation();
		const double Yaw = Character->GetActorRotation().Yaw;
		for (const int32 Offset : {0, -24, 24, -48, 48, -72, 72, -96, 96, -120, 120, -144, 144, 180})
		{
			if (Targets.Num() == 3) break;
			const FVector Direction = FRotator(0, Yaw + Offset, 0).Vector();
			FVector Floor;
			if (FindTargetFloor(*Character, Eye, Direction, Floor)) SpawnTarget(Floor, (-Direction).Rotation());
		}
	}
	SetComponentTickEnabled(true);
}

void UPracticeEquipment::ClearOperator()
{
	Combat.SetWeapon(nullptr);
	if (View) View->Clear();
	if (BodyView) BodyView->Clear();
	View = BodyView = nullptr;
}

void UPracticeEquipment::ClearRange()
{
	SetComponentTickEnabled(false);
	Combat.Reset(Cast<APlayerController>(GetOwner()));
	ClearOperator();
	for (AActor* Target : Targets) if (IsValid(Target)) Target->Destroy();
	Targets.Reset();
	bCrashRange = false;
	if (IsValid(Feet)) Feet->DestroyComponent();
	Feet = nullptr;
	if (HiddenBody.IsValid()) HiddenBody->SetVisibility(true);
	HiddenBody.Reset();
	LandTime = 0;
	bInAir = false;
}

void UPracticeEquipment::DressOperator(APlayerController* PC, ACallOfProModCharacter* Character)
{
	ClearOperator();
	if (!FieldTuning::IsWeapon(EquippedIndex) || !Feet || !PC->PlayerCameraManager) return;
	View = NewObject<UFieldView>(this);
	BodyView = NewObject<UFieldView>(this);
	if (!View->Setup(Character,PC->PlayerCameraManager->GetRootComponent(),true,IsHeritage(),EquippedIndex) ||
		!BodyView->Setup(Character,Feet,false,IsHeritage(),EquippedIndex))
	{
		UE_LOG(LogTemp, Error, TEXT("Field practice failed to load the operator or weapon rig"));
		ClearOperator();
		return;
	}
	Combat.SetWeapon(View->GetWeapon());
}

void UPracticeEquipment::ToggleOutfit()
{
	if (!IsFieldRange() || bCrashRange) return;
	bHeritage = !bHeritage;
	auto* PC = CastChecked<APlayerController>(GetOwner());
	if (auto* Character = Cast<ACallOfProModCharacter>(PC->GetPawn()))
	{
		Combat.CancelInput();
		DressOperator(PC,Character);
	}
}

bool UPracticeEquipment::HandleFieldInput(FKey Key, EInputEvent Event)
{
	if (Key != EKeys::LeftMouseButton && Key != EKeys::RightMouseButton && Key != EKeys::R && Key != EKeys::B) return false;
	if (!IsFieldRange()) return false;
	if (Key == EKeys::B)
	{
		if (Event == IE_Pressed) ToggleOutfit();
	}
	else Combat.Input(Key,Event);
	return true;
}

FName UPracticeEquipment::MovementPose(const ACallOfProModCharacter& Character, float Dt)
{
	const auto* Move = Character.GetClassicMovement();
	if (Move->IsMantling())
	{
		bInAir = true;
		return TEXT("Mantle");
	}
	if (Move->IsFalling())
	{
		bInAir = true;
		return TEXT("Jump");
	}
	if (bInAir) LandTime = .3f;
	bInAir = false;
	LandTime = FMath::Max(0.f, LandTime - Dt);
	if (Move->IsProne()) return TEXT("Prone");
	if (Character.bIsCrouched) return TEXT("Crouch");
	if (Move->GetLeanDirection() != 0) return Move->GetLeanDirection() < 0 ? TEXT("LeanL") : TEXT("LeanR");
	if (LandTime > 0) return TEXT("Land");
	if (Move->IsSprinting()) return TEXT("Sprint");
	return Character.GetVelocity().SizeSquared2D() > 25 ? TEXT("Walk") : TEXT("Idle");
}

void UPracticeEquipment::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* Tick)
{
	Super::TickComponent(Dt, TickType, Tick);
	auto* PC = Cast<APlayerController>(GetOwner());
	auto* Character = PC ? Cast<ACallOfProModCharacter>(PC->GetPawn()) : nullptr;
	if (!Character || !IsValid(Feet)) return;
	const auto* HUD = Cast<AProModHUD>(PC->GetHUD());
	Combat.Tick(PC, Dt, EquippedIndex, View && HUD && HUD->GetPage() == ProMod::EFrontPage::Play);
	Feet->SetRelativeLocation(FVector(0,0,-Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
	const FName Motion = MovementPose(*Character,Dt);
	if (View && BodyView)
	{
		FFieldAction Action;
		if (FieldTuning::IsWeapon(EquippedIndex))
		{
			const auto& Spec = FieldTuning::Spec(EquippedIndex);
			Action.Seconds = Spec.ReloadSeconds(Combat.bEmptyReload, Combat.GetLoads());
			Action.Rounds = Spec.Rounds;
			Action.bFromEmpty = Combat.bEmptyReload;
			Action.bEmpty = !Combat.Ammo;
		}
		View->SetAction(Action);
		BodyView->SetAction(Action);
		View->SetMantle(Character->GetClassicMovement()->GetMantleSeconds());
		View->Update(Dt,EquippedIndex,Combat.Aim,Combat.Reload,Combat.Kick,Motion,Combat.bCycling);
		BodyView->Move(FFieldGait::Of(*Character));
		BodyView->Update(Dt,EquippedIndex,Combat.Aim,Combat.Reload,Combat.Kick,Motion,Combat.bCycling);
	}
	for (AFieldPracticeTarget* Target : Targets)
	{
		if (IsValid(Target)) Target->Update(Dt);
	}
}
