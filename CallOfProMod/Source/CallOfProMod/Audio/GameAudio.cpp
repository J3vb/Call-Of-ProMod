#include "Audio/GameAudio.h"
#include "Audio/BankWave.h"
#include "Audio/ShotSounds.h"
#include "Audio/Surroundings.h"
#include "Equipment/FieldTuning.h"

#include "CallOfProModCharacter.h"
#include "CallOfProModPlayerController.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Effects/WreckFire.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "Equipment/FieldHealthComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Movement/ClassicMovementComponent.h"
#include "Replays/ProModDemoController.h"
#include "UI/ProModHUD.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyState.h"

using namespace ProMod::FieldAudio;

static TAutoConsoleVariable<bool> CVarRooms(TEXT("ProMod.Audio.Rooms"), true,
	TEXT("Bend sound around corners, muffle it more behind thick walls and let steps echo indoors. Never in a ProMod match."));

// The own pawn, or else the teammate whose eyes a dead player looks through.
static APawn* HearingPawn(const APlayerController& PC)
{
	if (APawn* Own = PC.GetPawn()) return Own;
	auto* Seen = Cast<ACallOfProModCharacter>(PC.GetViewTarget());
	return Seen && Seen->FindComponentByClass<USearchDestroyCombat>() ? Seen : nullptr;
}

bool UGameAudio::DoesSupportWorldType(EWorldType::Type Type) const
{
	return Type == EWorldType::Game || Type == EWorldType::PIE;
}

TStatId UGameAudio::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UGameAudio, STATGROUP_Tickables);
}

void UGameAudio::Deinitialize()
{
	Mix.Reset();
	Bank.Reset();
	Super::Deinitialize();
}

void UGameAudio::ResetVoices()
{
	if (Mix) Mix->Reset(++Epoch);
	Bed.bPlaying = false;
	Bed.NextAttempt = 0.;
	Hands.Reset();
	Music.bPlaying = false;
	Music.NextAttempt = 0.;
	Blaze.bPlaying = false;
	Blaze.NextAttempt = 0.;
	Footsteps.Reset();
	Surrounding.Reset();
	Health = 0.f;
	LastDamage = -1.;
}

// Stop only sounds that belong to the previous body. A round, menu or ambience
// sound can start in the same frame as a respawn and has to finish.
void UGameAudio::ChangePawn()
{
	if (Mix)
	{
		for (EStream Personal : {EStream::Movement, EStream::LocalShot, EStream::Handling, EStream::Feedback})
		{
			Mix->StopStream(uint64(Personal));
		}
	}
	Hands.Reset();
	Footsteps.Reset();
	Surrounding.Reset();
	Health = 0.f;
	LastDamage = -1.;
}

APlayerController* UGameAudio::ResolveListener()
{
	UWorld* World = GetWorld();
	auto* Instance = World->GetGameInstance();
	APlayerController* PC = Instance ? Instance->GetFirstLocalPlayerController(World) : nullptr;
	const bool bOurs = IsValid(PC) && (PC->IsA<ACallOfProModPlayerController>() || PC->IsA<AProModDemoController>());
	if (!bOurs || !CanRender(PC->IsLocalPlayerController(), World->GetNetMode() == NM_DedicatedServer,
		Instance->GetNumLocalPlayers()))
	{
		Mix.Reset();
		Listener.Reset();
		return nullptr;
	}
	if (Listener.Get() != PC)
	{
		Listener = PC;
		Hearing = HearingPawn(*PC);
		Mix = MakeUnique<FListenerMix>(*PC);
		ResetVoices();
		Rounds = {};
		const FString Map = UGameplayStatics::GetCurrentLevelName(World, true);
		if (Map == TEXT("Lvl_FirstPerson"))
		{
			Bed.Family = TEXT("Environment.Training.Room");
			Surrounding.Detail = TEXT("Environment.Training.Vent");
		}
		else if (Map == TEXT("Lvl_Crash"))
		{
			Bed.Family = TEXT("Environment.Rooftops.Traffic");
			Surrounding.Detail = TEXT("Environment.Rooftops.Canvas");
		}
		else if (Map == TEXT("Lvl_Wawa"))
		{
			Bed.Family = TEXT("Environment.Courtyard.Air");
			Surrounding.Detail = TEXT("Environment.Courtyard.Bird");
		}
		if (!Bank && GEngine && GEngine->UseSound())
		{
			Bank = MakeUnique<FCueBank>();
			if (!Bank->Load()) UE_LOG(LogTemp, Warning, TEXT("ProMod audio library incomplete"));
		}
	}
	else if (Hearing.IsStale() || Hearing.Get() != HearingPawn(*PC))
	{
		Hearing = HearingPawn(*PC);
		ChangePawn();
	}
	return PC;
}

