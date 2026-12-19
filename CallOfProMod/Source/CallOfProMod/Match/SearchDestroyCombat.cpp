#include "Match/SearchDestroyCombat.h"

#include "CallOfProModCharacter.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldView.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Movement/ClassicMovementComponent.h"
#include "Net/UnrealNetwork.h"

void FSearchDestroyLife::Apply(int32 Amount, double Now)
{
	if (Health <= 0 || Amount <= 0) return;
	Health = FMath::Max(0, Health - Amount);
	RecoverAt = Now + 5.;
	bCritical = Health <= 55;
}

void FSearchDestroyLife::Recover(double Now)
{
	if (Health <= 0 || Health == 100 || Now < RecoverAt) return;
	if (!bCritical) Health = 100;
	else
	{
		const int32 Steps = 1 + FMath::FloorToInt32((Now - RecoverAt) / .05 + 1.e-8);
		Health = FMath::Min(100, Health + 10 * Steps);
		RecoverAt += Steps * .05;
	}
}

bool FSearchDestroyRifle::TryShot(FSearchDestroyGunPose& Pose, double Now)
{
	if (Pose.ActionEnd > 0 || Ammo[Pose.Slot] <= 0 || Now + 1.e-8 < NextShot || Now < ReadyAt ||
		(Pose.Slot == 1 && bBoltPending)) return false;
	--Ammo[Pose.Slot];
	// No catch-up bursts after a hitch or a batch of input RPCs.
	NextShot = Now + SearchDestroyDamage::Spec(Pose.Slot).Interval;
	if (Pose.Slot == 1)
	{
		bBoltPending = true;
		Update(Pose, Now);
	}
	return true;
}

void FSearchDestroyRifle::StartReload(FSearchDestroyGunPose& Pose, double Now)
{
	const int32 Loaded = Ammo[Pose.Slot];
	const auto& Spec = SearchDestroyDamage::Spec(Pose.Slot);
	if (Now < ReadyAt || Loaded >= Spec.Capacity || Reserve[Pose.Slot] <= 0) return;
	if (Pose.Slot == 1 && bBoltPending)
	{
		bReloadQueued = true;
		return;
	}
	if (Pose.ActionEnd > 0) return;
	Pose.ActionStart = Now;
	Pose.ActionEnd = Now + (Loaded ? Spec.Reload : Spec.EmptyReload);
}

void FSearchDestroyRifle::Update(FSearchDestroyGunPose& Pose, double Now)
{
	if (Now < ReadyAt || Now < Pose.ActionEnd) return;
	if (Pose.ActionEnd > 0)
	{
		if (Pose.bCycling) bBoltPending = false;
		else
		{
			const int32 Slot = Pose.Slot;
			const int32 Transfer = FMath::Min(SearchDestroyDamage::Spec(Slot).Capacity - Ammo[Slot], Reserve[Slot]);
			Ammo[Slot] += Transfer;
			Reserve[Slot] -= Transfer;
		}
		Pose.ActionEnd = 0;
		Pose.bCycling = false;
	}
	if (Pose.Slot == 1 && bBoltPending)
	{
		Pose.bCycling = true;
		Pose.ActionStart = Now;
		Pose.ActionEnd = Now + SearchDestroyDamage::Alder.Interval;
	}
	else if (bReloadQueued)
	{
		bReloadQueued = false;
		StartReload(Pose, Now);
	}
}

void FSearchDestroyRifle::Interrupt(FSearchDestroyGunPose& Pose)
{
	Pose.ActionEnd = 0;
	Pose.bCycling = false;
	bReloadQueued = false;
	// A stopped bolt must still cycle before the next Alder shot.
}

void FSearchDestroyRifle::Select(FSearchDestroyGunPose& Pose, int32 Slot, double Now)
{
	if (Slot == Pose.Slot || (Slot != 0 && Slot != 1) || Now < ReadyAt) return;
	Interrupt(Pose);
	Pose.Slot = Slot;
	ReadyAt = Now + 14. / 30.;
}

