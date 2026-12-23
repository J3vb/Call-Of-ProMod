#include "Equipment/FieldPracticeTarget.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldView.h"

AFieldPracticeTarget::AFieldPracticeTarget()
{
	Tags.Add(TEXT("FieldTarget"));
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Floor")));
	Health = CreateDefaultSubobject<UFieldHealthComponent>(TEXT("Health"));
	auto* HitZone = CreateDefaultSubobject<UCapsuleComponent>(TEXT("HitZone"));
	HitZone->SetupAttachment(GetRootComponent());
	HitZone->InitCapsuleSize(32.f, 89.f);
	// The upright capsule is rotationally symmetric. Its local bounding box is not.
	// Keep head-on practice shots off the box axes so Chaos returns the same
	// cylinder contact when point damage independently retraces the shot.
	HitZone->SetRelativeRotation(FRotator(0, 45, 0));
	HitZone->SetRelativeLocation(FVector(0,0,89));
	HitZone->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	HitZone->SetCollisionResponseToAllChannels(ECR_Ignore);
	HitZone->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	HitZone->SetGenerateOverlapEvents(false);
	HitZone->SetCanEverAffectNavigation(false);
}

bool AFieldPracticeTarget::Setup(bool bHeritage, int32 WeaponSlot, bool bAlly, int32 Class)
{
	if (!HasAuthority() || GetNetMode() != NM_Standalone) return false;
	Slot = WeaponSlot;
	Crown = FieldHitbox::Crown(bHeritage, Class);
	Model = NewObject<UFieldView>(this);
	if (!Model->Setup(this, GetRootComponent(), false, bHeritage, Slot, Class)) return false;
	if (bAlly)
	{
		// The formation is scenery in solo practice. Never intercept shots or take splash damage.
		Tags.Remove(TEXT("FieldTarget"));
		Tags.Add(TEXT("FieldAlly"));
		SetCanBeDamaged(false);
		SetActorEnableCollision(false);
		return true;
	}
	Health->OnWounded.AddUObject(this, &AFieldPracticeTarget::Wound);
	Health->OnEliminated.AddUObject(this, &AFieldPracticeTarget::Fall);
	return true;
}

bool AFieldPracticeTarget::GetHitPose(FieldHitbox::FPose& Out) const
{
	if (!GetActorEnableCollision() || !Health->IsAlive()) return false;
	Out = FieldHitbox::Sample(TEXT("Idle"), 0.);
	Out.Crown = Crown;
	Out.Feet = GetActorLocation();
	Out.Yaw = GetActorRotation().Yaw;
	return true;
}

void AFieldPracticeTarget::Wound(FVector Point)
{
	WoundSide = GetActorTransform().InverseTransformPosition(Point).Y >= 0. ? 1.f : -1.f;
	WoundStart = GetWorld()->GetTimeSeconds();
}

void AFieldPracticeTarget::Fall(AActor* Victim, AController* InstigatorController, AActor* Causer)
{
	SetActorEnableCollision(false);
	SetCanBeDamaged(false);
	FallStart = GetWorld()->GetTimeSeconds();
	// The horizontal body can extend beyond the imported standing bounds.
	Model->GetDriver()->SetBoundsScale(2.f);
}

void AFieldPracticeTarget::Update(float DeltaSeconds)
{
	const float Now = GetWorld()->GetTimeSeconds();
	float Down = Health->IsAlive() ? 0.f : Now - FallStart;
	if (Down >= 3.f)
	{
		Health->ResetForRound();
		SetCanBeDamaged(true);
		SetActorEnableCollision(true);
		SetActorHiddenInGame(false);
		Model->GetDriver()->SetBoundsScale(1.f);
		Down = 0.f;
	}
	else if (Down >= 2.8f)
	{
		// Leave the lane empty briefly between the settled pose and a fresh target.
		if (!IsHidden()) SetActorHiddenInGame(true);
		return;
	}

	// A second round during recovery builds on the current deflection.
	const float Age = Now - WoundStart;
	const float Weight = FMath::SmoothStep(0.f, .085f, Age) - FMath::SmoothStep(.1f, .4f, Age);
	Stagger = FMath::FInterpConstantTo(Stagger, Weight, DeltaSeconds, 15.f);
	Model->UpdateTarget(DeltaSeconds, Slot, Stagger, WoundSide, Down);
}