bool UGameAudio::HasRooms() const
{
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	return CVarRooms.GetValueOnGameThread() && !(State && State->bProMod);
}

bool UGameAudio::Play(EStream Layer, const FString& Family, EProfile Profile, ERoute Route, FVector Origin,
	bool bOwn, float Skip, float Gain, const void* Tail)
{
	if (!Mix || !Bank) return false;
	TRACE_CPUPROFILER_EVENT_SCOPE(ProModAudioPlay);
	const bool bRooms = HasRooms();
	Mix->SetDetailedCover(bRooms);
	const ERecipient Recipient = bOwn ? ERecipient::Owner : ERecipient::Other;
	FClip Clip = Bank->Draw(Family, Profile, Skip);
	Clip.Gain = Gain;
	Clip.Tail = Tail;
	// A shot brings its own recorded room. These short sounds get theirs here.
	const bool bRings = Layer == EStream::Movement || Layer == EStream::OtherHandling ||
		(Layer == EStream::World && (Profile == EProfile::Body || Profile == EProfile::Bounce));
	const auto* PC = Listener.Get();
	if (bRooms && bRings && Clip.Wave && PC)
	{
		FVector Ear, Front, Right;
		PC->GetAudioListenerPosition(Ear, Front, Right);
		const FProfile& Reach = Profiles[int32(Profile)];
		if (FVector::DistSquared(Ear, Origin) < FMath::Square(Reach.OuterCm))
		{
			// Look around from above the furniture.
			const FVector Middle = Origin + FVector(0, 0, Layer == EStream::OtherHandling ? 0. : 100.);
			const float Width = RoomWidth(*GetWorld(), Middle);
			if (Width > 0.f) Clip.Ring = CastChecked<UProModBankWave>(Clip.Wave)->RingIn(Width, Buses[int32(Reach.Bus)].Peak);
		}
	}
	const bool bStarted = Mix->Play({Epoch, uint64(Layer), ++Serial}, Recipient, Route, Clip, Origin);
#if WITH_DEV_AUTOMATION_TESTS
	if (bStarted && GIsAutomationTesting) ++Started.FindOrAdd(Family);
#endif
	return bStarted;
}

bool UGameAudio::NearFire(FVector& Origin) const
{
	const auto* Starter = GetWorld()->GetSubsystem<UWreckFireStarter>();
	const AWreckFire* Fire = Starter ? Starter->GetFire() : nullptr;
	if (!Fire || !Hearing.IsValid()) return false;
	Origin = Fire->GetHeart();
	// Stop just before the sound is silent: the engine may drop a silent loop, and then it would not come back.
	const float Reach = Profiles[int(EProfile::Blaze)].OuterCm - (Blaze.bPlaying ? 50.f : 100.f);
	return FVector::DistSquared(Origin, Hearing->GetPawnViewLocation()) < FMath::Square(Reach);
}

void UGameAudio::UpdateLoop(FLoop& Loop, bool bActive, EProfile Profile, ERoute Route, FVector Origin)
{
	if (!bActive && Loop.bPlaying)
	{
		Mix->StopLoop({Epoch, uint64(Loop.Layer), ++Serial});
		Loop.bPlaying = false;
	}
	else if (bActive && !Loop.bPlaying && !Loop.Family.IsEmpty() && Bank &&
		GetWorld()->GetTimeSeconds() >= Loop.NextAttempt)
	{
		Loop.bPlaying = Play(Loop.Layer, Loop.Family, Profile, Route, Origin);
		if (!Loop.bPlaying) Loop.NextAttempt = GetWorld()->GetTimeSeconds() + 1.;
	}
}

