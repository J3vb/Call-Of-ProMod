#include "Equipment/FieldCombat.h"

#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "CallOfProModCharacter.h"
#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Equipment/FieldHealthComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Movement/ClassicMovementComponent.h"
#include "Sound/SoundWaveProcedural.h"

namespace FieldPractice
{
	// Durations follow the authored 30 Hz clips. Only the local game clock advances them.
	constexpr float RaiseSeconds = 9.f / 30.f;
	constexpr float SwitchSeconds = 14.f / 30.f;
	constexpr float PulseSeconds = .052f;

	// Generate each short sound once. The mono source is copied into a fresh FIFO for overlap.
	constexpr int32 Rate = 24000;
	TArray<int16> MakeSound(float Frequency, float Decay)
	{
		TArray<int16> Samples;
		Samples.SetNumUninitialized(FMath::CeilToInt(Rate * 7.f / Decay));
		FRandomStream Random(731);
		float Phase = 0.f;
		float Low = 0.f;
		for (int32 I = 0; I < Samples.Num(); ++I)
		{
			const float Time = float(I) / Rate;
			const float Noise = Random.FRand() * 2.f - 1.f;
			Low += .2f * (Noise - Low);
			const float Body = FMath::Exp(-Time * Decay);
			Phase += 2.f * UE_PI * Frequency * (1.f + 1.8f * Body * Body * Body) / Rate;
			const float Sample = (.42f * FMath::Sin(Phase) + Low * .87f + Noise * .45f * Body) * Body;
			Samples[I] = int16(22000.f * FMath::Clamp(Sample, -1.f, 1.f) * FMath::Min(1.f, Time * 2500.f));
		}
		return Samples;
	}

	enum class ECue { Burst, Snap, Dry, Release, Seat };

	void PlayCue(APlayerController& PC, ECue Cue)
	{
		if (!GEngine || !GEngine->UseSound()) return;
		static const TArray<int16> Bank[] = {
			MakeSound(96.f, 28.f), MakeSound(68.f, 17.f), MakeSound(680.f, 116.f),
			MakeSound(505.f, 79.f), MakeSound(285.f, 62.f)
		};
		const auto& Samples = Bank[int32(Cue)];
		const float Volume = Cue == ECue::Burst || Cue == ECue::Snap ? .52f : .19f;
		auto* Wave = NewObject<USoundWaveProcedural>();
		Wave->SetSampleRate(Rate);
		Wave->NumChannels = 1;
		Wave->Duration = float(Samples.Num()) / Rate;
		Wave->bLooping = false;
		Wave->QueueAudio(reinterpret_cast<const uint8*>(Samples.GetData()), Samples.Num() * sizeof(int16));
		if (auto* Player = UGameplayStatics::SpawnSound2D(&PC, Wave, Volume))
		{
			// A procedural stream does not terminate itself on an empty buffer.
			Player->StopDelayed(Wave->Duration + .02f);
		}
	}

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
	bTriggerDown = bPressed = bAimDown = bReloadRequested = false;
	// Never credit a partial reload. A pending bolt still has to cycle before the next shot.
	Reload = 0.f;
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
	if (!Impact.IsValid()) Impact = FieldPractice::Pulse(PC.GetPawn(), FLinearColor(5.f, 2.1f, .45f), nullptr);
	if (Impact.IsValid())
	{
		Impact->SetWorldLocationAndRotation(Hit.ImpactPoint + Hit.ImpactNormal * .6, Hit.ImpactNormal.Rotation());
		Impact->SetVisibility(true);
	}
}

void FFieldCombat::Fire(APlayerController& PC)
{
	const auto& Spec = Current == 0 ? FieldTuning::Kestrel : FieldTuning::Alder;
	--Magazines[Current].Loaded;
	++ShotCount;
	Cooldown += Spec.Interval;
	if (!Spec.bAutomatic)
	{
		bBoltPending = bCycling = true;
		Reload = UE_SMALL_NUMBER;
	}

	FVector Eye;
	FRotator Look;
	PC.GetPlayerViewPoint(Eye, Look);
	const FVector Direction = Look.Vector();
	FHitResult Hit;
	// Trace simple collision so solid cover stops the shot.
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldPracticeShot), false, PC.GetPawn());
	PC.GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye + Direction * 10000., ECC_Visibility, Query);

	Kick = 1.f;
	ChangeRecoil(PC, Spec.Rise * (1.f - Aim * .45f));
	ShowEffects(PC, Hit);
	FieldPractice::PlayCue(PC, Spec.bAutomatic ? FieldPractice::ECue::Burst : FieldPractice::ECue::Snap);

	AActor* Target = Hit.GetActor();
	if (IsValid(Target) && Target->ActorHasTag(TEXT("FieldTarget")))
	{
		auto* Health = Target->FindComponentByClass<UFieldHealthComponent>();
		if (!Health || !Health->IsAlive()) return;
		const float Before = Health->GetHealth();
		const int32 Damage = FieldTuning::BulletDamage(Current, Hit.Distance, FieldTuning::HitZone(Hit));
		UGameplayStatics::ApplyPointDamage(Target, Damage, Direction, Hit, &PC, PC.GetPawn(), nullptr);
		// TakeDamage's return value alone cannot tell whether a receiver rejected the hit.
		if (Health->GetHealth() < Before)
		{
			++HitCount;
			HitFeedback = 1.f;
		}
	}
}

