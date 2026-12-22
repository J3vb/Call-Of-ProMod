#include "Equipment/FieldGrenadeComponent.h"

#include "CallOfProModCharacter.h"
#include "Engine/World.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/PracticeEquipment.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Movement/ClassicMovementComponent.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

UFieldGrenadeComponent::UFieldGrenadeComponent()
{
	SetIsReplicatedByDefault(true);
}

void UFieldGrenadeComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(UFieldGrenadeComponent, bHasFrag, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UFieldGrenadeComponent, bHasFlash, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UFieldGrenadeComponent, bSmoke, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UFieldGrenadeComponent, FlashAt, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UFieldGrenadeComponent, FlashStrength, COND_OwnerOnly);
}

void UFieldGrenadeComponent::Issue(bool bTakeSmoke)
{
	if (!GetOwner()->HasAuthority()) return;
	bSmoke = bTakeSmoke && IsProMod();
	GetOwner()->ForceNetUpdate();
}

bool UFieldGrenadeComponent::HandleInput(FKey Key, EInputEvent Event)
{
	if (Key != EKeys::Four && Key != EKeys::Five) return false;
	const auto* Pawn = Cast<APawn>(GetOwner());
	if (!Pawn || !Pawn->IsLocallyControlled()) return false;
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!State && !CanFight(0)) return false;
	const bool bFrag = Key == EKeys::Four;
	if (Event == IE_Pressed && (bFrag ? bHasFrag : bHasFlash))
	{
		auto& Move = *CastChecked<ACallOfProModCharacter>(GetOwner())->GetClassicMovement();
		Move.EndSprint();
		Move.FlushServerMoves();
		ServerThrow(State ? State->Snapshot().Round : 0, bFrag, FSearchDestroyView::Pack(Pawn->GetControlRotation()));
	}
	return true;
}

bool UFieldGrenadeComponent::CanFight(uint32 Round) const
{
	auto* Pawn = Cast<ACallOfProModCharacter>(GetOwner());
	if (!IsValid(Pawn) || !Pawn->HasAuthority() || GetNetMode() == NM_Client) return false;
	const auto* PC = Cast<APlayerController>(Pawn->GetController());
	const auto* Health = Pawn->FindComponentByClass<UFieldHealthComponent>();
	if (!PC || PC->GetPawn() != Pawn || !Health || !Health->IsAlive()) return false;
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>())
	{
		return Mode->CanFight(Pawn, Round);
	}
	const auto* Kit = PC->FindComponentByClass<UPracticeEquipment>();
	return Round == 0 && GetNetMode() == NM_Standalone && Kit && Kit->IsFieldRange();
}