void UGameAudio::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!GetWorld()->HasBegunPlay() || GetWorld()->GetNetMode() == NM_DedicatedServer) return;
	auto* PC = ResolveListener();
	if (!PC) return;
	UpdateRound(*PC);
	const auto* Pawn = Cast<ACallOfProModCharacter>(Hearing.Get());
	const auto* HUD = Cast<AProModHUD>(PC->GetHUD());
	const auto* Receiver = Pawn && PC->GetPawn() ? Pawn->FindComponentByClass<UFieldHealthComponent>() : nullptr;
	const bool bPlaying = Pawn && Pawn->GetClassicMovement()->bUseClassicMovement &&
		(!HUD || HUD->GetPage() == ProMod::EFrontPage::Play) && (!Receiver || Receiver->IsAlive());
	bool bAmbience = bPlaying;
	bool bMusic = HUD && HUD->IsMainMenu();
#if WITH_DEV_AUTOMATION_TESTS
	if (bMuteAmbienceForTest) bAmbience = bMusic = false;
#endif
	UpdateLoop(Bed, bAmbience, EProfile::Ambience);
	UpdateLoop(Music, bMusic, EProfile::Menu);
	FVector Hearth = FVector::ZeroVector;
	const bool bFire = bAmbience && NearFire(Hearth);
	UpdateLoop(Blaze, bFire, EProfile::Blaze, ERoute::Public3D, Hearth);
	if (!bPlaying)
	{
		Footsteps.Reset();
		Surrounding.Reset();
		Health = 0.f;
		CancelHandling();
		return;
	}
	UpdateHandling();

	if (Receiver)
	{
		const double Now = GetWorld()->GetTimeSeconds();
		if (Health > Receiver->GetHealth() && Now - LastDamage >= .085)
		{
			Play(EStream::Feedback, TEXT("Match.Combat.Damage"), EProfile::Objective, ERoute::Owner2D);
			LastDamage = Now;
		}
		Health = Receiver->GetHealth();
	}
	Footsteps.Update(*GetWorld(), DeltaSeconds, [this, Pawn](ACallOfProModCharacter& Source, const FString& Family,
		EProfile Profile, FVector Point)
	{
		const bool bOwn = &Source == Pawn;
#if WITH_DEV_AUTOMATION_TESTS
		++(bOwn ? LocalSteps : RemoteSteps);
		if (!bOwn && GIsAutomationTesting) ++RemoteContacts.FindOrAdd(Family);
#endif
		Play(EStream::Movement, Family, Profile, bOwn ? ERoute::Owner2D : ERoute::Others3D, Point, bOwn);
	});
	Surrounding.Update(*GetWorld(), *PC, bAmbience,
		[this](const FString& Family, EProfile Profile, FVector Point, const APawn* Source)
	{
		WorldSound(Family, Profile, Point, Source);
	});
}

void UGameAudio::Menu(EMenu Action)
{
	if (!ResolveListener()) return;
	const double Now = FPlatformTime::Seconds();
	if (Action == EMenu::Navigate)
	{
		if (Now - LastMenuMove < .1) return;
		LastMenuMove = Now;
	}
	static const TCHAR* Names[] = { TEXT("Navigate"), TEXT("Select"), TEXT("Confirm"),
		TEXT("Cancel"), TEXT("Error"), TEXT("Connect"), TEXT("Team"), TEXT("Class") };
	Play(EStream::Menu, FString(TEXT("Interface.Menu.")) + Names[int32(Action)], EProfile::Menu, ERoute::Owner2D);
}

void UGameAudio::Weapon(APawn& Source, int32 Slot, EWeapon Action)
{
	auto* PC = ResolveListener();
	if (!PC || !Hearing.IsValid() || Source.GetWorld() != GetWorld() || !FieldTuning::IsWeapon(Slot)) return;
	const bool bOwn = Hearing.Get() == &Source;
	if (Action == EWeapon::Shot)
	{
		Shot(*PC, Source, Slot, bOwn);
		return;
	}
	if (!bOwn || !Bank) return;
	CancelHandling(&Source);
	if (Action == EWeapon::Dry)
	{
		Play(EStream::Handling, ShotSounds(*Bank, Slot).Dry, EProfile::Handling, ERoute::Owner2D);
		return;
	}
	FHands& Held = Hands.FindOrAdd(&Source);
	Held.Contacts = PlanDraw(Action == EWeapon::Switch);
	Held.Slot = Slot;
	Held.Start = GetWorld()->GetTimeSeconds();
}

