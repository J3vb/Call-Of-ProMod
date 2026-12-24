#include "Equipment/FieldGrenade.h"

#include "Audio/GameAudio.h"
#include "CallOfProModCharacter.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/Breaking/FieldBreakables.h"
#include "Effects/MapMood.h"
#include "Effects/Physics/FieldPhysics.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldBlast.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldGrenadeFlight.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldPracticeTarget.h"
#include "Equipment/FieldSmoke.h"
#include "Equipment/PracticeEquipment.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Movement/MatchMotion.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"
#include "Replays/Killcam.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

namespace FieldGrenadeFX
{
	void Tint(UStaticMeshComponent* Mesh, FLinearColor Color, bool bGlow)
	{
		auto* Material = Mesh->CreateDynamicMaterialInstance(0, bGlow && GEngine ? GEngine->EmissiveMeshMaterial.Get() : nullptr);
		if (Material) Material->SetVectorParameterValue(TEXT("Color"), Color);
	}
}

AFieldGrenade::AFieldGrenade()
{
	bReplicates = true;
	SetReplicateMovement(true);
	SetNetUpdateFrequency(45.f);
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	SetRootComponent(Collision);
	Collision->InitSphereRadius(FieldGrenadeTuning::Radius);
	Collision->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Collision->SetCollisionObjectType(ECC_WorldDynamic);
	Collision->SetCollisionResponseToAllChannels(ECR_Ignore);
	Collision->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	Collision->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	Collision->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Block);
	Collision->SetGenerateOverlapEvents(false);
	Collision->SetCanEverAffectNavigation(false);

	Flight = CreateDefaultSubobject<UFieldGrenadeFlight>(TEXT("Flight"));
	Flight->SetUpdatedComponent(Collision);
	Flight->SetAutoActivate(false);
	Flight->Velocity = FVector::ZeroVector;
	Flight->bShouldBounce = true;
	Flight->Bounciness = .4f;
	Flight->Friction = .5f;
	Flight->BounceVelocityStopSimulatingThreshold = 70.f;
	Flight->bForceSubStepping = true;
	Flight->MaxSimulationTimeStep = 1.f / 90.f;
	Flight->MaxSimulationIterations = 12;

	// Hard references on the CDO keep both shapes in cooked builds.
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Ball(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Tube(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	Sphere = Ball.Object;
	Cylinder = Tube.Object;
	// A checkout without the imported props keeps the plain shapes, without load errors.
	if (FPackageName::DoesPackageExist(TEXT("/Game/ProMod/Weapons/Field/SM_FieldFrag")))
	{
		static ConstructorHelpers::FObjectFinder<UStaticMesh> Prop(TEXT("/Game/ProMod/Weapons/Field/SM_FieldFrag.SM_FieldFrag"));
		FragModel = Prop.Object;
	}
	if (FPackageName::DoesPackageExist(TEXT("/Game/ProMod/Weapons/Field/SM_FieldFlash")))
	{
		static ConstructorHelpers::FObjectFinder<UStaticMesh> Prop(TEXT("/Game/ProMod/Weapons/Field/SM_FieldFlash.SM_FieldFlash"));
		FlashModel = Prop.Object;
	}
	if (FPackageName::DoesPackageExist(TEXT("/Game/ProMod/Weapons/Field/SM_Eider")))
	{
		static ConstructorHelpers::FObjectFinder<UStaticMesh> Prop(TEXT("/Game/ProMod/Weapons/Field/SM_Eider.SM_Eider"));
		SmokeModel = Prop.Object;
	}
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Box(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Cube = Box.Object;
	if (FPackageName::DoesPackageExist(FieldSmoke::MaterialPackage))
	{
		static ConstructorHelpers::FObjectFinder<UMaterialInterface> Look(FieldSmoke::MaterialPackage);
		SmokeMaterial = Look.Object;
	}
	Visual = CreateDefaultSubobject<USceneComponent>(TEXT("Visual"));
	Visual->SetupAttachment(Collision);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Band = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Band"));
	for (auto* Mesh : {Body.Get(), Band.Get()})
	{
		Mesh->SetupAttachment(Visual);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->SetCanEverAffectNavigation(false);
		Mesh->SetCastShadow(false);
		Mesh->SetVisibleInRayTracing(false);
	}
}

void AFieldGrenade::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AFieldGrenade, bFrag, COND_InitialOnly);
	DOREPLIFETIME(AFieldGrenade, bBurst);
	DOREPLIFETIME(AFieldGrenade, Bounce);
	DOREPLIFETIME_CONDITION(AFieldGrenade, bSmoke, COND_InitialOnly);
	DOREPLIFETIME(AFieldGrenade, Cloud);
	DOREPLIFETIME(AFieldGrenade, Gaps);
}

