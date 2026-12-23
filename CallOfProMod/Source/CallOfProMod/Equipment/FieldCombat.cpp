#include "Equipment/FieldCombat.h"

#include "Audio/GameAudio.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "CallOfProModCharacter.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Equipment/FieldFeedback.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldShot.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Movement/ClassicMovementComponent.h"

using ProMod::FieldAudio::EWeapon;

namespace FieldPractice
{
	// Durations follow the authored 30 Hz clips. Only the local game clock advances them.
	constexpr float RaiseSeconds = 9.f / 30.f;
	constexpr float SwitchSeconds = 14.f / 30.f;
	constexpr float PulseSeconds = .052f;

	UStaticMeshComponent* Pulse(AActor* Owner, const FLinearColor& Color, USkeletalMeshComponent* Gun)
	{
		if (!GEngine || !GEngine->EmissiveMeshMaterial || !FApp::CanEverRender()) return nullptr;
		auto* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
		if (!Sphere) return nullptr;

		auto* Mesh = NewObject<UStaticMeshComponent>(Owner, NAME_None, RF_Transient);
		Mesh->SetMobility(EComponentMobility::Movable);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->SetCanEverAffectNavigation(false);
		Mesh->SetCastShadow(false);
		Mesh->SetVisibleInRayTracing(false);
		Mesh->SetStaticMesh(Sphere);
		auto* Glow = UMaterialInstanceDynamic::Create(GEngine->EmissiveMeshMaterial, Mesh);
		Glow->SetVectorParameterValue(TEXT("Color"), Color);
		Mesh->SetMaterial(0, Glow);
		if (Gun)
		{
			const FName Muzzle(TEXT("muzzle"));
			Mesh->SetOnlyOwnerSee(true);
			Mesh->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			Mesh->SetupAttachment(Gun, Muzzle);
			const FTransform Frame = Gun->GetSocketTransform(Muzzle, RTS_Component);
			const FQuat Barrel = FQuat::FindBetweenNormals(FVector::ForwardVector, Frame.GetLocation().GetSafeNormal2D());
			const FQuat Local = Frame.GetRotation().Inverse() * Barrel;
			Mesh->SetRelativeLocationAndRotation(Local.RotateVector(FVector(4, 0, 0)), Local);
			Mesh->SetRelativeScale3D(FVector(.15, .052, .052));
		}
		else
		{
			Mesh->SetAbsolute(true, true, true);
			Mesh->SetRelativeScale3D(FVector(.018, .065, .065));
		}
		Mesh->SetVisibility(false);
		Mesh->RegisterComponent();
		return Mesh;
	}
}

void FFieldCombat::SetWeapon(USkeletalMeshComponent* Gun)
{
	if (Gun == ViewWeapon.Get() && Gun) return;
	if (Flash.IsValid()) Flash->DestroyComponent();
	Flash.Reset();
	ViewWeapon = Gun;
	if (IsValid(Gun)) RaiseTime = FieldPractice::RaiseSeconds;
	if (IsValid(Gun) && Gun->DoesSocketExist(TEXT("muzzle")))
	{
		Flash = FieldPractice::Pulse(Gun->GetOwner(), FLinearColor(12.f, 5.f, .8f), Gun);
	}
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
		Camera->SetFieldOfView(BaseFOV);
		if (IsValid(PC) && PC->GetPawn() == Camera->GetOwner()) ChangeRecoil(*PC, -RecoilPitch);
		Camera.Reset();
	}
	if (Flash.IsValid()) Flash->SetVisibility(false);
	if (Impact.IsValid()) Impact->SetVisibility(false);
	Aim = RecoilPitch = Kick = HitFeedback = PulseTime = 0.f;
}

void FFieldCombat::Reset(APlayerController* PC)
{
	ClearView(PC);
	SetWeapon(nullptr);
	if (Impact.IsValid()) Impact->DestroyComponent();
	*this = FFieldCombat{};
}

