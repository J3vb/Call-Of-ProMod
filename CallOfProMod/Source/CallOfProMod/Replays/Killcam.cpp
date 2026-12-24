#include "Replays/Killcam.h"

#include "Algo/BinarySearch.h"
#include "Audio/GameAudio.h"
#include "CallOfProModCharacter.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Effects/Breaking/FieldBreakables.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldFlash.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldMelee.h"
#include "Equipment/FieldView.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Info.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyState.h"
#include "Misc/App.h"

using namespace ProMod;

namespace
{
constexpr double KillcamLead = 5.;
// A respawn follows after three seconds in the other modes.
constexpr double KillcamShortLead = 1.8;
constexpr double KillcamDelay = .4;
constexpr double KillcamShortDelay = .2;
constexpr double KillcamTail = .7;
constexpr double KillcamPatience = 1.5;
constexpr double KillcamLeast = .5;
constexpr double KillcamGap = 1.5;
constexpr double KillcamEyeResponse = 20.;
// The killing shot comes after the last pose of the victim, by up to one frame. After a stall the world clock takes
// steps of 0.4 s.
constexpr double KillcamShotSlack = .45;
// As long as a weapon kicks after a shot, see USearchDestroyCombat::TickComponent.
constexpr double KillcamKick = .12;

// One life per round. The warm-up of the same mode has respawns.
bool HasTime(const ASearchDestroyGameState& State)
{
	return State.Mode == EFieldMode::SearchDestroy && State.Snapshot().Phase != EMatchPhase::WarmUp;
}
}

void FKillcamTrack::Add(const FKillcamMoment& Moment)
{
	if (!Moments.IsEmpty())
	{
		const FKillcamMoment& Previous = Moments.Last();
		const double Passed = Moment.Time - Previous.Time;
		if (Moment.Life != Previous.Life || Passed <= 0. || Passed > KillcamGap)
		{
			Moments.Reset();
			Shots.Reset();
		}
	}
	Moments.Add(Moment);
	int32 Old = 0;
	while (Moments[Old].Time < Moment.Time - Seconds) ++Old;
	if (Old) Moments.RemoveAt(0, Old, EAllowShrinking::No);
	Shots.RemoveAll([Oldest = Moment.Time - Seconds](double Shot) { return Shot < Oldest; });
}

double FKillcamTrack::LastShot(double Until) const
{
	for (int32 I = Shots.Num() - 1; I >= 0; --I)
	{
		if (Shots[I] <= Until) return Shots[I];
	}
	return -1.;
}

bool FKillcamTrack::Read(double Time, FKillcamMoment& Out) const
{
	if (Moments.IsEmpty()) return false;
	const int32 Next = Algo::UpperBoundBy(Moments, Time, &FKillcamMoment::Time);
	Out = Moments[FMath::Max(0, Next - 1)];
	if (Next == 0 || Next == Moments.Num()) return true;
	const FKillcamMoment& A = Moments[Next - 1];
	const FKillcamMoment& B = Moments[Next];
	const float Part = float((Time - A.Time) / (B.Time - A.Time));
	Out.Time = Time;
	Out.Feet.Blend(A.Feet, B.Feet, Part);
	Out.Eye = FMath::Lerp(A.Eye, B.Eye, double(Part));
	Out.View = A.View + (B.View - A.View).GetNormalized() * Part;
	Out.Fov = FMath::Lerp(A.Fov, B.Fov, Part);
	Out.Aim = FMath::Lerp(A.Aim, B.Aim, Part);
	Out.Kick = FMath::Lerp(A.Kick, B.Kick, Part);
	Out.ViewKick = FMath::Lerp(A.ViewKick, B.ViewKick, Part);
	Out.AimPitch = FMath::Lerp(A.AimPitch, B.AimPitch, Part);
	Out.CrouchLean = FMath::Lerp(A.CrouchLean, B.CrouchLean, Part);
	Out.ProneLean = FMath::Lerp(A.ProneLean, B.ProneLean, Part);
	Out.Swing = FMath::Lerp(A.Swing, B.Swing, Part);
	// A new reload or attack starts again at zero.
	if (B.Reload > A.Reload) Out.Reload = FMath::Lerp(A.Reload, B.Reload, Part);
	if (A.Knife >= 0. && B.Knife > A.Knife) Out.Knife = FMath::Lerp(A.Knife, B.Knife, double(Part));
	return true;
}

bool UKillcam::DoesSupportWorldType(EWorldType::Type Type) const
{
	return Type == EWorldType::Game || Type == EWorldType::PIE;
}

TStatId UKillcam::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UKillcam, STATGROUP_Tickables);
}

