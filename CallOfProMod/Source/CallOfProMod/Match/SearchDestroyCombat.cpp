#include "Match/SearchDestroyCombat.h"

#include "Audio/GameAudio.h"
#include "CallOfProModCharacter.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Equipment/FieldArsenal.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldMelee.h"
#include "Equipment/FieldShot.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Equipment/FieldView.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Movement/ClassicMovementComponent.h"
#include "Net/UnrealNetwork.h"

namespace SearchDestroyHandling
{
	constexpr double ClickSeconds = .1;
	constexpr double EchoSeconds = .5;
	constexpr double MaxDelay = .2;

	// Carry the rest of the frame while the weapon keeps firing. Never catch up after a hitch or a batch of RPCs.
	static double NextShot(double Previous, double Now, double Interval, double Held)
	{
		return Held > 0. && Now - Previous <= FMath::Min(Held, Interval * .9) ? Previous + Interval : Now + Interval;
	}

	static int32 SpreadStance(const UClassicMovementComponent& Move)
	{
		return Move.IsProne() ? 2 : Move.IsCrouching() ? 1 : 0;
	}

	/** The stance that UFieldView::PlaceBody shows. A busy or walking body leans at the waist instead. */
	static FieldHitbox::EStance BodyStance(const ACallOfProModCharacter& Character, const FFieldGait& Gait, double Crossed, bool bBusy)
	{
		using EMode = FFieldGait::EMode;
		using EStance = FieldHitbox::EStance;
		const bool bMoving = Gait.Velocity.SizeSquared2D() >= FMath::Square(FieldStride::StandStill);
		switch (Gait.Mode)
		{
		case EMode::Climb: return EStance::Climb;
		case EMode::Prone: return EStance::Prone;
		case EMode::Crouch: return bMoving ? EStance::CrouchWalk : EStance::Crouch;
		case EMode::Air: return EStance::Stand;
		case EMode::Kneel: return EStance::Kneel;
		case EMode::Mantle: return FieldHitbox::Obstacle(Gait.Edge - Gait.Height, Crossed, Gait.bOver);
		default: break;
		}
		if (!bMoving) return !Gait.Lean || bBusy ? EStance::Stand : Gait.Lean < 0 ? EStance::LeanLeft : EStance::LeanRight;
		if (Gait.bSprint) return EStance::Sprint;
		const double Forward = FVector::DotProduct(Gait.Velocity, Character.GetActorForwardVector());
		return Forward < -.9 * Gait.Velocity.Size2D() ? EStance::WalkBack : EStance::Walk;
	}

	static double AimPitch(const ACallOfProModCharacter& Character)
	{
		const auto* Controller = Character.GetController();
		const FRotator View = Controller ? Controller->GetControlRotation() : Character.GetBaseAimRotation();
		return FieldHitbox::ClampPitch(View.Pitch, Character.GetClassicMovement()->IsProne());
	}

	// The engine smooths remote pawns by moving their mesh inside the capsule.
	static FVector SmoothingOffset(const ACallOfProModCharacter& Character)
	{
		return Character.GetMesh()->GetRelativeLocation() - Character.GetBaseTranslationOffset();
	}

	// The dead local player that looks through these eyes. Everybody else sees the body.
	static APlayerController* Watcher(const ACallOfProModCharacter& Character)
	{
		auto* Viewer = Character.GetWorld()->GetFirstPlayerController();
		return Viewer && Viewer->IsLocalPlayerController() && Viewer->PlayerCameraManager && !Viewer->GetPawn() &&
			!Character.IsLocallyControlled() && Viewer->GetViewTarget() == &Character ? Viewer : nullptr;
	}
}

FSearchDestroyView FSearchDestroyView::Pack(const FRotator& View)
{
	FSearchDestroyView Result;
	Result.Pitch = FRotator::CompressAxisToShort(View.Pitch);
	Result.Yaw = FRotator::CompressAxisToShort(View.Yaw);
	return Result;
}

FRotator FSearchDestroyView::Unpack() const
{
	const double Up = FRotator::NormalizeAxis(FRotator::DecompressAxisFromShort(Pitch));
	return FRotator(FMath::Clamp(Up, -89., 89.), FRotator::DecompressAxisFromShort(Yaw), 0.);
}

FHitResult FSearchDestroyImpact::ToHit() const
{
	FHitResult Hit;
	Hit.bBlockingHit = Surface != nullptr;
	Hit.Component = Surface.Get();
	Hit.ImpactPoint = Point;
	Hit.TraceStart = Point - Direction * 32.;
	Hit.TraceEnd = Point;
	Hit.Item = Item;
	return Hit;
}

bool FSearchDestroyTrigger::Press(double Now)
{
	if (bDown) return false;
	bDown = bHeld = true;
	ClickUntil = Now + SearchDestroyHandling::ClickSeconds;
	return true;
}

void FSearchDestroyTrigger::Release()
{
	bDown = bHeld = false;
}

void FSearchDestroyTrigger::Drop()
{
	Stop();
	ClickUntil = -1.;
}

void FSearchDestroyTrigger::Stop()
{
	bHeld = false;
	Burst = 0;
}

void FSearchDestroyTrigger::Delay(double Now)
{
	Burst = 0;
	if (bHeld && Now <= ClickUntil) ClickUntil = Now + SearchDestroyHandling::ClickSeconds;
}

void FSearchDestroyTrigger::Fired(const FieldTuning::FWeaponSpec& Spec)
{
	ClickUntil = -1.;
	bHeld &= Spec.bAutomatic;
	Burst = FMath::Max(Burst > 0 ? Burst - 1 : Spec.Burst - 1, 0);
}

void FSearchDestroyPrediction::Reset(int32 Ammo)
{
	Unreported.Reset();
	Unpaid.Reset();
	Magazine = Ammo;
}

void FSearchDestroyPrediction::Update(double Now, int32 Ammo)
{
	const auto IsOld = [Now](double At) { return Now - At > SearchDestroyHandling::EchoSeconds; };
	Unreported.RemoveAll(IsOld);
	Unpaid.RemoveAll(IsOld);
	const int32 Paid = FMath::Clamp(Magazine - Ammo, 0, Unpaid.Num());
	Unpaid.RemoveAt(0, Paid);
	Magazine = Ammo;
}