void UGameAudio::ReplayedShot(int32 Slot, FVector Eye)
{
	if (!ResolveListener() || !Bank || !FieldTuning::IsWeapon(Slot)) return;
	const FShotSounds Sounds = ShotSounds(*Bank, Slot);
	Play(EStream::LocalShot, Sounds.Local, EProfile::Fire, ERoute::Owner2D);
	Play(EStream::Tail, Sounds.Tail + (IsIndoor(*GetWorld(), Eye) ? TEXT("Indoor") : TEXT("Outdoor")) + TEXT("Own"),
		EProfile::Tail, ERoute::Owner2D);
}

void UGameAudio::Shot(const APlayerController& PC, const APawn& Source, int32 Slot, bool bOwn)
{
	if (!Bank) return;
	const FShotSounds Sounds = ShotSounds(*Bank, Slot);
	const FVector Muzzle = Source.GetPawnViewLocation();
	const FString Tail = Sounds.Tail + (IsIndoor(*GetWorld(), Muzzle, &Source) ? TEXT("Indoor") : TEXT("Outdoor"));
	if (bOwn)
	{
		Play(EStream::WorldShot, Sounds.World, EProfile::Fire, ERoute::Public3D, Muzzle);
		Play(EStream::LocalShot, Sounds.Local, EProfile::Fire, ERoute::Owner2D);
		Play(EStream::Tail, Tail + TEXT("Own"), EProfile::Tail, ERoute::Owner2D, FVector::ZeroVector, true, 0.f, 1.f, &Source);
		return;
	}
	FVector Ear, Front, Right;
	if (!PC.GetAudioListenerAttenuationOverridePosition(Ear)) PC.GetAudioListenerPosition(Ear, Front, Right);
	// The crack of the close report gives way to the dull far one.
	const float Turn = Bank->Has(Sounds.Far) ? FarTurn(FVector::Dist(Ear, Muzzle)) : 0.f;
	const float Near = FMath::Cos(Turn);
	const float Away = FMath::Sin(Turn);
	if (Near > .02f) Play(EStream::WorldShot, Sounds.World, EProfile::Fire, ERoute::Others3D, Muzzle, false, 0.f, Near);
	if (Away > .02f) Play(EStream::WorldShot, Sounds.Far, EProfile::Fire, ERoute::Others3D, Muzzle, false, 0.f, Away);
	Play(EStream::Tail, Tail, EProfile::Tail, ERoute::Others3D, Muzzle, false, 0.f, 1.f, &Source);
}

void UGameAudio::Handle(APawn& Source, const FHandling& Action, bool bNewLength)
{
	const auto* PC = ResolveListener();
	if (!PC || !Hearing.IsValid() || Source.GetWorld() != GetWorld()) return;
	const bool bGoesOn = bNewLength && Hands.Contains(&Source);
	if (!bGoesOn) CancelHandling(&Source);
	FHands& Held = Hands.FindOrAdd(&Source);
	if (!bGoesOn) Held.Last = Action.Elapsed;
	Held.Slot = Action.Slot;
	Held.Start = GetWorld()->GetTimeSeconds() - Action.Elapsed;
	Held.Contacts = PlanHandling(Action);
	Held.Contacts.RemoveAll([&Held](const FContact& Contact) { return Contact.At <= Held.Last; });
}

