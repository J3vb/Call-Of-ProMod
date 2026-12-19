#include "Equipment/FieldHealthComponent.h"

#include "Components/PrimitiveComponent.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"

UFieldHealthComponent::UFieldHealthComponent()
{
	SetIsReplicatedByDefault(true);
}

void UFieldHealthComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UFieldHealthComponent, Health);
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
		GetOwner()->ForceNetUpdate();
	}
}

void UFieldHealthComponent::Recover()
{
	if (!GetOwner()->HasAuthority() || !IsAlive()) return;
	Health = bGradualRecovery ? FMath::Min(Health + FieldTuning::RecoveryStep, FieldTuning::MaxHealth)
		: FieldTuning::MaxHealth;
	if (Health == FieldTuning::MaxHealth) GetWorld()->GetTimerManager().ClearTimer(RecoveryTimer);
	GetOwner()->ForceNetUpdate();
}

void UFieldHealthComponent::ReceivePointDamage(AActor* Victim, float Damage, AController* InstigatedBy,
	FVector Point, UPrimitiveComponent* HitComponent, FName Bone, FVector Direction, const UDamageType* Type, AActor* Causer)
{
	if (Victim != GetOwner() || !Victim->HasAuthority() || GetNetMode() == NM_Client ||
		!Victim->CanBeDamaged() || !IsAlive() || !FMath::IsFinite(Damage) || Damage <= 0.f ||
		!IsValid(HitComponent) || HitComponent->GetOwner() != Victim || Point.ContainsNaN()) return;

	const APawn* Shooter = IsValid(InstigatedBy) ? InstigatedBy->GetPawn() : nullptr;
	if (!IsValid(Shooter) || Shooter == Victim || !Shooter->HasAuthority() ||
		!IsValid(Causer) || (Causer != Shooter && !Causer->IsOwnedBy(Shooter))) return;
	const auto* Source = Shooter->FindComponentByClass<UFieldHealthComponent>();
	if (!Source || !Source->IsAlive()) return;

	// Recheck cover from the server pawn's stance and lean, independent of the reported hit.
	// Extend just inside the surface so an endpoint exactly on a capsule still registers.
	const FVector Eye = Shooter->GetPawnViewLocation();
	const FVector End = Point + (Point - Eye).GetSafeNormal() * 2.;
	FHitResult First;
	GetWorld()->LineTraceSingleByChannel(First, Eye, End, ECC_Visibility,
		FCollisionQueryParams(SCENE_QUERY_STAT(FieldDamage), false, Shooter));
	if (First.GetActor() != Victim) return;

	Health = FMath::Max(0.f, Health - Damage);
	Victim->ForceNetUpdate();
	auto& Timers = GetWorld()->GetTimerManager();
	if (IsAlive())
	{
		// Replacing the timer also restarts the full delay if a round interrupts recovery.
		bGradualRecovery = Health <= FieldTuning::CriticalHealth;
		Timers.SetTimer(RecoveryTimer, this, &UFieldHealthComponent::Recover,
			FieldTuning::RecoveryInterval, true, FieldTuning::RecoveryDelay);
		OnWounded.Broadcast(Point);
	}
	else
	{
		Timers.ClearTimer(RecoveryTimer);
		OnEliminated.Broadcast(Victim, InstigatedBy, Causer);
	}
}
