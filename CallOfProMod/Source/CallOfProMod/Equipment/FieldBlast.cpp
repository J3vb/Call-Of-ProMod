#include "Equipment/FieldBlast.h"

#include "Camera/CameraTypes.h"
#include "Components/DecalComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldPracticeTarget.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "UObject/ConstructorHelpers.h"

namespace FieldBlast
{
	constexpr double Pull = 980.;

	static FVector Toss(FRandomStream& Random, float LowZ, float HighZ)
	{
		const float Z = Random.FRandRange(LowZ, HighZ);
		const float Yaw = Random.FRandRange(0.f, 2.f * UE_PI);
		const float Flat = FMath::Sqrt(1.f - Z * Z);
		return FVector(Flat * FMath::Cos(Yaw), Flat * FMath::Sin(Yaw), Z);
	}

	/** Loads each material once. A checkout without them compiles and says so at the first burst. */
	template<int32 Number>
	static UMaterialInterface* FindLook(const TCHAR* Place, const TCHAR* Name)
	{
		static const FString Path = FString(Place) + Name;
		static const bool bExists = FPackageName::DoesPackageExist(Path);
		if (!bExists) return nullptr;
		static ConstructorHelpers::FObjectFinder<UMaterialInterface> Found(*Path);
		return Found.Object;
	}
}

FieldBlast::FFling FieldBlast::Shard(FRandomStream& Random, const FKind& Kind)
{
	const FVector Way = Toss(Random, .45f, .98f);
	const float Speed = Random.FRandRange(450.f, 1150.f);
	return { Way * Speed, float(Random.FRandRange(2.4f, 7.f)), Kind.Seconds };
}

FieldBlast::FFling FieldBlast::Spark(FRandomStream& Random, const FKind& Kind)
{
	const FVector Way = Toss(Random, Kind.SparkLow, .95f);
	const float Speed = Random.FRandRange(Kind.SparkSlow, Kind.SparkFast);
	return { Way * Speed, float(Random.FRandRange(1.2f, 2.2f)), float(Random.FRandRange(Kind.SparkShort, Kind.SparkLong)) };
}

double FieldBlast::Landing(double Rise, double Below)
{
	return (Rise + FMath::Sqrt(FMath::Max(0., Rise * Rise + 2. * Pull * Below))) / Pull;
}

float FieldBlast::Shake(const FKind& Kind, double Distance, double Age, FVector& Move)
{
	Move = FVector::ZeroVector;
	if (Age < 0. || Age >= 1. || !(Distance < Kind.ShakeReach)) return 0.f;
	const double Strength = (1. - Distance / Kind.ShakeReach) * FMath::Exp(-6. * Age) * (1. - Age);
	Move = FVector(FMath::Sin(53. * Age), FMath::Sin(47. * Age), FMath::Sin(71. * Age)) * (Kind.ShakeMost * Strength);
	return float(Kind.ShakeMost * Strength * FMath::Sin(62. * Age));
}

AFieldBlast::AFieldBlast() : AFieldBlast(FieldBlast::Frag) {}

AFieldBlast::AFieldBlast(const FieldBlast::FKind& InKind) : Kind(&InKind)
{
	bReplicates = false;
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Cloud = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Cloud"));
	Shards = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Shards"));
	Sparks = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Sparks"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Box(TEXT("/Engine/BasicShapes/Cube.Cube"));
	for (UStaticMeshComponent* Mesh : { Cloud.Get(), static_cast<UStaticMeshComponent*>(Shards.Get()), static_cast<UStaticMeshComponent*>(Sparks.Get()) })
	{
		Mesh->SetupAttachment(Root);
		Mesh->SetStaticMesh(Box.Object);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->SetCanEverAffectNavigation(false);
		Mesh->SetCastShadow(false);
		Mesh->SetReceivesDecals(false);
		Mesh->SetVisibleInRayTracing(false);
		Mesh->SetVisibility(false);
	}
	Cloud->SetRelativeLocation(FVector(0, 0, Kind->Middle * 100.));
	Cloud->SetRelativeScale3D(FVector(Kind->CubeScale));
	// Before the smoke grenade, which draws over it.
	Cloud->SetTranslucentSortPriority(90);

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Root);
	Light->SetRelativeLocation(FVector(0, 0, 70));
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(0.f);
	Light->SetAttenuationRadius(Kind->LightReach);
	Light->SetSourceRadius(30.f);
	Light->SetLightColor(Kind->LightColor);
	Light->SetCastShadows(true);
	Light->SetVisibility(false);

	// Hard references on the CDO load the materials with the game and keep them in cooked builds.
	// The engine prepares the shaders of a mesh for the material it has when it enters the world.
	CloudMaterial = FieldBlast::FindLook<0>(FieldBlast::Folder, TEXT("M_FieldBlast"));
	if (CloudMaterial) Cloud->SetMaterial(0, CloudMaterial);
	ScorchMaterial = FieldBlast::FindLook<1>(FieldBlast::Folder, TEXT("M_FieldScorch"));
	if (UMaterialInterface* Material = FieldBlast::FindLook<2>(FieldBlast::Folder, TEXT("M_FieldShard"))) Shards->SetMaterial(0, Material);
	if (UMaterialInterface* Material = FieldBlast::FindLook<3>(FieldBlast::Folder, TEXT("M_FieldSpark"))) Sparks->SetMaterial(0, Material);
}