void AFieldGrenade::BeginPlay()
{
	Super::BeginPlay();
	if (!bBurst && GetNetMode() != NM_DedicatedServer)
	{
		if (FApp::CanEverRender()) Dress();
		if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>(); Audio && Cloud.At < 0.)
		{
			using namespace ProMod::FieldAudio;
			Audio->WorldSound(TEXT("Environment.Grenade.Throw"), EProfile::Soft, GetActorLocation(), GetInstigator());
		}
	}
	if (!HasAuthority() || GetNetMode() == NM_Client)
	{
		Collision->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Flight->SetComponentTickEnabled(false);
		return;
	}
	const auto& Throw = FieldGrenadeTuning::Rules(bProMod);
	Flight->Velocity = GetActorForwardVector() * (bSmoke && bProMod ? FieldGrenadeTuning::SmokeSpeed : Throw.Speed) +
		FVector(0, 0, bSmoke && bProMod ? FieldGrenadeTuning::SmokeLoft : Throw.Loft);
	if (!bProMod) Flight->UseSurfaces(bFrag);
	else Flight->ProjectileGravityScale = float(MatchMotion::Gravity / -GetWorld()->GetGravityZ());
	Flight->OnProjectileBounce.AddDynamic(this, &AFieldGrenade::Bounced);
	Flight->Activate();
	FTimerHandle Fuse;
	GetWorldTimerManager().SetTimer(Fuse, this, &AFieldGrenade::Detonate,
		bSmoke ? FieldGrenadeTuning::SmokeFuse : bFrag ? Throw.FragFuse : Throw.FlashFuse, false);
}

void AFieldGrenade::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// A burst goes on without the grenade. One that never came goes with it.
	if (IsValid(Blast) && !Blast->IsLit()) Blast->Destroy();
	Super::EndPlay(EndPlayReason);
}

void AFieldGrenade::PrepareBlast()
{
	if (bSmoke || IsValid(Blast)) return;
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Blast = GetWorld()->SpawnActor<AFieldBlast>(bFrag ? AFieldBlast::StaticClass() : AFieldFlashBlast::StaticClass(), GetActorLocation(), FRotator::ZeroRotator, Spawn);
}

void AFieldGrenade::Dress()
{
	PrepareBlast();
	LastLocation = GetActorLocation();
	Glide.Reset(LastLocation);
	SetActorTickEnabled(true);
#if WITH_EDITOR
	// In PIE an unfinished shader would draw an opaque fallback.
	if (bSmoke && SmokeMaterial) SmokeMaterial->EnsureIsComplete();
#endif
	if (UStaticMesh* Model = bFrag ? FragModel : bSmoke ? SmokeModel : FlashModel)
	{
		Body->SetStaticMesh(Model);
		// The smoke model has its real size. Enlarge it like the other two, to read at a distance.
		if (bSmoke) Body->SetRelativeScale3D(FVector(1.3));
		Body->SetUsingAbsoluteRotation(true);
		Turning.Reset(FRotator(0, GetActorRotation().Yaw, 0).Quaternion(), GetActorForwardVector());
		Body->SetWorldRotation(Turning.Turn);
		return;
	}
	Body->SetStaticMesh(bFrag ? Sphere : Cylinder);
	Body->SetRelativeScale3D(bFrag ? FVector(.115) : FVector(.078, .078, .115));
	FieldGrenadeFX::Tint(Body, bFrag ? FLinearColor(.12f, .15f, .08f) :
		bSmoke ? FLinearColor(.2f, .22f, .21f) : FLinearColor(.09f, .14f, .25f), false);
	Band->SetStaticMesh(Cylinder);
	Band->SetRelativeScale3D(bFrag ? FVector(.12, .12, .023) : FVector(.086, .086, .05));
	FieldGrenadeFX::Tint(Band, bFrag ? FLinearColor(3.f, .75f, .08f) :
		bSmoke ? FLinearColor(.9f, .9f, .85f) : FLinearColor(.28f, 2.f, 4.f), true);
}