void UFieldGrenadeComponent::ServerThrow_Implementation(uint32 Round, bool bFrag, FSearchDestroyView View)
{
	using namespace FieldGrenadeTuning;
	auto* World = GetWorld();
	const double Now = World->GetTimeSeconds();
	if (!(bFrag ? bHasFrag : bHasFlash) || Now < NextThrow || !CanFight(Round)) return;
	auto* Pawn = CastChecked<ACallOfProModCharacter>(GetOwner());
	const auto* Combat = Pawn->FindComponentByClass<USearchDestroyCombat>();
	Pawn->GetClassicMovement()->EndSprint();
	const auto& Move = *Pawn->GetClassicMovement();
	if (Move.IsSprinting() || Move.IsMantling() || (Combat && (Combat->IsReloading() || Combat->IsStriking()))) return;
	if (!World->GetGameState<ASearchDestroyGameState>())
	{
		const auto* Range = Pawn->GetController()->FindComponentByClass<UPracticeEquipment>();
		if (!Range || (Range->GetCombat().Reload > 0.f && !Range->GetCombat().bCycling)) return;
	}

	// The view is a request, like the view of a shot. The server owns the collision-limited eye. The swept
	// release prevents aiming or leaning through a thin wall to spawn beyond it.
	const FVector Eye = Pawn->GetPawnViewLocation();
	const FVector Look = View.Unpack().Vector();
	const FVector Release = Eye + Look * 28. - FVector(0, 0, 6);
	if (Eye.ContainsNaN() || Look.ContainsNaN()) return;
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldGrenadeThrow), false, Pawn);
	const FCollisionShape Shape = FCollisionShape::MakeSphere(Radius);
	for (const auto Channel : { ECC_Visibility, ECC_WorldDynamic })
	{
		if (World->SweepTestByChannel(Pawn->GetActorLocation(), Eye, FQuat::Identity, Channel, Shape, Query) ||
			World->SweepTestByChannel(Eye, Release, FQuat::Identity, Channel, Shape, Query)) return;
	}

	const FTransform Transform(Look.Rotation(), Release);
	auto* Grenade = World->SpawnActorDeferred<AFieldGrenade>(AFieldGrenade::StaticClass(), Transform,
		Pawn, Pawn, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!Grenade) return;
	const bool bThrowSmoke = !bFrag && bSmoke;
	Grenade->bFrag = bFrag;
	Grenade->bSmoke = bThrowSmoke;
	// A cloud changes what everybody can see, so distance never drops it.
	Grenade->bAlwaysRelevant = bThrowSmoke;
	Grenade->ThrowRound = Round;
	Grenade->bProMod = IsProMod();
	if (const auto* Player = Pawn->GetPlayerState<ASearchDestroyPlayerState>()) Grenade->Thrower = Player->Slot;
	Grenade->FinishSpawning(Transform);

	(bFrag ? bHasFrag : bHasFlash) = false;
	const auto& Throw = FieldGrenadeTuning::Rules(IsProMod());
	NextThrow = Now + (bThrowSmoke ? SmokeWait : bFrag ? Throw.FragWait : Throw.FlashWait);
	Pawn->ForceNetUpdate();
	// Practice targets return, so let solo players repeat the drill. A match
	// always spawns a fresh pawn on the next life, even when hosted offline.
	if (!World->GetAuthGameMode<ASearchDestroyGameMode>())
	{
		FTimerHandle Refill;
		World->GetTimerManager().SetTimer(Refill, FTimerDelegate::CreateWeakLambda(this, [this, bFrag]()
		{
			(bFrag ? bHasFrag : bHasFlash) = true;
		}), RangeRefill, false);
	}
}

void UFieldGrenadeComponent::Expose(float Strength)
{
	auto* State = GetWorld()->GetGameState();
	if (!State || !GetOwner()->HasAuthority() || Strength <= 0.f) return;
	const double Now = State->GetServerWorldTimeSeconds();
	// Keep the brighter wash. In ProMod both are equally bright, so keep the longer one.
	if (IsProMod() ? FlashAt >= 0. && Now + FieldGrenadeTuning::FlashSeconds(Strength, true) <=
			FlashAt + FieldGrenadeTuning::FlashSeconds(FlashStrength, true) :
		FieldGrenadeTuning::Fade(Strength, 0.f) <= CurrentAlpha()) return;
	FlashAt = Now;
	FlashStrength = Strength;
	GetOwner()->ForceNetUpdate();
}

float UFieldGrenadeComponent::CurrentAlpha() const
{
	const auto* State = GetWorld()->GetGameState();
	if (!State || FlashAt < 0.) return 0.f;
	const float Age = float(FMath::Max(0., State->GetServerWorldTimeSeconds() - FlashAt));
	return FieldGrenadeTuning::Fade(FlashStrength, Age, IsProMod());
}

bool UFieldGrenadeComponent::IsProMod() const
{
	const auto* Match = GetWorld()->GetGameState<ASearchDestroyGameState>();
	return Match && Match->bProMod;
}

float UFieldGrenadeComponent::GetFlashAlpha() const
{
	const auto* Pawn = Cast<APawn>(GetOwner());
	if (FlashAt < 0. || !Pawn || !Pawn->IsLocallyControlled()) return 0.f;
	const float Alpha = CurrentAlpha();
	if (Alpha <= 0.f) return 0.f;
	const auto* Health = Pawn->FindComponentByClass<UFieldHealthComponent>();
	if (!Health || !Health->IsAlive()) return 0.f;
	if (const auto* Match = GetWorld()->GetGameState<ASearchDestroyGameState>())
	{
		const auto Phase = Match->Snapshot().Phase;
		if (Phase != ProMod::EMatchPhase::Live && Phase != ProMod::EMatchPhase::Planted) return 0.f;
	}
	return Alpha;
}
