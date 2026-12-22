#include "Audio/GameAudio.h"
#include "Equipment/FieldTuning.h"

#include "CallOfProModCharacter.h"
#include "CallOfProModPlayerController.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Equipment/FieldHealthComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Movement/ClassicMovementComponent.h"
#include "UI/ProModHUD.h"
#include "Match/SearchDestroyState.h"

using namespace ProMod::FieldAudio;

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
	bPlayingBed = false;
	NextBedAttempt = 0.;
	Footsteps.Reset();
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
	Footsteps.Reset();
	Health = 0.f;
	LastDamage = -1.;
}

APlayerController* UGameAudio::ResolveListener()
{
	UWorld* World = GetWorld();
	auto* Instance = World->GetGameInstance();
	auto* PC = Instance ? Cast<ACallOfProModPlayerController>(Instance->GetFirstLocalPlayerController(World)) : nullptr;
	if (!IsValid(PC) || !CanRender(PC->IsLocalPlayerController(), World->GetNetMode() == NM_DedicatedServer,
		Instance->GetNumLocalPlayers()))
	{
		Mix.Reset();
		Listener.Reset();
		return nullptr;
	}
	if (Listener.Get() != PC)
	{
		Listener = PC;
		Controlled = PC->GetPawn();
		Mix = MakeUnique<FListenerMix>(*PC);
		ResetVoices();
		Rounds = {};
		const FString Map = UGameplayStatics::GetCurrentLevelName(World, true);
		if (Map == TEXT("Lvl_FirstPerson")) Bed = TEXT("Environment.Training.Room");
		else if (Map == TEXT("Lvl_Crash")) Bed = TEXT("Environment.Rooftops.Traffic");
		else if (Map == TEXT("Lvl_Wawa")) Bed = TEXT("Environment.Courtyard.Air");
		if (!Bank && GEngine && GEngine->UseSound())
		{
			Bank = MakeUnique<FCueBank>();
			if (!Bank->Load()) UE_LOG(LogTemp, Warning, TEXT("ProMod audio library incomplete"));
		}
	}
	else if (Controlled.IsStale() || Controlled.Get() != PC->GetPawn())
	{
		Controlled = PC->GetPawn();
		ChangePawn();
	}
	return PC;
}

bool UGameAudio::Play(EStream Layer, const FString& Family, EProfile Profile, ERoute Route, FVector Origin,
	bool bOwn, float ActionSeconds)
{
	if (!Mix || !Bank) return false;
	const ERecipient Recipient = bOwn ? ERecipient::Owner : ERecipient::Other;
	const bool bStarted = Mix->Play({Epoch, uint64(Layer), ++Serial}, Recipient, Route,
		Bank->Draw(Family, Profile, ActionSeconds), Origin);
#if WITH_DEV_AUTOMATION_TESTS
	if (bStarted && GIsAutomationTesting) ++Started.FindOrAdd(Family);
#endif
	return bStarted;
}

void UGameAudio::Ambience(bool bActive)
{
#if WITH_DEV_AUTOMATION_TESTS
	if (bMuteAmbienceForTest) bActive = false;
#endif
	if (!bActive && bPlayingBed)
	{
		Mix->StopLoop({Epoch, uint64(EStream::Bed), ++Serial});
		bPlayingBed = false;
	}
	else if (bActive && !bPlayingBed && !Bed.IsEmpty() && Bank && GetWorld()->GetTimeSeconds() >= NextBedAttempt)
	{
		bPlayingBed = Play(EStream::Bed, Bed, EProfile::Ambience, ERoute::Public2D);
		if (!bPlayingBed) NextBedAttempt = GetWorld()->GetTimeSeconds() + 1.;
	}
}