USearchDestroyCombat::USearchDestroyCombat()
{
	SetIsReplicatedByDefault(true);
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void USearchDestroyCombat::EquipForLife(uint8 Weapon, uint8 Outfit)
{
	if (!GetOwner()->HasAuthority() || Weapon > 1 || Outfit > 1) return;
	Pose.Slot = Weapon;
	Pose.bHeritage = Outfit == 1;
}

void USearchDestroyCombat::BeginPlay()
{
	Super::BeginPlay();
	if (!GetWorld()->GetGameState<ASearchDestroyGameState>()) return;
	auto* Character = CastChecked<ACallOfProModCharacter>(GetOwner());
	Character->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	SetComponentTickEnabled(true);
}

void USearchDestroyCombat::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Arms) Arms->Clear();
	if (Body) Body->Clear();
	Super::EndPlay(Reason);
}

void USearchDestroyCombat::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(USearchDestroyCombat, Rifle, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(USearchDestroyCombat, Life, COND_OwnerOnly);
	DOREPLIFETIME(USearchDestroyCombat, Pose);
}

bool USearchDestroyCombat::HandleInput(FKey Key, EInputEvent Event)
{
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!State) return false;
	const bool bFire = Key == EKeys::LeftMouseButton || Key == EKeys::Gamepad_RightTrigger;
	const bool bAim = Key == EKeys::RightMouseButton || Key == EKeys::Gamepad_LeftTrigger;
	const bool bPrimary = Key == EKeys::One || Key == EKeys::Gamepad_DPad_Up;
	const bool bSecondary = Key == EKeys::Two || Key == EKeys::Gamepad_DPad_Right;
	if (!bFire && !bAim && !bPrimary && !bSecondary && Key != EKeys::R && Key != EKeys::Gamepad_RightShoulder) return false;
	const bool bDown = Event == IE_Pressed || Event == IE_DoubleClick;
	if (!bDown && Event != IE_Released) return true;
	if (bAim) bAimHeld = bDown;
	else if (bFire) ServerInput(State->Snapshot().Round, bDown ? ESearchDestroyGunInput::Press : ESearchDestroyGunInput::Release);
	else if (bDown) ServerInput(State->Snapshot().Round, bPrimary ? ESearchDestroyGunInput::Primary :
		bSecondary ? ESearchDestroyGunInput::Secondary : ESearchDestroyGunInput::Reload);
	return true;
}

void USearchDestroyCombat::CancelInput()
{
	bAimHeld = false;
	if (IsComponentTickEnabled() && CastChecked<APawn>(GetOwner())->IsLocallyControlled())
	{
		ServerInput(0, ESearchDestroyGunInput::Cancel);
	}
}

void USearchDestroyCombat::ServerInput_Implementation(uint32 Round, ESearchDestroyGunInput Input)
{
	// The RPC is bound to the owning pawn. A new pawn is spawned each round.
	if (Input == ESearchDestroyGunInput::Cancel || Input == ESearchDestroyGunInput::Release)
	{
		bTriggerHeld = false;
		if (Input == ESearchDestroyGunInput::Cancel) Rifle.Interrupt(Pose);
		return;
	}
	if (Input != ESearchDestroyGunInput::Press && Input != ESearchDestroyGunInput::Reload &&
		Input != ESearchDestroyGunInput::Primary && Input != ESearchDestroyGunInput::Secondary) return;
	if (Input == ESearchDestroyGunInput::Press && bTriggerHeld) return;
	bTriggerHeld = Input == ESearchDestroyGunInput::Press;
	TriggerRound = Round;
	AdvanceWeapon(*CastChecked<ACallOfProModCharacter>(GetOwner()), Input);
}

