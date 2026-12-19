#include "Match/SearchDestroyCombat.h"

#include "Audio/GameAudio.h"
#include "CallOfProModCharacter.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldShot.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Equipment/FieldView.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Movement/ClassicMovementComponent.h"
#include "Net/UnrealNetwork.h"

FSearchDestroyRifle::FSearchDestroyRifle()
{
	static_assert(UE_ARRAY_COUNT(Ammo) == FieldTuning::WeaponCount && UE_ARRAY_COUNT(Reserve) == FieldTuning::WeaponCount);
	for (int32 Slot = 0; Slot < FieldTuning::WeaponCount; ++Slot)
	{
		Ammo[Slot] = FieldTuning::Spec(Slot).Capacity;
		Reserve[Slot] = FieldTuning::Reserve(Slot);
	}
}

bool FSearchDestroyRifle::TryShot(FSearchDestroyGunPose& Pose, double Now)
{
	if (!FieldTuning::IsWeapon(Pose.Slot) || Pose.ActionEnd > 0 || Ammo[Pose.Slot] <= 0 ||
		Now + 1.e-8 < NextShot[Pose.Slot] || Now < Pose.ReadyAt || NeedsCycle(Pose.Slot)) return false;
	--Ammo[Pose.Slot];
	// No catch-up bursts after a hitch or a batch of input RPCs.
	NextShot[Pose.Slot] = Now + Pose.Spec().Interval;
	if (FieldTuning::Cycles(Pose.Slot))
	{
		bCyclePending[Pose.Slot] = true;
		Update(Pose, Now);
	}
	return true;
}

