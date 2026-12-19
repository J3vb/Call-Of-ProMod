#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Animation/AnimSingleNodeInstance.h"
#include "Camera/PlayerCameraManager.h"
#include "Animation/AnimationAsset.h"
#include "Editor.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldCombat.h"
#include "Equipment/FieldView.h"
#include "Equipment/PracticeEquipment.h"
#include "FileHelpers.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"
#include "UnrealClient.h"

namespace FieldPracticeTests
{
	constexpr const TCHAR* Map = TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa");

	class FSession final : public IAutomationLatentCommand
	{
	public:
		explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Field practice timed out at step %d, pending %s"), Step, *Pending));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Pawn || !Pawn->HasActorBegunPlay() || !PC->PlayerCameraManager || World->GetTimeSeconds() < Next) return false;
			auto& Files = IFileManager::Get();
			if (!Pending.IsEmpty() && (FScreenshotRequest::IsScreenshotRequested() ||
				Files.GetTimeStamp(*Pending) == Previous || Files.FileSize(*Pending) < 3000)) return false;
			Pending.Reset();

			auto* Kit = PC->FindComponentByClass<UPracticeEquipment>();
			auto* HUD = Cast<AProModHUD>(PC->GetHUD());
			if (!Test.TestNotNull(TEXT("Local equipment"), Kit) || !Test.TestNotNull(TEXT("Practice HUD"), HUD)) return true;
			const FFieldCombat& C = Kit->GetCombat();
			const float FOV = PC->PlayerCameraManager->GetFOVAngle();
			auto Key = [PC](FKey Button, bool bDown)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
			};
			auto Tap = [&](FKey Button) { Key(Button, true); Key(Button, false); };
			auto FaceTarget = [&](const FVector& From)
			{
				Test.TestTrue(TEXT("Place player on test lane"), Pawn->SetActorLocation(From, false, nullptr, ETeleportType::TeleportPhysics));
				PC->SetControlRotation((AimPoint - (From + FVector(0, 0, 66))).Rotation());
			};
			auto CheckLane = [&](bool bCovered)
			{
				FVector Eye;
				FRotator View;
				PC->GetPlayerViewPoint(Eye, View);
				FHitResult Hit;
				World->LineTraceSingleByChannel(Hit, Eye, Eye + View.Vector() * 2500, ECC_Visibility,
					FCollisionQueryParams(NAME_None, false, Pawn));
				Test.TestTrue(bCovered ? TEXT("Cover in front of operator") : TEXT("Clear line to operator"),
					Hit.GetActor() && (bCovered ? Hit.GetActor()->ActorHasTag(TEXT("WawaCover")) : Hit.GetActor() == Target.Get()));
				Shots = C.ShotCount;
				Hits = C.HitCount;
			};