AFieldFlashBlast::AFieldFlashBlast() : AFieldBlast(FieldBlast::Flash)
{
	CloudMaterial = FieldBlast::FindLook<4>(FieldBlast::FlashFolder, TEXT("M_FieldFlashbang"));
	Cloud->SetMaterial(0, CloudMaterial);
	Sparks->SetMaterial(0, FieldBlast::FindLook<5>(FieldBlast::FlashFolder, TEXT("M_FieldFlashSpark")));
}

void AFieldBlast::BeginPlay()
{
	Super::BeginPlay();
#if WITH_EDITOR
	// In PIE an unfinished shader would draw an opaque fallback.
	if (FApp::CanEverRender())
	{
		for (UMaterialInterface* Material : { CloudMaterial.Get(), ScorchMaterial.Get(), Shards->GetMaterial(0), Sparks->GetMaterial(0) })
		{
			if (Material) Material->EnsureIsComplete();
		}
	}
#endif
	const FTransform Unseen(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector);
	TArray<FTransform> Start;
	Start.Init(Unseen, Kind->SparkCount);
	Sparks->AddInstances(Start, false);
	if (!Kind->ShardCount) return;
	Start.Init(Unseen, Kind->ShardCount);
	Shards->AddInstances(Start, false);
}

void AFieldBlast::Ignite(const FVector& At)
{
	if (IsLit()) return;
	SetActorLocationAndRotation(At, FRotator::ZeroRotator);
	SetLifeSpan(FieldBlast::ScorchSeconds + FieldBlast::ScorchFade + .5f);
	if (!CloudMaterial)
	{
		UE_LOG(LogTemp, Error, TEXT("The %s burst cannot be drawn without its material"), Kind->Name);
		return;
	}
	Look = Cloud->CreateDynamicMaterialInstance(0, CloudMaterial);

	// As bright against the sun of the map as in the drawing of the effect.
	Brightness = Kind->LightLeast;
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
	{
		if (const auto* Sun = It->GetLightComponent()) Brightness = FMath::Max(Brightness, Kind->LightPerSun * Sun->Intensity);
	}
	Survey();
	SetActorTickEnabled(true);
	Present(0.f);
}