void FFieldCombat::ChangeRecoil(APlayerController& PC, float Offset)
{
	if (Offset == 0.f || !PC.PlayerCameraManager) return;
	FRotator View = PC.GetControlRotation().GetNormalized();
	const double Before = View.Pitch;
	View.Pitch = FMath::Clamp(Before + Offset, double(PC.PlayerCameraManager->ViewPitchMin),
		double(PC.PlayerCameraManager->ViewPitchMax));
	// Remove only the pitch we actually applied. Mouse input remains independent.
	RecoilPitch = FMath::Max(0.f, RecoilPitch + float(View.Pitch - Before));
	PC.SetControlRotation(View);
}

void FFieldCombat::ShowEffects(APlayerController& PC, const FHitResult& Hit)
{
	PulseTime = FieldPractice::PulseSeconds;
	if (Flash.IsValid()) Flash->SetVisibility(true);
	if (!Hit.bBlockingHit) return;
	UFieldImpactSubsystem::Show(Hit);
	if (!Impact.IsValid()) Impact = FieldPractice::Pulse(PC.GetPawn(), FLinearColor(5.f, 2.1f, .45f), nullptr);
	if (Impact.IsValid())
	{
		Impact->SetWorldLocationAndRotation(Hit.ImpactPoint + Hit.ImpactNormal * .6, Hit.ImpactNormal.Rotation());
		Impact->SetVisibility(true);
	}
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
	FieldShot::Fire(*PC.GetPawn(), Direction, Current, Shots);
	if (Shots.IsEmpty()) return;

	Kick = 1.f;
	ChangeRecoil(PC, Spec.Rise * (1.f - Aim * .45f));
	ShowEffects(PC, Shots[0].Contact);
	auto* Audio = PC.GetWorld()->GetSubsystem<UGameAudio>();
	if (Audio)
	{
		Audio->Weapon(*PC.GetPawn(), Current, EWeapon::Shot);
		if (!Magazines[Current].Loaded) Audio->LastShot(*PC.GetPawn(), Current);
		if (bCycling) Audio->Handle(*PC.GetPawn(), { .Slot = Current, .bCycle = true, .Seconds = FieldTuning::CycleSeconds(Current) });
	}

	FFieldHitReport Report;
	for (const auto& Shot : Shots)
	{
		AActor* Target = Shot.Hit.GetActor();
		if (!IsValid(Target) || !Target->ActorHasTag(TEXT("FieldTarget"))) continue;
		auto* Health = Target->FindComponentByClass<UFieldHealthComponent>();
		if (!Health || !Health->IsAlive()) continue;
		const float Before = Health->GetHealth();
		const FVector Ray = (Shot.Hit.ImpactPoint - PC.GetPawn()->GetPawnViewLocation()).GetSafeNormal();
		UGameplayStatics::ApplyPointDamage(Target, Shot.Damage(Current), Ray, Shot.Hit, &PC, PC.GetPawn(), nullptr);
		Report.Add(*Health, Before);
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
	ChangeRecoil(*PC, -FMath::Min(RecoilPitch, DT * (Spec.bAutomatic ? 6.f : 9.f)));
	if (PulseTime > 0.f && (PulseTime -= DT) <= 0.f)
	{
		if (Flash.IsValid()) Flash->SetVisibility(false);
		if (Impact.IsValid()) Impact->SetVisibility(false);
	}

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
	Lens->SetFieldOfView(BaseFOV * FMath::Lerp(1.f, Spec.Zoom, Aim * Aim * (3.f - 2.f * Aim)));
	if (bReady && Cooldown <= UE_KINDA_SMALL_NUMBER && (bPressed || Burst > 0 || (bTriggerDown && Spec.bAutomatic)))
	{
		if (Mag.Loaded > 0) Fire(*PC);
		else if (bPressed && Audio) Audio->Weapon(*Pawn, Current, EWeapon::Dry);
	}
	bPressed = false;
	Ammo = Mag.Loaded;
	Reserve = Mag.Spare;
}