void FSearchDestroyRifle::StartReload(FSearchDestroyGunPose& Pose, double Now)
{
	if (!FieldTuning::IsWeapon(Pose.Slot)) return;
	const int32 Loaded = Ammo[Pose.Slot];
	const auto& Spec = Pose.Spec();
	if (Now < Pose.ReadyAt || Loaded >= Spec.Capacity || Reserve[Pose.Slot] <= 0) return;
	if (NeedsCycle(Pose.Slot))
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
	if (!FieldTuning::IsWeapon(Pose.Slot) || Now < Pose.ReadyAt || Now < Pose.ActionEnd) return;
	if (Pose.ActionEnd > 0)
	{
		if (Pose.bCycling) bCyclePending[Pose.Slot] = false;
		else
		{
			const int32 Slot = Pose.Slot;
			const int32 Transfer = FMath::Min(Pose.Spec().Capacity - Ammo[Slot], Reserve[Slot]);
			Ammo[Slot] += Transfer;
			Reserve[Slot] -= Transfer;
		}
		Pose.ActionEnd = 0;
		Pose.bCycling = false;
	}
	if (NeedsCycle(Pose.Slot))
	{
		Pose.bCycling = true;
		Pose.ActionStart = Now;
		Pose.ActionEnd = Now + FieldTuning::CycleSeconds(Pose.Slot);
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
	// Each interrupted bolt or pump must finish when that weapon is drawn again.
}

void FSearchDestroyRifle::Select(FSearchDestroyGunPose& Pose, int32 Slot, double Now)
{
	if (Slot == Pose.Slot || !FieldTuning::IsWeapon(Slot) || Now < Pose.ReadyAt) return;
	Interrupt(Pose);
	Pose.Slot = Slot;
	Pose.ReadyAt = Now + 14. / 30.;
}

USearchDestroyCombat::USearchDestroyCombat()
{
	SetIsReplicatedByDefault(true);
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void USearchDestroyCombat::EquipForLife(uint8 Weapon, uint8 Outfit)
{
	if (!GetOwner()->HasAuthority() || !FieldTuning::IsWeapon(Weapon) || Outfit > 1) return;
	Pose.Slot = Weapon;
	Pose.bHeritage = Outfit == 1;
}

void USearchDestroyCombat::BeginPlay()
{
	Super::BeginPlay();
	if (!GetWorld()->GetGameState<ASearchDestroyGameState>()) return;
	auto* Character = CastChecked<ACallOfProModCharacter>(GetOwner());
	Character->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Character->GetMesh()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	if (Character->HasAuthority() && GetNetMode() != NM_Client)
	{
		// Spawned once per life. The server component replicates with its owning pawn.
		auto* Health = Character->FindComponentByClass<UFieldHealthComponent>();
		if (!Health)
		{
			Health = NewObject<UFieldHealthComponent>(Character);
			Health->RegisterComponent();
		}
		Health->OnWounded.AddUObject(this, &USearchDestroyCombat::Wounded);
		Health->OnEliminated.AddUObject(this, &USearchDestroyCombat::Eliminated);
	}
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
	DOREPLIFETIME(USearchDestroyCombat, EliminatedAt);
	DOREPLIFETIME(USearchDestroyCombat, Pose);
}

bool USearchDestroyCombat::HandleInput(FKey Key, EInputEvent Event)
{
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!State) return false;
	using EInput = ESearchDestroyGunInput;
	const bool bFire = Key == EKeys::LeftMouseButton || Key == EKeys::Gamepad_RightTrigger;
	const bool bAim = Key == EKeys::RightMouseButton || Key == EKeys::Gamepad_LeftTrigger;
	EInput Input = EInput::Reload;
	if (Key == EKeys::One || Key == EKeys::Gamepad_DPad_Up) Input = EInput::Primary;
	else if (Key == EKeys::Two || Key == EKeys::Gamepad_DPad_Right) Input = EInput::Secondary;
	else if (Key == EKeys::Six) Input = EInput::Pistol;
	else if (Key == EKeys::Seven) Input = EInput::Shrike;
	else if (Key == EKeys::Eight) Input = EInput::Osprey;
	else if (Key == EKeys::Nine) Input = EInput::ScopedAlder;
	else if (Key == EKeys::Gamepad_DPad_Left) Input = EInput::NextWeapon;
	else if (!bFire && !bAim && Key != EKeys::R && Key != EKeys::Gamepad_RightShoulder) return false;
	const bool bDown = Event == IE_Pressed || Event == IE_DoubleClick;
	if (!bDown && Event != IE_Released) return true;
	if (bAim) bAimHeld = bDown;
	else if (bFire) ServerInput(State->Snapshot().Round, bDown ? EInput::Press : EInput::Release);
	else if (bDown) ServerInput(State->Snapshot().Round, Input);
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
	using EInput = ESearchDestroyGunInput;
	if (Input == EInput::Cancel || Input == EInput::Release)
	{
		bTriggerDown = false;
		bTriggerHeld = false;
		if (Input == EInput::Cancel) Rifle.Interrupt(Pose);
		return;
	}
	if (Input >= EInput::Tick) return;
	// A held semi-auto trigger cannot become a fresh press after the cooldown.
	if (Input == EInput::Press)
	{
		if (bTriggerDown) return;
		bTriggerDown = true;
	}
	if (Input == EInput::Press || Input == EInput::Reload) bTriggerHeld = Input == EInput::Press;
	TriggerRound = Round;
	AdvanceWeapon(*CastChecked<ACallOfProModCharacter>(GetOwner()), Input);
}

void USearchDestroyCombat::AdvanceWeapon(ACallOfProModCharacter& Shooter, ESearchDestroyGunInput Input)
{
	auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>();
	const auto* PC = Cast<APlayerController>(Shooter.GetController());
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	const auto* Player = Shooter.GetPlayerState<ASearchDestroyPlayerState>();
	if (!Mode || !State || !Player || !PC || PC->GetPawn() != &Shooter || GetHealth() <= 0 || Shooter.GetClassicMovement()->IsSprinting()
		|| !Mode->CanFight(&Shooter, TriggerRound))
	{
		bTriggerHeld = false;
		Rifle.Interrupt(Pose);
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	Rifle.Update(Pose, Now);
	using EInput = ESearchDestroyGunInput;
	if (Input >= EInput::Primary && Input <= EInput::NextWeapon)
	{
		// Primary through ScopedAlder follow the six standard weapon slots.
		static_assert(int32(EInput::NextWeapon) - int32(EInput::Primary) == FieldTuning::WeaponCount);
		int32 Slot = Input == EInput::NextWeapon ? (Pose.Slot + 1) % FieldTuning::WeaponCount :
			int32(Input) - int32(EInput::Primary);
		if (State->bProMod)
		{
			if (Input == EInput::Primary) Slot = FieldTuning::ClassWeapon(Player->SelectedClass);
			else if (Input == EInput::Secondary || Input == EInput::Pistol) Slot = 2;
			else return;
		}
		const int32 Previous = Pose.Slot;
		Rifle.Select(Pose, Slot, Now);
		if (Previous != Pose.Slot) bTriggerHeld = false;
		return;
	}
	else if (Input == EInput::Reload) Rifle.StartReload(Pose, Now);
	if (bTriggerHeld && Rifle.TryShot(Pose, Now))
	{
		TraceShot(Shooter, *Mode);
	}
	if (!GetAmmo() || !Pose.Spec().bAutomatic || IsReloading()) bTriggerHeld = false;
}

void USearchDestroyCombat::TraceShot(ACallOfProModCharacter& Shooter, ASearchDestroyGameMode& Mode)
{
	// Never accept a client origin, hit, damage, timestamp or direction. Use the
	// server's movement pose, collision-limited lean and latest control rotation.
	const FVector Direction = Shooter.GetControlRotation().Vector();
	TArray<FieldShot::FResult, TInlineAllocator<8>> Shots;
	FieldShot::Fire(Shooter, Direction, Pose.Slot, Shots);
	// One public report per trigger pull, even for a spread. Never serialize
	// the hidden victim or the remainder of a server ray through cover.
	FHitResult Scenery;
	for (const auto& Shot : Shots)
	{
		if (!Shot.Contact.IsValidBlockingHit() || !Cast<UStaticMeshComponent>(Shot.Contact.GetComponent()) ||
			Cast<APawn>(Shot.Contact.GetActor())) continue;
		Scenery = Shot.Contact;
		const FVector Ray = (Scenery.ImpactPoint - Scenery.TraceStart).GetSafeNormal();
		Scenery.TraceStart = Scenery.ImpactPoint - Ray * FMath::Min(Scenery.Distance, 32.f);
		Scenery.TraceEnd = Scenery.ImpactPoint;
		Scenery.Time = 1.f;
		Scenery.Distance = float(FVector::Dist(Scenery.TraceStart, Scenery.TraceEnd));
		break;
	}
	MulticastShot(Scenery, uint8(Pose.Slot));
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	bool bConfirmed = false;
	for (const auto& Shot : Shots)
	{
		// Each pellet needs its own range, zone and cover revalidation. A lethal
		// hit ends that life synchronously before another pellet can score.
		const auto& Hit = Shot.Hit;
		auto* Target = Cast<ACallOfProModCharacter>(Hit.GetActor());
		if (!Target || Target->GetCapsuleComponent() != Hit.GetComponent() || !Mode.CanDamage(&Shooter, Target)) continue;
		const auto* Health = Target->FindComponentByClass<UFieldHealthComponent>();
		if (!Health || !Health->IsAlive()) continue;
		const float Before = Health->GetHealth();
		const FVector Ray = (Hit.ImpactPoint - Hit.TraceStart).GetSafeNormal();
		UGameplayStatics::ApplyPointDamage(Target, Shot.Damage(Pose.Slot), Ray, Hit, Shooter.GetController(), &Shooter, nullptr);
		if (State && Shot.AllowsMarker(State->bProMod) && Health->GetHealth() < Before) bConfirmed = true;
	}
	if (bConfirmed) ClientHit();
}

int32 USearchDestroyCombat::GetHealth() const
{
	const auto* Health = GetOwner()->FindComponentByClass<UFieldHealthComponent>();
	return Health ? FMath::RoundToInt(Health->GetHealth()) : 0;
}

void USearchDestroyCombat::Wounded(FVector Point)
{
	Pose.WoundAt = GetWorld()->GetTimeSeconds();
	Pose.WoundSide = GetOwner()->GetActorTransform().InverseTransformPosition(Point).Y >= 0. ? 1.f : -1.f;
}

void USearchDestroyCombat::Eliminated(AActor* Victim, AController* InstigatedBy, AActor* Causer)
{
	auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>();
	if (Mode && Victim == GetOwner() && IsValid(InstigatedBy))
	{
		Mode->Eliminate(CastChecked<APawn>(Victim), InstigatedBy->GetPawn());
	}
}

void USearchDestroyCombat::PlayElimination()
{
	if (!GetOwner()->HasAuthority() || EliminatedAt >= 0.) return;
	bTriggerHeld = false;
	Rifle.Interrupt(Pose);
	EliminatedAt = GetWorld()->GetTimeSeconds();
	GetOwner()->ForceNetUpdate();
}

void USearchDestroyCombat::OnRep_EliminatedAt()
{
	if (EliminatedAt < 0.) return;
	// Collision state does not replicate. Mirror the server before predicting movement.
	auto* Character = CastChecked<ACallOfProModCharacter>(GetOwner());
	Character->SetActorEnableCollision(false);
	Character->GetClassicMovement()->DisableMovement();
}

void USearchDestroyCombat::ClientHit_Implementation()
{
	HitFeedback = 1.f;
	// The server suppresses this RPC for ProMod penetration. Never infer a hit from a decal.
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
	{
		if (auto* Shooter = Cast<APawn>(GetOwner())) Audio->ConfirmedHit(*Shooter);
	}
}

void USearchDestroyCombat::MulticastShot_Implementation(const FHitResult& Scenery, uint8 ShotSlot)
{
	if (EliminatedAt >= 0. || GetNetMode() == NM_DedicatedServer) return;
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
	{
		if (auto* Shooter = Cast<APawn>(GetOwner()))
			Audio->Weapon(*Shooter, ShotSlot, ProMod::FieldAudio::EWeapon::Shot);
	}
	UFieldImpactSubsystem::Show(Scenery);
	// Delayed cosmetics from the old gun must not kick the new model.
	if (!FApp::CanEverRender() || ShotSlot != Pose.Slot) return;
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
	if (Character->HasAuthority() && EliminatedAt < 0. &&
		(bTriggerHeld || Pose.ActionEnd > 0 || Rifle.NeedsCycle(Pose.Slot)))
	{
		AdvanceWeapon(*Character, ESearchDestroyGunInput::Tick);
	}
	HitFeedback = FMath::Max(0.f, HitFeedback - Dt / .19f);
	if (Character->IsLocallyControlled() && EliminatedAt < 0.) UpdateHandlingAudio(*Character);
	if (GetNetMode() != NM_DedicatedServer && FApp::CanEverRender()) UpdateView(*Character, Dt);
}

void USearchDestroyCombat::UpdateHandlingAudio(ACallOfProModCharacter& Character)
{
	// Drive private handling from the same authoritative pose for hosts and owners.
	// Repeated replication of the same action (e.g. on injury) never starts it twice.
	if (LastAudioSlot == Pose.Slot && LastActionEnd == Pose.ActionEnd) return;
	auto* Audio = GetWorld()->GetSubsystem<UGameAudio>();
	const auto* Game = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!Audio || !Game) return;
	using ProMod::FieldAudio::EWeapon;
	if (Pose.ActionEnd > Game->GetServerWorldTimeSeconds())
	{
		Audio->Weapon(Character, Pose.Slot, Pose.bCycling ? EWeapon::Bolt : EWeapon::Reload,
			float(Pose.ActionEnd - Pose.ActionStart));
	}
	else if (LastAudioSlot != Pose.Slot)
	{
		Audio->Weapon(Character, Pose.Slot, LastAudioSlot == INDEX_NONE ? EWeapon::Equip : EWeapon::Switch);
	}
	else if (LastActionEnd > 0.) Audio->CancelHandling();
	LastAudioSlot = Pose.Slot;
	LastActionEnd = Pose.ActionEnd;
}

void USearchDestroyCombat::UpdateView(ACallOfProModCharacter& Character, float Dt)
{
	const auto* State = Character.GetPlayerState<ASearchDestroyPlayerState>();
	const auto* Game = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!Game || (EliminatedAt < 0. && (!State || !State->Slot))) return;
	const auto* Capsule = Character.GetCapsuleComponent();
	if (!Body)
	{
		bViewHeritage = Pose.bHeritage;
		if ((Game->Mode == EFieldMode::SearchDestroy || Game->Mode == EFieldMode::TeamDeathmatch) &&
			UGameplayStatics::GetCurrentLevelName(this, true) == TEXT("Lvl_Crash"))
		{
			// Team uniforms are relative to the local player, including a waiting spectator.
			// The two server-assigned slots can arrive in either order on a client.
			auto* Instance = GetWorld()->GetGameInstance();
			const auto* Local = Instance ? Instance->GetFirstLocalPlayerController(GetWorld()) : nullptr;
			const auto* Viewer = Local ? Local->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (!Viewer || !Viewer->Slot || !State || !State->Slot)
			{
				if (EliminatedAt >= 0.) Character.GetMesh()->SetVisibility(false);
				return;
			}
			bViewHeritage = Viewer->IsBlue() != State->IsBlue();
		}
		Feet = NewObject<USceneComponent>(&Character, NAME_None, RF_Transient);
		Feet->SetupAttachment(Character.GetCapsuleComponent());
		Feet->RegisterComponent();
		Body = NewObject<UFieldView>(this);
		if (Body->Setup(&Character, Feet, false, bViewHeritage, Pose.Slot)) Character.GetMesh()->SetVisibility(false);
	}
	const double HalfHeight = Capsule->GetScaledCapsuleHalfHeight();
	const double Now = Game->GetServerWorldTimeSeconds();
	const float Age = float(Now - Pose.WoundAt);
	const float Weight = FMath::SmoothStep(0.f, .085f, Age) - FMath::SmoothStep(.1f, .4f, Age);
	Stagger = FMath::FInterpConstantTo(Stagger, Weight, Dt, 15.f);
	auto* Driver = Cast<UFieldPoseDriver>(Body->GetDriver());
	if (EliminatedAt >= 0.)
	{
		if (!bShowingFall)
		{
			bShowingFall = true;
			if (Flash) Flash->DestroyComponent();
			Flash = nullptr;
			if (Arms) Arms->Clear();
			Arms = nullptr;
			if (Driver) Driver->SetBoundsScale(2.f);
			// The disabled capsule must never block a live player. Settle just
			// the visual body on the ground if the final hit came mid-jump.
			const FVector Start = Character.GetActorLocation() - FVector(0, 0, HalfHeight);
			FCollisionQueryParams Query(SCENE_QUERY_STAT(SearchDestroyFall), false, &Character);
			for (const APlayerState* Other : Game->PlayerArray)
			{
				if (IsValid(Other) && Other->GetPawn()) Query.AddIgnoredActor(Other->GetPawn());
			}
			FHitResult Floor;
			if (GetWorld()->LineTraceSingleByChannel(Floor, Start + FVector(0,0,10),
				Start - FVector(0,0,1800), ECC_Pawn, Query))
			{
				FallDistance = FMath::Max(0., Start.Z - Floor.ImpactPoint.Z);
			}
		}
		const float Down = FMath::Max(.001f, float(Now - EliminatedAt));
		const double Drop = FMath::Min(FallDistance, -.5 * GetWorld()->GetGravityZ() * Down * Down);
		Feet->SetRelativeLocation(FVector(0, 0, -HalfHeight - Drop));
		if (Driver) Body->UpdateTarget(Dt, Pose.Slot, Stagger, Pose.WoundSide, Down);
		return;
	}
	Feet->SetRelativeLocation(FVector(0, 0, -HalfHeight));
	if (Driver) Driver->SetReaction(Stagger, Pose.WoundSide, 0.f);
	auto* PC = Cast<APlayerController>(Character.GetController());
	auto* Camera = Character.GetFirstPersonCameraComponent();
	if (!Arms && PC && PC->IsLocalPlayerController() && PC->PlayerCameraManager)
	{
		BaseFov = Camera->FieldOfView;
		Arms = NewObject<UFieldView>(this);
		if (Arms->Setup(&Character, PC->PlayerCameraManager->GetRootComponent(), true, bViewHeritage, Pose.Slot))
		{
			Character.GetFirstPersonMesh()->SetVisibility(false);
		}
	}
	const auto* Move = Character.GetClassicMovement();
	if (Arms && Arms->GetDriver())
	{
		const bool bVisible = !State->bHolding;
		if (Arms->GetDriver()->GetVisibleFlag() != bVisible) Arms->GetDriver()->SetVisibility(bVisible, true);
	}
	const bool bAim = bAimHeld && !State->bHolding && Pose.ActionEnd == 0 && !Move->IsSprinting();
	const auto& Spec = Pose.Spec();
	// Never carry the previous weapon's zoom directly into a newly drawn scope.
	Aim = Now < Pose.ReadyAt ? 0.f : FMath::FInterpConstantTo(Aim, bAim ? 1.f : 0.f, Dt, 1.f / (bAim ? Spec.AimIn : Spec.AimOut));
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

	const float Reload = Pose.ActionEnd > Pose.ActionStart ? float(FMath::Clamp(
		(Now - Pose.ActionStart) / (Pose.ActionEnd - Pose.ActionStart), 0., 1.)) : 0.f;
	Body->Update(Dt, Pose.Slot, Aim, Reload, Kick, Motion, Pose.bCycling);
	if (Arms) Arms->Update(Dt, Pose.Slot, Aim, Reload, Kick * Spec.Rise * (1.f - Aim * .45f), Motion, Pose.bCycling);
}