void AFieldGrenade::Tumble(float DeltaSeconds)
{
	// Cosmetic, on each screen by itself. Clients have no velocity and no hits, so look for the ground here.
	using namespace FieldGrenadePhysics;
	const FVector At = Visual->GetComponentLocation();
	const FVector Travel = At - LastLocation;
	LastLocation = At;
	FHitResult Ground;
	const bool bGround = GetWorld()->LineTraceSingleByChannel(Ground, At, At - FVector(0, 0, FieldGrenadeTuning::Radius + 3.),
		ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(FieldGrenadeGround), false, this));
	// The lever and the head stick out, so these are a little slimmer than the models.
	const FShape Shape = bFrag ? FShape{ 4.4, 5. } : bSmoke ? FShape{ 4.2, 7.4 } : FShape{ 3., 5.4 };
	Turning.Step(Travel, bGround ? Ground.ImpactNormal : FVector::ZeroVector, Shape, DeltaSeconds);
	Body->SetWorldLocationAndRotation(At - FVector(0, 0, FieldGrenadeTuning::Radius - Turning.Depth), Turning.Turn);
}

void AFieldGrenade::Detonate()
{
	APawn* Shooter = GetInstigator();
	const auto* Kit = IsValid(Shooter) ? Shooter->FindComponentByClass<UFieldGrenadeComponent>() : nullptr;
	auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>();
	// A case interaction can block a new throw without cancelling a live fuse. A ProMod
	// grenade also outlives its thrower, for the rest of the round.
	const bool bBelongs = Kit && Shooter == GetOwner();
	if (Mode && bProMod ? !Mode->IsRunning(ThrowRound) : !bBelongs ||
		!(Mode ? Mode->HasLivePawn(Shooter, ThrowRound) : Kit->CanFight(ThrowRound)))
	{
		// The throw belongs to the old pawn, never a later occupant of the seat.
		Destroy();
		return;
	}
	if (bSmoke && !IsSettled() && GetGameTimeSinceCreation() < FieldGrenadeTuning::SmokeLimit)
	{
		FTimerHandle Fuse;
		GetWorldTimerManager().SetTimer(Fuse, this, &AFieldGrenade::Detonate, .1f, false);
		return;
	}
	Flight->StopMovementImmediately();
	Flight->Deactivate();
	Collision->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (bSmoke)
	{
		// One origin and one start time for everybody, including players who join later.
		Cloud.Origin = GetActorLocation();
		Cloud.At = GetWorld()->GetTimeSeconds();
		ForceNetUpdate();
		OnRep_Cloud();
		// A killcam can still draw the cloud when it is gone.
		SetLifeSpan(FieldSmoke::Seconds + .5f + (bProMod ? 0.f : float(ProMod::FKillcamTrack::LongestLag)));
		return;
	}
	FFieldHitReport Report;
	bApplying = true;
	if (GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>())
	{
		for (auto It = GetWorld()->GetControllerIterator(); It; ++It)
		{
			auto* PC = It->Get();
			if (PC && IsValid(PC->GetPawn())) Affect(*PC->GetPawn(), Report);
		}
	}
	else if (bFrag)
	{
		for (TActorIterator<AFieldPracticeTarget> It(GetWorld()); It; ++It) Affect(**It, Report);
	}
	else Affect(*Shooter, Report);
	bApplying = false;
	if (bFrag) FieldSmoke::Blow(*GetWorld(), GetActorLocation());
	// One marker for the whole blast, after every victim. A thrower who is out gets none.
	if (IsValid(Shooter) && Shooter->GetController())
	{
		if (Mode)
		{
			if (auto* Combat = Shooter->FindComponentByClass<USearchDestroyCombat>()) Combat->ConfirmHit(Report);
		}
		else if (auto* Range = Shooter->GetController()->FindComponentByClass<UPracticeEquipment>()) Range->ConfirmHit(*Shooter, Report);
	}
	// After the victims, who still had this cover.
	AFieldBreakables::Blast(GetWorld(), GetActorLocation(), bFrag ? FieldBreaking::FragGlass : FieldBreaking::FlashGlass,
		bFrag ? FieldBreaking::FragProps : 0.);
	bBurst = true;
	ForceNetUpdate();
	OnRep_Burst();
	SetLifeSpan(FieldGrenadeTuning::BurstLinger);
}

