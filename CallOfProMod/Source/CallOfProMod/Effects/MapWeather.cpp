#include "Effects/MapWeather.h"

#include "Async/ParallelFor.h"
#include "CallOfProMod.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/MapMood.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Math/Float16.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "UObject/ConstructorHelpers.h"

namespace MapWeather
{
	// The map from above, in cells of 25 cm. A little larger than the 132 x 70 m where players walk.
	constexpr int32 Columns = 576;
	constexpr int32 Rows = 352;
	constexpr double Cell = 25.;
	const FVector2D Corner(-7200., -4400.);
	constexpr float Open = -1000.f;
	/** Kerbs and stones do not keep the street beside them dry. The same number is in field_weather.py. */
	constexpr float Slack = 35.f;

	const FLinearColor RoomLight(1.f, .78f, .5f);
	const FLinearColor StreetLight(1.f, .64f, .32f);

	/** Floor in the middle of every room that players can enter. Without a lamp a room is black at night. */
	const FVector Rooms[] = {
		{180, 2560, 8}, {200, 2520, 350}, // Blue house, bombsite A below
		{-3220, 2400, 8}, {-3180, 2340, 350}, // Balconies
		{2740, -1540, 8}, {2600, -1360, 350}, // Residence
		{3460, -3380, 8}, {3460, -3280, 350}, {-5520, 2280, 8}, {-5480, 2240, 350}, // Flats
		{2000, -280, 8}, {1980, -260, 350}, // Pharmacy
		{-2940, -1200, 8}, // Kitchen house. The room above has a lamp in the level
		{-3780, 760, 8}, {1320, -3200, 8}, // Laundries
		{-3880, -1260, 8}, {-5440, 860, 8}, // Depots
		{4140, -1320, 8}, {-2880, -160, 8} // Workshop, back shop
	};

	template<int32 Number>
	UMaterialInterface* FindLook(const TCHAR* Name)
	{
		static const FString Path = FString(TEXT("/Game/ProMod/Weapons/Field/Weather/")) + Name;
		static const bool bExists = FPackageName::DoesPackageExist(Path);
		if (!bExists) return nullptr;
		static ConstructorHelpers::FObjectFinder<UMaterialInterface> Found(*Path);
		return Found.Object;
	}

	bool Shows(const AStaticMeshActor& Actor, const TCHAR* Mesh)
	{
		const UStaticMesh* Model = Actor.GetStaticMeshComponent()->GetStaticMesh();
		return Model && Model->GetPathName().StartsWith(FString(TEXT("/Game/ProMod/Maps/Crash/Meshes/")) + Mesh + TEXT("."));
	}
}

AMapWeather::AMapWeather()
{
	bReplicates = false;
	// A jump in a demo leaves it alone.
	bReplayRewindable = true;
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	SkyMaterial = MapWeather::FindLook<0>(TEXT("M_WeatherSky"));
	RainMaterial = MapWeather::FindLook<1>(TEXT("M_WeatherRain"));
	WetMaterial = MapWeather::FindLook<2>(TEXT("M_WeatherWet"));
	LampMaterial = MapWeather::FindLook<3>(TEXT("M_WeatherLamp"));
}

int32 AMapWeather::CountRooms()
{
	return UE_ARRAY_COUNT(MapWeather::Rooms);
}

UStaticMeshComponent* AMapWeather::AddShape(const TCHAR* Shape, UMaterialInterface* Material, const FVector& Place, const FVector& Scale)
{
	auto* Part = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
	Part->SetupAttachment(GetRootComponent());
	Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"), Shape, Shape)));
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetGenerateOverlapEvents(false);
	Part->SetCanEverAffectNavigation(false);
	Part->SetCastShadow(false);
	Part->SetReceivesDecals(false);
	Part->SetVisibleInRayTracing(false);
	Part->SetAffectDistanceFieldLighting(false);
	Part->SetWorldLocation(Place);
	Part->SetWorldScale3D(Scale);
	if (Material) Part->SetMaterial(0, Material);
	Part->RegisterComponent();
	return Part;
}

void AMapWeather::AddLamp(ULocalLightComponent* Light, const FVector& Place, float Strength, float Reach)
{
	Light->SetupAttachment(GetRootComponent());
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetIntensity(Strength);
	Light->SetAttenuationRadius(Reach);
	// With shadows, so that no lamp shines through a wall. Nothing moves, so the shadows of the map are drawn once.
	Light->SetCastShadows(true);
	Light->SetVolumetricScatteringIntensity(0.f);
	Light->MaxDrawDistance = 7000.f;
	Light->MaxDistanceFadeRange = 1000.f;
	Light->SetWorldLocation(Place);
	Light->RegisterComponent();
	Lamps.Add(Light);
}

