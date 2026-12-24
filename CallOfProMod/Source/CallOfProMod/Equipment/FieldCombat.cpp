#include "Equipment/FieldCombat.h"

#include "Audio/GameAudio.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "CallOfProModCharacter.h"
#include "Components/SkeletalMeshComponent.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Effects/Physics/FieldPhysics.h"
#include "Engine/World.h"
#include "Equipment/FieldFeedback.h"
#include "Equipment/FieldFlash.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldShot.h"
#include "Equipment/FieldView.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Movement/ClassicMovementComponent.h"

using ProMod::FieldAudio::EWeapon;

namespace FieldPractice
{
	// Durations follow the authored 30 Hz clips. Only the local game clock advances them.
	constexpr float RaiseSeconds = 9.f / 30.f;
	constexpr float SwitchSeconds = 14.f / 30.f;
}

void FFieldCombat::SetWeapon(USkeletalMeshComponent* Gun)
{
	if (Gun == ViewWeapon.Get() && Gun) return;
	if (Flash.IsValid()) Flash->DestroyComponent();
	Flash.Reset();
	ViewWeapon = Gun;
	if (IsValid(Gun)) RaiseTime = FieldPractice::RaiseSeconds;
	Flash = UFieldFlash::Build(Gun, true, true);
}

void FFieldCombat::Input(FKey Key, EInputEvent Event)
{
	const bool bDown = Event == IE_Pressed || Event == IE_DoubleClick;
	if (!bDown && Event != IE_Released) return;
	if (Key == EKeys::LeftMouseButton)
	{
		bPressed |= bDown && !bTriggerDown;
		bTriggerDown = bDown;
	}
	else if (Key == EKeys::RightMouseButton)
	{
		bAimDown = bDown;
	}
	else if (Key == EKeys::R && bDown)
	{
		bReloadRequested = true;
	}
}

void FFieldCombat::CancelInput()
{
	if (Reload > 0.f && ViewWeapon.IsValid())
	{
		if (auto* Audio = ViewWeapon->GetWorld()->GetSubsystem<UGameAudio>()) Audio->CancelHandling();
	}
	bTriggerDown = bPressed = bAimDown = bReloadRequested = false;
	// Never credit rounds that are not in yet. A pending bolt still has to cycle before the next shot.
	Reload = 0.f;
	Burst = 0;
	bCycling = false;
}

void FFieldCombat::ClearView(APlayerController* PC)
{
	if (Camera.IsValid())
	{
		UFieldView::Focus(*Camera, BaseFOV, Current, 1.f, 0.f);
		if (IsValid(PC) && PC->GetPawn() == Camera->GetOwner()) Recoil.Clear(*PC);
		Camera.Reset();
	}
	if (Flash.IsValid()) Flash->Stop();
	Recoil = {};
	Spread.Reset();
	Aim = Kick = HitFeedback = Cone = 0.f;
}

void FFieldCombat::Reset(APlayerController* PC)
{
	ClearView(PC);
	SetWeapon(nullptr);
	*this = FFieldCombat{};
}

void FFieldCombat::ShowEffects(const FHitResult& Hit)
{
	if (Flash.IsValid()) Flash->Fire(Current, Aim);
	UFieldImpactSubsystem::Show(Hit);
	if (auto* Physics = UFieldPhysics::Find(Hit.GetComponent())) Physics->Shot(Hit.TraceStart, Hit.ImpactPoint);
}