void FSearchDestroyPrediction::Shot(double Now)
{
	Unreported.Add(Now);
	Unpaid.Add(Now);
}

bool FSearchDestroyPrediction::Report()
{
	if (!Unreported.Num()) return false;
	Unreported.RemoveAt(0);
	return true;
}

FSearchDestroyRifle::FSearchDestroyRifle()
{
	static_assert(UE_ARRAY_COUNT(Ammo) == FieldTuning::WeaponCount && UE_ARRAY_COUNT(Reserve) == FieldTuning::WeaponCount);
	Fill(false);
}

void FSearchDestroyRifle::Fill(bool bProMod)
{
	for (int32 Slot = 0; Slot < FieldTuning::WeaponCount; ++Slot)
	{
		Ammo[Slot] = FieldTuning::Spec(Slot, bProMod).Capacity;
		Reserve[Slot] = FieldTuning::Reserve(Slot, bProMod);
	}
}

bool FSearchDestroyRifle::TryShot(FSearchDestroyGunPose& Pose, double Now, double Held, bool bPause)
{
	if (!FieldTuning::IsWeapon(Pose.Slot) || Pose.ActionEnd > 0 || Ammo[Pose.Slot] <= 0 ||
		Now + 1.e-8 < NextShot[Pose.Slot] || Now < Pose.ReadyAt || NeedsCycle(Pose.Slot)) return false;
	--Ammo[Pose.Slot];
	const auto& Spec = Pose.Spec();
	NextShot[Pose.Slot] = SearchDestroyHandling::NextShot(NextShot[Pose.Slot], Now, bPause ? Spec.Pause : Spec.Interval, Held);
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
	const auto& Spec = Pose.Spec();
	const int32 Missing = FMath::Min(Spec.Capacity - Ammo[Pose.Slot], Reserve[Pose.Slot]);
	if (Now < Pose.ReadyAt || Missing <= 0) return;
	if (NeedsCycle(Pose.Slot))
	{
		bReloadQueued = true;
		return;
	}
	if (Pose.ActionEnd > 0) return;
	Loaded = 0;
	Loads = Spec.LoadsRounds() ? Missing : 1;
	Pose.bEmptyReload = !Ammo[Pose.Slot];
	Pose.ActionStart = Now;
	Pose.ActionEnd = Now + Spec.ReloadSeconds(Pose.bEmptyReload, Loads);
}

void FSearchDestroyRifle::EndReload(FSearchDestroyGunPose& Pose, double Now)
{
	const auto& Spec = Pose.Spec();
	if (!FieldTuning::IsWeapon(Pose.Slot) || !Spec.LoadsRounds() || Pose.ActionEnd <= 0 || Pose.bCycling || !Ammo[Pose.Slot]) return;
	const int32 Count = Spec.Rounds.InHand(float(Now - Pose.ActionStart));
	if (Count >= Loads) return;
	Loads = Count;
	Pose.ActionEnd = Pose.ActionStart + Spec.Rounds.Seconds(Loads);
}