bool FieldGrenadeTuning::HasBlastPath(UWorld& World, FVector Origin, FVector Point)
{
	// Only world cover counts. An earlier elimination can disable a capsule in
	// this same tick, so player bodies must never change another player's result.
	FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldGrenadeCover));
	for (TActorIterator<APawn> It(&World); It; ++It) Query.AddIgnoredActor(*It);
	for (TActorIterator<AFieldPracticeTarget> It(&World); It; ++It) Query.AddIgnoredActor(*It);
	return !World.LineTraceTestByChannel(Origin, Point, ECC_Visibility, Query);
}

bool FieldGrenadeTuning::HasFlashPath(UWorld& World, FVector Origin, FVector Eye)
{
	if (HasBlastPath(World, Origin, Eye)) return true;
	const FVector Above = Origin + FVector(0, 0, 40);
	return HasBlastPath(World, Origin, Above) && HasBlastPath(World, Above, Eye);
}

void AFieldGrenade::Affect(AActor& Target, FFieldHitReport& Report)
{
	auto* Pawn = Cast<ACallOfProModCharacter>(&Target);
	auto* Health = Target.FindComponentByClass<UFieldHealthComponent>();
	if (!Health || !Health->IsAlive() || !Target.CanBeDamaged()) return;
	if (auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>())
	{
		if (!Pawn || (bProMod ? !Mode->CanBlast(Thrower, ThrowRound, Pawn) :
			(bFrag || Pawn != GetInstigator()) && !Mode->CanDamage(GetInstigator(), Pawn))) return;
	}

	const FVector Origin = GetActorLocation();
	const FVector Center = Target.GetActorLocation() + (Pawn ? FVector::ZeroVector : FVector(0, 0, 89));
	const FVector Point = !bFrag && Pawn ? Pawn->GetPawnViewLocation() : Center;
	const FVector ToBurst = Origin - Point;
	const float Distance = float(ToBurst.Size());
	if (ToBurst.ContainsNaN() || Distance >= (bFrag ? FieldGrenadeTuning::Rules(bProMod).FragRange : FieldGrenadeTuning::FlashRange)) return;
	if (bFrag ? !FieldGrenadeTuning::HasBlastPath(*GetWorld(), Origin, Point) :
		!FieldGrenadeTuning::HasFlashPath(*GetWorld(), Origin, Point)) return;

	if (bFrag)
	{
		const float Before = Health->GetHealth();
		Health->ReceiveGrenadeDamage(this, GetInstigator(), FieldGrenadeTuning::Damage(Distance, bProMod), Origin);
		if (&Target != GetInstigator()) Report.Add(*Health, Before);
	}
	else if (Pawn)
	{
		if (auto* Kit = Pawn->FindComponentByClass<UFieldGrenadeComponent>())
		{
			const float Facing = float(FVector::DotProduct(Pawn->GetControlRotation().Vector(), ToBurst.GetSafeNormal()));
			Kit->Expose(FieldGrenadeTuning::Exposure(Distance, Facing));
		}
	}
}

void AFieldGrenade::Bounced(const FHitResult& Hit, const FVector& Velocity)
{
	const double Force = FMath::Abs(FVector::DotProduct(Velocity, Hit.ImpactNormal));
	const double Now = GetWorld()->GetTimeSeconds();
	if (bBurst || Force < 60. || Now - BouncedAt < .05) return;
	BouncedAt = Now;
	Bounce.Surface = Flight->GetSurface();
	Bounce.bStrong = Force > 220.;
	++Bounce.Count;
	OnRep_Bounce();
}

void AFieldGrenade::OnRep_Bounce()
{
	if (GetNetMode() == NM_DedicatedServer || bBurst || Cloud.At >= 0. || !Bounce.Count) return;
	static const TCHAR* Families[] = { TEXT("Environment.Grenade.BounceHard"), TEXT("Environment.Grenade.BounceMetal"),
		TEXT("Environment.Grenade.BounceWood"), TEXT("Environment.Grenade.BounceSoft") };
	if (int32(Bounce.Surface) >= UE_ARRAY_COUNT(Families)) return;
	using ProMod::FieldAudio::EProfile;
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>())
		Audio->WorldSound(Families[int32(Bounce.Surface)], Bounce.bStrong ? EProfile::Bounce : EProfile::Soft, GetActorLocation());
}