			float Delay = .1f;
			switch (Step)
			{
			case 0:
				if (HUD->GetPage() == ProMod::EFrontPage::Home) Tap(EKeys::Enter);
				break;
			case 1:
			{
				Test.TestTrue(TEXT("Entered offline practice"), World->GetNetMode() == NM_Standalone &&
					HUD->GetPage() == ProMod::EFrontPage::Play && !PC->IsMoveInputIgnored());
				Test.TestEqual(TEXT("Play equips Kestrel by default"), Kit->GetEquippedIndex(), 0);
				TSet<FName> Bodies;
				for (TActorIterator<AActor> It(World); It; ++It)
				{
					if (!It->ActorHasTag(TEXT("FieldTarget"))) continue;
					if (It->GetActorLocation().Equals(FVector(-250, -1090, 0), 5)) Target = *It;
					TInlineComponentArray<USkeletalMeshComponent*> Parts(*It);
					for (auto* Part : Parts)
					{
						if (Part->IsVisible() && Part->GetSkeletalMeshAsset()) Bodies.Add(Part->GetSkeletalMeshAsset()->GetFName());
					}
				}
				Test.TestTrue(TEXT("Both world outfits present"), Bodies.Contains(TEXT("SKM_FieldModern_Body")) &&
					Bodies.Contains(TEXT("SKM_FieldHeritage_Body")));
				if (!Test.TestNotNull(TEXT("South practice operator"), Target.Get())) return true;
				AimPoint = Target->GetActorLocation() + FVector(0, 0, 130);
				FaceTarget(FVector(-250, -520, 99));
				Delay = bScreens ? 2.5f : .8f;
				break;
			}
			case 2:
				bFirstKit = Kit->IsHeritage();
				CheckModel(*Kit, 0, TEXT("SKM_Kestrel"));
				Test.TestEqual(TEXT("Kestrel rounds"), C.Ammo, 30);
				BaseFOV = FOV;
				Capture(TEXT("FieldKestrel.png"));
				break;
			case 3:
				Key(EKeys::RightMouseButton, true);
				Delay = .5f;
				break;
			case 4:
				CheckAim(*Kit, *PC->PlayerCameraManager);
				CheckLane(false);
				Capture(TEXT("FieldADS.png"));
				break;
			case 5:
				Key(EKeys::LeftMouseButton, true);
				Delay = 0;
				break;
			case 6:
				if (C.ShotCount == Shots) return false;
				Test.TestTrue(TEXT("Crosshair hit awards feedback"), C.HitCount > Hits && C.HitFeedback > 0);
				Capture(TEXT("FieldShot.png"));
				Delay = .23f;
				break;
			case 7:
				Key(EKeys::LeftMouseButton, false);
				Key(EKeys::RightMouseButton, false);
				Spent = C.ShotCount - Shots;
				Test.TestTrue(TEXT("Held Kestrel fires multiple rounds"), Spent >= 2);
				Test.TestEqual(TEXT("One round per shot"), C.Ammo, 30 - Spent);
				Delay = .5f;
				break;
			case 8:
				Test.TestTrue(TEXT("ADS releases"), C.Aim == 0 && FMath::Abs(FOV - BaseFOV) < .5f);
				Tap(EKeys::R);
				Delay = .52f;
				break;
			case 9:
				CheckReload(*Kit, TEXT("AS_Kestrel_ReloadKestrel"));
				Test.TestEqual(TEXT("No premature refill"), C.Ammo, 30 - Spent);
				Capture(TEXT("FieldReload.png"));
				Delay = 1.f;
				break;
			case 10:
				Test.TestEqual(TEXT("Kestrel reloaded"), C.Ammo, 30);
				Test.TestEqual(TEXT("Reserve debited"), C.Reserve, 120 - Spent);
				// Same operator, different viewpoint. The central stack must intercept this shot.
				FaceTarget(FVector(60, 580, 99));
				Delay = .35f;
				break;
			case 11:
				CheckLane(true);
				Capture(TEXT("FieldCover.png"));
				break;
			case 12:
				Tap(EKeys::LeftMouseButton);
				Delay = .23f;
				break;
			case 13:
				Test.TestEqual(TEXT("Single press shoots once"), C.ShotCount, Shots + 1);
				Test.TestEqual(TEXT("No hits through cover"), C.HitCount, Hits);
				Tap(EKeys::V);
				Delay = .75f;
				break;
			case 14:
				Test.TestTrue(TEXT("Outfit changed"), Kit->IsHeritage() != bFirstKit);
				CheckModel(*Kit, 0, TEXT("SKM_Kestrel"));
				Test.TestEqual(TEXT("No free ammo on wardrobe swap"), C.Ammo, 29);
				FaceTarget(FVector(-250, -520, 99));
				Tap(EKeys::Two);
				Delay = .8f;
				break;
			case 15:
				CheckModel(*Kit, 1, TEXT("SKM_Alder"));
				Test.TestEqual(TEXT("Alder rounds"), C.Ammo, 5);
				Capture(TEXT("FieldAlder.png"));
				break;
			case 16:
				Key(EKeys::RightMouseButton, true);
				Delay = .5f;
				break;
			case 17:
				CheckAim(*Kit, *PC->PlayerCameraManager);
				CheckLane(false);
				Capture(TEXT("FieldAlderADS.png"));
				break;
			case 18:
				Key(EKeys::LeftMouseButton, true);
				Delay = .46f;
				break;
			case 19:
				CheckReload(*Kit, TEXT("AS_Alder_ReloadAlder"));
				Test.TestTrue(TEXT("Alder cycles bolt"), C.bCycling);
				Test.TestEqual(TEXT("Alder hit"), C.HitCount, Hits + 1);
				Capture(TEXT("FieldBolt.png"));
				Delay = 1.f;
				break;
			case 20:
				Key(EKeys::LeftMouseButton, false);
				Test.TestEqual(TEXT("Held Alder fires once"), C.ShotCount, Shots + 1);
				Test.TestTrue(TEXT("Bolt does not refill magazine"), !C.bCycling && C.Ammo == 4);
				Tap(EKeys::M);
				Key(EKeys::RightMouseButton, false);
				Tap(EKeys::R);
				Delay = .4f;
				break;
			case 21:
				Test.TestTrue(TEXT("Menu owns input and clears aim"), PC->IsMoveInputIgnored() && C.Aim == 0 && C.Reload == 0);
				Tap(EKeys::M);
				Delay = .4f;
				break;
			case 22:
				Test.TestTrue(TEXT("No deferred input on resume"), !PC->IsMoveInputIgnored() &&
					C.ShotCount == Shots + 1 && C.Reload == 0 && C.Ammo == 4 && C.Aim == 0);
				Tap(EKeys::R);
				Delay = .35f;
				break;
			case 23:
				Test.TestTrue(TEXT("Alder manual reload started"), C.Reload > 0 && !C.bCycling);
				Tap(EKeys::One);
				Delay = .8f;
				break;
			case 24:
				CheckModel(*Kit, 0, TEXT("SKM_Kestrel"));
				Test.TestEqual(TEXT("Kestrel magazine persists"), C.Ammo, 29);
				Tap(EKeys::Two);
				Delay = .8f;
				break;
			case 25:
				CheckModel(*Kit, 1, TEXT("SKM_Alder"));
				Test.TestTrue(TEXT("Interrupted reload grants no ammo"), C.Ammo == 4 && C.Reserve == 30);
				Tap(EKeys::R);
				Delay = 1.3f;
				break;
			case 26:
				Test.TestTrue(TEXT("Alder topped up from reserve"), C.Ammo == 5 && C.Reserve == 29);
				Tap(EKeys::One);
				Delay = .8f;
				break;
			case 27:
				Shots = C.ShotCount;
				Key(EKeys::LeftMouseButton, true);
				break;
			case 28:
				if (C.Ammo > 0) return false;
				Key(EKeys::LeftMouseButton, false);
				Test.TestEqual(TEXT("Empty Kestrel stops after remaining rounds"), C.ShotCount - Shots, 29);
				Delay = .25f;
				break;
			case 29:
				Tap(EKeys::LeftMouseButton);
				Delay = .25f;
				break;
			case 30:
				Test.TestTrue(TEXT("Dry trigger cannot fire"), C.ShotCount - Shots == 29 && C.Ammo == 0);
				Tap(EKeys::R);
				Delay = 1.5f;
				break;
			default:
				Test.TestTrue(TEXT("Full reload debits reserve exactly once"), C.Ammo == 30 && C.Reserve == 90 - Spent);
				Test.AddInfo(FString::Printf(TEXT("Kestrel burst %d, blocked single, dry fire, both reloads, Alder bolt and both outfits checked"), Spent));
				return true;
			}
			Next = World->GetTimeSeconds() + Delay;
			++Step;
			return Test.HasAnyErrors();
		}

	private:
		void CheckModel(UPracticeEquipment& Kit, int32 Slot, FName Name)
		{
			Test.TestEqual(TEXT("Equipped slot"), Kit.GetEquippedIndex(), Slot);
			auto* View = Kit.GetFieldView();
			if (!Test.TestNotNull(TEXT("First-person presentation"), View) ||
				!Test.TestNotNull(TEXT("Driver"), View->GetDriver()) ||
				!Test.TestNotNull(TEXT("Weapon"), View->GetWeapon())) return;
			const FName Arms = Kit.IsHeritage() ? TEXT("SKM_FieldHeritage_Arms") : TEXT("SKM_FieldModern_Arms");
			Test.TestEqual(TEXT("Owner arms mesh"), GetFNameSafe(View->GetDriver()->GetSkeletalMeshAsset()), Arms);
			Test.TestEqual(TEXT("Owner weapon mesh"), GetFNameSafe(View->GetWeapon()->GetSkeletalMeshAsset()), Name);
			Test.TestTrue(TEXT("Equipped weapon attached to grip"), View->GetWeapon()->GetAttachParent() == View->GetDriver() &&
				View->GetWeapon()->GetAttachSocketName() == TEXT("weapon_r"));
		}

		void CheckAim(UPracticeEquipment& Kit, APlayerCameraManager& Camera)
		{
			Test.TestTrue(TEXT("ADS narrows the camera"), Kit.GetCombat().Aim > .99f && Camera.GetFOVAngle() < BaseFOV * .85f);
			auto* View = Kit.GetFieldView();
			auto* Gun = View ? View->GetWeapon() : nullptr;
			if (!Test.TestTrue(TEXT("Sight reference"), Gun && Gun->DoesSocketExist(TEXT("sight")))) return;
			const FVector Axis = Camera.GetCameraRotation().Vector();
			const FVector Offset = Gun->GetSocketLocation(TEXT("sight")) - Camera.GetCameraLocation();
			const double Error = FVector::CrossProduct(Offset, Axis).Size();
			Test.AddInfo(FString::Printf(TEXT("ADS %.1f degrees, sight offset %.2f cm"), Camera.GetFOVAngle(), Error));
			Test.TestTrue(TEXT("Sight centered in front of camera"), FVector::DotProduct(Offset, Axis) > 10 && Error < 2);
		}

		void CheckReload(UPracticeEquipment& Kit, FName GunClip)
		{
			auto* View = Kit.GetFieldView();
			auto* Gun = View && View->GetWeapon() ? View->GetWeapon()->GetSingleNodeInstance() : nullptr;
			auto* Arms = View && View->GetDriver() ? View->GetDriver()->GetSingleNodeInstance() : nullptr;
			if (!Test.TestTrue(TEXT("Both animation players present"), Gun && Arms)) return;
			Test.TestEqual(TEXT("Mechanical action"), GetFNameSafe(Gun->GetCurrentAsset()), GunClip);
			const FName Clip = Kit.GetEquippedIndex() == 0 ? TEXT("AS_FieldFP_ReloadKestrel") : TEXT("AS_FieldFP_ReloadAlder");
			Test.TestEqual(TEXT("Matching arms pose"), GetFNameSafe(Arms->GetCurrentAsset()), Clip);
			Test.TestTrue(TEXT("Reload clocks agree"), Kit.GetCombat().Reload > 0 && Gun->GetCurrentTime() > 0 &&
				FMath::Abs(Arms->GetCurrentTime() - Gun->GetCurrentTime()) < .06f);
		}

		void Capture(const TCHAR* Name)
		{
			if (!bScreens) return;
			Pending = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Wawa") / Name);
			auto& Files = IFileManager::Get();
			Files.MakeDirectory(*FPaths::GetPath(Pending), true);
			Previous = Files.GetTimeStamp(*Pending);
			FScreenshotRequest::RequestScreenshot(Pending, false, false);
		}

		FAutomationTestBase& Test;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("FieldScreens"));
		const double Deadline = FPlatformTime::Seconds() + 120;
		float Next = 0, BaseFOV = 0;
		int32 Step = 0, Shots = 0, Hits = 0, Spent = 0;
		bool bFirstKit = false;
		TWeakObjectPtr<AActor> Target;
		FVector AimPoint = FVector::ZeroVector;
		FString Pending;
		FDateTime Previous;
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
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldPracticeTest, "CallOfProMod.Wawa.FieldPractice",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldPracticeTest::RunTest(const FString& Parameters)
{
	if (FParse::Param(FCommandLine::Get(), TEXT("FieldScreens")) &&
		!TestTrue(TEXT("Captures require a renderer"), FApp::CanEverRender())) return false;
	TArray<UPackage*> Dirty;
	FEditorFileUtils::GetDirtyWorldPackages(Dirty);
	UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Save current level and stop PIE first"), !GEditor->PlayWorld && Dirty.IsEmpty() && World)) return false;
	const bool bRestore = World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap();
	if (bRestore) World = UEditorLoadingAndSavingUtils::LoadMap(FieldPracticeTests::Map);
	if (!TestTrue(TEXT("Open Wawa or the default map"), World && World->GetPackage()->GetName() == FieldPracticeTests::Map)) return false;

	FRequestPlaySessionParams P;
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
	P.EditorPlaySettings->SetPlayNumberOfClients(1);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 1680;
	P.EditorPlaySettings->NewWindowHeight = 1050;
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(FieldPracticeTests::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	if (bRestore)
	{
		ADD_LATENT_AUTOMATION_COMMAND(FieldPracticeTests::FRestore());
	}
	return true;
}
#endif