void AMapWeather::HangLamps()
{
	UWorld* World = GetWorld();
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		if (!MapWeather::Shows(**It, TEXT("SM_Lamp"))) continue;
		// The head hangs 1.52 m beside the pole. See Lamp in ArtSource/Environments/Crash/district.py.
		const FVector Head = It->GetActorTransform().TransformPosition(FVector(-152, 0, 590));
		auto* Spot = NewObject<USpotLightComponent>(this, NAME_None, RF_Transient);
		// Without the inverse square a pole right beside the lamp gets no more light than the street below it.
		Spot->SetIntensityUnits(ELightUnits::Unitless);
		Spot->bUseInverseSquaredFalloff = false;
		Spot->LightFalloffExponent = 2.f;
		Spot->SetLightColor(MapWeather::StreetLight);
		Spot->SetInnerConeAngle(30.f);
		Spot->SetOuterConeAngle(68.f);
		Spot->SetSourceRadius(12.f);
		Spot->SetWorldRotation(FRotator(-90, 0, 0));
		AddLamp(Spot, Head, 5.f, 1300.f);
		UStaticMeshComponent* Post = It->GetStaticMeshComponent();
		if (const int32 Glass = Post->GetMaterialIndex(TEXT("cream")); Glass != INDEX_NONE)
		{
			Posts.Add(Post);
			PostMaterials.Add(Post->GetMaterial(Glass));
		}
	}
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(RoomLamp), true);
	for (const FVector& Floor : MapWeather::Rooms)
	{
		FHitResult Ceiling;
		if (!World->LineTraceSingleByChannel(Ceiling, Floor + FVector(0, 0, 200), Floor + FVector(0, 0, 480), ECC_Visibility, Query))
		{
			UE_LOG(LogCallOfProMod, Warning, TEXT("Weather: no ceiling for the lamp at %s"), *Floor.ToCompactString());
			continue;
		}
		const FVector Bulb = Ceiling.ImpactPoint - FVector(0, 0, 42);
		Fittings.Add(AddShape(TEXT("Cylinder"), nullptr, Ceiling.ImpactPoint - FVector(0, 0, 18), FVector(.014, .014, .36)));
		Fittings.Add(AddShape(TEXT("Sphere"), LampMaterial, Bulb, FVector(.085)));
		auto* Light = NewObject<UPointLightComponent>(this, NAME_None, RF_Transient);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetLightColor(MapWeather::RoomLight);
		Light->SetSourceRadius(5.f);
		AddLamp(Light, Bulb, 5.f, 900.f);
	}
}

void AMapWeather::FindRoofs()
{
	using namespace MapWeather;
	const double Start = FPlatformTime::Seconds();
	const UWorld* World = GetWorld();
	TArray<float> Tops;
	Tops.Init(Open, Columns * Rows);
	FCollisionQueryParams Query(SCENE_QUERY_STAT(RainRoofs), true);
	// Leaves, wires and poles do not keep the ground dry.
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		for (const TCHAR* Mesh : { TEXT("SM_TallDate"), TEXT("SM_BentDate"), TEXT("SM_Poplar"), TEXT("SM_Weeds"),
			TEXT("SM_Lines"), TEXT("SM_UtilityPole"), TEXT("SM_Lamp") })
		{
			if (Shows(**It, Mesh)) Query.AddIgnoredActor(*It);
		}
	}
	FCollisionResponseParams Responses;
	Responses.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	ParallelFor(Rows, [&](int32 Y)
	{
		for (int32 X = 0; X < Columns; ++X)
		{
			const FVector Place(Corner.X + (X + .5) * Cell, Corner.Y + (Y + .5) * Cell, 0.);
			FHitResult Top;
			if (World->LineTraceSingleByChannel(Top, Place + FVector(0, 0, 2500), Place - FVector(0, 0, 200), ECC_Visibility, Query, Responses))
			{
				Tops[Y * Columns + X] = float(Top.ImpactPoint.Z);
			}
		}
	});
	// The highest of the neighbours too, so that no drop falls inside a wall. The outer ring stays open to the hills.
	Heights.Init(Open, Columns * Rows);
	for (int32 Y = 1; Y < Rows - 1; ++Y)
	{
		for (int32 X = 1; X < Columns - 1; ++X)
		{
			float Top = Open;
			for (int32 V = -1; V <= 1; ++V)
			{
				for (int32 U = -1; U <= 1; ++U) Top = FMath::Max(Top, Tops[(Y + V) * Columns + X + U]);
			}
			Heights[Y * Columns + X] = Top;
		}
	}
	if (FApp::CanEverRender())
	{
		Roofs = UTexture2D::CreateTransient(Columns, Rows, PF_R16F);
		Roofs->SRGB = false;
		Roofs->CompressionSettings = TC_HalfFloat;
		Roofs->Filter = TF_Nearest;
		Roofs->AddressX = Roofs->AddressY = TA_Clamp;
		Roofs->NeverStream = true;
		FTexture2DMipMap& Mip = Roofs->GetPlatformData()->Mips[0];
		auto* Pixels = static_cast<FFloat16*>(Mip.BulkData.Lock(LOCK_READ_WRITE));
		for (int32 I = 0; I < Heights.Num(); ++I) Pixels[I] = FFloat16(Heights[I]);
		Mip.BulkData.Unlock();
		Roofs->UpdateResource();
	}
	UE_LOG(LogCallOfProMod, Log, TEXT("Weather: roofs of the map found in %.0f ms"), 1000. * (FPlatformTime::Seconds() - Start));
}

