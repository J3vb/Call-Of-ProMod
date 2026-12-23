#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Effects/SkyLightCheck.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FileHelpers.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PawnMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UnrealClient.h"

namespace Crash
{
	constexpr const TCHAR* Map = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash");

	/** Litter never stops a player or a bullet. Furniture stops both. */
	void CheckDressing(FAutomationTestBase& Test, UWorld* World)
	{
		static const TSet<FName> Litter{
			TEXT("SM_GravelA"), TEXT("SM_GravelB"), TEXT("SM_DirtWide"), TEXT("SM_DirtRound"), TEXT("SM_DriftLong"),
			TEXT("SM_DriftShort"), TEXT("SM_LeafScatter"), TEXT("SM_StreetTrash"), TEXT("SM_PlasterFall"),
			TEXT("SM_FloorPapers"), TEXT("SM_RugRed"), TEXT("SM_RugBlue"), TEXT("SM_Cushions")};
		static const TSet<FName> Furniture{
			TEXT("SM_SofaRed"), TEXT("SM_SofaGreen"), TEXT("SM_Wardrobe"), TEXT("SM_StoreShelf"), TEXT("SM_ShopCounter"),
			TEXT("SM_Workbench"), TEXT("SM_Washer"), TEXT("SM_BedBlue"), TEXT("SM_DiningTable"), TEXT("SM_Bookcase")};
		int32 Loose = 0;
		TSet<FName> Solid;
		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			const auto* Component = It->GetStaticMeshComponent();
			const FName Mesh = GetFNameSafe(Component->GetStaticMesh());
			if (Litter.Contains(Mesh))
			{
				++Loose;
				Test.TestFalse(Mesh.ToString() + TEXT(" has no collision"), Component->IsCollisionEnabled());
			}
			else if (Furniture.Contains(Mesh))
			{
				Solid.Add(Mesh);
				Test.TestTrue(Mesh.ToString() + TEXT(" blocks players and bullets"), Component->IsCollisionEnabled() &&
					Component->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block &&
					Component->GetCollisionResponseToChannel(ECC_Visibility) == ECR_Block);
			}
		}
		Test.TestTrue(TEXT("Litter on the ground"), Loose > 100);
		Test.TestEqual(TEXT("Kinds of furniture in the buildings"), Solid.Num(), Furniture.Num());
	}

	void CheckStreets(FAutomationTestBase& Test, UWorld* World)
	{
		int32 Starts = 0, Garage = 0, Apartments = 0;
		for (TActorIterator<APlayerStart> It(World); It; ++It)
		{
			++Starts;
			const FVector Pos = It->GetActorLocation();
			if (Pos.X > 4500 && Pos.Y < -1750 && It->GetActorForwardVector().X < -.9) ++Garage;
			if (Pos.X < -5100 && Pos.Y > 1200 && It->GetActorForwardVector().X > .9) ++Apartments;
			FCollisionQueryParams Params(NAME_None, false, *It);
			Params.AddIgnoredActor(World->GetFirstPlayerController()->GetPawn());
			Test.TestFalse(TEXT("Standing clearance"), World->OverlapBlockingTestByChannel(Pos,
				FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(36, 96), Params));
			FHitResult Hit;
			Test.TestTrue(TEXT("Spawn above the road"), World->LineTraceSingleByChannel(Hit, Pos,
				Pos - FVector(0, 0, 125), ECC_Pawn, Params) && FMath::Abs(Hit.ImpactPoint.Z) < 1);
		}
		Test.TestEqual(TEXT("Player starts"), Starts, 10);
		Test.TestEqual(TEXT("Southwest garage starts facing in"), Garage, 5);
		Test.TestEqual(TEXT("Northeast apartment starts facing in"), Apartments, 5);

		// UE's default ray query uses render triangles. Test the simple shapes the pawn uses.
		const FCollisionQueryParams Simple(NAME_None, false);
		FHitResult Hit;
		Test.TestTrue(TEXT("Cockpit blocks movement"), World->LineTraceSingleByChannel(Hit,
			FVector(250,-325,124), FVector(-360,-325,124), ECC_Pawn, Simple) &&
			FMath::Abs(Hit.ImpactPoint.X) < 130);
		Test.TestFalse(TEXT("Gap between the two halves"), World->SweepTestByChannel(
			FVector(267,-87,104), FVector(-267,87,104), FQuat::Identity, ECC_Pawn,
			FCollisionShape::MakeCapsule(36,96), Simple));
		Test.TestFalse(TEXT("Clear passage inside the hold"), World->SweepTestByChannel(
			FVector(62,190,122), FVector(228,702,122), FQuat::Identity, ECC_Pawn,
			FCollisionShape::MakeCapsule(36,96), Simple));
		Test.TestFalse(TEXT("Exterior stair landing opens into the upper room"), World->SweepTestByChannel(
			FVector(-356,2931,449), FVector(-116,2931,449), FQuat::Identity, ECC_Pawn,
			FCollisionShape::MakeCapsule(36,96), Simple));
		// UE mirrors Blender X. Verify that upper-floor plates and the cargo floor
		// still carry simple collision after FBX conversion.
		for (const FVector& Floor : { FVector(-1222,778,1034), FVector(144,443,20.2),
			FVector(-1702,1159,350), FVector(-3220,-878,350), FVector(-816,1747,64),
			FVector(-4370,-210,86.4) })
		{
			const bool bHit = World->LineTraceSingleByChannel(Hit,
				Floor + FVector(0,0,45), Floor - FVector(0,0,35), ECC_Pawn, Simple);
			Test.TestTrue(FString::Printf(TEXT("Walkable floor height %s, got %s"), *Floor.ToString(),
				*Hit.ImpactPoint.ToString()), bHit && FMath::Abs(Hit.ImpactPoint.Z - Floor.Z) < 1);
		}

		// Traverse the actual imported shapes in both directions. Allow clearance
		// over kerbs and thresholds, but not a crouch or jump through a doorway.
		const auto Open = [&](const TCHAR* Name, FVector A, FVector B)
		{
			const FCollisionShape Standing = FCollisionShape::MakeCapsule(36,96);
			Test.TestFalse(Name, World->SweepTestByChannel(A,B,FQuat::Identity,ECC_Pawn,Standing,Simple));
			Test.TestFalse(Name, World->SweepTestByChannel(B,A,FQuat::Identity,ECC_Pawn,Standing,Simple));
		};
		Open(TEXT("Walk beside the cafe"), {-2320,1950,110}, {-2320,1450,110});
		Open(TEXT("Cross the breach without jumping"), {-4110,111,110}, {-4610,111,110});
		Open(TEXT("Move from the planter into the gap"), {-4370,-210,185}, {-4370,111,185});
		Open(TEXT("Pharmacy side door"), {1657,534,110}, {1657,220,110});
		Open(TEXT("Kitchen to terrace"), {-2775,-1340,449}, {-2775,-974,449});
		Open(TEXT("Ladder at street level"), {-3220,-691,101}, {-3220,-691,455});
		Open(TEXT("Ladder over the parapet"), {-3220,-691,455}, {-3220,-878,455});
		for (double Y : {1014.,1222.,1430.})
		{
			Open(TEXT("Former gate and piers"), {1610,Y,110}, {1720,Y,110});
		}
		auto Closed = [&](const TCHAR* Name, FVector A, FVector B)
		{
			Test.TestTrue(Name, World->LineTraceTestByChannel(A,B,ECC_Pawn,Simple));
			Test.TestTrue(Name, World->LineTraceTestByChannel(A,B,ECC_Visibility,FCollisionQueryParams(NAME_None,true)));
		};
		Closed(TEXT("Former cafe doorway"), {-1247,1820,164}, {-1247,1570,164});
		Closed(TEXT("Cafe window"), {-1054,1820,164}, {-1054,1570,164});
		Closed(TEXT("Cafe return wall at street height"), {-816,1850,164}, {-816,1470,164});
		Test.TestFalse(TEXT("Peek over the wall from the pallets"),
			World->LineTraceTestByChannel(FVector(-816,1850,228), FVector(-816,1470,228),ECC_Visibility,Simple));
		for (const FVector Center : {FVector(-852,-1421,156),FVector(-464,-1324,156),
			FVector(-76,-1227,156),FVector(312,-1131,156)})
		{
			Closed(TEXT("Shuttered arch"),Center+FVector(0,100,0),Center-FVector(0,100,0));
		}
		// The door replaces the left bay. Test remaining masonry on its edge,
		// the central span, and the middle of the former right-hand window.
		for (double X : {1760.,1980.,2254.})
		{
			Closed(*FString::Printf(TEXT("Pharmacy side wall at X=%.0f"), X), {X,503,170}, {X,324,170});
		}
		Closed(TEXT("Garden wall retained south of the breach"), {-4140,-210,165}, {-4500,-210,165});
		CheckDressing(Test, World);
	}

	// Trace against the active PIE physics scene. Screenshot capture is opt-in.
	class FPlayStreets final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		double Deadline = FPlatformTime::Seconds() + (FParse::Param(FCommandLine::Get(),TEXT("CrashScreens")) ? 300 : 180);
		double Next = 0;
		int32 Step = 0;
		double WalkDeadline = 0;
		FString Pending;
		FDateTime Previous;
		const bool bScreens = FParse::Param(FCommandLine::Get(),TEXT("CrashScreens"));

	public:
		explicit FPlayStreets(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (Now > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Crash PIE timeout, step %d"), Step));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			if (Now < Next || !PC || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay()) return false;
			auto& Files = IFileManager::Get();
			if (!Pending.IsEmpty() && (FScreenshotRequest::IsScreenshotRequested() ||
				Files.GetTimeStamp(*Pending) == Previous || Files.FileSize(*Pending) < 3000)) return false;
			Pending.Reset();
			auto Key = [PC](FKey Button, bool bDown)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
			};
			auto Capture = [&](const TCHAR* Name)
			{
				Pending = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Crash") / Name);
				Previous = Files.GetTimeStamp(*Pending);
				FScreenshotRequest::RequestScreenshot(Pending, false, false);
			};
			struct FView { FVector From; FRotator Rotation; float Fov; const TCHAR* Name; };
			const FView Views[] = {
				{{-1156,-911,186}, {4.2,41,0}, 82.f, TEXT("UE_01_Wreck.png")},
				{{1044,1889,213}, {3.1,260,0}, 79.f, TEXT("UE_02_Garden.png")},
				{{956,244,176}, {2,288,0}, 80.f, TEXT("UE_03_Pharmacy.png")},
				{{-6156,-1311,352}, {-6,26,0}, 73.f, TEXT("UE_04_Palms.png")},
				{{-4444,667,172}, {3,73,0}, 83.f, TEXT("UE_05_Archway.png")},
				{{-422,1000,213}, {1,61,0}, 79.f, TEXT("UE_06_Service.png")},
				{{3911,-2644,254}, {-1.7,134,0}, 81.f, TEXT("UE_07_Corner.png")},
				{{-1218.64,2431.75,164}, {0,-90.96,0}, 94.f, TEXT("UE_08_Cafe.png")},
				{{689,622,166}, {-1,206,0}, 90.f, TEXT("UE_09_Tail.png")},
				{{-2000,-5022,5100}, {-43,69,0}, 77.f, TEXT("UE_Aerial.png")},
				{{-2028.85,2431.98,164}, {0,-106.43,0}, 94.f, TEXT("UE_10_Gap.png")},
				{{-858.84,2152.07,164}, {-5,-74.83,0}, 94.f, TEXT("UE_11_Pallets.png")},
				{{-1202.17,-773.14,164}, {5,-45.17,0}, 94.f, TEXT("UE_12_Arches.png")},
				{{1329.84,1781.2,164}, {8,-57.08,0}, 94.f, TEXT("UE_13_Garden.png")},
				{{2204.55,1018.51,164}, {13,-108.82,0}, 94.f, TEXT("UE_14_Door.png")},
				{{-3673.7,130.4,164}, {0,-178.35,0}, 94.f, TEXT("UE_15_Breach.png")},
				{{-4683.51,768.09,164}, {0,-69.5,0}, 94.f, TEXT("UE_16_Planter.png")},
				{{-1756.9,-1348.43,164}, {1,174.92,0}, 94.f, TEXT("UE_17_Terrace.png")},
				{{-3706.36,-348.2,164}, {8,-44,0}, 94.f, TEXT("UE_18_Ladder.png")},
				{{-2630,-1480,514}, {-8,159,0}, 94.f, TEXT("UE_19_Kitchen.png")},
				{{-3110,-911,514}, {-6,-20,0}, 94.f, TEXT("UE_20_Roof.png")},
				{{-4001.83,1679.89,163}, {0,84.11,0}, 94.f, TEXT("UE_21_Kiosk.png")},
				{{-1156,-911,127}, {-60,41,0}, 83.f, TEXT("UE_22_Asphalt.png")},
				{{-120,2800,164}, {0,-40,0}, 90.f, TEXT("UE_23_SiteA.png")},
				{{-168,2961,168}, {-9,303,0}, 88.f, TEXT("UE_24_BlueHouseGround.png")},
				{{-160,2141,510}, {-9,54,0}, 88.f, TEXT("UE_25_BlueHouseUpstairs.png")},
				{{-3144,1842,168}, {-9,114,0}, 88.f, TEXT("UE_26_BalconiesGround.png")},
				{{-3703,1829,510}, {-9,60,0}, 88.f, TEXT("UE_27_BalconiesUpstairs.png")},
				{{-6154,2675,168}, {-9,317,0}, 88.f, TEXT("UE_28_FlatsEastGround.png")},
				{{-6140,2675,510}, {-9,329,0}, 88.f, TEXT("UE_29_FlatsEastUpstairs.png")},
				{{4109,-2969,168}, {-9,227,0}, 88.f, TEXT("UE_30_FlatsWestGround.png")},
				{{4096,-2969,510}, {-9,223,0}, 88.f, TEXT("UE_31_FlatsWestUpstairs.png")},
				{{3183,-1874,168}, {-9,130,0}, 88.f, TEXT("UE_32_ResidenceGround.png")},
				{{3171,-1005,510}, {-9,230,0}, 88.f, TEXT("UE_33_ResidenceUpstairs.png")},
				{{-3418,496,168}, {-9,143,0}, 88.f, TEXT("UE_34_LaundryEast.png")},
				{{991,-2950,168}, {-9,324,0}, 88.f, TEXT("UE_35_LaundrySouth.png")},
				{{3763,-1271,168}, {-9,353,0}, 96.f, TEXT("UE_36_Workshop.png")},
				{{-2659,-233,168}, {-9,149,0}, 96.f, TEXT("UE_37_BackShop.png")},
				{{-5091,607,168}, {-9,146,0}, 88.f, TEXT("UE_38_DepotEast.png")},
				{{-3546,-1027,168}, {-9,214,0}, 88.f, TEXT("UE_39_DepotSiteB.png")},
				{{1638,-762,168}, {-9,51,0}, 88.f, TEXT("UE_40_PharmacyGround.png")},
				{{2368,98,510}, {-9,224,0}, 88.f, TEXT("UE_41_PharmacyUpstairs.png")},
				{{-3293,-1387,168}, {-9,37,0}, 88.f, TEXT("UE_42_KitchenGround.png")},
				{{-3093,-1427,510}, {-9,21,0}, 88.f, TEXT("UE_43_KitchenUpstairs.png")},
				{{-5150,-1450,170}, {-7,40,0}, 85.f, TEXT("UE_44_StreetSiteB.png")},
				{{-667,-2844,170}, {-7,168,0}, 85.f, TEXT("UE_45_StreetSouth.png")},
				{{-4444,178,170}, {-7,115,0}, 85.f, TEXT("UE_46_StreetEast.png")},
				{{-1000,2511,170}, {-8,190,0}, 85.f, TEXT("UE_47_StreetNorth.png")},
				{{5333,-2933,170}, {-7,145,0}, 85.f, TEXT("UE_48_StreetWest.png")}
			};
			Next = Now + .45;
			switch (Step++)
			{
			case 0:
				CheckStreets(Test,World);
				Key(EKeys::Enter,true);
				Key(EKeys::Enter,false);
				Next = Now + (bScreens ? 3. : .20);
				break;
			case 1:
				Test.TestFalse(TEXT("Play unlocks controls"), PC->IsMoveInputIgnored());
				if (!Test.TestTrue(TEXT("Clear approach to kitchen stairwell"),
					PC->GetPawn()->TeleportTo(FVector(-3264,-1605,106), FRotator::ZeroRotator))) return true;
				PC->SetControlRotation(FRotator::ZeroRotator);
				// Let the pawn reacquire its floor and input focus after teleportation.
				break;
			case 2:
				Test.AddInfo(FString::Printf(TEXT("Stair approach %s, paused=%d, input ignored=%d, grounded=%d"),
					*PC->GetPawn()->GetActorLocation().ToString(), World->IsPaused(), PC->IsMoveInputIgnored(),
					PC->GetPawn()->GetMovementComponent()->IsMovingOnGround()));
				Key(EKeys::W,true);
				WalkDeadline = Now + 10;
				break;
			case 3:
			{
				const FVector At = PC->GetPawn()->GetActorLocation();
				if (At.X < -2680 && Now < WalkDeadline)
				{
					--Step;
					Next = Now;
					return false;
				}
				Key(EKeys::W,false);
				Test.AddInfo(FString::Printf(TEXT("Stair landing %s"), *At.ToString()));
				Test.TestTrue(TEXT("Walked up 18 steps to the upper landing"),
					At.X >= -2680 && FMath::Abs(At.Z - 448) < 12);
				PC->GetPawn()->GetMovementComponent()->StopMovementImmediately();
				if (!Test.TestTrue(TEXT("Start in front of the pallets"),
					PC->GetPawn()->TeleportTo(FVector(-816,1950,101), FRotator(0,-90,0)))) return true;
				PC->SetControlRotation(FRotator(0,-90,0));
				break;
			}
			case 4:
				Key(EKeys::W,true);
				Key(EKeys::SpaceBar,true);
				WalkDeadline = Now + 5;
				break;
			case 5:
			{
				const FVector At = PC->GetPawn()->GetActorLocation();
				if ((!PC->GetPawn()->GetMovementComponent()->IsMovingOnGround() || At.Z < 150 || At.Y > 1810)
					&& Now < WalkDeadline)
				{
					--Step;
					Next = Now;
					return false;
				}
				Key(EKeys::W,false);
				Key(EKeys::SpaceBar,false);
				Test.AddInfo(FString::Printf(TEXT("Pallet landing %s"), *At.ToString()));
				Test.TestTrue(TEXT("Jumped on pallets for a higher view"), At.Y < 1820 && FMath::Abs(At.Z-162) < 6);
				if (bScreens) Capture(TEXT("UE_Peek.png"));
				PC->GetPawn()->GetMovementComponent()->StopMovementImmediately();
				break;
			}
			case 6:
				if (!Test.TestTrue(TEXT("Approach the planter from the road"),
					PC->GetPawn()->TeleportTo(FVector(-4580,-210,104), FRotator::ZeroRotator))) return true;
				PC->SetControlRotation(FRotator::ZeroRotator);
				break;
			case 7:
				Key(EKeys::W,true);
				WalkDeadline = Now + 5;
				break;
			case 8:
				if (PC->GetPawn()->GetActorLocation().X < -4450 && Now < WalkDeadline)
				{
					--Step;
					return false;
				}
				Key(EKeys::SpaceBar,true);
				WalkDeadline = Now + 5;
				break;
			case 9:
			{
				const FVector At = PC->GetPawn()->GetActorLocation();
				if ((!PC->GetPawn()->GetMovementComponent()->IsMovingOnGround() || At.Z < 171) && Now < WalkDeadline)
				{
					--Step;
					Next = Now;
					return false;
				}
				Key(EKeys::SpaceBar,false);
				Key(EKeys::W,false);
				Test.AddInfo(FString::Printf(TEXT("Planter landing %s"), *At.ToString()));
				Test.TestTrue(TEXT("Reach the planter from the street with a jump"), At.X > -4415 && FMath::Abs(At.Z-184.55) < 5);
				PC->GetPawn()->GetMovementComponent()->StopMovementImmediately();
				break;
			}
			case 10:
			{
				const auto* Sky = World->GetSubsystem<USkyLightCheck>();
				Test.TestTrue(TEXT("Sky light captured again after loading"), Sky && Sky->GetCaptures() > 0);
				if (!bScreens) return true;
				Test.TestTrue(TEXT("Sky light reaches the map"), Sky && Sky->GetLevel() > 0.f);
				PC->GetPawn()->GetMovementComponent()->StopMovementImmediately();
				if (!Test.TestTrue(TEXT("Plaza view clear"),
					PC->GetPawn()->TeleportTo(FVector(-1156,-911,105), FRotator(0,41,0)))) return true;
				PC->SetControlRotation(FRotator(4.2,41,0));
				Next = Now + 2.0;
				break;
			}
			case 11:
				Capture(TEXT("UE_Player.png"));
				break;
			default:
			{
				const int32 Index = (Step - 13) / 2;
				if (Index >= UE_ARRAY_COUNT(Views)) return true;
				const FView& View = Views[Index];
				if (Step % 2 == 0)
				{
					Capture(View.Name);
					break;
				}
				if (auto* HUD = PC->GetHUD()) HUD->bShowHUD = false;
				PC->GetPawn()->SetActorHiddenInGame(true);
				auto* Camera = World->SpawnActor<ACameraActor>(View.From, View.Rotation);
				if (!Test.TestNotNull(TEXT("Survey camera"), Camera)) return true;
				Camera->GetCameraComponent()->SetAspectRatio(16.f / 9.f);
				Camera->GetCameraComponent()->SetConstraintAspectRatio(true);
				Camera->GetCameraComponent()->SetFieldOfView(View.Fov);
				PC->SetViewTarget(Camera);
				Next = Now + 1.6;
			}
			}
			return false;
		}
	};

	class FRestoreStartup final : public IAutomationLatentCommand
	{
	public:
		virtual bool Update() override
		{
			if (GEditor->PlayWorld) return false;
			UEditorLoadingAndSavingUtils::LoadMap(UGameMapsSettings::GetGameDefaultMap());
			return true;
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLocalCrashTest, "CallOfProMod.Crash.Traversal",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FLocalCrashTest::RunTest(const FString& Parameters)
{
	TArray<UPackage*> Dirty;
	FEditorFileUtils::GetDirtyWorldPackages(Dirty);
	UWorld* World = GEditor->GetEditorWorldContext().World();
	const FString DefaultMap = UGameMapsSettings::GetGameDefaultMap();
	if (!TestTrue(TEXT("Save edits and open the default map or Crash first"), !GEditor->PlayWorld &&
		Dirty.IsEmpty() && World && (World->GetPackage()->GetName() == DefaultMap || World->GetPackage()->GetName() == Crash::Map))) return false;
	if (FParse::Param(FCommandLine::Get(),TEXT("CrashScreens")) &&
		!TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	const bool bLoad = World->GetPackage()->GetName() != Crash::Map;
	if (bLoad) World = UEditorLoadingAndSavingUtils::LoadMap(Crash::Map);
	if (!TestNotNull(TEXT("Crash loads"), World)) return false;
	{
		FRequestPlaySessionParams P;
		P.bAllowOnlineSubsystem = false;
		P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
		P.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
		P.EditorPlaySettings->SetPlayNumberOfClients(1);
		P.EditorPlaySettings->SetRunUnderOneProcess(true);
		P.EditorPlaySettings->bLaunchSeparateServer = false;
		P.EditorPlaySettings->NewWindowWidth = 1920;
		P.EditorPlaySettings->NewWindowHeight = 1080;
		GEditor->RequestPlaySession(P);
		ADD_LATENT_AUTOMATION_COMMAND(Crash::FPlayStreets(*this));
		ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	}
	if (bLoad)
	{
		ADD_LATENT_AUTOMATION_COMMAND(Crash::FRestoreStartup());
	}
	return !HasAnyErrors();
}
#endif