void AFieldGrenade::OnRep_Burst()
{
	if (GetNetMode() == NM_DedicatedServer || !bBurst) return;
	if (auto* Audio = GetWorld()->GetSubsystem<UGameAudio>()) Audio->Blast(bFrag, GetActorLocation());
	if (!FApp::CanEverRender()) return;
	if (auto* Physics = bFrag ? UFieldPhysics::Find(this) : nullptr) Physics->Blast(GetActorLocation());
	Body->SetVisibility(false);
	Band->SetVisibility(false);
	SetActorTickEnabled(false);
	PrepareBlast();
	if (IsValid(Blast)) Blast->Ignite(GetActorLocation());
}

void AFieldGrenade::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bSmoke && Cloud.At >= 0.)
	{
		UpdateCloud();
		return;
	}
	if (bBurst) return;
	if (!HasAuthority()) Visual->SetWorldLocation(Glide.Step(GetActorLocation(), DeltaSeconds));
	if (Body->IsUsingAbsoluteRotation()) Tumble(DeltaSeconds);
}

bool AFieldGrenade::IsSettled() const
{
	if (Flight->Velocity.SizeSquared() > FMath::Square(150.)) return false;
	// The top of a steep throw is slow as well. Only the ground counts.
	const FVector At = GetActorLocation();
	return GetWorld()->LineTraceTestByChannel(At, At - FVector(0, 0, 25), ECC_Visibility,
		FCollisionQueryParams(SCENE_QUERY_STAT(FieldSmokeGround), false, this));
}

bool AFieldGrenade::GetCloud(FVector& Origin, double& Age, double Ago) const
{
	const auto* State = GetWorld()->GetGameState();
	if (!bSmoke || Cloud.At < 0. || !State) return false;
	Origin = Cloud.Origin;
	Age = FMath::Max(0., State->GetServerWorldTimeSeconds() - Ago - Cloud.At);
	return Age < FieldSmoke::Seconds;
}

void AFieldGrenade::Cut(const FVector& From, const FVector& To, FieldSmoke::ECut Kind)
{
	FVector Origin;
	double Age;
	if (!HasAuthority() || !Reacts() || !GetCloud(Origin, Age)) return;
	const double Now = GetWorld()->GetTimeSeconds();
	const auto Left = [Now](const FFieldGap& Gap) { return Gap.At + FieldSmoke::GapSeconds(FieldSmoke::ECut(Gap.Cut)) - Now; };
	// A shot along a tunnel that is still open keeps it open, so a burst does not use up every place.
	for (FFieldGap& Gap : Gaps)
	{
		const double Same = FMath::Square(FieldSmoke::GapRadius(Kind, FieldSmoke::OpenSeconds(Kind)) * .5);
		if (Gap.Cut != uint8(Kind) || Left(Gap) <= 0. || FVector::DistSquared(Gap.From, From) > Same ||
			FVector::DistSquared(Gap.To, To) > Same) continue;
		Gap.At = FMath::Max(Gap.At, Now - FieldSmoke::OpenSeconds(Kind));
		ForceNetUpdate();
		return;
	}
	FFieldGap* Place = nullptr;
	if (Gaps.Num() < FieldSmoke::MaxGaps) Place = &Gaps.AddDefaulted_GetRef();
	else for (FFieldGap& Gap : Gaps) if (!Place || Left(Gap) < Left(*Place)) Place = &Gap;
	Place->At = Now;
	Place->From = From;
	Place->To = To;
	Place->Cut = uint8(Kind);
	ForceNetUpdate();
}

void AFieldGrenade::GetGaps(FieldSmoke::FGaps& Out, double Ago) const
{
	const auto* State = GetWorld()->GetGameState();
	if (!State || Gaps.IsEmpty()) return;
	const double Now = State->GetServerWorldTimeSeconds() - Ago;
	for (const FFieldGap& Gap : Gaps)
	{
		const double Radius = FieldSmoke::GapRadius(FieldSmoke::ECut(Gap.Cut), Now - Gap.At);
		if (Radius > 0. && Out.Num() < FieldSmoke::MaxGaps) Out.Add({ Gap.From, Gap.To, Radius });
	}
}