void FFieldCombat::Tick(APlayerController* PC, float DeltaSeconds, int32 Slot, bool bEnabled)
{
	using namespace FieldPractice;
	auto* Pawn = IsValid(PC) ? Cast<ACallOfProModCharacter>(PC->GetPawn()) : nullptr;
	auto* Lens = IsValid(Pawn) ? Pawn->GetFirstPersonCameraComponent() : nullptr;
	if (Slot != Current)
	{
		CancelInput();
		ClearView(PC);
		RaiseTime = (Current == 0 || Current == 1) ? SwitchSeconds : RaiseSeconds;
		Cooldown = 0.f;
		Current = Slot;
	}
	const bool bField = Current == 0 || Current == 1;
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
	const auto& Spec = Current == 0 ? FieldTuning::Kestrel : FieldTuning::Alder;
	FMagazine& Mag = Magazines[Current];
	const float DT = FMath::Max(0.f, DeltaSeconds);
	Kick = FMath::Max(0.f, Kick - DT / .12f);
	HitFeedback = FMath::Max(0.f, HitFeedback - DT / .19f);
	ChangeRecoil(*PC, -FMath::Min(RecoilPitch, DT * (Spec.bAutomatic ? 6.f : 9.f)));
	if (PulseTime > 0.f && (PulseTime -= DT) <= 0.f)
	{
		if (Flash.IsValid()) Flash->SetVisibility(false);
		if (Impact.IsValid()) Impact->SetVisibility(false);
	}

	const bool bSprint = Pawn->GetClassicMovement()->IsSprinting();
	RaiseTime = FMath::Max(RaiseTime - DT, bSprint ? .1f : 0.f);
	// Carry sub-frame cadence across automatic shots. Never burst through a stall.
	const bool bContinuous = bTriggerDown && Spec.bAutomatic && !bPressed && RaiseTime == 0.f && Reload == 0.f;
	Cooldown = FMath::Max(Cooldown - DT, bContinuous ? -FMath::Min(DT, Spec.Interval * .9f) : 0.f);

	if (RaiseTime == 0.f && Reload == 0.f)
	{
		bCycling = Current == 1 && bBoltPending;
		if (bCycling || (bReloadRequested && Mag.Loaded < Spec.Capacity && Mag.Spare > 0))
		{
			Reload = UE_SMALL_NUMBER;
		}
		if (!bCycling) bReloadRequested = false;
	}
	if (Reload > 0.f)
	{
		const float Previous = Reload;
		Reload += DT / (Mag.Loaded > 0 ? Spec.Reload : Spec.EmptyReload);
		// Match the lift and return of the bolt or release and seating of the magazine.
		const float Release = Spec.bAutomatic ? .25f : .24f;
		const float Seat = Spec.bAutomatic ? .72f : .70f;
		if (Previous < Release && Reload >= Release) PlayCue(*PC, ECue::Release);
		if (Previous < Seat && Reload >= Seat) PlayCue(*PC, ECue::Seat);
		if (!bCycling) bReloadRequested = false;
		if (Reload >= 1.f - UE_KINDA_SMALL_NUMBER)
		{
			if (bCycling)
			{
				bBoltPending = false;
			}
			else
			{
				const int32 Transfer = FMath::Min(Spec.Capacity - Mag.Loaded, Mag.Spare);
				Mag.Loaded += Transfer;
				Mag.Spare -= Transfer;
			}
			Reload = 0.f;
			bCycling = false;
		}
	}

	const bool bReady = RaiseTime == 0.f && Reload == 0.f;
	const bool bAim = bReady && bAimDown;
	Aim = FMath::FInterpConstantTo(Aim, bAim ? 1.f : 0.f, DT, 1.f / (bAim ? Spec.AimIn : Spec.AimOut));
	Lens->SetFieldOfView(BaseFOV * FMath::Lerp(1.f, Spec.Zoom, Aim * Aim * (3.f - 2.f * Aim)));
	if (bReady && Cooldown <= UE_KINDA_SMALL_NUMBER && (bPressed || (bTriggerDown && Spec.bAutomatic)))
	{
		if (Mag.Loaded > 0) Fire(*PC);
		else if (bPressed) PlayCue(*PC, ECue::Dry);
	}
	bPressed = false;
	Ammo = Mag.Loaded;
	Reserve = Mag.Spare;
}