void FFieldCombat::Fire(APlayerController& PC)
{
	const auto& Spec = FieldTuning::Spec(Current);
	--Magazines[Current].Loaded;
	++ShotCount;
	Cooldown += Burst == 1 ? Spec.Pause : Spec.Interval;
	Burst = FMath::Max(Burst > 0 ? Burst - 1 : Spec.Burst - 1, 0);
	if (FieldTuning::Cycles(Current))
	{
		Magazines[Current].bNeedsCycle = bCycling = true;
		Reload = UE_SMALL_NUMBER;
		ReloadAge = 0.f;
	}

	const FVector Direction = PC.GetControlRotation().Vector();
	TArray<FieldShot::FResult, TInlineAllocator<8>> Shots;
	FieldShot::Fire(*PC.GetPawn(), Direction, Current, Shots, Cone);
	if (Shots.IsEmpty()) return;

	Kick = 1.f;
	Recoil.Fire(PC, Current, Aim, false);
	Spread.Shot(FieldTuning::Spread(Current, false));
	ShowEffects(Shots[0].Contact);
	UFieldImpactSubsystem::Show(Shots[0].Leaves);
	auto* Audio = PC.GetWorld()->GetSubsystem<UGameAudio>();
	if (Audio)
	{
		Audio->Weapon(*PC.GetPawn(), Current, EWeapon::Shot);
		if (!Magazines[Current].Loaded) Audio->LastShot(*PC.GetPawn(), Current);
		if (bCycling) Audio->Handle(*PC.GetPawn(), { .Slot = Current, .bCycle = true, .Seconds = FieldTuning::CycleSeconds(Current) });
	}

	FFieldHitReport Report;
	auto Apply = [&](const FieldShot::FStrike& Strike)
	{
		AActor* Target = Strike.Hit.GetActor();
		if (!IsValid(Target) || !Target->ActorHasTag(TEXT("FieldTarget"))) return;
		auto* Health = Target->FindComponentByClass<UFieldHealthComponent>();
		if (!Health || !Health->IsAlive()) return;
		const float Before = Health->GetHealth();
		const FVector Ray = (Strike.Hit.ImpactPoint - PC.GetPawn()->GetPawnViewLocation()).GetSafeNormal();
		UGameplayStatics::ApplyPointDamage(Target, Strike.Damage(Current), Ray, Strike.Hit, &PC, PC.GetPawn(), nullptr);
		Report.Add(*Health, Before);
	};
	for (const auto& Shot : Shots)
	{
		// The farthest target first, so the ones in front still stand when the line is checked.
		for (int32 I = Shot.Behind.Num() - 1; I >= 0; --I) Apply(Shot.Behind[I]);
		Apply(Shot);
	}
	if (Report.bHit) ++HitCount;
	ConfirmHit(*PC.GetPawn(), Report);
}

void FFieldCombat::ConfirmHit(APawn& Shooter, const FFieldHitReport& Report)
{
	if (!Report.bHit) return;
	HitFeedback = 1.f;
	bHitKill = Report.bKill;
	if (auto* Audio = Shooter.GetWorld()->GetSubsystem<UGameAudio>()) Audio->ConfirmedHit(Shooter);
}