void AFieldBlast::Survey()
{
	const UWorld* World = GetWorld();
	const FVector At = GetActorLocation();
	FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldBlast), false, this);
	for (TActorIterator<APawn> It(World); It; ++It) Query.AddIgnoredActor(*It);
	for (TActorIterator<AFieldPracticeTarget> It(World); It; ++It) Query.AddIgnoredActor(*It);

	// The same place gives the same burst.
	FRandomStream Random{ int32(GetTypeHash(FIntVector(At))) };
	const double Edge = Kind->CubeScale * .5;
	FVector Low(-Edge, -Edge, Kind->Middle - Edge);
	FVector High(Edge, Edge, Kind->Middle + Edge);

	FHitResult Hit;
	const bool bGround = World->LineTraceSingleByChannel(Hit, At + FVector(0, 0, 5), At - FVector(0, 0, 100), ECC_Visibility, Query);
	const double Floor = bGround ? (Hit.ImpactPoint.Z - At.Z) / 100. : Low.Z;
	if (bGround)
	{
		Low.Z = FMath::Max(Low.Z, Floor - .4);
		Scorch(Hit);
	}
	if (World->LineTraceSingleByChannel(Hit, At, At + FVector(0, 0, High.Z * 100.), ECC_Visibility, Query))
	{
		High.Z = FMath::Max(.3, (Hit.ImpactPoint.Z - At.Z) / 100.);
	}
	// A wall counts when it blocks low and higher up, and stands straight across this axis.
	const double Heights[] = { 25., FMath::Min(150., High.Z * 80.) };
	for (int32 Axis = 0; Axis < 2; ++Axis)
	{
		for (const double Sign : { -1., 1. })
		{
			FVector Way = FVector::ZeroVector;
			Way[Axis] = Sign;
			double Free = 0.;
			for (const double Height : Heights)
			{
				const FVector Start = At + FVector(0, 0, Height);
				const bool bWall = World->LineTraceSingleByChannel(Hit, Start, Start + Way * (Edge * 100.), ECC_Visibility, Query) &&
					FVector::DotProduct(Hit.ImpactNormal, Way) < -.95;
				Free = FMath::Max(Free, bWall ? Hit.Distance / 100. : Edge);
			}
			if (Sign < 0.) Low[Axis] = -FMath::Max(Free, .3);
			else High[Axis] = FMath::Max(Free, .3);
		}
	}

	Look->SetScalarParameterValue(TEXT("Seconds"), Kind->Seconds);
	Look->SetScalarParameterValue(TEXT("Metre"), float(Kind->CubeScale / 100.));
	Look->SetScalarParameterValue(TEXT("Seed"), Random.FRandRange(0.f, 40.f));
	Look->SetScalarParameterValue(TEXT("Floor"), float(Floor));
	Look->SetScalarParameterValue(TEXT("Ground"), bGround ? 1.f : 0.f);
	Look->SetVectorParameterValue(TEXT("Middle"), FLinearColor(0.f, 0.f, float(Kind->Middle)));
	Look->SetVectorParameterValue(TEXT("Low"), FLinearColor(Low));
	Look->SetVectorParameterValue(TEXT("High"), FLinearColor(High));

	Earth.Reset();
	Splinters.Reset();
	for (int32 I = 0; I < Kind->ShardCount; ++I) Earth.Add(Launch(FieldBlast::Shard(Random, *Kind), Random, Query));
	for (int32 I = 0; I < Kind->SparkCount; ++I) Splinters.Add(Launch(FieldBlast::Spark(Random, *Kind), Random, Query));
}

AFieldBlast::FPiece AFieldBlast::Launch(const FieldBlast::FFling& Fling, FRandomStream& Random, const FCollisionQueryParams& Query) const
{
	const UWorld* World = GetWorld();
	const FVector At = GetActorLocation() + FVector(0, 0, 5);
	FPiece Piece{ Fling.Velocity, Fling.Life, Fling.Life, Fling.Size, Fling.Life,
		FRotator(Random.FRandRange(-700.f, 700.f), Random.FRandRange(-700.f, 700.f), Random.FRandRange(-700.f, 700.f)) };
	FHitResult Hit;
	// One straight look ahead is enough for something this small and short.
	if (World->LineTraceSingleByChannel(Hit, At, At + Fling.Velocity * double(Fling.Life), ECC_Visibility, Query))
	{
		Piece.Wall = Hit.Time * Fling.Life * .97;
	}
	const FVector Top = At + Fling.Velocity * FMath::Min(Piece.Wall, FMath::Max(.05, Fling.Velocity.Z / FieldBlast::Pull * .5));
	const double Flight = FMath::Min(Piece.Wall, FieldBlast::Landing(Fling.Velocity.Z, 5.));
	const FVector Over(At.X + Fling.Velocity.X * Flight, At.Y + Fling.Velocity.Y * Flight, Top.Z);
	if (World->LineTraceSingleByChannel(Hit, Over, Over - FVector(0, 0, 1500), ECC_Visibility, Query))
	{
		Piece.Land = FieldBlast::Landing(Fling.Velocity.Z, GetActorLocation().Z - Hit.ImpactPoint.Z);
	}
	return Piece;
}

FVector AFieldBlast::Place(const FPiece& Piece, double Time)
{
	const double Fall = FMath::Min(Time, Piece.Land);
	const double Flat = FMath::Min(Fall, Piece.Wall);
	return FVector(Piece.Velocity.X * Flat, Piece.Velocity.Y * Flat, Piece.Velocity.Z * Fall - .5 * FieldBlast::Pull * Fall * Fall);
}

