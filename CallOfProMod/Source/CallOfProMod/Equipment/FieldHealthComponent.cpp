#include "Equipment/FieldHealthComponent.h"

#include "Components/PrimitiveComponent.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "Equipment/FieldShot.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Net/UnrealNetwork.h"

UFieldHealthComponent::UFieldHealthComponent()
{
	SetIsReplicatedByDefault(true);
}

void UFieldHealthComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UFieldHealthComponent, Health);
	DOREPLIFETIME_CONDITION(UFieldHealthComponent, LastInjury, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UFieldHealthComponent, DamageBearing, COND_OwnerOnly);
}

float UFieldHealthComponent::GetDamageAge() const
{
	const auto* State = GetWorld()->GetGameState();
	return State && LastInjury >= 0. && IsAlive() && Health < FieldTuning::MaxHealth
		? float(FMath::Max(0., State->GetServerWorldTimeSeconds() - LastInjury)) : MAX_flt;
}

void UFieldHealthComponent::ClearInjury()
{
	LastInjury = -1.;
	DamageBearing = 0;
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>()) Mode->ClearWounds(GetOwner());
}

void UFieldHealthComponent::BeginPlay()
{
	Super::BeginPlay();
	if (GetOwner()->HasAuthority() && GetNetMode() != NM_Client)
	{
		GetOwner()->OnTakePointDamage.AddDynamic(this, &UFieldHealthComponent::ReceivePointDamage);
	}
}

void UFieldHealthComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorld()->GetTimerManager().ClearTimer(RecoveryTimer);
	GetOwner()->OnTakePointDamage.RemoveDynamic(this, &UFieldHealthComponent::ReceivePointDamage);
	Super::EndPlay(EndPlayReason);
}

void UFieldHealthComponent::ResetForRound()
{
	if (GetOwner() && GetOwner()->HasAuthority() && GetNetMode() != NM_Client)
	{
		GetWorld()->GetTimerManager().ClearTimer(RecoveryTimer);
		Health = FieldTuning::MaxHealth;
		ClearInjury();
		GetOwner()->ForceNetUpdate();
	}
}

void UFieldHealthComponent::Recover()
{
	if (!GetOwner()->HasAuthority() || !IsAlive()) return;
	Health = bGradualRecovery ? FMath::Min(Health + FieldTuning::RecoveryStep, FieldTuning::MaxHealth)
		: FieldTuning::MaxHealth;
	if (Health == FieldTuning::MaxHealth)
	{
		GetWorld()->GetTimerManager().ClearTimer(RecoveryTimer);
		ClearInjury();
	}
	GetOwner()->ForceNetUpdate();
}

void UFieldHealthComponent::ReceivePointDamage(AActor* Victim, float Damage, AController* InstigatedBy,
	FVector Point, UPrimitiveComponent* HitComponent, FName Bone, FVector Direction, const UDamageType* Type, AActor* Causer)
{
	if (Victim != GetOwner() || !Victim->HasAuthority() || GetNetMode() == NM_Client ||
		!Victim->CanBeDamaged() || !IsAlive() || !FMath::IsFinite(Damage) || Damage <= 0.f ||
		!IsValid(HitComponent) || HitComponent->GetOwner() != Victim || Point.ContainsNaN()) return;

	APawn* Shooter = IsValid(InstigatedBy) ? InstigatedBy->GetPawn() : nullptr;
	if (!IsValid(Shooter) || Shooter == Victim || !Shooter->HasAuthority() ||
		!IsValid(Causer) || (Causer != Shooter && !Causer->IsOwnedBy(Shooter))) return;
	const auto* Source = Shooter->FindComponentByClass<UFieldHealthComponent>();
	if (!Source || !Source->IsAlive()) return;

	if (!FieldShot::Revalidate(*Shooter, *HitComponent, Point, Damage)) return;
	ApplyWound(Shooter, Causer, Damage, Point, Shooter->GetPawnViewLocation());
}