void FFieldCombat::Tick(APlayerController* PC, float DeltaSeconds, int32 Slot, bool bEnabled)
{
	using namespace FieldPractice;
	auto* Pawn = IsValid(PC) ? Cast<ACallOfProModCharacter>(PC->GetPawn()) : nullptr;
	auto* Lens = IsValid(Pawn) ? Pawn->GetFirstPersonCameraComponent() : nullptr;
	if (Slot != Current)
	{
		bSwitchSound = FieldTuning::IsWeapon(Current);
		bRaiseSound = true;
		CancelInput();
		ClearView(PC);
		RaiseTime = bSwitchSound ? SwitchSeconds : RaiseSeconds;
		Cooldown = 0.f;
		Current = Slot;
	}
	const bool bField = FieldTuning::IsWeapon(Current);
	const auto* Health = IsValid(Pawn) ? Pawn->FindComponentByClass<UFieldHealthComponent>() : nullptr;
	if (!bEnabled || !bField || !IsValid(Lens) || !PC->IsLocalPlayerController() ||
		PC->GetNetMode() != NM_Standalone || !Pawn->HasAuthority() || !Health || !Health->IsAlive() ||
		PC->IsMoveInputIgnored() || PC->IsLookInputIgnored())
	{
		CancelInput();
		ClearView(PC);
		Ammo = bField ? Magazines[Current].Loaded : 0;
		Reserve = bField ? Magazines[Current].Spare : 0;
		return;
	}

	if (Camera.Get() != Lens)
	{
		ClearView(PC);
		Camera = Lens;
		BaseFOV = Lens->FieldOfView;
	}
	const auto& Spec = FieldTuning::Spec(Current);
	FMagazine& Mag = Magazines[Current];
	auto* Audio = PC->GetWorld()->GetSubsystem<UGameAudio>();
	if (bRaiseSound)
	{
		if (Audio) Audio->Weapon(*Pawn, Current, bSwitchSound ? EWeapon::Switch : EWeapon::Equip);
		bRaiseSound = false;
	}
	const float DT = FMath::Max(0.f, DeltaSeconds);
	Kick = FMath::Max(0.f, Kick - DT / .12f);
	HitFeedback = FMath::Max(0.f, HitFeedback - DT / FieldFeedback::HitDuration);
	Recoil.Tick(*PC, DT);

	const bool bSprint = Pawn->GetClassicMovement()->IsSprinting() || Pawn->GetClassicMovement()->IsMantling();
	RaiseTime = FMath::Max(RaiseTime - DT, bSprint ? .1f : 0.f);
	// Carry sub-frame cadence across automatic shots. Never burst through a stall.
	if (RaiseTime > 0.f || Reload > 0.f || !Mag.Loaded) Burst = 0;
	const bool bContinuous = (Burst > 0 || (bTriggerDown && Spec.bAutomatic)) && !bPressed && RaiseTime == 0.f && Reload == 0.f;
	Cooldown = FMath::Max(Cooldown - DT, bContinuous ? -FMath::Min(DT, Spec.Interval * .9f) : 0.f);

	if (RaiseTime == 0.f && Reload == 0.f)
	{
		bCycling = Mag.bNeedsCycle;
		if (bCycling || (bReloadRequested && Mag.Loaded < Spec.Capacity && Mag.Spare > 0))
		{
			Reload = UE_SMALL_NUMBER;
			ReloadAge = 0.f;
			bEmptyReload = Mag.Loaded == 0;
			Loaded = 0;
			Loads = Spec.LoadsRounds() ? FMath::Min(Spec.Capacity - Mag.Loaded, Mag.Spare) : 1;
			if (Audio) Audio->Handle(*Pawn, { .Slot = Current, .bCycle = bCycling, .bEmpty = bEmptyReload,
				.Seconds = bCycling ? FieldTuning::CycleSeconds(Current) : Spec.ReloadSeconds(bEmptyReload, Loads) });
		}
		if (!bCycling) bReloadRequested = false;
	}
	if (Reload > 0.f)
	{
		ReloadAge += DT;
		// Fire stops the loading of single rounds after the one in hand.
		if (!bCycling && bPressed && Spec.LoadsRounds() && Mag.Loaded > 0)
		{
			const int32 Left = FMath::Min(Loads, Spec.Rounds.InHand(ReloadAge));
			if (Left < Loads && Audio) Audio->Handle(*Pawn, { .Slot = Current, .bEmpty = bEmptyReload,
				.Seconds = Spec.ReloadSeconds(bEmptyReload, Left), .Elapsed = ReloadAge }, true);
			Loads = Left;
		}
		Reload = ReloadAge / (bCycling ? FieldTuning::CycleSeconds(Current) : Spec.ReloadSeconds(bEmptyReload, Loads));
		const bool bDone = Reload >= 1.f - UE_KINDA_SMALL_NUMBER;
		if (!bCycling)
		{
			bReloadRequested = false;
			// Rounds count as soon as they are in, also when the rest of the reload is cut short.
			for (; Loaded < Loads; ++Loaded)
			{
				const float At = Spec.LoadSeconds(bEmptyReload, Loaded);
				if (!bDone && (At <= 0.f || ReloadAge < At)) break;
				const int32 Transfer = FMath::Min(Spec.LoadsRounds() ? 1 : Spec.Capacity - Mag.Loaded, Mag.Spare);
				Mag.Loaded += Transfer;
				Mag.Spare -= Transfer;
			}
		}
		if (bDone)
		{
			if (bCycling) Mag.bNeedsCycle = false;
			Reload = 0.f;
			bCycling = false;
		}
	}

	const bool bReady = RaiseTime == 0.f && Reload == 0.f;
	const bool bAim = bReady && bAimDown;
	Aim = FMath::FInterpConstantTo(Aim, bAim ? 1.f : 0.f, DT, 1.f / (bAim ? Spec.AimIn : Spec.AimOut));
	UFieldView::Focus(*Lens, BaseFOV, Current, Spec.Zoom, Aim);
	const auto& Move = *Pawn->GetClassicMovement();
	const auto& Hip = FieldTuning::Spread(Current, false);
	Spread.Tick(Hip, FFieldSpread::Motion(Move), DT);
	Cone = FSteady::Count ? 0.f : Spread.Cone(Hip, FFieldSpread::Stance(Move), Aim);
	if (bReady && Cooldown <= UE_KINDA_SMALL_NUMBER && (bPressed || Burst > 0 || (bTriggerDown && Spec.bAutomatic)))
	{
		if (Mag.Loaded > 0) Fire(*PC);
		else if (bPressed && Audio) Audio->Weapon(*Pawn, Current, EWeapon::Dry);
	}
	bPressed = false;
	Ammo = Mag.Loaded;
	Reserve = Mag.Spare;
}