void UGameAudio::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!GetWorld()->HasBegunPlay() || GetWorld()->GetNetMode() == NM_DedicatedServer) return;
	auto* PC = ResolveListener();
	if (!PC) return;
	UpdateRound(*PC);
	auto* Pawn = Cast<ACallOfProModCharacter>(PC->GetPawn());
	const auto* HUD = Cast<AProModHUD>(PC->GetHUD());
	const auto* Receiver = Pawn ? Pawn->FindComponentByClass<UFieldHealthComponent>() : nullptr;
	const bool bPlaying = Pawn && Pawn->GetClassicMovement()->bUseClassicMovement &&
		(!HUD || HUD->GetPage() == ProMod::EFrontPage::Play) && (!Receiver || Receiver->IsAlive());
	Ambience(bPlaying);
	if (!bPlaying)
	{
		Footsteps.Reset();
		Health = 0.f;
		CancelHandling();
		return;
	}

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
		TEXT("Cancel"), TEXT("Error"), TEXT("Connect") };
	Play(EStream::Menu, FString(TEXT("Interface.Menu.")) + Names[int32(Action)], EProfile::Menu, ERoute::Owner2D);
}

void UGameAudio::Weapon(APawn& Source, int32 Slot, EWeapon Action, float ActionSeconds)
{
	auto* PC = ResolveListener();
	if (!PC || !PC->GetPawn() || Source.GetWorld() != GetWorld() || !FieldTuning::IsWeapon(Slot)) return;
	const bool bOwn = PC->GetPawn() == &Source;
	static constexpr const TCHAR* Families[] = { TEXT("Weapons.Kestrel."), TEXT("Weapons.Alder."),
		TEXT("Weapons.Harrier."), TEXT("Weapons.Shrike."), TEXT("Weapons.Osprey."), TEXT("Weapons.Alder.") };
	static_assert(UE_ARRAY_COUNT(Families) == FieldTuning::WeaponCount);
	const FString Prefix = Families[Slot];
	if (Action == EWeapon::Shot)
	{
		Play(EStream::WorldShot, Prefix + TEXT("ShotWorld"), EProfile::Fire, ERoute::Public3D,
			Source.GetPawnViewLocation(), bOwn);
		if (bOwn) Play(EStream::LocalShot, Prefix + TEXT("ShotLocal"), EProfile::Fire, ERoute::Owner2D);
		return;
	}
	if (!bOwn) return;
	static const TCHAR* Handling[] = { TEXT(""), TEXT("Dry"), TEXT("Reload"), TEXT("Bolt"), TEXT("Equip"), TEXT("Switch") };
	CancelHandling();
	const TCHAR* Cue = Action == EWeapon::Bolt && Slot == 4 ? TEXT("Pump") : Handling[int32(Action)];
	Play(EStream::Handling, Prefix + Cue, EProfile::Handling, ERoute::Owner2D,
		FVector::ZeroVector, true, ActionSeconds);
}

void UGameAudio::CancelHandling()
{
	if (Mix) Mix->StopStream(uint64(EStream::Handling));
}

void UGameAudio::SceneryImpact(FieldImpacts::EFinish Finish, FVector Origin)
{
	const auto* PC = ResolveListener();
	if (!PC || !PC->GetPawn()) return;
	using FieldImpacts::EFinish;
	const TCHAR* Family = Finish == EFinish::Wood ? TEXT("Environment.Wood.Impact") :
		Finish == EFinish::Metal ? TEXT("Environment.Metal.Impact") :
		Finish == EFinish::Earth ? TEXT("Environment.Sand.Impact") : TEXT("Environment.Stone.Impact");
	Play(EStream::Impact, Family, EProfile::Ambience, ERoute::Public3D, Origin);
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
	const auto* Self = PC.GetPlayerState<ASearchDestroyPlayerState>();
	if (Self && Self->Slot && Self->Slot <= Snapshot.Players.size())
	{
		View.bCarrier = Self->bCarrier;
		View.Alive = Snapshot.Players[Self->Slot - 1].bAlive;
		View.Kills = Self->Kills;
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
		Play(EStream::Round, Family, EProfile::Objective, At ? ERoute::Public3D : ERoute::Public2D,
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