void UKillcam::Deinitialize()
{
	Stop();
	Super::Deinitialize();
}

UKillcam* UKillcam::Showing(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	auto* Killcam = World ? World->GetSubsystem<UKillcam>() : nullptr;
	return Killcam && Killcam->bPlaying ? Killcam : nullptr;
}

double UKillcam::Lag(const UObject* Context)
{
	const auto* Killcam = Showing(Context);
	return Killcam ? FMath::Max(0., Killcam->GetWorld()->GetTimeSeconds() - FMath::Min(Killcam->Playhead, Killcam->End)) : 0.;
}

FKillcamTrack* UKillcam::Track(const UObject* Context, uint32 Slot)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	// The tests of a match judge the live view of a dead player.
	if (!World || GIsAutomationTesting || World->IsPlayingReplay()) return nullptr;
	const auto* State = World->GetGameState<ASearchDestroyGameState>();
	auto* Killcam = World->GetSubsystem<UKillcam>();
	if (!State || State->bProMod || !Killcam || !Slot || Slot > UE_ARRAY_COUNT(Killcam->Tracks)) return nullptr;
	return &Killcam->Tracks[Slot - 1];
}

FKillcamTrack* UKillcam::Recorder(const UObject* Context, uint32 Slot)
{
	FKillcamTrack* Found = Track(Context, Slot);
	return Found && Found->IsDue(Context->GetWorld()->GetTimeSeconds()) ? Found : nullptr;
}

void UKillcam::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UWorld* World = GetWorld();
	const auto* State = World->GetGameState<ASearchDestroyGameState>();
	auto* PC = World->GetGameInstance() ? World->GetGameInstance()->GetFirstLocalPlayerController(World) : nullptr;
	if (!State || State->bProMod || !PC || !PC->PlayerCameraManager || World->IsPlayingReplay() || !FApp::CanEverRender())
	{
		Stop();
		return;
	}
	const auto* Pawn = PC->GetPawn().Get();
	const auto* Combat = Pawn ? Pawn->FindComponentByClass<USearchDestroyCombat>() : nullptr;
	const bool bAlive = Combat && !Combat->IsEliminated();
	if (!bPlaying) FindDeath(*State, *PC, bAlive);
	else if (bAlive || Viewer != PC || State->Snapshot().Phase == EMatchPhase::MatchOver) Stop();
	if (bPlaying) Advance(*PC, DeltaSeconds);
}

void UKillcam::FindDeath(const ASearchDestroyGameState& State, APlayerController& PC, bool bAlive)
{
	const double Now = GetWorld()->GetTimeSeconds();
	const auto* Own = PC.GetPlayerState<ASearchDestroyPlayerState>();
	if (!Own || !Own->Slot || Own->Slot > UE_ARRAY_COUNT(Tracks))
	{
		DiedAt = -1.;
		return;
	}
	for (const FFieldKill& Line : State.Kills)
	{
		if (Line.VictimSlot != Own->Slot || Line.At <= HandledAt) continue;
		HandledAt = Line.At;
		DiedAt = -1.;
		// The view of someone who threw a grenade seconds ago says little and gives away where they are.
		if (!Line.KillerSlot || Line.KillerSlot > UE_ARRAY_COUNT(Tracks) || Line.KillerSlot == Own->Slot ||
			Line.Cause == FFieldKill::Fall || Line.Cause == FFieldKill::Grenade) continue;
		DiedAt = Now;
		VictimSlot = Own->Slot;
		KillerSlot = Line.KillerSlot;
		KillerName = Line.Killer;
		Cause = Line.Cause;
	}
	if (DiedAt < 0.) return;
	// The kill list can arrive before the news about the own body.
	const double Delay = HasTime(State) ? KillcamDelay : KillcamShortDelay;
	if (Now - DiedAt > KillcamPatience || VictimSlot != Own->Slot || State.Snapshot().Phase == EMatchPhase::MatchOver) DiedAt = -1.;
	else if (!bAlive && Now - DiedAt >= Delay)
	{
		DiedAt = -1.;
		if (!Begin(State, PC)) Stop();
	}
}