void UGameAudio::UpdateHandling()
{
	constexpr float OthersGain = .6f;
	for (auto It = Hands.CreateIterator(); It; ++It)
	{
		const APawn* Source = It.Key().Get();
		if (!Source)
		{
			It.RemoveCurrent();
			continue;
		}
		FHands& Held = It.Value();
		if (Held.Contacts.IsEmpty() || !Bank) continue;
		const bool bOwn = Source == Hearing.Get();
		const auto* Body = Source->FindComponentByClass<UFieldHealthComponent>();
		if (!bOwn && Body && !Body->IsAlive())
		{
			It.RemoveCurrent();
			continue;
		}
		// Start early, so that the slide before a contact is heard and the contact itself falls on its moment.
		const double Now = GetWorld()->GetTimeSeconds() - Held.Start + ContactLead;
		while (!Held.Contacts.IsEmpty() && Now >= Held.Contacts[0].At)
		{
			const FContact Next = Held.Contacts[0];
			Held.Contacts.RemoveAt(0);
			Held.Last = Next.At;
			// Behind by a frame, or by the way from the server. Leave out that part of the slide.
			const float Skip = float(Now - Next.At);
			const FString Family = ContactFamily(*Bank, Held.Slot, Next.Sound);
			if (bOwn) Play(EStream::Handling, Family, EProfile::Handling, ERoute::Owner2D, FVector::ZeroVector, true, Skip);
			else Play(EStream::OtherHandling, Family, EProfile::Handling, ERoute::Others3D, Source->GetPawnViewLocation(), false, Skip, OthersGain);
		}
	}
}

void UGameAudio::LastShot(APawn& Source, int32 Slot)
{
	const auto* PC = ResolveListener();
	// Only the owner knows how many rounds are left, so a watcher does not hear this.
	if (!PC || PC->GetPawn() != &Source || !Bank || !ThrowsClip(Slot)) return;
	// On the stream of the shot, so that a quick reload does not cut the ringing.
	Play(EStream::LocalShot, ContactFamily(*Bank, Slot, EContact::ClipOut), EProfile::Handling, ERoute::Owner2D,
		FVector::ZeroVector, true, ContactLead);
}

void UGameAudio::CancelHandling(const APawn* Source)
{
	// A short contact of somebody else rings out. Only the ones to come are dropped.
	if (Source) Hands.Remove(Source);
	else Hands.Reset();
	if (Mix && (!Source || Source == Hearing.Get())) Mix->StopStream(uint64(EStream::Handling));
}

void UGameAudio::SceneryImpact(const FString& Material, FieldImpacts::EFinish Finish, FVector Origin, float Glance)
{
	auto* PC = ResolveListener();
	if (!PC || !Hearing.IsValid()) return;
	const FString Family = ImpactFamily(Material, Finish);
	Play(EStream::Impact, Family, EProfile::Impact, ERoute::Public3D, Origin);
	const bool bHard = Family == TEXT("Environment.Stone.Impact") || Family == TEXT("Environment.Metal.Impact");
	if (bHard && Glance < .5f && FMath::FRand() < .4f)
	{
		Play(EStream::Impact, TEXT("Environment.Bullet.Ricochet"), EProfile::Impact, ERoute::Public3D, Origin);
	}
}

void UGameAudio::BulletPath(const APawn& Shooter, int32 Slot, FVector End)
{
	auto* PC = ResolveListener();
	if (!PC || !Hearing.IsValid() || Hearing.Get() == &Shooter || !FieldTuning::IsWeapon(Slot)) return;
	FVector Ear, Front, Right, Point;
	PC->GetAudioListenerPosition(Ear, Front, Right);
	if (!PassesBy(Shooter.GetPawnViewLocation(), End, Ear, Point)) return;
	// Pistol bullets and pellets are slow, and further away the crack is gone too.
	const auto& Row = FieldTuning::Weapon(Slot);
	const bool bCrack = Row.Action != FieldTuning::EAction::Pistol && Row.Pellets == 1 && FVector::Dist(Ear, Point) < 200.;
	WorldSound(bCrack ? TEXT("Environment.Bullet.Crack") : TEXT("Environment.Bullet.Whiz"), EProfile::PassBy, Point);
}

void UGameAudio::Blast(bool bFrag, FVector Origin)
{
	auto* PC = ResolveListener();
	if (!PC) return;
	FVector Ear, Front, Right;
	PC->GetAudioListenerPosition(Ear, Front, Right);
	WorldSound(FString::Printf(TEXT("Environment.%s.%s"), bFrag ? TEXT("Frag") : TEXT("Flash"),
		FVector::Dist(Ear, Origin) > 3500. ? TEXT("Far") : TEXT("Burst")), EProfile::Fire, Origin);
}