void AFieldBlast::Scorch(const FHitResult& Floor)
{
	const auto* Surface = Floor.GetComponent();
	if (!ScorchMaterial || !Surface || !Surface->bReceivesDecals) return;
	const float Radius = Kind->ScorchRadius;
	FRotator Rotation = (-Floor.ImpactNormal).Rotation();
	Rotation.Roll = float(GetTypeHash(FIntVector(Floor.ImpactPoint)) % 360);
	auto* Spot = NewObject<UDecalComponent>(this, NAME_None, RF_Transient);
	Spot->SetDecalMaterial(ScorchMaterial);
	Spot->DecalSize = FVector(12., Radius, Radius);
	Spot->FadeScreenSize = .002f;
	Spot->bDestroyOwnerAfterFade = false;
	Spot->FadeInDuration = .1f;
	Spot->FadeStartDelay = FieldBlast::ScorchSeconds;
	Spot->FadeDuration = FieldBlast::ScorchFade;
	Spot->SetupAttachment(Root);
	Spot->SetWorldLocationAndRotation(Floor.ImpactPoint, Rotation);
	Spot->RegisterComponent();
}

void AFieldBlast::Present(float Time)
{
	Age = Time;
	if (!Look) return;
	const bool bOver = Age >= Kind->Seconds;
	Cloud->SetVisibility(!bOver);
	Shards->SetVisibility(!bOver && Kind->ShardCount);
	Sparks->SetVisibility(Age < 1.f);
	Look->SetScalarParameterValue(TEXT("Age"), Age);
	const float Glow = Age < Kind->LightSeconds ? FMath::Exp(-Kind->LightDecay * Age) * (1.f - Age / Kind->LightSeconds) : 0.f;
	Light->SetIntensity(Brightness * Glow);
	Light->SetVisibility(Glow > 0.f);
	if (bOver)
	{
		// Only the burnt spot is left.
		SetActorTickEnabled(false);
		return;
	}

	TArray<FTransform> Places;
	Places.Reserve(Earth.Num());
	const float Shrink = FMath::Clamp((Kind->Seconds - Age) * 2.f, 0.f, 1.f);
	for (const FPiece& Piece : Earth)
	{
		Places.Emplace((Piece.Spin * FMath::Min(double(Age), Piece.Land)).Quaternion(), Place(Piece, Age),
			FVector(1., .7, .55) * (Piece.Size * Shrink / 100.));
	}
	if (Places.Num()) Shards->BatchUpdateInstancesTransforms(0, Places, false, true, true);

	if (Age >= 1.f) return;
	Places.Reset();
	for (const FPiece& Piece : Splinters)
	{
		const double Until = FMath::Min3(double(Piece.Life), Piece.Wall, Piece.Land);
		const double Left = Age < Until ? 1. - Age / Piece.Life : 0.;
		const FVector Way = Piece.Velocity - FVector(0, 0, FieldBlast::Pull * Age);
		// A bright line along its path.
		Places.Emplace(Way.ToOrientationQuat(), Place(Piece, Age),
			FVector(FMath::Min(Way.Size() * .028, 60.), Piece.Size, Piece.Size) * (Left > 0. ? .4 + .6 * Left : 0.) / 100.);
	}
	Sparks->BatchUpdateInstancesTransforms(0, Places, false, true, true);
}

void AFieldBlast::ShakeView(const UWorld& World, FMinimalViewInfo& View)
{
	for (TActorIterator<AFieldBlast> It(&World); It; ++It)
	{
		if (!It->IsLit()) continue;
		FVector Move;
		View.Rotation.Roll += FieldBlast::Shake(*It->Kind, FVector::Dist(View.Location, It->GetActorLocation()), It->GetAge(), Move);
		View.Location += Move;
	}
}

void AFieldBlast::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Present(Age + DeltaSeconds);
}

bool UFieldBlastPreparation::DoesSupportWorldType(EWorldType::Type Type) const
{
	return Type == EWorldType::Game || Type == EWorldType::PIE;
}

void UFieldBlastPreparation::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (InWorld.GetNetMode() == NM_DedicatedServer || !FApp::CanEverRender()) return;
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	// The finished shaders stay behind when it goes.
	for (UClass* Kind : { AFieldBlast::StaticClass(), AFieldFlashBlast::StaticClass() })
	{
		if (auto* Blast = InWorld.SpawnActor<AFieldBlast>(Kind, FVector::ZeroVector, FRotator::ZeroRotator, Spawn)) Blast->SetLifeSpan(30.f);
	}
}
