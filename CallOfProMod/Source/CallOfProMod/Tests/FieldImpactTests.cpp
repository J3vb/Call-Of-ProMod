#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Audio/GameAudio.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Effects/Impacts/FieldDebris.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldFlash.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldView.h"
#include "Equipment/PracticeEquipment.h"
#include "FileHelpers.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/Material.h"
#include "Misc/PackageName.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"

namespace FieldImpactTests
{
	struct FLane
	{
		const TCHAR* Name;
		FVector Feet, Point;
		int32 FirstTile;
		// Two where the bullet comes out again: the way in and the way out.
		int32 Marks = 1;
	};

	const FLane Training[] = {{TEXT("Training"), {-1560,810,106}, {-1800,810,134}, 0}};
	const FLane Wawa[] = {
		{TEXT("WawaWood"), {-473,-475,99}, {-473,-707,113}, 4, 2},
		{TEXT("WawaMetal"), {871,-235,99}, {871,-421,124}, 7},
		{TEXT("WawaGround"), {-473,-475,99}, {-473,-560,0}, 10}
	};
	const FLane Crash[] = {{TEXT("Crash"), {-682,-390,106}, {-682,-134,156}, 0}};

	int32 Count(AActor* Owner)
	{
		return TInlineComponentArray<UDecalComponent*>(Owner).Num();
	}

	int32 ImpactCount(const UGameAudio& Audio)
	{
		int32 Total = 0;
		for (const auto& Pair : Audio.Started)
			if (Pair.Key.StartsWith(TEXT("Environment.")) && Pair.Key.EndsWith(TEXT(".Impact"))) Total += Pair.Value;
		return Total;
	}