bool UKillcam::Begin(const ASearchDestroyGameState& State, APlayerController& PC)
{
	KillerTrack = Tracks[KillerSlot - 1];
	VictimTrack = Tracks[VictimSlot - 1];
	const double Now = GetWorld()->GetTimeSeconds();
	if (KillerTrack.IsEmpty() || VictimTrack.IsEmpty() || Now - VictimTrack.Last() > 2. * KillcamPatience) return false;
	End = VictimTrack.Last();
	const double Lead = HasTime(State) ? KillcamLead : KillcamShortLead;
	Playhead = FMath::Max3(End - Lead, KillerTrack.First(), VictimTrack.First());
	if (End - Playhead < KillcamLeast || KillerTrack.Last() < End - KillcamGap || !KillerTrack.Read(Playhead, Shown)) return false;
	FKillcamMoment Prey;
	VictimTrack.Read(Playhead, Prey);

	// Every soldier has the same scale for the arms.
	bLens = false;
	for (TActorIterator<ACallOfProModCharacter> It(GetWorld()); It && !bLens; ++It)
	{
		const auto* Camera = It->GetFirstPersonCameraComponent();
		bLens = true;
		LensScale = Camera->FirstPersonScale;
	}
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Stage = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Spawn);
	if (!Stage) return false;
	auto* Root = NewObject<USceneComponent>(Stage, NAME_None, RF_Transient);
	Stage->SetRootComponent(Root);
	Root->RegisterComponent();
	Root->SetWorldTransform(Prey.Feet);
	Victim = NewObject<UFieldView>(this);
	Arms = NewObject<UFieldView>(this);
	if (!Victim->Setup(Stage, Root, false, Prey.Faction, Prey.Weapon, Prey.Class) ||
		!Arms->Setup(Stage, PC.PlayerCameraManager->GetRootComponent(), true, Shown.Faction, Shown.Weapon, INDEX_NONE, true)) return false;
	Viewer = &PC;
	EyeLift = Shown.Eye.Z - Shown.Feet.GetLocation().Z;
	PC.PlayerCameraManager->GetCameraViewPoint(LiveLocation, LiveRotation);
	PC.PlayerCameraManager->SetGameCameraCutThisFrame();
	bFell = false;
	ShownShot = FMath::Max(0., KillerTrack.LastShot(Playhead));
	bPlaying = true;
	return true;
}

void UKillcam::Advance(APlayerController& PC, float DeltaSeconds)
{
	Playhead += DeltaSeconds;
	if (Playhead > End + KillcamTail)
	{
		Stop();
		return;
	}
	// Never a moment after the death.
	const double Time = FMath::Min(Playhead, End);
	FKillcamMoment Prey;
	KillerTrack.Read(Time, Shown);
	VictimTrack.Read(Time, Prey);
	const double Lift = Shown.Eye.Z - Shown.Feet.GetLocation().Z;
	EyeLift = FMath::Lerp(EyeLift, Lift, 1. - FMath::Exp(-KillcamEyeResponse * DeltaSeconds));

	// A shot that arrived after the start of the killcam is only in the running record.
	const double Heard = FMath::Min(Playhead, End + KillcamShotSlack);
	const double Shot = FMath::Max(KillerTrack.LastShot(Heard), Tracks[KillerSlot - 1].LastShot(Heard));
	const bool bShot = Shot > ShownShot;
	if (bShot) ShownShot = Shot;
	const float Kick = float(FMath::Clamp(1. - (Playhead - ShownShot) / KillcamKick, 0., 1.));
	Shown.ViewKick = FMath::Max(Shown.ViewKick,
		Kick * FieldTuning::Spec(Shown.Weapon).Rise * (1.f - Shown.Aim * .45f));

	Arms->SetAction(Shown.Action);
	Arms->SetKnife(Shown.Knife);
	Arms->SetMantle(-1.f);
	Arms->Update(DeltaSeconds, Shown.Weapon, Shown.Aim, Shown.Reload, Shown.ViewKick, Shown.Motion, Shown.bCycling);
	if (Arms->GetDriver() && !Arms->ShowsKnife()) FieldMelee::PoseArms(*Arms->GetDriver(), Shown.Swing);
	if (bShot) Shoot();

	Stage->GetRootComponent()->SetWorldTransform(Prey.Feet);
	auto* Driver = Victim->GetDriver();
	if (Playhead < End)
	{
		Victim->SetKnife(Prey.Knife, Prey.Room);
		Driver->SetAim(Prey.AimPitch, Prey.CrouchLean, Prey.ProneLean);
		Driver->SetStrike(Prey.Room * Prey.Swing);
		Victim->SetAction(Prey.Action);
		Victim->Move(Prey.Gait);
		Victim->Update(DeltaSeconds, Prey.Weapon, Prey.Aim, Prey.Reload, Prey.Kick, Prey.Motion, Prey.bCycling);
	}
	else
	{
		if (!bFell)
		{
			bFell = true;
			const FRotator Facing(0., Prey.View.Yaw, 0.);
			const FVector Toward = Facing.UnrotateVector(Shown.Eye - Prey.Eye);
			Victim->SetFall(FieldStride::Fall(Prey.Gait.Mode, Toward.Rotation().Yaw, Facing.UnrotateVector(Prey.Gait.Velocity).X));
			Driver->SetBoundsScale(2.f);
		}
		Victim->UpdateTarget(DeltaSeconds, Prey.Weapon, 0.f, 1.f, FMath::Max(.001f, float(Playhead - End)));
	}
	HideLive(PC);
}