void UFieldHealthComponent::ReceiveGrenadeDamage(AActor* Source, APawn* Shooter, float Damage, FVector Origin)
{
	auto* Victim = GetOwner();
	const auto* Grenade = Cast<AFieldGrenade>(Source);
	if (!IsValid(Victim) || !Victim->HasAuthority() || GetNetMode() == NM_Client || !Victim->CanBeDamaged() ||
		!IsAlive() || !IsValid(Grenade) || !Grenade->IsFrag() || !Grenade->IsDetonating() || Origin.ContainsNaN() ||
		!Origin.Equals(Grenade->GetActorLocation(), .1) || !FMath::IsFinite(Damage) || Damage <= 0.f) return;
	auto* World = GetWorld();
	auto* Mode = World->GetAuthGameMode<ASearchDestroyGameMode>();
	const auto* State = World->GetGameState<ASearchDestroyGameState>();
	const bool bProMod = Mode && State && State->bProMod;
	// In ProMod the thrower can be the victim or already gone. The mode checks the seat instead.
	if (!bProMod && (!IsValid(Shooter) || Shooter == Victim || !Shooter->HasAuthority() ||
		Grenade->GetOwner() != Shooter || Grenade->GetInstigator() != Shooter)) return;
	if (bProMod)
	{
		if (!Mode->CanBlast(Grenade->GetThrower(), Grenade->GetThrowRound(), Cast<APawn>(Victim))) return;
	}
	else if (Mode)
	{
		if (!State || Grenade->GetThrowRound() != State->Snapshot().Round ||
			!Mode->CanDamage(Shooter, Cast<APawn>(Victim))) return;
	}
	else if (GetNetMode() != NM_Standalone || !Victim->ActorHasTag(TEXT("FieldTarget"))) return;

	const FVector Center = Victim->GetActorLocation() + (Mode ? FVector::ZeroVector : FVector(0, 0, 89));
	if (Damage != FieldGrenadeTuning::Damage(float(FVector::Dist(Origin, Center)), bProMod)) return;
	if (!FieldGrenadeTuning::HasBlastPath(*World, Origin, Center)) return;
	ApplyWound(Shooter, Source, Damage, Center, Origin);
}

void UFieldHealthComponent::ReceiveFall(double Drop)
{
	auto* Victim = GetOwner();
	const float Damage = FieldTuning::FallDamage(Drop);
	if (!IsValid(Victim) || !Victim->HasAuthority() || GetNetMode() == NM_Client || !Victim->CanBeDamaged() ||
		!IsAlive() || Damage <= 0.f) return;
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>();
	if (!State || !State->bProMod || !Mode || !Mode->HasLivePawn(Cast<APawn>(Victim), State->Snapshot().Round)) return;
	ApplyWound(nullptr, Victim, Damage, Victim->GetActorLocation(), Victim->GetActorLocation());
}

void UFieldHealthComponent::ApplyWound(APawn* Shooter, AActor* Causer, float Damage, FVector Point, FVector Origin)
{
	auto* Victim = GetOwner();
	Health = FMath::Max(0.f, Health - Damage);
	Victim->ForceNetUpdate();
	auto& Timers = GetWorld()->GetTimerManager();
	if (IsAlive())
	{
		// A fall has no direction to point at.
		if (const auto* State = GetWorld()->GetGameState(); State && Causer != Victim)
		{
			LastInjury = State->GetServerWorldTimeSeconds();
			DamageBearing = FRotator::CompressAxisToByte((Origin - Victim->GetActorLocation()).Rotation().Yaw);
		}
		// Replacing the timer also restarts the full delay if a round interrupts recovery.
		bGradualRecovery = Health <= FieldTuning::CriticalHealth;
		Timers.SetTimer(RecoveryTimer, this, &UFieldHealthComponent::Recover,
			FieldTuning::RecoveryInterval, true, FieldTuning::RecoveryDelay);
		if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>()) Mode->RecordWound(Victim, Shooter);
		OnWounded.Broadcast(Point);
	}
	else
	{
		Timers.ClearTimer(RecoveryTimer);
		OnEliminated.Broadcast(Victim, IsValid(Shooter) ? Shooter->GetController() : nullptr, Causer);
	}
}