void AFieldGrenade::OnRep_Cloud()
{
	if (Cloud.At < 0.) return;
	SetActorTickEnabled(true);
	if (GetNetMode() == NM_DedicatedServer) return;
	Visual->SetRelativeLocation(FVector::ZeroVector);
	FVector Origin;
	double Age;
	auto* Audio = GetWorld()->GetSubsystem<UGameAudio>();
	if (Audio && GetCloud(Origin, Age) && Age < 1.)
	{
		Audio->WorldSound(TEXT("Environment.Smoke.Release"), ProMod::FieldAudio::EProfile::Bounce, Origin);
	}
	if (!FApp::CanEverRender() || Haze) return;
	if (!SmokeMaterial)
	{
		UE_LOG(LogTemp, Error, TEXT("Smoke cannot be drawn without %s"), FieldSmoke::MaterialPackage);
		return;
	}
	Haze = NewObject<UStaticMeshComponent>(this);
	Haze->SetStaticMesh(Cube);
	Haze->SetUsingAbsoluteLocation(true);
	Haze->SetUsingAbsoluteRotation(true);
	Haze->SetUsingAbsoluteScale(true);
	Haze->SetupAttachment(Collision);
	Haze->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Haze->SetGenerateOverlapEvents(false);
	Haze->SetCanEverAffectNavigation(false);
	Haze->SetCastShadow(false);
	Haze->SetReceivesDecals(false);
	Haze->SetVisibleInRayTracing(false);
	Haze->SetTranslucentSortPriority(100);
	Haze->SetVisibility(false);
	HazeLook = Haze->CreateDynamicMaterialInstance(0, SmokeMaterial);
	for (int32 I = 0; I < FieldSmoke::PuffCount; ++I)
	{
		const auto& Puff = FieldSmoke::Puff(I);
		const FVector At = (Puff.Offset - FieldSmoke::Middle) / FieldSmoke::CubeScale;
		HazeLook->SetVectorParameterValue(*FString::Printf(TEXT("Puff%d"), I),
			FLinearColor(float(At.X), float(At.Y), float(At.Z), float(Puff.Radius / FieldSmoke::CubeScale)));
	}
	HazeLook->SetScalarParameterValue(TEXT("Swell"), FieldSmoke::Swell);
	HazeLook->SetScalarParameterValue(TEXT("Ragged"), FieldSmoke::Ragged);
	Haze->RegisterComponent();
	UpdateCloud();
}

void AFieldGrenade::UpdateCloud()
{
	const auto* Match = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (HasAuthority() && Match)
	{
		const auto View = Match->Snapshot();
		if (View.Round != ThrowRound || View.Phase == ProMod::EMatchPhase::Waiting)
		{
			// The next round always starts with clear air.
			Destroy();
			return;
		}
	}
	if (!Haze) return;
	FVector Origin;
	double Age = 0.;
	const double Ago = UKillcam::Lag(this);
	const bool bOpen = GetCloud(Origin, Age, Ago);
	Visual->SetVisibility(Age < FieldSmoke::Seconds + .5f, true);
	const double Size = bOpen ? FieldSmoke::Growth(Age) : 0.;
	const float Density = bOpen ? FieldSmoke::Density(Age) : 0.f;
	const bool bVisible = Size > 0. && Density > 0.f;
	if (bVisible)
	{
		Haze->SetWorldLocation(Origin + FieldSmoke::Middle * Size);
		Haze->SetWorldScale3D(FVector(FieldSmoke::CubeScale * Size));
		HazeLook->SetScalarParameterValue(TEXT("Thickness"), FieldSmoke::Extinction * Density);
		HazeLook->SetScalarParameterValue(TEXT("Age"), float(Age));
		if (const auto* Mood = GetWorld()->GetSubsystem<UMapMood>()) HazeLook->SetScalarParameterValue(TEXT("Daylight"), Mood->GetDaylight());
		FieldSmoke::FGaps Open;
		GetGaps(Open, Ago);
		const double Scale = FieldSmoke::CubeScale * Size;
		const FVector Center = Origin + FieldSmoke::Middle * Size;
		for (int32 I = 0; I < Open.Num(); ++I)
		{
			const FVector From = (Open[I].From - Center) / Scale, To = (Open[I].To - Center) / Scale;
			HazeLook->SetVectorParameterValue(FName(TEXT("GapFrom"), I + 1),
				FLinearColor(float(From.X), float(From.Y), float(From.Z), float(Open[I].Radius / Scale)));
			HazeLook->SetVectorParameterValue(FName(TEXT("GapTo"), I + 1), FLinearColor(float(To.X), float(To.Y), float(To.Z)));
		}
		if (Open.Num() != DrawnGaps) HazeLook->SetScalarParameterValue(TEXT("Gaps"), float(DrawnGaps = Open.Num()));
	}
	Haze->SetVisibility(bVisible);
}