void FSearchDestroyRifle::Update(FSearchDestroyGunPose& Pose, double Now)
{
	if (!FieldTuning::IsWeapon(Pose.Slot) || Now < Pose.ReadyAt) return;
	const bool bDone = Now >= Pose.ActionEnd;
	if (Pose.ActionEnd > 0 && !Pose.bCycling)
	{
		// Rounds count as soon as they are in, also when the rest of the reload is cut short.
		const auto& Spec = Pose.Spec();
		for (; Loaded < Loads; ++Loaded)
		{
			const double At = Spec.LoadSeconds(Pose.bEmptyReload, Loaded);
			if (!bDone && (At <= 0. || Now < Pose.ActionStart + At)) break;
			int32& Magazine = Ammo[Pose.Slot];
			const int32 Transfer = FMath::Min(Spec.LoadsRounds() ? 1 : Spec.Capacity - Magazine, Reserve[Pose.Slot]);
			Magazine += Transfer;
			Reserve[Pose.Slot] -= Transfer;
		}
	}
	if (!bDone) return;
	if (Pose.ActionEnd > 0)
	{
		if (Pose.bCycling) bCyclePending[Pose.Slot] = false;
		Pose.ActionEnd = 0;
		Pose.bCycling = false;
	}
	if (NeedsCycle(Pose.Slot))
	{
		Pose.bCycling = true;
		Pose.ActionStart = Now;
		Pose.ActionEnd = Now + FieldTuning::CycleSeconds(Pose.Slot, Pose.bProMod);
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

void USearchDestroyCombat::EquipForLife(uint8 Weapon, uint8 Faction, uint8 Sidearm)
{
	if (!GetOwner()->HasAuthority() || !FieldTuning::IsWeapon(Weapon) || Faction >= FieldFaction::Count) return;
	IssuedWeapon = Weapon;
	IssuedSidearm = FieldTuning::IsSidearm(Sidearm) ? Sidearm : uint8(FieldWeapon::Harrier);
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	Pose.Slot = Weapon;
	Pose.Faction = Faction;
	Pose.bProMod = State && State->bProMod;
	Rifle.Fill(Pose.bProMod);
	const auto* Character = CastChecked<ACallOfProModCharacter>(GetOwner());
	const auto* Player = Character->GetPlayerState<ASearchDestroyPlayerState>();
	Pose.Class = Player ? Player->LifeClass : 0;
	Character->GetClassicMovement()->SetClassPace(Pose.bProMod && Player && Player->LifeClass == 0 ? .95f : 1.f);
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
		Character->LandedDelegate.AddDynamic(this, &USearchDestroyCombat::Landed);
	}
	// Read the pose and the smoothing of this frame, not the last one.
	AddTickPrerequisiteComponent(Character->GetClassicMovement());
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
	const bool bMelee = Key == EKeys::V || Key == EKeys::Gamepad_RightThumbstick;
	EInput Input = EInput::Reload;
	if (Key == EKeys::One || Key == EKeys::Gamepad_DPad_Up) Input = EInput::Primary;
	else if (Key == EKeys::Two || Key == EKeys::Gamepad_DPad_Right) Input = EInput::Secondary;
	else if (Key == EKeys::Six) Input = EInput::Pistol;
	else if (Key == EKeys::Seven) Input = EInput::Shrike;
	else if (Key == EKeys::Eight) Input = EInput::Osprey;
	else if (Key == EKeys::Nine) Input = EInput::ScopedAlder;
	else if (Key == EKeys::Gamepad_DPad_Left) Input = EInput::NextWeapon;
	else if (bMelee) Input = EInput::Melee;
	else if (!bFire && !bAim && Key != EKeys::R && Key != EKeys::Gamepad_RightShoulder) return false;
	const bool bDown = Event == IE_Pressed || Event == IE_DoubleClick;
	if (!bDown && Event != IE_Released) return true;
	if (bMelee && !Pose.bProMod) return true;
	auto& Shooter = *CastChecked<ACallOfProModCharacter>(GetOwner());
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bPredict = !Shooter.HasAuthority();
	if (bDown && Pose.bProMod) Shooter.GetClassicMovement()->EndSprint();
	if (bAim)
	{
		if (bAimHeld != bDown) SendInput(bDown ? EInput::AimDown : EInput::AimUp);
		bAimHeld = bDown;
	}
	else if (bFire)
	{
		// On a host the input fires at once, so look at the magazine first.
		const bool bEmpty = bDown && !GetAmmo() && IsWeaponReady(Shooter);
		SendInput(bDown ? EInput::Press : EInput::Release);
		if (bPredict && !bDown) Trigger.Release();
		if (bPredict && bDown && Trigger.Press(Now)) PredictShot(Shooter, 0.);
		if (bEmpty)
		{
			if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
				Audio->Weapon(Shooter, Pose.Slot, ProMod::FieldAudio::EWeapon::Dry);
		}
	}
	else if (bMelee)
	{
		if (!bDown || IsStriking() || !CanAct(Shooter) || State->GetServerWorldTimeSeconds() < Pose.ReadyAt ||
			(SwingAt >= 0. && Now - SwingAt < FieldMelee::Seconds)) return true;
		SendInput(Input);
		if (bPredict)
		{
			Trigger.Drop();
			PredictAfter = Now + .25;
			StartSwing(Shooter);
		}
	}
	else if (bDown)
	{
		SendInput(Input);
		if (bPredict)
		{
			// The answer of the server is still on its way. Leave the next shots to its reports.
			PredictAfter = Now + .25;
			if (Input == EInput::Reload) Trigger.Drop();
		}
	}
	return true;
}

void USearchDestroyCombat::SendInput(ESearchDestroyGunInput Input)
{
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	// The server must stand where this input was given. A delayed move would arrive after it.
	CastChecked<ACallOfProModCharacter>(GetOwner())->GetClassicMovement()->FlushServerMoves();
	ServerInput(State ? State->Snapshot().Round : 0, Input,
		FSearchDestroyView::Pack(CastChecked<APawn>(GetOwner())->GetControlRotation()));
}

void USearchDestroyCombat::CancelInput()
{
	bAimHeld = false;
	if (IsComponentTickEnabled() && CastChecked<APawn>(GetOwner())->IsLocallyControlled())
	{
		if (!GetOwner()->HasAuthority()) Trigger = FSearchDestroyTrigger();
		SendInput(ESearchDestroyGunInput::Cancel);
	}
}

void USearchDestroyCombat::ServerInput_Implementation(uint32 Round, ESearchDestroyGunInput Input, FSearchDestroyView View)
{
	// The RPC is bound to the owning pawn. A new pawn is spawned each round.
	using EInput = ESearchDestroyGunInput;
	auto& Shooter = *CastChecked<ACallOfProModCharacter>(GetOwner());
	switch (Input)
	{
	case EInput::Release:
		Trigger.Release();
		return;
	case EInput::Cancel:
		Trigger = FSearchDestroyTrigger();
		Pose.bAiming = false;
		Rifle.Interrupt(Pose);
		return;
	case EInput::AimDown:
	case EInput::AimUp:
		Pose.bAiming = Input == EInput::AimDown;
		if (Pose.bAiming) Shooter.GetClassicMovement()->EndSprint();
		return;
	default:
		break;
	}
	if (Input >= EInput::Tick) return;
	if (Input == EInput::Melee)
	{
		TriggerRound = Round;
		Strike(Shooter, View.Unpack());
		return;
	}
	// A held semi-auto trigger cannot become a fresh press after the cooldown.
	if (Input == EInput::Press && !Trigger.Press(GetWorld()->GetTimeSeconds())) return;
	if (Input == EInput::Reload) Trigger.Drop();
	TriggerRound = Round;
	Shooter.GetClassicMovement()->EndSprint();
	AdvanceWeapon(Shooter, Input, View.Unpack());
}

void USearchDestroyCombat::AdvanceWeapon(ACallOfProModCharacter& Shooter, ESearchDestroyGunInput Input,
	const FRotator& View, double Dt)
{
	auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>();
	const auto* PC = Cast<APlayerController>(Shooter.GetController());
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	const auto* Player = Shooter.GetPlayerState<ASearchDestroyPlayerState>();
	if (!Mode || !State || !Player || !PC || PC->GetPawn() != &Shooter || GetHealth() <= 0 ||
		!Mode->CanFight(&Shooter, TriggerRound))
	{
		Trigger.Drop();
		Rifle.Interrupt(Pose);
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (IsWeaponDown(Shooter))
	{
		// The weapon is down. A trigger that stays held fires once it is back up.
		SprintedAt = Now;
		Trigger.Delay(Now);
		Rifle.Interrupt(Pose);
		return;
	}
	if (!IsRaised(Now)) Trigger.Delay(Now);
	Rifle.Update(Pose, Now);
	using EInput = ESearchDestroyGunInput;
	if (Input >= EInput::Primary && Input <= EInput::NextWeapon)
	{
		const int32 Previous = Pose.Slot;
		Rifle.Select(Pose, PickWeapon(Input), Now);
		if (Previous != Pose.Slot) Trigger.Drop();
		return;
	}
	else if (Input == EInput::Reload) Rifle.StartReload(Pose, Now);
	else if (Input == EInput::Press) Rifle.EndReload(Pose, Now);
	const auto& Spec = Pose.Spec();
	const double Held = Input == EInput::Tick && Trigger.Continues(Spec) ? Dt : 0.;
	if (IsRaised(Now) && Trigger.Wants(Now, Spec) && Rifle.TryShot(Pose, Now, Held, Trigger.Pauses()))
	{
		Trigger.Fired(Spec);
		TraceShot(Shooter, *Mode, View);
	}
	if (!GetAmmo() || IsReloading()) Trigger.Stop();
}

int32 USearchDestroyCombat::PickWeapon(ESearchDestroyGunInput Input) const
{
	using EInput = ESearchDestroyGunInput;
	if (Pose.bProMod)
	{
		if (Input == EInput::Primary) return IssuedWeapon;
		return Input == EInput::Secondary || Input == EInput::Pistol ? IssuedSidearm : INDEX_NONE;
	}
	if (Input == EInput::NextWeapon) return FieldArsenal::Next(Pose.Slot, 1);
	// The six number keys hold the first six weapons. A newer weapon from the loadout takes over the first key.
	static_assert(int32(EInput::NextWeapon) - int32(EInput::Primary) == FieldWeapon::AlderScoped + 1);
	if (Input == EInput::Primary && IssuedWeapon > FieldWeapon::AlderScoped) return IssuedWeapon;
	return int32(Input) - int32(EInput::Primary);
}

void USearchDestroyCombat::TraceShot(ACallOfProModCharacter& Shooter, ASearchDestroyGameMode& Mode, const FRotator& View)
{
	// Never accept a client origin, hit, damage or timestamp. The view is a request like the
	// movement rotation. The server owns the eye, the spread and where everybody else was.
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	TArray<FieldShot::FResult, TInlineAllocator<8>> Shots;
	FieldShot::Fire(Shooter, View.Vector(), Pose.Slot, Shots, GetSpread());
	Spread.Shot(FieldTuning::Spread(Pose.Slot, State && State->bProMod));
	// One public report per trigger pull, even for a spread. Never serialize
	// the hidden victim or the remainder of a server ray through cover.
	FSearchDestroyImpact Impact;
	for (const auto& Shot : Shots)
	{
		const FHitResult& Contact = Shot.Contact;
		if (!Contact.IsValidBlockingHit() || !Cast<UStaticMeshComponent>(Contact.GetComponent()) ||
			Cast<APawn>(Contact.GetActor())) continue;
		Impact.Surface = Contact.GetComponent();
		Impact.Point = Contact.ImpactPoint;
		Impact.Direction = (Contact.ImpactPoint - Contact.TraceStart).GetSafeNormal();
		Impact.Item = Contact.Item;
		break;
	}
	MulticastShot(Impact, uint8(Pose.Slot));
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
		UGameplayStatics::ApplyPointDamage(Target, Shot.Damage(Pose.Slot, Pose.bProMod), Ray, Hit, Shooter.GetController(), &Shooter, nullptr);
		if (State && Shot.AllowsMarker(State->bProMod) && Health->GetHealth() < Before) bConfirmed = true;
	}
	if (bConfirmed) ClientHit();
}

void USearchDestroyCombat::Strike(ACallOfProModCharacter& Attacker, const FRotator& View)
{
	// The client only asks for an attack. Reach, cover and the victim are decided here.
	auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>();
	const double Now = GetWorld()->GetTimeSeconds();
	if (!Mode || !Pose.bProMod || Attacker.GetClassicMovement()->IsClimbing() ||
		Attacker.GetClassicMovement()->IsMantling() ||
		GetHealth() <= 0 || Now < Pose.ReadyAt || !Mode->CanFight(&Attacker, TriggerRound)) return;
	Attacker.GetClassicMovement()->EndSprint();
	Trigger.Drop();
	Rifle.Update(Pose, Now);
	Rifle.Interrupt(Pose);
	Pose.MeleeAt = Now;
	Pose.ReadyAt = Now + FieldMelee::Seconds;
	Attacker.ForceNetUpdate();
	FHitResult Hit;
	if (!FieldMelee::Find(Attacker, View.Vector(), *Mode, Hit)) return;
	const auto* Health = Hit.GetActor()->FindComponentByClass<UFieldHealthComponent>();
	if (!Health || !Health->IsAlive()) return;
	const float Before = Health->GetHealth();
	const FVector Ray = (Hit.ImpactPoint - Hit.TraceStart).GetSafeNormal();
	UGameplayStatics::ApplyPointDamage(Hit.GetActor(), FieldMelee::Damage, Ray, Hit, Attacker.GetController(), &Attacker, nullptr);
	if (Health->GetHealth() < Before) ClientHit();
}

bool USearchDestroyCombat::IsStriking() const
{
	const auto* Game = GetWorld()->GetGameState();
	return Game && Pose.MeleeAt >= 0. && Game->GetServerWorldTimeSeconds() < Pose.MeleeAt + FieldMelee::Seconds;
}

UFieldPoseDriver* USearchDestroyCombat::GetBody() const
{
	return Body ? Body->GetDriver() : nullptr;
}

UFieldPoseDriver* USearchDestroyCombat::GetArms() const
{
	return Arms ? Arms->GetDriver() : nullptr;
}

float USearchDestroyCombat::GetSwing() const
{
	return SwingAt < 0. ? 0.f : FieldMelee::Swing(GetWorld()->GetTimeSeconds() - SwingAt);
}

void USearchDestroyCombat::StartSwing(ACallOfProModCharacter& Attacker)
{
	SwingAt = GetWorld()->GetTimeSeconds();
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
	{
		using ProMod::FieldAudio::EProfile;
		Audio->WorldSound(TEXT("Movement.Melee.Swing"), EProfile::Handling, Attacker.GetPawnViewLocation(), &Attacker);
	}
}

float USearchDestroyCombat::GetSpread() const
{
	const auto* Game = GetWorld()->GetGameState<ASearchDestroyGameState>();
	const auto& Move = *CastChecked<ACallOfProModCharacter>(GetOwner())->GetClassicMovement();
	return Spread.Cone(FieldTuning::Spread(Pose.Slot, Game && Game->bProMod), SearchDestroyHandling::SpreadStance(Move), Aim);
}

double USearchDestroyCombat::ShotDelay(const APawn& Shooter)
{
	const auto* Player = Shooter.GetPlayerState();
	if (!Player || Shooter.IsLocallyControlled()) return 0.;
	return FMath::Clamp(Player->GetPingInMilliseconds() * .001, 0., SearchDestroyHandling::MaxDelay);
}

FieldHitbox::FPose USearchDestroyCombat::BuildHitPose(const ACallOfProModCharacter& Character) const
{
	FieldHitbox::FPose Result = HitMotion.Get();
	FieldHitbox::Bend(Result, SearchDestroyHandling::AimPitch(Character) * (1. - Work), CrouchLean + UprightLean, ProneLean);
	Result.Feet = Character.GetActorLocation() - FVector(0, 0, Character.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	Result.Yaw = Character.GetActorRotation().Yaw + WorkTurn;
	Result.Feet -= FRotator(0, Result.Yaw, 0).Vector() * WorkBack;
	return Result;
}

bool USearchDestroyCombat::GetHitPose(double SecondsAgo, FieldHitbox::FPose& Out) const
{
	const auto* Character = Cast<ACallOfProModCharacter>(GetOwner());
	if (!Character || EliminatedAt >= 0. || !Character->GetActorEnableCollision() || GetHealth() <= 0) return false;
	const double Now = GetWorld()->GetTimeSeconds();
	Out = HitHistory.At(Now - SecondsAgo, Now, BuildHitPose(*Character));
	if (SecondsAgo <= 0. && GetNetMode() == NM_ListenServer)
	{
		// The host aims at the smoothed body on their own screen.
		Out.Feet += Character->GetActorQuat().RotateVector(SearchDestroyHandling::SmoothingOffset(*Character));
	}
	return true;
}

bool USearchDestroyCombat::IsWeaponDown(const ACallOfProModCharacter& Shooter) const
{
	const auto& Move = *Shooter.GetClassicMovement();
	return Move.IsSprinting() || Move.IsMantling() || (Pose.bProMod && Move.IsClimbing());
}

bool USearchDestroyCombat::CanAct(const ACallOfProModCharacter& Character) const
{
	const auto* Game = GetWorld()->GetGameState<ASearchDestroyGameState>();
	const auto* Player = Character.GetPlayerState<ASearchDestroyPlayerState>();
	if (!Game || !Player || Player->bHolding || EliminatedAt >= 0. || GetHealth() <= 0) return false;
	const auto Phase = Game->Snapshot().Phase;
	return (Phase == ProMod::EMatchPhase::Live || Phase == ProMod::EMatchPhase::Planted) &&
		!Character.GetClassicMovement()->IsMantling() &&
		!(Pose.bProMod && Character.GetClassicMovement()->IsClimbing());
}

bool USearchDestroyCombat::IsWeaponReady(const ACallOfProModCharacter& Shooter) const
{
	if (!CanAct(Shooter)) return false;
	const double Now = GetWorld()->GetGameState()->GetServerWorldTimeSeconds();
	return Now >= Pose.ReadyAt && Now >= Pose.ActionEnd && !IsWeaponDown(Shooter) &&
		IsRaised(GetWorld()->GetTimeSeconds());
}

void USearchDestroyCombat::PredictShot(ACallOfProModCharacter& Shooter, double Dt)
{
	// Cosmetic only. The server decides on ammo, spread and hits when the same input arrives.
	const double Now = GetWorld()->GetTimeSeconds();
	if (EchoSlot != Pose.Slot)
	{
		if (EchoSlot != INDEX_NONE) Trigger.Drop();
		EchoSlot = Pose.Slot;
		NextEcho = 0.;
		Predicted.Reset(GetAmmo());
	}
	Predicted.Update(Now, GetAmmo());
	if (IsWeaponDown(Shooter) || !IsRaised(Now)) Trigger.Delay(Now);
	const auto& Spec = Pose.Spec();
	if (!Trigger.Wants(Now, Spec) || Now < PredictAfter || Now + 1.e-8 < NextEcho ||
		!IsWeaponReady(Shooter)) return;
	if (Predicted.Left() <= 0)
	{
		// Keep the pull while the server still has rounds. It may refuse a shot that was shown here.
		if (!GetAmmo()) Trigger.Stop();
		return;
	}
	NextEcho = SearchDestroyHandling::NextShot(NextEcho, Now, Trigger.Pauses() ? Spec.Pause : Spec.Interval,
		Trigger.Continues(Spec) ? Dt : 0.);
	Trigger.Fired(Spec);
	Predicted.Shot(Now);
	PlayShot(Shooter, Pose.Slot);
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
	if (!Mode || Victim != GetOwner()) return;
	auto* Pawn = CastChecked<APawn>(Victim);
	// From the shooter or the grenade. The contact point belongs to a slightly older pose.
	Pose.WoundYaw = IsValid(Causer) && Causer != Victim ? float(FRotator::NormalizeAxis(
		(Causer->GetActorLocation() - Victim->GetActorLocation()).Rotation().Yaw - Victim->GetActorRotation().Yaw)) : 0.f;
	const auto* Grenade = Cast<AFieldGrenade>(Causer);
	if (Pose.bProMod && (Grenade || Causer == Victim)) Mode->Perish(Pawn, Grenade ? Grenade->GetThrower() : 0);
	else if (IsValid(InstigatedBy)) Mode->Eliminate(Pawn, InstigatedBy->GetPawn(), Grenade != nullptr);
}

void USearchDestroyCombat::Landed(const FHitResult& Hit)
{
	// Wait for the next tick. A death must not interrupt the move that caused it.
	PendingDrop = FMath::Max(PendingDrop, CastChecked<ACallOfProModCharacter>(GetOwner())->GetClassicMovement()->GetDrop());
}

void USearchDestroyCombat::PlayElimination()
{
	if (!GetOwner()->HasAuthority() || EliminatedAt >= 0.) return;
	Trigger.Drop();
	Pose.bAiming = false;
	Rifle.Interrupt(Pose);
	HitHistory.Reset();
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

void USearchDestroyCombat::MulticastShot_Implementation(const FSearchDestroyImpact& Impact, uint8 ShotSlot)
{
	if (EliminatedAt >= 0. || GetNetMode() == NM_DedicatedServer) return;
	auto& Shooter = *CastChecked<ACallOfProModCharacter>(GetOwner());
	UFieldImpactSubsystem::Show(Impact.ToHit());
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
	{
		// Without a public contact the bullet reached a body or the sky. The view of the shooter is public too.
		Audio->BulletPath(Shooter, ShotSlot, Impact.Surface ? FVector(Impact.Point) :
			Shooter.GetPawnViewLocation() + Shooter.GetBaseAimRotation().Vector() * 12000.);
	}
	if (Shooter.IsLocallyControlled() && !Shooter.HasAuthority())
	{
		if (Predicted.Report()) return;
		// This shot was not predicted. Count it before the local trigger fires again.
		const auto& Spec = FieldTuning::Spec(ShotSlot, Pose.bProMod);
		NextEcho = GetWorld()->GetTimeSeconds() + (Trigger.Pauses() ? Spec.Pause : Spec.Interval);
		Trigger.Fired(Spec);
	}
	PlayShot(Shooter, ShotSlot);
}

void USearchDestroyCombat::PlayShot(ACallOfProModCharacter& Shooter, int32 Slot)
{
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
	{
		Audio->Weapon(Shooter, Slot, ProMod::FieldAudio::EWeapon::Shot);
		// A client counts the shots that the server has not confirmed yet.
		if (Slot == Pose.Slot && (Shooter.HasAuthority() ? GetAmmo() : Predicted.Left()) <= 0) Audio->LastShot(Shooter, Slot);
	}
	// Delayed cosmetics from the old gun must not kick the new model.
	if (Slot != Pose.Slot) return;
	auto* PC = Cast<APlayerController>(Shooter.GetController());
	if (PC && PC->IsLocalPlayerController())
	{
		const auto* Game = GetWorld()->GetGameState<ASearchDestroyGameState>();
		const bool bProMod = Game && Game->bProMod;
		Recoil.Fire(*PC, Slot, Aim, bProMod);
		// A host already added the heat of this shot on the server side.
		if (!Shooter.HasAuthority()) Spread.Shot(FieldTuning::Spread(Slot, bProMod));
	}
	if (!FApp::CanEverRender()) return;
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
			Flash->SetOnlyOwnerSee(!bWatched);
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
	const bool bLocal = Character->IsLocallyControlled();
	if (EliminatedAt < 0.)
	{
		const double Now = GetWorld()->GetTimeSeconds();
		UpdateHandling(*Character, Dt);
		if (Character->HasAuthority())
		{
			if (PendingDrop > 0.)
			{
				Character->FindComponentByClass<UFieldHealthComponent>()->ReceiveFall(PendingDrop);
				PendingDrop = 0.;
			}
			if (Trigger.Wants(Now, Pose.Spec()) || Pose.ActionEnd > 0 || Rifle.NeedsCycle(Pose.Slot))
			{
				AdvanceWeapon(*Character, ESearchDestroyGunInput::Tick, Character->GetControlRotation(), Dt);
			}
			if (GetNetMode() != NM_Standalone) HitHistory.Add(Now, BuildHitPose(*Character));
		}
		else if (bLocal) PredictShot(*Character, Dt);
		if (bLocal)
		{
			auto* PC = Cast<APlayerController>(Character->GetController());
			if (PC) Recoil.Tick(*PC, Dt);
		}
		if (GetNetMode() != NM_DedicatedServer) UpdateHandlingAudio(*Character);
	}
	HitFeedback = FMath::Max(0.f, HitFeedback - Dt / .19f);
	if (LastMelee != Pose.MeleeAt)
	{
		// The owner already showed this attack. Late news of an old one stays silent.
		LastMelee = Pose.MeleeAt;
		const double Now = GetWorld()->GetTimeSeconds();
		const bool bShown = SwingAt >= 0. && Now - SwingAt < FieldMelee::Seconds;
		const auto* Game = GetWorld()->GetGameState();
		if (!bShown && EliminatedAt < 0. && Game && Game->GetServerWorldTimeSeconds() - Pose.MeleeAt < .5) StartSwing(*Character);
	}
	if (GetNetMode() != NM_DedicatedServer && FApp::CanEverRender()) UpdateView(*Character, Dt);
}

void USearchDestroyCombat::UpdateHandling(ACallOfProModCharacter& Character, float Dt)
{
	const auto* Game = GetWorld()->GetGameState<ASearchDestroyGameState>();
	const auto* Player = Character.GetPlayerState<ASearchDestroyPlayerState>();
	if (!Game) return;
	auto& Move = *Character.GetClassicMovement();
	const bool bDown = IsWeaponDown(Character);
	if (bDown) SprintedAt = GetWorld()->GetTimeSeconds();

	const auto& Spec = Pose.Spec();
	const bool bWanted = Character.IsLocallyControlled() ? bAimHeld : Pose.bAiming;
	bool bAim = bWanted && Player && !Player->bHolding && Pose.ActionEnd == 0 && !bDown;
	// Remote sights only stay up while the received movement input is as slow as aiming requires.
	const float AimPace = FieldTuning::AimPace(Pose.Slot, Pose.bProMod);
	const bool bRushing = bAim && !Character.IsLocallyControlled() && Character.HasAuthority() &&
		Move.GetCurrentAcceleration().Size2D() > Move.GetMaxAcceleration() * (AimPace + .1f);
	RushTime = bRushing ? RushTime + Dt : 0.f;
	bAim &= RushTime < .4f;
	// Never carry the previous weapon's zoom directly into a newly drawn scope.
	Aim = Game->GetServerWorldTimeSeconds() < Pose.ReadyAt ? 0.f :
		FMath::FInterpConstantTo(Aim, bAim ? 1.f : 0.f, Dt, 1.f / (bAim ? Spec.AimIn : Spec.AimOut));

	if (Character.IsLocallyControlled()) Move.SetAimPace(FMath::Lerp(1.f, AimPace, Aim));

	const double Pace = Move.IsFalling() ? 1. : Character.GetVelocity().Size2D() / FMath::Max(1., Move.GetWalkSpeed());
	Spread.Tick(FieldTuning::Spread(Pose.Slot, Game->bProMod), Pace, Dt);

	const float Lean = Move.GetLeanDirection();
	const bool bProne = Move.IsProne();
	CrouchLean = FMath::FInterpConstantTo(CrouchLean, Move.IsCrouching() && !bProne ? Lean : 0.f, Dt, 5.f);
	ProneLean = FMath::FInterpConstantTo(ProneLean, bProne ? Lean : 0.f, Dt, 5.f);
	using EStance = FieldHitbox::EStance;
	const bool bBusy = Pose.ActionEnd > 0. || Game->GetServerWorldTimeSeconds() < Pose.ReadyAt;
	FFieldGait Gait = FFieldGait::Of(Character);
	FVector Case = FVector::ZeroVector;
	float Toward = 0.f;
	float Back = 0.f;
	if ((Gait.Mode == FFieldGait::EMode::Stand || Gait.Mode == FFieldGait::EMode::Crouch) &&
		Gait.Velocity.SizeSquared2D() < FMath::Square(FieldStride::StandStill) && Game->FindCaseWork(Character, Case))
	{
		Gait.Mode = FFieldGait::EMode::Kneel;
		const FVector Way = Case - Character.GetActorLocation();
		// The hands of the clip work about 40 cm in front of the feet.
		Back = float(FMath::Clamp(40. - Way.Size2D(), 0., 35.));
		if (Way.SizeSquared2D() > FMath::Square(15.)) Toward = float(FRotator::NormalizeAxis(Way.Rotation().Yaw - Character.GetActorRotation().Yaw));
	}
	const bool bKneel = Gait.Mode == FFieldGait::EMode::Kneel;
	Work = FMath::FInterpConstantTo(Work, bKneel ? 1.f : 0.f, Dt, 1.f / .3f);
	WorkTurn = FRotator3f::NormalizeAxis(WorkTurn + FMath::Clamp(FRotator3f::NormalizeAxis(Toward - WorkTurn), -500.f * Dt, 500.f * Dt));
	WorkBack = FMath::FInterpConstantTo(WorkBack, Back, Dt, 35.f / .3f);
	if (bKneel) CrouchLean = FMath::FInterpConstantTo(CrouchLean, 0.f, Dt, 10.f);
	LastGait = Gait;
	Crossed = Gait.Mode == FFieldGait::EMode::Mantle && Gait.Edge <= Gait.Height ? Crossed + Gait.Velocity.Size2D() * Dt : 0.;
	const EStance Stance = SearchDestroyHandling::BodyStance(Character, Gait, Crossed, bBusy);
	const bool bWaist = Stance == EStance::Stand || Stance == EStance::Walk || Stance == EStance::WalkBack;
	UprightLean = FMath::FInterpConstantTo(UprightLean, bWaist ? .8f * Lean : 0.f, Dt, 5.f);
	HitMotion.Advance(Stance, Dt);
}

void USearchDestroyCombat::UpdateHandlingAudio(ACallOfProModCharacter& Character)
{
	// Drive the handling from the same authoritative pose for hosts, owners and players close by.
	// Repeated replication of the same action (e.g. on injury) never starts it twice.
	if (LastAudioSlot == Pose.Slot && LastActionEnd == Pose.ActionEnd) return;
	auto* Audio = GetWorld()->GetSubsystem<UGameAudio>();
	const auto* Game = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!Audio || !Game) return;
	using ProMod::FieldAudio::EWeapon;
	const double Now = Game->GetServerWorldTimeSeconds();
	const bool bSameAction = LastAudioSlot == Pose.Slot && LastActionEnd > 0. && LastActionStart == Pose.ActionStart;
	if (Pose.ActionEnd > Now)
	{
		// A shot can shorten the loading. What already sounds goes on and the closing contacts move forward.
		Audio->Handle(Character, { .Slot = Pose.Slot, .bCycle = Pose.bCycling, .bEmpty = Pose.bEmptyReload, .bProMod = Pose.bProMod,
			.Seconds = float(Pose.ActionEnd - Pose.ActionStart), .Elapsed = float(FMath::Max(0., Now - Pose.ActionStart)) }, bSameAction);
	}
	else if (LastAudioSlot != Pose.Slot)
	{
		Audio->Weapon(Character, Pose.Slot, LastAudioSlot == INDEX_NONE ? EWeapon::Equip : EWeapon::Switch);
	}
	else if (LastActionEnd > 0.) Audio->CancelHandling(&Character);
	LastAudioSlot = Pose.Slot;
	LastActionStart = Pose.ActionStart;
	LastActionEnd = Pose.ActionEnd;
}

void USearchDestroyCombat::DropArms(ACallOfProModCharacter& Character)
{
	// The flash hangs on the weapon of the arms or of the body. The next shot makes a new one.
	if (Flash) Flash->DestroyComponent();
	Flash = nullptr;
	if (Arms)
	{
		Arms->Clear();
		Character.GetFirstPersonCameraComponent()->SetFieldOfView(BaseFov);
	}
	Arms = nullptr;
	bWatched = false;
}

void USearchDestroyCombat::UpdateView(ACallOfProModCharacter& Character, float Dt)
{
	const auto* State = Character.GetPlayerState<ASearchDestroyPlayerState>();
	const auto* Game = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!Game || (EliminatedAt < 0. && (!State || !State->Slot))) return;
	const auto* Capsule = Character.GetCapsuleComponent();
	if (!Body)
	{
		Feet = NewObject<USceneComponent>(&Character, NAME_None, RF_Transient);
		Feet->SetupAttachment(Character.GetCapsuleComponent());
		Feet->RegisterComponent();
		Body = NewObject<UFieldView>(this);
	}
	// Strat time can still change the class, and the headgear with it.
	if (ShownClass != Pose.Class)
	{
		ShownClass = Pose.Class;
		if (Body->Setup(&Character, Feet, false, Pose.Faction, Pose.Slot, Pose.Class)) Character.GetMesh()->SetVisibility(false);
	}
	const double HalfHeight = Capsule->GetScaledCapsuleHalfHeight();
	const FVector Smoothing = SearchDestroyHandling::SmoothingOffset(Character);
	const FVector Behind = FRotator(0, WorkTurn, 0).RotateVector(FVector(-WorkBack, 0, 0));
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
			const FVector Pace = Character.GetActorRotation().UnrotateVector(LastGait.Velocity);
			Body->SetFall(FieldStride::Fall(LastGait.Mode, Pose.WoundYaw, Pace.X));
			bOwnFall = Arms && !bWatched;
			DropArms(Character);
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
		Feet->SetRelativeLocation(Smoothing + Behind + FVector(0, 0, -HalfHeight - Drop));
		if (Driver) Body->UpdateTarget(Dt, Pose.Slot, Stagger, Pose.WoundSide, Down);
		// Without a pawn the own view stays where the eyes were, inside the falling head. A watcher also
		// stays there until the server picks the next teammate. The shadow remains.
		const auto* Viewer = GetWorld()->GetFirstPlayerController();
		const AActor* Seen = Viewer ? Viewer->GetViewTarget() : nullptr;
		Body->SetHidden(Seen == &Character || (Viewer && bOwnFall && !Cast<APawn>(Seen)));
		return;
	}
	const FQuat Turn = Character.GetMesh()->GetRelativeRotation().Quaternion() * Character.GetBaseRotationOffset().Inverse();
	const float Swing = GetSwing();
	const FQuat Twist = FRotator(0, WorkTurn - 18.f * Swing, 0).Quaternion();
	// A short step into the attack. The capsule stays where it is.
	Feet->SetRelativeLocationAndRotation(Smoothing + Behind + FVector(18.f * Swing, 0, -HalfHeight), Turn * Twist);
	if (Driver)
	{
		Driver->SetReaction(Stagger, Pose.WoundSide, 0.f);
		Driver->SetAim(SearchDestroyHandling::AimPitch(Character) * (1.f - Work), CrouchLean, ProneLean);
		// Someone lying down has no room to turn the chest.
		Driver->SetStrike(Character.GetClassicMovement()->IsProne() ? Swing * .3f : Swing);
	}
	auto* Watcher = SearchDestroyHandling::Watcher(Character);
	if (bWatched != (Watcher != nullptr)) DropArms(Character);
	bWatched = Watcher != nullptr;
	Body->SetHidden(bWatched);
	auto* PC = bWatched ? Watcher : Cast<APlayerController>(Character.GetController());
	auto* Camera = Character.GetFirstPersonCameraComponent();
	if (!Arms && PC && PC->IsLocalPlayerController() && PC->PlayerCameraManager)
	{
		BaseFov = Camera->FieldOfView;
		Arms = NewObject<UFieldView>(this);
		if (Arms->Setup(&Character, PC->PlayerCameraManager->GetRootComponent(), true, Pose.Faction, Pose.Slot, INDEX_NONE, bWatched))
		{
			Character.GetFirstPersonMesh()->SetVisibility(false);
		}
	}
	const auto* Move = Character.GetClassicMovement();
	if (Arms && Arms->GetDriver())
	{
		const bool bVisible = !State->bHolding && !(Pose.bProMod && Move->IsClimbing());
		if (Arms->GetDriver()->GetVisibleFlag() != bVisible) Arms->GetDriver()->SetVisibility(bVisible, true);
	}
	const auto& Spec = Pose.Spec();
	if (Arms) Camera->SetFieldOfView(BaseFov * FMath::Lerp(1.f, Spec.Zoom, FMath::SmoothStep(0.f, 1.f, Aim)));
	Kick = FMath::Max(0.f, Kick - Dt / .12f);
	if (Flash && Kick < .6f) Flash->SetVisibility(false);

	FName Motion = TEXT("Idle");
	if (Move->IsFalling() || Move->IsMantling()) Motion = TEXT("Jump");
	else if (Move->IsProne()) Motion = TEXT("Prone");
	else if (Character.bIsCrouched) Motion = TEXT("Crouch");
	else if (Move->GetLeanDirection()) Motion = Move->GetLeanDirection() < 0 ? TEXT("LeanL") : TEXT("LeanR");
	else if (Move->IsSprinting()) Motion = TEXT("Sprint");
	else if (Character.GetVelocity().SizeSquared2D() > 25) Motion = TEXT("Walk");

	const float Reload = Pose.ActionEnd > Pose.ActionStart ? float(FMath::Clamp(
		(Now - Pose.ActionStart) / (Pose.ActionEnd - Pose.ActionStart), 0., 1.)) : 0.f;
	FFieldAction Action;
	Action.Seconds = float(FMath::Max(0., Pose.ActionEnd - Pose.ActionStart));
	Action.bFromEmpty = Pose.bEmptyReload;
	// Only the server and the owner know the magazine. A watched weapon looks loaded until its reload.
	if (Character.HasAuthority()) Action.bEmpty = !GetAmmo();
	else if (Arms && !bWatched) Action.bEmpty = !GetAmmo() || (EchoSlot == Pose.Slot && Predicted.Left() <= 0);
	Action.Rounds = Spec.Rounds;
	Body->SetAction(Action);
	if (Arms) Arms->SetAction(Action);
	Body->Move(LastGait);
	Body->Update(Dt, Pose.Slot, Aim, Reload, Kick, Motion, Pose.bCycling);
	if (Arms) Arms->SetMantle(bWatched && !Character.HasAuthority() ? -1.f : Move->GetMantleSeconds());
	if (Arms) Arms->Update(Dt, Pose.Slot, Aim, Reload, Kick * Spec.Rise * (1.f - Aim * .45f),
		Move->IsMantling() ? FName(TEXT("Mantle")) : Motion, Pose.bCycling);
	if (Arms && Arms->GetDriver()) FieldMelee::PoseArms(*Arms->GetDriver(), Swing);
}