void UGameAudio::WorldSound(const FString& Family, EProfile Profile, FVector Origin, const APawn* Source)
{
	const auto* PC = ResolveListener();
	if (!PC) return;
	const bool bOwn = Source && Source == Hearing.Get();
	Play(EStream::World, Family, Profile, bOwn ? ERoute::Owner2D : ERoute::Public3D, Origin, bOwn);
}

void UGameAudio::ConfirmedHit(APawn& Shooter)
{
	auto* PC = ResolveListener();
	if (PC && PC->GetPawn() == &Shooter)
	{
		Play(EStream::Feedback, TEXT("Match.Combat.Hit"), EProfile::Objective, ERoute::Owner2D);
	}
}

void UGameAudio::UpdateRound(APlayerController& PC)
{
	// Listen to the same public snapshot on hosts and clients.
	// Never inspect a remote player state. Self is the listener's own.
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!State) return;
	const auto Snapshot = State->Snapshot();
	if (Round != Snapshot.Round)
	{
		Round = Snapshot.Round;
		ResetVoices();
	}
	FRoundView View;
	View.Round = Snapshot.Round;
	View.Phase = Snapshot.Phase;
	View.Result = Snapshot.Result;
	View.RemainingMs = Snapshot.RemainingMs;
	View.Mode = State->Mode == EFieldMode::SearchDestroy ? EMode::Search :
		State->Mode == EFieldMode::TeamDeathmatch ? EMode::Team : EMode::Solo;
	if (View.Phase == ProMod::EMatchPhase::Planted && !State->CaseLocation.IsZero())
	{
		View.PublicCase = State->CaseLocation + FVector(0,0,10);
	}
	View.bDropped = State->bDropped;
	View.bProMod = State->bProMod;
	View.StartSeconds = State->SecondsToStart();
	const auto* Self = PC.GetPlayerState<ASearchDestroyPlayerState>();
	if (Self && Self->Slot && Self->Slot <= Snapshot.Players.size())
	{
		View.bCarrier = Self->bCarrier;
		View.Alive = Snapshot.Players[Self->Slot - 1].bAlive;
		View.Kills = Self->Kills;
		View.bReady = State->bPaused && Self->bReadyUp;
		for (uint32 I = 0; I < Snapshot.Players.size(); ++I)
		{
			if (I + 1 != Self->Slot && Snapshot.Players[I].bAlive &&
				Snapshot.Players[I].Team == Snapshot.Players[Self->Slot - 1].Team) ++View.LivingMates;
		}
		if (PC.GetPawn() && Self->bHolding && Snapshot.Players[Self->Slot - 1].bAlive &&
			Self->bCarrier == (View.Phase == ProMod::EMatchPhase::Live)) View.LocalHold = Self->HoldProgress();
		if (State->Mode == EFieldMode::FreeForAll)
		{
			if (Snapshot.WinnerId) View.LocalWin = Self->Slot == Snapshot.WinnerId;
		}
		else if (Snapshot.Winner != ProMod::ETeam::Unassigned)
		{
			View.LocalWin = Self->IsBlue() == (Snapshot.Winner == ProMod::ETeam::Blue);
		}
	}
	Rounds.Update(View, GetWorld()->GetTimeSeconds(), [this](const FString& Family, TOptional<FVector> At)
	{
		// The blast is as loud as a gun beside the listener. Everything else stays under the shots.
		const EProfile Profile = Family == TEXT("Match.Case.Expired") ? EProfile::Fire : EProfile::Objective;
		Play(EStream::Round, Family, Profile, At ? ERoute::Public3D : ERoute::Public2D,
			At.Get(FVector::ZeroVector));
	});
}

#if WITH_DEV_AUTOMATION_TESTS
bool UGameAudio::ProbeStep(FVector Point, EProfile Profile)
{
	const TCHAR* Cue = Profile == EProfile::Soft ? TEXT("Movement.Concrete.Soft01") :
		Profile == EProfile::Step ? TEXT("Movement.Concrete.Walk01") : TEXT("Movement.Concrete.Sprint01");
	return ResolveListener() && Play(EStream::Movement, Cue, Profile, ERoute::Others3D, Point, false);
}
#endif