bool AMapWeather::IsOpen(const FVector& Place) const
{
	using namespace MapWeather;
	const int32 X = FMath::FloorToInt32((Place.X - Corner.X) / Cell);
	const int32 Y = FMath::FloorToInt32((Place.Y - Corner.Y) / Cell);
	if (Heights.IsEmpty() || X < 0 || Y < 0 || X >= Columns || Y >= Rows) return true;
	return Place.Z > Heights[Y * Columns + X] - Slack;
}

void AMapWeather::Show(const FMapMood& Mood, const FVector& TowardsSun)
{
	if (!IsReady()) return;
#if WITH_EDITOR
	// In PIE an unfinished shader would draw an opaque fallback.
	if (FApp::CanEverRender())
	{
		for (UMaterialInterface* Material : { SkyMaterial.Get(), RainMaterial.Get(), WetMaterial.Get(), LampMaterial.Get() }) Material->EnsureIsComplete();
	}
#endif
	if (!Dome)
	{
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
		{
			if (!MapWeather::Shows(**It, TEXT("SM_Sky"))) continue;
			Dome = It->GetStaticMeshComponent();
			DomeMaterial = Dome->GetMaterial(0);
			SkyLook = UMaterialInstanceDynamic::Create(SkyMaterial, this);
			break;
		}
	}
	if (Dome)
	{
		if (Mood.bOwnSky)
		{
			SkyLook->SetVectorParameterValue(TEXT("Zenith"), Mood.Zenith);
			SkyLook->SetVectorParameterValue(TEXT("Horizon"), Mood.Horizon);
			SkyLook->SetVectorParameterValue(TEXT("Glow"), Mood.Glow);
			SkyLook->SetVectorParameterValue(TEXT("Light"), FLinearColor(TowardsSun));
			SkyLook->SetScalarParameterValue(TEXT("Clouds"), Mood.Clouds);
			SkyLook->SetScalarParameterValue(TEXT("Stars"), Mood.Stars);
		}
		Dome->SetMaterial(0, Mood.bOwnSky ? SkyLook.Get() : DomeMaterial.Get());
	}

	if (Mood.bLamps && Lamps.IsEmpty()) HangLamps();
	for (ULocalLightComponent* Lamp : Lamps) Lamp->SetVisibility(Mood.bLamps);
	for (UStaticMeshComponent* Fitting : Fittings) Fitting->SetVisibility(Mood.bLamps);
	for (int32 I = 0; I < Posts.Num(); ++I)
	{
		Posts[I]->SetMaterial(Posts[I]->GetMaterialIndex(TEXT("cream")), Mood.bLamps ? LampMaterial.Get() : PostMaterials[I].Get());
	}

	if (Mood.bRain && Heights.IsEmpty())
	{
		using namespace MapWeather;
		FindRoofs();
		const FVector2D Size(Columns * Cell, Rows * Cell);
		const auto Prepare = [&](UMaterialInstanceDynamic* Look)
		{
			Look->SetVectorParameterValue(TEXT("Corner"), FLinearColor(float(Corner.X), float(Corner.Y), 0.f, 0.f));
			Look->SetVectorParameterValue(TEXT("Size"), FLinearColor(float(Size.X), float(Size.Y), 0.f, 0.f));
			if (Roofs) Look->SetTextureParameterValue(TEXT("Roofs"), Roofs);
			return Look;
		};
		// The cube only carries the shader, which draws the drops around the eye. Behind the smoke grenade at 100.
		Drops = AddShape(TEXT("Cube"), nullptr, FVector::ZeroVector, FVector(6.));
		Drops->SetMaterial(0, Prepare(UMaterialInstanceDynamic::Create(RainMaterial, this)));
		Drops->SetTranslucentSortPriority(60);
		Wet = NewObject<UDecalComponent>(this, NAME_None, RF_Transient);
		Wet->SetupAttachment(GetRootComponent());
		Wet->SetDecalMaterial(Prepare(UMaterialInstanceDynamic::Create(WetMaterial, this)));
		Wet->DecalSize = FVector(1300., Size.Y / 2., Size.X / 2.);
		Wet->FadeScreenSize = 0.f;
		// Below the bullet holes and burnt spots.
		Wet->SortOrder = -10;
		Wet->SetWorldLocationAndRotation(FVector(Corner + Size / 2., 1100.), FRotator(-90, 0, 0));
		Wet->RegisterComponent();
	}
	if (Drops)
	{
		Drops->SetVisibility(Mood.bRain);
		CastChecked<UMaterialInstanceDynamic>(Drops->GetMaterial(0))->SetVectorParameterValue(TEXT("Tint"), Mood.RainColor);
	}
	if (Wet) Wet->SetVisibility(Mood.bRain);
	SetActorTickEnabled(Mood.bRain);
}

void AMapWeather::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const auto* Player = GetWorld()->GetFirstPlayerController();
	if (Drops && Player && Player->PlayerCameraManager) Drops->SetWorldLocation(Player->PlayerCameraManager->GetCameraLocation());
}