void UKillcam::Shoot()
{
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>()) Audio->ReplayedShot(Shown.Weapon, Shown.Eye);
	USkeletalMeshComponent* Gun = Arms->GetWeapon();
	if (!Flash.IsValid() || Flash->GetAttachParent() != Gun)
	{
		if (Flash.IsValid()) Flash->DestroyComponent();
		// Nobody owns the stage, so the flame must not be for its owner only.
		Flash = UFieldFlash::Build(Gun, true, false);
	}
	if (Flash.IsValid()) Flash->Fire(Shown.Weapon, Shown.Aim);
}

void UKillcam::HideLive(APlayerController& PC)
{
	// Players, grenades, explosions, the case and whatever a later version adds. The map itself stays, and so does
	// lasting scenery that a PC made, which carries the mark that also keeps it after a jump in a demo.
	const double Ago = Lag(this);
	PC.HiddenActors.Reset();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (*It == Stage || It->IsNetStartupActor() || It->bReplayRewindable || It->IsA<AInfo>() || It->IsA<AController>() ||
			It->IsA<APlayerCameraManager>() || It->IsA<AHUD>()) continue;
		// A cloud draws itself as it was then. One that opened later is as live as the rest.
		FVector Origin;
		double Age;
		const auto* Grenade = Cast<AFieldGrenade>(*It);
		if (Grenade && Grenade->GetCloud(Origin, Age, Ago) && Age > 0.) continue;
		// The windows wait with every change until the end.
		if (It->IsA<AFieldBreakables>()) continue;
		PC.HiddenActors.Add(*It);
		// That list leaves lights and decals. Hiding an actor itself takes them along, but on a host it would reach
		// everybody if the actor is replicated.
		if (It->GetIsReplicated() || It->IsHidden()) continue;
		It->SetActorHiddenInGame(true);
		Hidden.Add(*It);
	}
}

void UKillcam::ShowLive()
{
	for (const auto& Entry : Hidden)
	{
		if (AActor* Actor = Entry.Get()) Actor->SetActorHiddenInGame(false);
	}
	Hidden.Reset();
}

void UKillcam::ApplyCamera(FMinimalViewInfo& View)
{
	LiveLocation = View.Location;
	LiveRotation = View.Rotation;
	// Hearing the live steps around the killer would give them away.
	if (Viewer.IsValid()) Viewer->SetAudioListenerOverride(nullptr, LiveLocation, LiveRotation);
	View.Location = Shown.Eye;
	View.Location.Z = Shown.Feet.GetLocation().Z + EyeLift;
	View.Rotation = Shown.View;
	View.FOV = Shown.Fov;
	View.DesiredFOV = Shown.Fov;
	// The blur of the live view follows the sights of somebody else.
	View.PostProcessSettings.bOverride_DepthOfFieldFocalDistance = false;
	View.PostProcessSettings.bOverride_DepthOfFieldFstop = false;
	if (bLens)
	{
		View.bUseFirstPersonParameters = true;
		// The same lens as UFieldView::Focus gives to a camera.
		const float Share = FMath::SmoothStep(0.f, 1.f, Shown.Aim);
		View.FirstPersonFOV = FMath::Lerp(FieldTuning::HipLens,
			FieldTuning::AimLens(Shown.Weapon, FieldTuning::Spec(Shown.Weapon).Zoom), Share);
		View.FirstPersonScale = LensScale;
	}
}

void UKillcam::Stop()
{
	const bool bWasPlaying = bPlaying;
	bPlaying = false;
	if (Arms) Arms->Clear();
	if (Victim) Victim->Clear();
	Arms = nullptr;
	Victim = nullptr;
	if (IsValid(Stage) && !GetWorld()->bIsTearingDown) Stage->Destroy();
	Stage = nullptr;
	if (!GetWorld()->bIsTearingDown) ShowLive();
	if (bWasPlaying && Viewer.IsValid())
	{
		Viewer->HiddenActors.Reset();
		Viewer->ClearAudioListenerOverride();
		if (Viewer->PlayerCameraManager) Viewer->PlayerCameraManager->SetGameCameraCutThisFrame();
	}
	if (bWasPlaying && !GetWorld()->bIsTearingDown) AFieldBreakables::CatchUp(GetWorld());
	Viewer.Reset();
}