	// As on the network, supply only the simple blocker. The visible triangle
	// has to resolve the actual material even if many faces share one box.
	void CheckFacade(FAutomationTestBase& Test, UWorld& World, FVector Start, const TCHAR* MeshName,
		const TCHAR* ExpectedCue, const FVector& Path = FVector(0,100,0), const TCHAR* FacadeName = nullptr)
	{
		FHitResult Hit;
		if (!Test.TestTrue(TEXT("Facade simple blocker"), World.LineTraceSingleByChannel(Hit, Start,
			Start + Path, ECC_Visibility, FCollisionQueryParams(NAME_None, false)))) return;
		auto* Mesh = Cast<UStaticMeshComponent>(Hit.GetComponent());
		if (!Test.TestTrue(MeshName, Mesh && Mesh->GetStaticMesh() &&
			Mesh->GetStaticMesh()->GetFName() == FName(MeshName))) return;
		if (FacadeName)
		{
			Mesh = nullptr;
			for (TActorIterator<AStaticMeshActor> It(&World); It; ++It)
			{
				auto* Part = It->GetStaticMeshComponent();
				if (Part->GetStaticMesh() && Part->GetStaticMesh()->GetFName() == FName(FacadeName)) Mesh = Part;
			}
			if (!Test.TestNotNull(FacadeName, Mesh)) return;
		}
		const auto& Audio = *World.GetSubsystem<UGameAudio>();
		const int32 Before = ImpactCount(Audio);
		const int32 Previous = ExpectedCue ? Audio.Started.FindRef(ExpectedCue) : 0;
		const int32 Marks = Count(Mesh->GetOwner());
		UFieldImpactSubsystem::Show(Hit);
		const int32 Delta = ExpectedCue ? 1 : 0;
		Test.TestEqual(TEXT("Only visible faces take marks"), Count(Mesh->GetOwner()) - Marks, Delta);
		if (FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio")))
		{
			Test.TestEqual(TEXT("Only visible faces make sound"), ImpactCount(Audio) - Before, Delta);
			if (ExpectedCue) Test.TestEqual(ExpectedCue, Audio.Started.FindRef(ExpectedCue) - Previous, 1);
		}
	}

	void CheckBudget(FAutomationTestBase& Test, FHitResult Hit)
	{
		auto* Owner = Hit.GetActor();
		auto* Mesh = Hit.GetComponent();
		UFieldImpactSubsystem::Show(Hit);
		Test.TestEqual(TEXT("Repeated point replaces existing mark"), Count(Owner), 1);
		auto* First = Owner->FindComponentByClass<UDecalComponent>();
		Hit.ImpactPoint.Z -= 25.;
		Hit.bBlockingHit = false;
		UFieldImpactSubsystem::Show(Hit);
		Hit.bBlockingHit = true;
		Hit.bStartPenetrating = true;
		UFieldImpactSubsystem::Show(Hit);
		Hit.bStartPenetrating = false;
		Mesh->SetReceivesDecals(false);
		UFieldImpactSubsystem::Show(Hit);
		Mesh->SetReceivesDecals(true);
		Owner->Tags.Add(TEXT("FieldTarget"));
		UFieldImpactSubsystem::Show(Hit);
		Owner->Tags.Remove(TEXT("FieldTarget"));
		Test.TestEqual(TEXT("Miss, penetration, opted-out receiver and operator ignored"), Count(Owner), 1);
		// A simple blocker aligned with empty space must not leave a floating mark.
		FHitResult Gap = Hit;
		Gap.ImpactPoint.X += 65.;
		UFieldImpactSubsystem::Show(Gap);
		Test.TestEqual(TEXT("No triangle near blocker"), Count(Owner), 1);
		for (int32 I = 0; I < UFieldImpactSubsystem::MaxMarks; ++I)
		{
			FHitResult Wall;
			const FVector Start = Hit.TraceStart + FVector(0, I * 2., -45);
			if (!Test.TestTrue(TEXT("Training wall sample"), Owner->GetWorld()->LineTraceSingleByChannel(Wall, Start,
				Start - FVector(400,0,0), ECC_Visibility, FCollisionQueryParams(NAME_None, false,
					Owner->GetWorld()->GetFirstPlayerController()->GetPawn())) && Wall.GetComponent() == Mesh)) return;
			UFieldImpactSubsystem::Show(Wall);
		}
		Test.TestEqual(TEXT("Shared impact cap"), Count(Owner), UFieldImpactSubsystem::MaxMarks);
		Test.TestFalse(TEXT("Oldest mark evicted"), IsValid(First));
	}

	class FSession final : public IAutomationLatentCommand
	{
	public:
		FSession(FAutomationTestBase& InTest, TConstArrayView<FLane> InLanes) : Test(InTest), Lanes(InLanes) {}

		virtual bool Update() override
		{
			const FLane& Lane = Lanes[Index];
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("%s PIE timeout at step %d"), Lane.Name, Step));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Pawn || !Pawn->HasActorBegunPlay() || !PC->PlayerCameraManager ||
				World->GetTimeSeconds() < Next || Shot.IsPending()) return false;
			auto* Kit = PC->FindComponentByClass<UPracticeEquipment>();
			if (!Test.TestNotNull(TEXT("Local equipment"), Kit)) return true;
			const bool bCrash = Lanes.GetData() == Crash;
			const auto& Combat = Kit->GetCombat();
			const TCHAR* LocalCue = Index ? TEXT("Shots.Alder.Local") : TEXT("Shots.Kestrel.Local");
			const TCHAR* WorldCue = Index ? TEXT("Shots.Alder.World") : TEXT("Shots.Kestrel.World");
			auto Tap = [PC](FKey Key)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
			};
			auto Capture = [&](const TCHAR* Phase)
			{
				if (bScreens) Shot.Request(FString::Printf(TEXT("Impacts/%s_%s.png"), Lane.Name, Phase));
			};
			float Delay = .12f;
			switch (Step++)
			{
			case 0:
				if (PC->IsMoveInputIgnored()) Tap(EKeys::Enter);
				break;
			case 1:
			{
				const auto* Health = Pawn->FindComponentByClass<UFieldHealthComponent>();
				if (!Test.TestTrue(TEXT("Solo Field range active"), Kit->IsFieldRange() && !PC->IsMoveInputIgnored()) ||
					!Test.TestTrue(TEXT("Live player at spawn"), Health && Health->IsAlive()) ||
					!Test.TestTrue(TEXT("First-person weapon equipped"), Kit->GetFieldView() && Kit->GetFieldView()->GetWeapon()))
					return true;
				PC->SetViewTarget(Pawn);
				Pawn->SetActorHiddenInGame(false);
				if (PC->GetHUD()) PC->GetHUD()->bShowHUD = true;
				Test.TestTrue(TEXT("Place player on shot lane"),
					Pawn->SetActorLocation(Lane.Feet, false, nullptr, ETeleportType::TeleportPhysics));
				if (Index == 1) Tap(EKeys::Two);
				Delay = .85f;
				break;
			}
			case 2:
				PC->SetControlRotation((Lane.Point - PC->PlayerCameraManager->GetCameraLocation()).Rotation());
				Delay = bScreens ? 1.6f : .2f;
				break;
			case 3:
			{
				FVector Eye;
				FRotator View;
				PC->GetPlayerViewPoint(Eye, View);
				if (!Test.TestTrue(TEXT("Solid shot lane"), World->LineTraceSingleByChannel(Hit, Eye,
					Eye + View.Vector() * 10000., ECC_Visibility, FCollisionQueryParams(NAME_None, false, Pawn)) &&
					Hit.GetActor() && Hit.GetComponent() && Hit.GetComponent()->IsA<UStaticMeshComponent>())) return true;
				Test.AddInfo(FString::Printf(TEXT("%s simple hit %s at %s"), Lane.Name,
					*GetNameSafe(Hit.GetActor()), *Hit.ImpactPoint.ToString()));
				Test.TestEqual(TEXT("Clean receiver"), Count(Hit.GetActor()), 0);
				Shots = Combat.ShotCount;
				Bursts = World->GetSubsystem<UFieldDebris>()->GetHits();
				Hits = Combat.HitCount;
				Ammo = Combat.Ammo;
				if (bAudio)
				{
					const auto& Audio = *World->GetSubsystem<UGameAudio>();
					Impacts = ImpactCount(Audio);
					LocalShots = Audio.Started.FindRef(LocalCue);
					WorldShots = Audio.Started.FindRef(WorldCue);
				}
				Test.TestEqual(TEXT("Active Field weapon"), Kit->GetEquippedIndex(), Index ? 1 : 0);
				Test.TestTrue(TEXT("Magazine loaded"), Ammo > 0);
				Capture(TEXT("Before"));
				break;
			}
			case 4:
				Tap(EKeys::LeftMouseButton);
				// Long enough for the muzzle flash to end, short enough to see the dust.
				Delay = .12f;
				break;
			case 5:
				Capture(TEXT("Dust"));
				Delay = bScreens ? 1.4f : .24f;
				break;
			case 6:
			{
				Test.TestEqual(TEXT("One burst of dust per face"), World->GetSubsystem<UFieldDebris>()->GetHits(), Bursts + Lane.Marks);
				Test.TestEqual(TEXT("One real Field round"), Combat.ShotCount, Shots + 1);
				Test.TestEqual(TEXT("One round spent"), Combat.Ammo, Ammo - 1);
				Test.TestEqual(TEXT("No damage feedback on scenery"), Combat.HitCount, Hits);
				if (!Test.TestEqual(TEXT("One persistent mark per face"), Count(Hit.GetActor()), Lane.Marks)) return true;
				UDecalComponent* Mark = nullptr;
				UDecalComponent* Out = nullptr;
				for (auto* Decal : TInlineComponentArray<UDecalComponent*>(Hit.GetActor()))
				{
					(Decal->GetComponentLocation().Equals(Lane.Point, 2.) ? Mark : Out) = Decal;
				}
				if (!Test.TestNotNull(TEXT("Mark at the way in"), Mark)) return true;
				if (Lane.Marks == 2)
				{
					// The crate is 205 cm deep and the lane runs along -Y.
					Test.TestTrue(TEXT("Mark at the way out, facing the other side"), Out &&
						Out->GetComponentLocation().Y < Lane.Point.Y - 150. &&
						FVector::DotProduct(Out->GetForwardVector(), Hit.ImpactNormal) > .95);
				}
				const auto* Material = Mark->GetDecalMaterial();
				Test.TestTrue(TEXT("Original deferred decal"), Material && Material->GetMaterial() &&
					Material->GetMaterial()->MaterialDomain == MD_DeferredDecal && Material->GetFName() == TEXT("M_FieldImpacts"));
				Test.TestTrue(TEXT("Cosmetic component on hit mesh"), Mark->GetAttachParent() == Hit.GetComponent() &&
					Mark->HasAnyFlags(RF_Transient) && !Mark->GetIsReplicated() && !Mark->bDestroyOwnerAfterFade);
				for (const auto* Part : TInlineComponentArray<UStaticMeshComponent*>(Pawn))
				{
					const auto* Face = Part->GetMaterial(0);
					Test.TestFalse(TEXT("No solid glow, which lights walls at any distance"),
						Face && Face->GetMaterial() == GEngine->EmissiveMeshMaterial.Get());
				}
				for (const auto* Light : TInlineComponentArray<UPointLightComponent*>(Pawn))
				{
					Test.TestTrue(TEXT("The only light of a shot is short and at the muzzle"), Light->Intensity == 0.f &&
						Light->AttenuationRadius <= UFieldFlash::LightReach &&
						Light->GetAttachParent() == Kit->GetFieldView()->GetWeapon());
				}
				if (FApp::CanEverRender() && FPackageName::DoesPackageExist(UFieldFlash::MaterialPackage))
				{
					const auto* Flash = Pawn->FindComponentByClass<UFieldFlash>();
					Test.TestTrue(TEXT("The muzzle flash is over"), Flash && !Flash->IsBurning());
				}
				const FLinearColor UV = Mark->DecalColor;
				const int32 Tile = FMath::RoundToInt(4*UV.R + 16*UV.G);
				const FVector Center = Mark->GetComponentLocation();
				Test.AddInfo(FString::Printf(TEXT("%s tile %d at %s"), Lane.Name, Tile, *Center.ToString()));
				Test.TestTrue(TEXT("Material family"), Tile >= Lane.FirstTile && Tile < Lane.FirstTile + (Lane.FirstTile ? 3 : 4));
				if (bAudio)
				{
					const auto& Audio = *World->GetSubsystem<UGameAudio>();
					const TCHAR* Cue = Lane.FirstTile == 10 ? TEXT("Environment.Sand.Impact") :
						Lane.FirstTile == 7 ? TEXT("Environment.Metal.Impact") :
						Lane.FirstTile == 4 ? TEXT("Environment.Wood.Impact") : TEXT("Environment.Stone.Impact");
					Test.TestEqual(LocalCue, Audio.Started.FindRef(LocalCue) - LocalShots, 1);
					Test.TestEqual(WorldCue, Audio.Started.FindRef(WorldCue) - WorldShots, 1);
					Test.TestEqual(TEXT("One impact per face"), ImpactCount(Audio) - Impacts, Lane.Marks);
					Test.TestEqual(Cue, Audio.Started.FindRef(Cue), Lane.Marks);
				}
				if (bCrash)
				{
					// The same SM_Stores box fronts plaster, a wooden frame and a painted metal door.
					CheckFacade(Test, *World, {1050,2350,145}, TEXT("SM_Stores"), TEXT("Environment.Stone.Impact"));
					CheckFacade(Test, *World, {1011,2350,145}, TEXT("SM_Stores"), TEXT("Environment.Wood.Impact"));
					CheckFacade(Test, *World, {956,2350,145}, TEXT("SM_Stores"), TEXT("Environment.Metal.Impact"));
				}
				else if (Lanes.GetData() == Wawa && Lane.FirstTile == 10)
				{
					// The court floor is audible. Its vertical collision box extends above the wall.
					CheckFacade(Test, *World, {55,1275,465}, TEXT("SM_Court"), nullptr);
					// The visible walls have no collision. They stand 1, 16 and 25 cm behind that box.
					CheckFacade(Test, *World, {55,1275,150}, TEXT("SM_Court"), TEXT("Environment.Stone.Impact"),
						FVector(0,100,0), TEXT("SM_NorthWall"));
					CheckFacade(Test, *World, {100,-1250,150}, TEXT("SM_Court"), TEXT("Environment.Stone.Impact"),
						FVector(170,-115,0), TEXT("SM_SouthReturn"));
					CheckFacade(Test, *World, {1150,300,250}, TEXT("SM_Court"), TEXT("Environment.Stone.Impact"),
						FVector(100,0,0), TEXT("SM_BazaarFlats"));
				}
				Test.TestTrue(TEXT("Visible face and inward projection"), Center.Equals(Lane.Point, 2.) &&
					FVector::DotProduct(Mark->GetForwardVector(), Hit.ImpactNormal) < -.95 && Mark->DecalSize.X < .4);
				Test.TestTrue(TEXT("Finite fade after flash"), Mark->FadeStartDelay > 1 && Mark->FadeDuration > 0);
				Capture(TEXT("After"));
				break;
			}
			case 7:
				if (bScreens)
				{
					const FVector View = (Lane.Point - Hit.TraceStart).GetSafeNormal();
					Pawn->SetActorHiddenInGame(true);
					if (PC->GetHUD()) PC->GetHUD()->bShowHUD = false;
					auto* Camera = World->SpawnActor<ACameraActor>(Lane.Point - View * 55., View.Rotation());
					if (!Test.TestNotNull(TEXT("Detail camera"), Camera)) return true;
					Camera->GetCameraComponent()->SetFieldOfView(39.f);
					Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
					PC->SetViewTarget(Camera);
					Delay = 1.3f;
				}
				break;
			case 8:
				Capture(TEXT("Detail"));
				break;
			case 9:
				if (Lanes.GetData() == Training)
				{
					CheckBudget(Test, Hit);
					UGameplayStatics::SetGlobalTimeDilation(World, 10.f);
					Delay = 18.f;
				}
				else
				{
					if (++Index >= Lanes.Num()) return true;
					Step = 1;
				}
				break;
			default:
				Test.TestTrue(TEXT("Fade removes marks and preserves wall"), IsValid(Hit.GetActor()) && Count(Hit.GetActor()) == 0);
				return true;
			}
			Next = World->GetTimeSeconds() + Delay;
			return Test.HasAnyErrors();
		}

	private:
		FAutomationTestBase& Test;
		TConstArrayView<FLane> Lanes;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("ImpactScreens"));
		const bool bAudio = FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio"));
		const FFieldCombat::FSteady Steady;
		const double Deadline = FPlatformTime::Seconds() + 150.;
		int32 Step = 0, Index = 0, Shots = 0, Hits = 0, Ammo = 0, Bursts = 0;
		int32 Impacts = 0, LocalShots = 0, WorldShots = 0;
		double Next = 0.;
		FHitResult Hit;
		FPlayViewportCapture Shot;
	};

	class FRestore final : public IAutomationLatentCommand
	{
	public:
		virtual bool Update() override
		{
			if (GEditor->PlayWorld) return false;
			UEditorLoadingAndSavingUtils::LoadMap(UGameMapsSettings::GetGameDefaultMap());
			return true;
		}
	};

	bool Run(FAutomationTestBase& Test, TConstArrayView<FLane> Lanes, FString Map)
	{
		TArray<UPackage*> Dirty;
		FEditorFileUtils::GetDirtyWorldPackages(Dirty);
		auto* World = GEditor->GetEditorWorldContext().World();
		const FString DefaultMap = UGameMapsSettings::GetGameDefaultMap();
		if (!Test.TestTrue(TEXT("Open clean startup map and stop PIE"), !GEditor->PlayWorld && Dirty.IsEmpty() &&
			World && World->GetPackage()->GetName() == DefaultMap)) return false;
		if (FParse::Param(FCommandLine::Get(), TEXT("ImpactScreens")) &&
			!Test.TestTrue(TEXT("Captures require renderer"), FApp::CanEverRender())) return false;
		if (Map != DefaultMap && !Test.TestNotNull(TEXT("Impact map loads"), UEditorLoadingAndSavingUtils::LoadMap(Map))) return false;
		FRequestPlaySessionParams P;
		P.bAllowOnlineSubsystem = false;
		P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
		P.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
		if (FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio"))) P.EditorPlaySettings->EnableGameSound = true;
		P.EditorPlaySettings->SetPlayNumberOfClients(1);
		P.EditorPlaySettings->SetRunUnderOneProcess(true);
		P.EditorPlaySettings->bLaunchSeparateServer = false;
		P.EditorPlaySettings->NewWindowWidth = 1600;
		P.EditorPlaySettings->NewWindowHeight = 900;
		GEditor->RequestPlaySession(P);
		ADD_LATENT_AUTOMATION_COMMAND(FSession(Test, Lanes));
		ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
		if (Map != DefaultMap) { ADD_LATENT_AUTOMATION_COMMAND(FRestore()); }
		return true;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FImpactDebrisTest, "CallOfProMod.Impacts.Debris",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FImpactDebrisTest::RunTest(const FString& Parameters)
{
	using FieldImpacts::EFinish;
	for (const EFinish Finish : {EFinish::Stone, EFinish::Wood, EFinish::Metal, EFinish::Earth, EFinish::Other})
	{
		for (int32 Seed = 0; Seed < 40; ++Seed)
		{
			TArray<FFieldSpeck> Puffs, Chips;
			FieldDebris::Burst(Finish, FVector::ZeroVector, FVector::ForwardVector, Seed, Puffs, Chips);
			TestTrue(TEXT("Every hit gives a little dust and some bits"), !Puffs.IsEmpty() && Puffs.Num() <= 3 &&
				!Chips.IsEmpty() && Chips.Num() <= 8);
			for (auto& Puff : Puffs)
			{
				for (; Puff.IsLive(); Puff.Age += .02f)
				{
					if (FieldDebris::PuffSize(Puff) > FieldDebris::WidestPuff || FieldDebris::PuffAlpha(Puff) > FieldDebris::ThickestPuff)
						AddError(TEXT("A puff is large or thick enough to hide a player"));
				}
				TestTrue(TEXT("Dust is gone within a second"), Puff.Life <= 1.f && FieldDebris::PuffAlpha(Puff) == 0.f);
				TestTrue(TEXT("Dust leaves the wall"), FieldDebris::PuffAt(Puff).X > 0.);
			}
			for (auto& Chip : Chips)
			{
				TestTrue(TEXT("Bits leave the wall"), Chip.Velocity.X > 0.);
				Chip.Age = Chip.Life;
				TestTrue(TEXT("Bits fall and vanish"), FieldDebris::ChipSize(Chip) == 0.f &&
					FieldDebris::ChipAt(Chip).Z < Chip.Start.Z + Chip.Velocity.Z * Chip.Life);
			}
		}
	}
	// Fire ten rounds a second at one spot of stone for three seconds. A player behind it stays visible.
	TArray<FFieldSpeck> Air;
	float Thickest = 0.f;
	for (int32 Step = 0; Step < 90; ++Step)
	{
		float Through = 1.f;
		int32 Nearby = 0;
		for (auto& Puff : Air)
		{
			Puff.Age += 1.f / 30.f;
			Through *= 1.f - FieldDebris::PuffAlpha(Puff);
			Nearby += Puff.IsLive();
		}
		Thickest = FMath::Max(Thickest, 1.f - Through);
		if (Step % 3) continue;
		TArray<FFieldSpeck> Puffs, Chips;
		FieldDebris::Burst(EFinish::Stone, FVector::ZeroVector, FVector::ForwardVector, Step, Puffs, Chips);
		for (auto& Puff : Puffs) Puff.Alpha *= FieldDebris::Share(Nearby);
		Air.Append(Puffs);
	}
	AddInfo(FString::Printf(TEXT("Thickest dust under automatic fire: %.2f"), Thickest));
	TestTrue(TEXT("Automatic fire never makes solid dust"), Thickest < .85f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingImpactTest, "CallOfProMod.Impacts.Training",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FTrainingImpactTest::RunTest(const FString& Parameters)
{
	return FieldImpactTests::Run(*this, FieldImpactTests::Training, UGameMapsSettings::GetGameDefaultMap());
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWawaImpactTest, "CallOfProMod.Impacts.Wawa",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FWawaImpactTest::RunTest(const FString& Parameters)
{
	return FieldImpactTests::Run(*this, FieldImpactTests::Wawa, TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa"));
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCrashImpactTest, "CallOfProMod.Impacts.Crash",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FCrashImpactTest::RunTest(const FString& Parameters)
{
	return FieldImpactTests::Run(*this, FieldImpactTests::Crash, TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash"));
}
#endif