void USearchDestroyCombat::AdvanceWeapon(ACallOfProModCharacter& Shooter, ESearchDestroyGunInput Input)
{
	auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>();
	const auto* PC = Cast<APlayerController>(Shooter.GetController());
	if (!Mode || !PC || PC->GetPawn() != &Shooter || Life.Health <= 0 || Shooter.GetClassicMovement()->IsSprinting()
		|| !Mode->CanFight(&Shooter, TriggerRound))
	{
		bTriggerHeld = false;
		Rifle.Interrupt(Pose);
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	Rifle.Update(Pose, Now);
	if (Input == ESearchDestroyGunInput::Primary || Input == ESearchDestroyGunInput::Secondary)
	{
		if (GetWorld()->GetGameState<ASearchDestroyGameState>()->bProMod) return;
		Rifle.Select(Pose, Input == ESearchDestroyGunInput::Primary ? 0 : 1, Now);
	}
	else if (Input == ESearchDestroyGunInput::Reload) Rifle.StartReload(Pose, Now);
	if (bTriggerHeld && Rifle.TryShot(Pose, Now))
	{
		MulticastShot();
		TraceShot(Shooter, *Mode);
	}
	if (!GetAmmo() || !SearchDestroyDamage::Spec(Pose.Slot).bAutomatic || IsReloading()) bTriggerHeld = false;
}

void USearchDestroyCombat::TraceShot(ACallOfProModCharacter& Shooter, ASearchDestroyGameMode& Mode)
{
	// Never accept a client origin, hit, damage, timestamp or direction. Use the
	// server's movement pose, collision-limited lean and latest control rotation.
	const FVector Eye = Shooter.GetPawnViewLocation();
	const FVector Direction = Shooter.GetControlRotation().Vector();
	FCollisionQueryParams Query(SCENE_QUERY_STAT(SearchDestroyShot), false, &Shooter);
	if (Eye.ContainsNaN() || Direction.ContainsNaN() ||
		GetWorld()->LineTraceTestByChannel(Shooter.GetActorLocation(), Eye, ECC_Visibility, Query)) return;

	// Clip to solid cover first, then intersect server pose volumes up to that
	// distance. Friendly bodies still stop a shot when friendly fire is off.
	TArray<ACallOfProModCharacter*, TInlineAllocator<10>> Players;
	for (TActorIterator<ACallOfProModCharacter> It(GetWorld()); It; ++It)
	{
		if (*It == &Shooter || !It->IsPlayerControlled()) continue;
		Players.Add(*It);
		Query.AddIgnoredActor(*It);
	}
	const FVector End = Eye + Direction * 10000.;
	FHitResult Cover;
	GetWorld()->LineTraceSingleByChannel(Cover, Eye, End, ECC_Visibility, Query);
	float Closest = Cover.bBlockingHit ? Cover.Time : 1.f;
	ACallOfProModCharacter* Target = nullptr;
	SearchDestroyDamage::EZone Zone = SearchDestroyDamage::EZone::Torso;
	for (auto* Player : Players)
	{
		const auto* Move = Player->GetClassicMovement();
		FTransform FeetFrame = Player->GetActorTransform();
		FeetFrame.AddToTranslation(FVector(0, 0, -Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
		const double Lean = Move->GetLeanDirection() ? FeetFrame.InverseTransformPosition(Player->GetPawnViewLocation()).Y : 0.;
		if (SearchDestroyDamage::TraceBody(FeetFrame.InverseTransformPosition(Eye), FeetFrame.InverseTransformPosition(End),
			Move->IsProne(), Player->bIsCrouched, Lean, Closest, Zone)) Target = Player;
	}
	if (!Target || !Mode.CanDamage(&Shooter, Target)) return;
	auto* Other = Target->FindComponentByClass<USearchDestroyCombat>();
	if (!Other || Other->Life.Health <= 0) return;
	Other->Life.Apply(SearchDestroyDamage::PlayerDamage(Pose.Slot, Zone, Closest * 10000.), GetWorld()->GetTimeSeconds());
	ClientHit();
	if (Other->Life.Health == 0) Mode.Eliminate(Target, &Shooter);
}

void USearchDestroyCombat::ClientHit_Implementation()
{
	HitFeedback = 1.f;
}

void USearchDestroyCombat::MulticastShot_Implementation()
{
	if (GetNetMode() == NM_DedicatedServer || !FApp::CanEverRender()) return;
	Kick = 1.f;
	if (!Flash)
	{
		auto* Model = Arms ? Arms.Get() : Body.Get();
		auto* Gun = Model ? Model->GetWeapon() : nullptr;
		if (!Gun || !GEngine || !GEngine->EmissiveMeshMaterial) return;
		auto* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
		if (!Sphere) return;
		Flash = NewObject<UStaticMeshComponent>(GetOwner(), NAME_None, RF_Transient);
		Flash->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Flash->SetCanEverAffectNavigation(false);
		Flash->SetStaticMesh(Sphere);
		Flash->SetCastShadow(false);
		Flash->SetVisibleInRayTracing(false);
		Flash->SetupAttachment(Gun, TEXT("muzzle"));
		Flash->SetRelativeScale3D(FVector(.085));
		if (Arms)
		{
			Flash->SetOnlyOwnerSee(true);
			Flash->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		}
		auto* Glow = UMaterialInstanceDynamic::Create(GEngine->EmissiveMeshMaterial, Flash);
		Glow->SetVectorParameterValue(TEXT("Color"), FLinearColor(12.f, 5.f, .8f));
		Flash->SetMaterial(0, Glow);
		Flash->RegisterComponent();
	}
	Flash->SetVisibility(true);
}

void USearchDestroyCombat::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* Tick)
{
	Super::TickComponent(Dt, TickType, Tick);
	auto* Character = CastChecked<ACallOfProModCharacter>(GetOwner());
	if (Character->HasAuthority())
	{
		Life.Recover(GetWorld()->GetTimeSeconds());
		if (bTriggerHeld || Pose.ActionEnd > 0 || (Pose.Slot == 1 && Rifle.NeedsCycle()))
		{
			AdvanceWeapon(*Character, ESearchDestroyGunInput::Tick);
		}
	}
	HitFeedback = FMath::Max(0.f, HitFeedback - Dt / .19f);
	if (GetNetMode() != NM_DedicatedServer && FApp::CanEverRender()) UpdateView(*Character, Dt);
}

void USearchDestroyCombat::UpdateView(ACallOfProModCharacter& Character, float Dt)
{
	const auto* State = Character.GetPlayerState<ASearchDestroyPlayerState>();
	if (!State || !State->Slot) return; // Possession and the roster can replicate separately.
	const auto* Capsule = Character.GetCapsuleComponent();
	if (!Body)
	{
		Feet = NewObject<USceneComponent>(&Character, NAME_None, RF_Transient);
		Feet->SetupAttachment(Character.GetCapsuleComponent());
		Feet->RegisterComponent();
		Body = NewObject<UFieldView>(this);
		if (Body->Setup(&Character, Feet, false, Pose.bHeritage, Pose.Slot)) Character.GetMesh()->SetVisibility(false);
	}
	Feet->SetRelativeLocation(FVector(0, 0, -Capsule->GetScaledCapsuleHalfHeight()));
	auto* PC = Cast<APlayerController>(Character.GetController());
	auto* Camera = Character.GetFirstPersonCameraComponent();
	if (!Arms && PC && PC->IsLocalPlayerController() && PC->PlayerCameraManager)
	{
		BaseFov = Camera->FieldOfView;
		Arms = NewObject<UFieldView>(this);
		if (Arms->Setup(&Character, PC->PlayerCameraManager->GetRootComponent(), true, Pose.bHeritage, Pose.Slot))
		{
			Character.GetFirstPersonMesh()->SetVisibility(false);
		}
	}
	const auto* Move = Character.GetClassicMovement();
	const bool bAim = bAimHeld && !State->bHolding && Pose.ActionEnd == 0 && !Move->IsSprinting();
	const auto& Spec = SearchDestroyDamage::Spec(Pose.Slot);
	Aim = FMath::FInterpConstantTo(Aim, bAim ? 1.f : 0.f, Dt, 1.f / (bAim ? Spec.AimIn : Spec.AimOut));
	if (Arms) Camera->SetFieldOfView(BaseFov * FMath::Lerp(1.f, Spec.Zoom, FMath::SmoothStep(0.f, 1.f, Aim)));
	Kick = FMath::Max(0.f, Kick - Dt / .12f);
	if (Flash && Kick < .6f) Flash->SetVisibility(false);

	FName Motion = TEXT("Idle");
	if (Move->IsFalling()) Motion = TEXT("Jump");
	else if (Move->IsProne()) Motion = TEXT("Prone");
	else if (Character.bIsCrouched) Motion = TEXT("Crouch");
	else if (Move->GetLeanDirection()) Motion = Move->GetLeanDirection() < 0 ? TEXT("LeanL") : TEXT("LeanR");
	else if (Move->IsSprinting()) Motion = TEXT("Sprint");
	else if (Character.GetVelocity().SizeSquared2D() > 25) Motion = TEXT("Walk");

	const auto* Game = GetWorld()->GetGameState<ASearchDestroyGameState>();
	const float Reload = Game && Pose.ActionEnd > Pose.ActionStart ? float(FMath::Clamp(
		(Game->GetServerWorldTimeSeconds() - Pose.ActionStart) / (Pose.ActionEnd - Pose.ActionStart), 0., 1.)) : 0.f;
	Body->Update(Dt, Pose.Slot, Aim, Reload, Kick, Motion);
	if (Arms) Arms->Update(Dt, Pose.Slot, Aim, Reload, Kick * Spec.Rise * (1.f - Aim * .45f), Motion);
}
