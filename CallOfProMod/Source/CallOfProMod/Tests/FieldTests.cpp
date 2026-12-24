#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Animation/AnimationAsset.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Audio/GameAudio.h"
#include "CallOfProModCharacter.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldCombat.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldPracticeTarget.h"
#include "Equipment/FieldTuning.h"
#include "Equipment/FieldView.h"
#include "Equipment/PracticeEquipment.h"
#include "FileHelpers.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerController.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "Misc/PackageName.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"
#include "Tests/PlayViewportCapture.h"

namespace FieldPracticeTests
{
	enum class ERange { Training, Wawa, Crash };
	constexpr const TCHAR* CrashMap = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash");
	constexpr const TCHAR* WawaMap = TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa");

	// The opponents of Crash solo wait at the far spawn. Check that, then bring them into clear
	// lanes near the player for the checks on aim, hits and falls.
	bool StageCrashOpponents(FAutomationTestBase& Test, UWorld& World, const APawn& Pawn)
	{
		TArray<AFieldPracticeTarget*> Opponents;
		for (TActorIterator<AFieldPracticeTarget> It(&World); It; ++It)
			if (It->ActorHasTag(TEXT("FieldTarget"))) Opponents.Add(*It);
		if (!Test.TestEqual(TEXT("Three opponents on Crash"), Opponents.Num(), 3)) return false;

		const FVector Origin = Pawn.GetActorLocation(), Eye = Pawn.GetPawnViewLocation();
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(FieldTestLane), false, &Pawn);
		for (const AFieldPracticeTarget* Opponent : Opponents)
		{
			const FVector Floor = Opponent->GetActorLocation();
			bool bAtStart = false;
			for (TActorIterator<APlayerStart> It(&World); It; ++It)
			{
				bAtStart |= (It->GetActorLocation().X > 0.) != (Origin.X > 0.) &&
					FVector::Dist2D(It->GetActorLocation(), Floor) < 5. && FMath::Abs(It->GetActorLocation().Z - Floor.Z) < 130. &&
					FVector::DotProduct(It->GetActorForwardVector(), Opponent->GetActorForwardVector()) > .99;
			}
			Test.TestTrue(TEXT("Opponent stands at a spawn of the other team"), bAtStart);
			Test.TestTrue(TEXT("Opponent is across the map"), FVector::Dist2D(Origin, Floor) > 9000.);
			FHitResult Hit;
			World.LineTraceSingleByChannel(Hit, Eye, Floor + FVector(0,0,130), ECC_Visibility, Query);
			Test.TestTrue(TEXT("Opponent is out of sight at spawn"), Hit.bBlockingHit && Hit.GetActor() != Opponent);
		}

		int32 Placed = 0;
		for (const int32 Offset : {0, -24, 24, -48, 48, -72, 72, -96, 96, -120, 120, -144, 144, 180})
		{
			if (Placed == Opponents.Num()) break;
			const FVector Direction = FRotator(0, Pawn.GetActorRotation().Yaw + Offset, 0).Vector();
			for (const float Distance : {1000.f, 750.f, 500.f, 390.f, 195.f})
			{
				const FVector Start = Origin + Direction * Distance;
				FHitResult Hit;
				if (!World.LineTraceSingleByObjectType(Hit, Start, Start - FVector(0,0,230),
					FCollisionObjectQueryParams(ECC_WorldStatic), Query) || Hit.bStartPenetrating || Hit.ImpactNormal.Z < .99f ||
					World.OverlapBlockingTestByChannel(Hit.ImpactPoint + FVector(0,0,92), FQuat::Identity,
						ECC_Pawn, FCollisionShape::MakeCapsule(45.f, 90.f), Query) ||
					World.SweepTestByChannel(Eye, Hit.ImpactPoint + FVector(0,0,130), FQuat::Identity,
						ECC_Visibility, FCollisionShape::MakeSphere(12.f), Query)) continue;
				Opponents[Placed++]->SetActorLocationAndRotation(Hit.ImpactPoint, (-Direction).Rotation(),
					false, nullptr, ETeleportType::TeleportPhysics);
				break;
			}
		}
		return Test.TestEqual(TEXT("Clear test lanes"), Placed, 3);
	}

	class FSession final : public IAutomationLatentCommand
	{
	public:
		FSession(FAutomationTestBase& InTest, ERange Level)
			: Test(InTest), bWawa(Level == ERange::Wawa), bCrash(Level == ERange::Crash) {}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Field practice timed out at step %d, pending %s"), Step, *Shot.PendingPath()));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Pawn || !Pawn->HasActorBegunPlay() || !PC->PlayerCameraManager || World->GetTimeSeconds() < Next) return false;
			if (Shot.IsPending()) return false;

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
			const FVector Eye = PC->PlayerCameraManager->GetCameraLocation();
			auto FaceTarget = [&](bool bCovered)
			{
				FVector From = Eye;
				if (bWawa)
				{
					// View the same operator from either side of the central stack.
					const FVector Lane = bCovered ? FVector(60, 580, 99) : FVector(-250, -520, 99);
					Test.TestTrue(TEXT("Place player on test lane"), Pawn->SetActorLocation(Lane, false, nullptr, ETeleportType::TeleportPhysics));
					From = Lane + FVector(0, 0, 66);
				}
				PC->SetControlRotation((AimPoint - From).Rotation());
			};
			auto CheckLane = [&](bool bCovered)
			{
				const FRotator View = PC->PlayerCameraManager->GetCameraRotation();
				FHitResult Hit;
				World->LineTraceSingleByChannel(Hit, Eye, Eye + View.Vector() * 10000., ECC_Visibility,
					FCollisionQueryParams(NAME_None, false, Pawn));
				const AActor* Blocker = Hit.GetActor();
				if (bCovered)
				{
					Test.TestTrue(TEXT("Cover in front of operator"), Blocker &&
						(bWawa ? Blocker->ActorHasTag(TEXT("WawaCover")) : Blocker == Cover.Get()));
				}
				else Test.TestTrue(TEXT("Clear line to operator"), Blocker && Blocker == Target.Get());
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
				Test.TestTrue(TEXT("Entered offline practice"), World->GetNetMode() == NM_Standalone && Kit->IsFieldRange() &&
					HUD->GetPage() == ProMod::EFrontPage::Play && !PC->IsMoveInputIgnored());
				Test.TestEqual(TEXT("Play equips Kestrel by default"), Kit->GetEquippedIndex(), 0);
				const auto* Mannequin = Cast<ACharacter>(Pawn);
				Test.TestTrue(TEXT("Hidden mannequin stops animating"), Mannequin && !Mannequin->GetMesh()->IsVisible() &&
					!Mannequin->GetMesh()->IsComponentTickEnabled());
				if (bCrash && !StageCrashOpponents(Test, *World, *Pawn)) return true;
				TSet<FName> Bodies;
				int32 TargetCount = 0, VisibleTargets = 0, Allies = 0;
				double BestAlignment = -2.;
				for (TActorIterator<AFieldPracticeTarget> It(World); It; ++It)
				{
					auto* Body = It->FindComponentByClass<UFieldPoseDriver>();
					auto* Receiver = It->FindComponentByClass<UFieldHealthComponent>();
					if (!Test.TestTrue(TEXT("Live range operator"), Body && Body->GetSkeletalMeshAsset() &&
						Body->IsVisible() && Receiver && Receiver->GetHealth() == 100)) return true;
					const FName Outfit = Body->GetSkeletalMeshAsset()->GetFName();
					Bodies.Add(Outfit);
					if (It->ActorHasTag(TEXT("FieldAlly")))
					{
						++Allies;
						Test.TestTrue(TEXT("Modern squadmate"), Outfit == TEXT("SKM_FieldModern_Body"));
						continue;
					}
					Test.TestTrue(TEXT("Shootable opponent"), It->ActorHasTag(TEXT("FieldTarget")) && It->CanBeDamaged());
					Test.TestTrue(TEXT("Opponent uniform"), Outfit == (bCrash || It->GetWeaponSlot() == 1
						? TEXT("SKM_FieldHeritage_Body") : TEXT("SKM_FieldModern_Body")));
					if (It->GetWeaponSlot() == 1) SecondOpponent = *It;
					else if (!FirstOpponent.IsValid() && (!bWawa || It->GetActorLocation().Y < 0)) FirstOpponent = *It;
					const FVector Chest = It->GetActorLocation() + FVector(0, 0, 130);
					++TargetCount;
					if (bWawa)
					{
						if (It->GetActorLocation().Equals(FVector(-250, -1090, 0), 5))
						{
							Target = *It;
							AimPoint = Chest;
						}
					}
					else
					{
						FHitResult Hit;
						World->LineTraceSingleByChannel(Hit, Eye, Chest, ECC_Visibility, FCollisionQueryParams(NAME_None, false, Pawn));
						if (Hit.GetActor() != *It) continue;
						++VisibleTargets;
						const double Alignment = FVector::DotProduct(PC->GetControlRotation().Vector(), (Chest - Eye).GetSafeNormal());
						if (Alignment > BestAlignment)
						{
							Target = *It;
							AimPoint = Chest;
							BestAlignment = Alignment;
						}
					}
				}
				Test.TestEqual(TEXT("Three practice opponents"), TargetCount, 3);
				Test.TestEqual(TEXT("Crash-only squadmates"), Allies, bCrash ? 3 : 0);
				if (!bWawa) Test.TestEqual(TEXT("Three targets visible from player start"), VisibleTargets, 3);
				Test.TestTrue(TEXT("Both world outfits present"), Bodies.Contains(TEXT("SKM_FieldModern_Body")) &&
					Bodies.Contains(TEXT("SKM_FieldHeritage_Body")));
				if (!Test.TestNotNull(bWawa ? TEXT("South practice operator") : TEXT("Practice operator in clear sight"), Target.Get())) return true;
				FaceTarget(false);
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
				Test.TestEqual(TEXT("Two close hits eliminate even if the trigger remains down"), C.HitCount, Hits + 2);
				Test.TestFalse(TEXT("Eliminated operator has no standing hit zone"), Target->GetActorEnableCollision());
				Delay = .5f;
				break;
			case 8:
				Test.TestTrue(TEXT("ADS releases"), C.Aim == 0 && FMath::Abs(FOV - BaseFOV) < .5f);
				Tap(EKeys::R);
				Delay = .52f;
				break;
			case 9:
				CheckReload(*Kit, TEXT("AS_Kestrel_ReloadKestrel"));
				Tap(EKeys::Four);
				Tap(EKeys::Five);
				if (const auto* Charges = Pawn->FindComponentByClass<UFieldGrenadeComponent>())
				{
					Test.TestTrue(TEXT("Reload blocks both throws on the range"),
						Charges->GetFragCount() == 1 && Charges->GetFlashCount() == 1);
				}
				else Test.AddError(TEXT("Missing grenade slots"));
				Test.TestEqual(TEXT("No premature refill"), C.Ammo, 30 - Spent);
				Capture(TEXT("FieldReload.png"));
				Delay = 2.25f;
				break;
			case 10:
				Test.TestEqual(TEXT("Kestrel reloaded"), C.Ammo, 30);
				Test.TestEqual(TEXT("Reserve debited"), C.Reserve, 120 - Spent);
				FaceTarget(true);
				if (!bWawa)
				{
					// Insert temporary cover into a clear lane on the dynamic ranges.
					Cover = SpawnCover(*World, Eye);
					if (!Test.TestNotNull(TEXT("Transient cover"), Cover.Get())) return true;
				}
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
				Test.TestEqual(TEXT("Returned target undamaged behind cover"), Target->FindComponentByClass<UFieldHealthComponent>()->GetHealth(), 100.f);
				if (Cover.IsValid()) Cover->Destroy();
				Tap(EKeys::B);
				Delay = .75f;
				break;
			case 14:
				if (bCrash) Test.TestTrue(TEXT("Crash keeps the player in Modern"), !Kit->IsHeritage() && !bFirstKit);
				else Test.TestTrue(TEXT("Outfit changed"), Kit->IsHeritage() != bFirstKit);
				CheckModel(*Kit, 0, TEXT("SKM_Kestrel"));
				Test.TestEqual(TEXT("No free ammo on wardrobe swap"), C.Ammo, 29);
				FaceTarget(false);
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
				if (Look == 0)
				{
					CheckAim(*Kit, *PC->PlayerCameraManager);
					CheckLane(false);
					Capture(TEXT("FieldAlderADS.png"));
				}
				if (LookAround(*Kit, *PC))
				{
					Next = World->GetTimeSeconds() + .2f;
					return false;
				}
				FaceTarget(false);
				Delay = .35f;
				break;
			case 18:
				Key(EKeys::LeftMouseButton, true);
				Delay = .46f;
				break;
			case 19:
				CheckReload(*Kit, TEXT("AS_Alder_ReloadAlder"));
				Test.TestTrue(TEXT("Alder cycles bolt"), C.bCycling);
				Test.TestEqual(TEXT("Alder hit"), C.HitCount, Hits + 1);
				Test.TestFalse(TEXT("Alder torso shot eliminates"), Target->FindComponentByClass<UFieldHealthComponent>()->IsAlive());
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
				Delay = FieldTuning::Spec(FieldWeapon::Alder).Reload + .3f;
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
				Delay = 2.8f;
				break;
			case 31:
				Test.TestTrue(TEXT("Empty reload takes longer than partial reload"), C.Ammo == 0 && C.Reload > 0);
				Delay = .7f;
				break;
			case 32:
				if (FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio")))
				{
					const auto& Started = World->GetSubsystem<UGameAudio>()->Started;
					auto Count = [&](const TCHAR* Family, int32 Expected)
					{
						Test.TestEqual(Family, Started.FindRef(Family), Expected);
					};
					Count(TEXT("Shots.Kestrel.World"), C.ShotCount - 1);
					Count(TEXT("Shots.Kestrel.Local"), C.ShotCount - 1);
					Count(TEXT("Shots.Kestrel.Dry"), 1);
					Count(TEXT("Weapons.Kestrel.MagazineOut"), 2);
					Count(TEXT("Weapons.Kestrel.MagazineIn"), 2);
					Count(TEXT("Weapons.Kestrel.BoltClosed"), 1);
					Count(TEXT("Shots.Alder.World"), 1);
					Count(TEXT("Shots.Alder.Local"), 1);
					// One stroke after the shot and one full reload. The interrupted reload stops before this.
					Count(TEXT("Weapons.Alder.BoltClosed"), 2);
					Count(TEXT("Weapons.Alder.RoundsIn"), 1);
					Count(TEXT("Match.Combat.Hit"), C.HitCount);
					Count(bCrash ? TEXT("Environment.Rooftops.Traffic") :
						bWawa ? TEXT("Environment.Courtyard.Air") : TEXT("Environment.Training.Room"), 2);
					Test.TestTrue(TEXT("Menu feedback"), Started.FindRef(TEXT("Interface.Menu.Select")) > 0 ||
						Started.FindRef(TEXT("Interface.Menu.Cancel")) > 0);
					Test.AddInfo(FString::Printf(TEXT("Offline mixer checked both layers for %d shots and %d hits"),
						C.ShotCount, C.HitCount));
				}
				Test.TestTrue(TEXT("Full reload debits reserve exactly once"), C.Ammo == 30 && C.Reserve == 90 - Spent);
				Test.AddInfo(FString::Printf(TEXT("Kestrel burst %d, blocked single, dry fire, both reloads, Alder bolt and both outfits checked"), Spent));
				Target = FirstOpponent;
				break;
			case 33:
				if (!Test.TestNotNull(TEXT("Outfit target"), Target.Get())) return true;
				AimPoint = Target->GetActorLocation() + FVector(0,0,130);
				if (bWawa)
				{
					const FVector Lane = Target->GetActorLocation() + FVector(0, 445, 99);
					Test.TestTrue(TEXT("Approach operator"), Pawn->SetActorLocation(Lane, false, nullptr, ETeleportType::TeleportPhysics));
					PC->SetControlRotation((AimPoint - Lane - FVector(0,0,66)).Rotation());
				}
				else PC->SetControlRotation((AimPoint - Eye).Rotation());
				Delay = .65f;
				break;
			case 34:
				CheckLane(false);
				CheckZones(*World);
				Standing = BonePosition(TEXT("head"));
				CaptureOutfit(TEXT("Ready"));
				break;
			case 35:
				Tap(EKeys::LeftMouseButton);
				Delay = .115f;
				break;
			case 36:
				Test.TestEqual(TEXT("One close Kestrel hit leaves 44 HP"), TargetHP(), 44.f);
				Test.TestEqual(TEXT("One confirmed hit"), C.HitCount, Hits + 1);
				Test.TestTrue(TEXT("Head recoils on impact"), FVector::Dist(BonePosition(TEXT("head")), Standing) > 6.);
				CaptureOutfit(TEXT("Hit"));
				Delay = .48f;
				break;
			case 37:
				Test.TestTrue(TEXT("Surviving operator regains stance"), FVector::Dist(BonePosition(TEXT("head")), Standing) < 5.);
				// Reacquire the torso for the follow-up after the first shot's recoil.
				PC->SetControlRotation((AimPoint - Pawn->GetPawnViewLocation()).Rotation());
				Tap(EKeys::LeftMouseButton);
				Delay = .39f;
				break;
			case 38:
			{
				Test.TestEqual(TEXT("Second press fires exactly one round"), C.ShotCount, Shots + 2);
				Test.TestEqual(TEXT("Second close hit eliminates"), TargetHP(), 0.f);
				Test.TestEqual(TEXT("Exactly two confirmed hits"), C.HitCount, Hits + 2);
				FHitResult Hit;
				World->LineTraceSingleByChannel(Hit, Eye, AimPoint, ECC_Visibility, FCollisionQueryParams(NAME_None, false, Pawn));
				Test.TestTrue(TEXT("Standing trace clears falling operator"), Hit.GetActor() != Target.Get());
				Test.TestTrue(TEXT("Hips in motion"), FMath::IsWithin(BonePosition(TEXT("pelvis")).Z, 20., 85.));
				CaptureOutfit(TEXT("Fall"));
				break;
			}
			case 39:
				Tap(EKeys::LeftMouseButton);
				Delay = .55f;
				break;
			case 40:
				Test.TestTrue(TEXT("Round past dead operator gives no feedback"), C.ShotCount == Shots + 3 &&
					C.HitCount == Hits + 2 && C.HitFeedback == 0 && TargetHP() == 0);
				Test.TestTrue(TEXT("Pelvis rests on floor"), FMath::IsWithin(BonePosition(TEXT("pelvis")).Z, 12., 25.));
				Test.TestTrue(TEXT("Helmet rests near floor"), FMath::IsWithin(BonePosition(TEXT("head")).Z, 8., 33.));
				Test.TestTrue(TEXT("Rifle lands on floor"), FMath::IsWithin(BonePosition(TEXT("weapon_r")).Z, 2., 10.));
				if (bWawa)
				{
					// View the grounded rifle and helmet from the side of the same lane.
					const FVector Side = Target->GetActorLocation() + FVector(Target == FirstOpponent ? 190. : -190., 92., 99.);
					Test.TestTrue(TEXT("Approach fallen operator"), Pawn->SetActorLocation(Side, false, nullptr, ETeleportType::TeleportPhysics));
					PC->SetControlRotation((Target->GetActorLocation() - Side - FVector(0,55,64)).Rotation());
				}
				else PC->SetControlRotation((Target->GetActorLocation() - Eye - FVector(0,0,30)).Rotation());
				Delay = .25f;
				break;
			case 41:
				CaptureOutfit(TEXT("Down"));
				// Drain the offline device before the editor tears down this PIE world.
				if (Target == SecondOpponent && FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio")))
					World->GetSubsystem<UGameAudio>()->bMuteAmbienceForTest = true;
				Delay = 1.95f;
				break;
			default:
				Test.TestTrue(TEXT("Solo range restores full target"), TargetHP() == 100 && Target->GetActorEnableCollision() &&
					BonePosition(TEXT("head")).Z > 140. && !Target->IsHidden());
				if (Target == SecondOpponent) return true;
				Target = SecondOpponent;
				Step = 32;
				break;
			}
			Next = World->GetTimeSeconds() + Delay;
			++Step;
			return Test.HasAnyErrors();
		}

	private:
		void CheckZones(UWorld& World)
		{
			using FieldTuning::EZone;
			const FTransform Frame = Target->GetActorTransform();
			auto Check = [&](double Side, double Height, EZone Zone, int32 AlderDamage)
			{
				FHitResult Hit;
				World.LineTraceSingleByChannel(Hit, Frame.TransformPosition(FVector(90,Side,Height)),
					Frame.TransformPosition(FVector(-40,Side,Height)), ECC_Visibility, FCollisionQueryParams(NAME_None, false));
				const auto Actual = FieldTuning::HitZone(Hit);
				Test.TestTrue(FString::Printf(TEXT("Capsule hit at %.0f, %.0f"), Side, Height),
					Hit.GetActor() == Target.Get() && Actual == Zone && FieldTuning::BulletDamage(1, Hit.Distance, Actual) == AlderDamage);
			};
			Check(0, 164, EZone::Head, 441);
			Check(0, 150, EZone::Neck, 441);
			Check(0, 125, EZone::Torso, 441);
			Check(26, 125, EZone::Limb, 98);
			Check(0, 56, EZone::Limb, 98);
		}

		float TargetHP() const { return Target->FindComponentByClass<UFieldHealthComponent>()->GetHealth(); }

		FVector BonePosition(FName Name) const
		{
			const auto* Body = Target->FindComponentByClass<UFieldPoseDriver>();
			return Target->GetActorTransform().InverseTransformPosition(Body->GetSocketLocation(Name));
		}

		void CaptureOutfit(const TCHAR* Phase)
		{
			const TCHAR* Label = Target == SecondOpponent ? TEXT("Heritage") : bCrash ? TEXT("HeritageKestrel") : TEXT("Modern");
			const FString Name = FString::Printf(TEXT("Field%s%s.png"), Label, Phase);
			Test.AddInfo(FString::Printf(TEXT("%s HP %.0f head %s pelvis %s"), *Name, TargetHP(),
				*BonePosition(TEXT("head")).ToCompactString(), *BonePosition(TEXT("pelvis")).ToCompactString()));
			Capture(*Name);
		}

		AActor* SpawnCover(UWorld& World, const FVector& Eye) const
		{
			auto* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
			if (!Cube) return nullptr;
			FActorSpawnParameters Params;
			Params.ObjectFlags |= RF_Transient;
			auto* Actor = World.SpawnActor<AActor>(Params);
			if (!Actor) return nullptr;
			auto* Wall = NewObject<UStaticMeshComponent>(Actor, NAME_None, RF_Transient);
			Actor->SetRootComponent(Wall);
			Wall->SetStaticMesh(Cube);
			Wall->SetCanEverAffectNavigation(false);
			Wall->SetGenerateOverlapEvents(false);
			Wall->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			Wall->SetCollisionResponseToAllChannels(ECR_Ignore);
			Wall->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
			const FRotator Facing(0, (AimPoint - Eye).Rotation().Yaw, 0);
			const FVector Midpoint = (Eye + AimPoint) * .5;
			Wall->SetWorldTransform(FTransform(Facing, Midpoint, FVector(.25, 1.4, 2.2)));
			Wall->RegisterComponent();
			return Actor;
		}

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
			const auto* Pawn = Cast<ACallOfProModCharacter>(Camera.GetOwningPlayerController()->GetPawn());
			const auto* Lens = Pawn ? Pawn->GetFirstPersonCameraComponent() : nullptr;
			Test.TestTrue(TEXT("The weapon grows along with the world"),
				Lens && Lens->FirstPersonFieldOfView < FieldTuning::HipLens - 2.f && Lens->FirstPersonFieldOfView > 40.f);
			Test.TestTrue(TEXT("Sight centered in front of camera"), FVector::DotProduct(Offset, Axis) > 10 && Error < 2);
		}

		/** Raised sights over the whole range of looking down and up. False once every angle is done. */
		bool LookAround(UPracticeEquipment& Kit, APlayerController& PC)
		{
			constexpr double Pitches[] = { -69., -45., -20., -5., 0., 5., 10., 15., 20., 30., 45., 60., 79. };
			if (Look > 0)
			{
				const double Pitch = Pitches[Look - 1];
				auto* View = Kit.GetFieldView();
				if (!Test.TestTrue(TEXT("Arms while looking around"), View && View->GetDriver() && View->GetWeapon())) return false;
				const FVector Eye = PC.PlayerCameraManager->GetCameraLocation();
				for (const USkeletalMeshComponent* Part : { static_cast<USkeletalMeshComponent*>(View->GetDriver()), View->GetWeapon() })
				{
					const FString What = FString::Printf(TEXT("%s at %.0f degrees"), *GetNameSafe(Part->GetSkeletalMeshAsset()), Pitch);
					Test.TestTrue(What + TEXT(" surrounds the eye"), Part->Bounds.GetBox().IsInside(Eye) &&
						FVector::Dist(Part->Bounds.Origin, Eye) < Part->Bounds.SphereRadius);
					if (FApp::CanEverRender()) Test.TestTrue(What + TEXT(" is drawn"), Part->WasRecentlyRendered(.1f));
				}
				Capture(*FString::Printf(TEXT("FieldAlderLook%d.png"), Look));
			}
			if (Look == UE_ARRAY_COUNT(Pitches)) return false;
			PC.SetControlRotation(FRotator(Pitches[Look++], PC.GetControlRotation().Yaw, 0));
			return true;
		}

		void CheckReload(UPracticeEquipment& Kit, FName GunClip)
		{
			auto* View = Kit.GetFieldView();
			auto* Gun = View && View->GetWeapon() ? View->GetWeapon()->GetSingleNodeInstance() : nullptr;
			auto* Arms = View && View->GetDriver() ? View->GetDriver()->GetSingleNodeInstance() : nullptr;
			if (!Test.TestTrue(TEXT("Both animation players present"), Gun && Arms)) return;
			const bool bKestrel = Kit.GetEquippedIndex() == 0;
			if (FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/ProMod/Animations/Field/AS_FieldFP_%s_Hold"), bKestrel ? TEXT("Kestrel") : TEXT("Alder"))))
			{
				// Imported clips of this weapon replace the shared reload.
				Test.TestEqual(TEXT("Own mechanical action"), GetFNameSafe(Gun->GetCurrentAsset()),
					FName(bKestrel ? TEXT("AS_Kestrel_Reload") : TEXT("AS_Alder_Cycle")));
				Test.TestTrue(TEXT("Hands on the weapon"), Kit.GetCombat().Reload > 0 && Gun->GetCurrentTime() > 0 &&
					View->GetDriver()->GetGrasp() > .99f);
				return;
			}
			Test.TestEqual(TEXT("Mechanical action"), GetFNameSafe(Gun->GetCurrentAsset()), GunClip);
			const FName Clip = Kit.GetEquippedIndex() == 0 ? TEXT("AS_FieldFP_ReloadKestrel") : TEXT("AS_FieldFP_ReloadAlder");
			Test.TestEqual(TEXT("Matching arms pose"), GetFNameSafe(Arms->GetCurrentAsset()), Clip);
			Test.TestTrue(TEXT("Reload clocks agree"), Kit.GetCombat().Reload > 0 && Gun->GetCurrentTime() > 0 &&
				FMath::Abs(Arms->GetCurrentTime() - Gun->GetCurrentTime()) < .06f);
		}

		void Capture(const TCHAR* Name)
		{
			if (bScreens) Shot.Request(FString(bCrash ? TEXT("Crash") : bWawa ? TEXT("Wawa") : TEXT("Field")) / Name);
		}

		FAutomationTestBase& Test;
		const bool bWawa;
		const bool bCrash;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("FieldScreens"));
		const FFieldCombat::FSteady Steady;
		const double Deadline = FPlatformTime::Seconds() + 120;
		float Next = 0, BaseFOV = 0;
		int32 Step = 0, Shots = 0, Hits = 0, Spent = 0, Look = 0;
		bool bFirstKit = false;
		TWeakObjectPtr<AActor> Target;
		TWeakObjectPtr<AActor> FirstOpponent, SecondOpponent;
		FVector Standing = FVector::ZeroVector;
		TWeakObjectPtr<AActor> Cover;
		FVector AimPoint = FVector::ZeroVector;
		FPlayViewportCapture Shot;
	};

	// Use a real respawn on each tagged start so a lucky random start cannot hide a bad lane.
	class FCrashArsenal final : public IAutomationLatentCommand
	{
	public:
		explicit FCrashArsenal(FAutomationTestBase& InTest) : Test(InTest) {}

		bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Crash arsenal timeout at %d/%d"), Start, Step));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			if (!PC || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay() ||
				World->GetTimeSeconds() < Next || Shot.IsPending()) return false;
			auto* Kit = PC->FindComponentByClass<UPracticeEquipment>();
			if (!Test.TestTrue(TEXT("Live range"), Kit && Kit->IsFieldRange())) return true;
			auto Key = [PC](FKey Button, bool Pressed)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, Pressed ? IE_Pressed : IE_Released, Pressed ? 1.f : 0.f));
			};
			auto Tap = [&](FKey Button) { Key(Button, true); Key(Button, false); };
			const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
			const TCHAR* Names[] = { TEXT("Kestrel"), TEXT("Alder"), TEXT("Harrier"), TEXT("Shrike"), TEXT("Osprey"), TEXT("Alder") };
			constexpr int32 KeyCount = UE_ARRAY_COUNT(Keys);
			const int32 Slot = Start % KeyCount;
			const auto& Spec = FieldTuning::Spec(Slot);
			const auto& C = Kit->GetCombat();
			const FString Tag = FString::Printf(TEXT("Quarter%d"), Start + 1);
			const FString Prefix = FString(TEXT("Shots.")) + Names[Slot];
			const auto Capture = [&](const TCHAR* Pose)
			{
				if (Start < KeyCount && FParse::Param(FCommandLine::Get(), TEXT("FieldScreens")))
					Shot.Request(FString::Printf(TEXT("Crash/Kit%d_%s.png"), Slot, Pose));
			};
			const auto SoundCount = [&]() { return World->GetSubsystem<UGameAudio>()->Started.FindRef(Prefix + TEXT(".Local")); };
			if (Step >= 11 && !Test.TestNotNull(Tag + TEXT(" Heritage target"), FollowUp.Get())) return true;
			float Delay = .2f;
			switch (Step++)
			{
			case 0:
				if (PC->IsMoveInputIgnored()) Tap(EKeys::Enter);
				break;
			case 1:
			{
				APlayerStart* Spawn = nullptr;
				for (TActorIterator<APlayerStart> It(World); It; ++It)
					if (It->PlayerStartTag == FName(*Tag)) Spawn = *It;
				if (!Test.TestNotNull(Tag, Spawn)) return true;
				SpawnForward = Spawn->GetActorForwardVector().GetSafeNormal2D();
				APawn* Previous = PC->GetPawn();
				PC->UnPossess();
				Previous->Destroy();
				World->GetAuthGameMode()->RestartPlayerAtPlayerStart(PC, Spawn);
				if (!Test.TestTrue(Tag + TEXT(" possessed"), PC->GetPawn() &&
					FVector::Dist(PC->GetPawn()->GetActorLocation(), Spawn->GetActorLocation()) < 30.)) return true;
				break;
			}
			case 2:
			{
				if (!StageCrashOpponents(Test, *World, *PC->GetPawn())) return true;
				int32 Visible = 0;
				bool bAimed = false;
				FollowUp.Reset();
				const FVector Eye = PC->GetPawn()->GetPawnViewLocation();
				TArray<FVector> Allies;
				int32 Opponents = 0;
				bool bLeft = false, bRight = false;
				for (TActorIterator<AFieldPracticeTarget> It(World); It; ++It)
				{
					const auto* Body = It->FindComponentByClass<UFieldPoseDriver>();
					if (!Test.TestTrue(Tag + TEXT(" visible operator"), Body && Body->GetSkeletalMeshAsset() &&
						Body->IsVisible() && !It->IsHidden())) return true;
					const FName Outfit = Body->GetSkeletalMeshAsset()->GetFName();
					const FVector Offset = (It->GetActorLocation() - Eye) * FVector(1.,1.,0.);
					if (It->ActorHasTag(TEXT("FieldAlly")))
					{
						Test.TestTrue(Tag + TEXT(" safe Modern ally"), Outfit == TEXT("SKM_FieldModern_Body") &&
							!It->ActorHasTag(TEXT("FieldTarget")) && !It->CanBeDamaged() && !It->GetActorEnableCollision());
						Test.TestTrue(Tag + TEXT(" faces street"), FVector::DotProduct(SpawnForward, It->GetActorForwardVector()) > .999);
						Test.TestTrue(Tag + TEXT(" clear of player"), Offset.Size() > 95. && Offset.Size() < 350.);
						const double Side = FVector::CrossProduct(SpawnForward, Offset).Z;
						bLeft |= Side < -50.;
						bRight |= Side > 50.;
						for (const FVector& Other : Allies)
							Test.TestTrue(Tag + TEXT(" squad spacing"), FVector::Dist(Offset, Other) > 105.);
						Allies.Add(Offset);
						continue;
					}
					++Opponents;
					Test.TestTrue(Tag + TEXT(" opposing Heritage target"), It->ActorHasTag(TEXT("FieldTarget")) &&
						Outfit == TEXT("SKM_FieldHeritage_Body") && It->CanBeDamaged() &&
						FVector::DotProduct(Offset.GetSafeNormal(), It->GetActorForwardVector()) < -.99);
					const FVector Chest = It->GetActorLocation() + FVector(0,0,130);
					FHitResult Hit;
					World->LineTraceSingleByChannel(Hit, Eye, Chest, ECC_Visibility,
						FCollisionQueryParams(NAME_None, false, PC->GetPawn()));
					if (Hit.GetActor() != *It) continue;
					++Visible;
					// Keep the same second lane untouched for the two centre-line shots.
					if (It->GetWeaponSlot() == 1)
					{
						FollowUp = It->FindComponentByClass<UFieldHealthComponent>();
					}
					else if (!bAimed)
					{
						PC->SetControlRotation((Chest - Eye).Rotation());
						bAimed = true;
					}
				}
				Test.TestEqual(Tag + TEXT(" three fresh allies"), Allies.Num(), 3);
				Test.TestTrue(Tag + TEXT(" both flanks occupied"), bLeft && bRight);
				Test.TestEqual(Tag + TEXT(" three fresh opponents"), Opponents, 3);
				Test.TestEqual(Tag + TEXT(" visible targets"), Visible, 3);
				if (!Test.TestTrue(Tag + TEXT(" separate shot lanes"), bAimed && FollowUp.IsValid())) return true;
				Tap(Keys[Slot]);
				Delay = .95f;
				break;
			}
			case 3:
			{
				auto* View = Kit->GetFieldView();
				Test.TestEqual(Tag + TEXT(" selected slot"), Kit->GetEquippedIndex(), Slot);
				if (!Test.TestTrue(TEXT("Equipped Field model"), View && View->GetWeapon() &&
					GetNameSafe(View->GetWeapon()->GetSkeletalMeshAsset()) == FString(TEXT("SKM_")) + Names[Slot])) return true;
				if (Slot == 5) Test.TestNotNull(TEXT("Scope attached"), View->GetScope());
				Test.TestEqual(TEXT("Fresh magazine"), C.Ammo, Spec.Capacity);
				Capture(TEXT("Ready"));
				break;
			}
			case 4:
				Key(EKeys::RightMouseButton, true);
				Delay = .6f;
				break;
			case 5:
				Test.TestTrue(TEXT("Aimed"), C.Aim > .99f);
				Capture(TEXT("ADS"));
				break;
			case 6:
				Sounds = SoundCount();
				Tap(EKeys::LeftMouseButton);
				Delay = .18f;
				break;
			case 7:
				Test.TestEqual(Tag + TEXT(" shot"), C.ShotCount, 1);
				Test.TestEqual(Tag + TEXT(" confirmed hit"), C.HitCount, 1);
				Test.TestEqual(TEXT("One cartridge"), C.Ammo, Spec.Capacity - 1);
				Test.TestEqual(TEXT("Mechanical cycle"), C.bCycling, FieldTuning::Cycles(Slot));
				if (FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio")))
					Test.TestEqual(Prefix + TEXT(" local report"), SoundCount(), Sounds + 1);
				Key(EKeys::RightMouseButton, false);
				Delay = .4f + FieldTuning::CycleSeconds(Slot);
				break;
			case 8:
				Tap(EKeys::R);
				Delay = Spec.ReloadSeconds(false) * .45f;
				break;
			case 9:
				Test.TestTrue(TEXT("Manual reload"), C.Reload > 0 && !C.bCycling);
				Capture(TEXT("Reload"));
				Delay = Spec.ReloadSeconds(false) * .55f + .3f;
				break;
			case 10:
				Test.TestTrue(TEXT("One round transferred"), C.Ammo == Spec.Capacity &&
					C.Reserve == FieldTuning::Reserve(Slot) - 1 && C.Reload == 0.f);
				Test.AddInfo(Tag + TEXT(" ") + Prefix + TEXT(" checked spawn, aim, hit and reload"));
				if (Slot != 0) Tap(EKeys::One);
				Delay = .9f;
				break;
			case 11:
				Test.TestEqual(Tag + TEXT(" switched to Kestrel"), Kit->GetEquippedIndex(), 0);
				Test.TestEqual(Tag + TEXT(" intact second target"), FollowUp->GetHealth(), 100.f);
				HitsBefore = C.HitCount;
				ShotsBefore = C.ShotCount;
				ChestPoint = FollowUp->GetOwner()->GetActorLocation() + FVector(0,0,130);
				PC->SetControlRotation((ChestPoint - PC->GetPawn()->GetPawnViewLocation()).Rotation());
				Delay = .5f;
				break;
			case 12:
				Tap(EKeys::LeftMouseButton);
				Delay = .6f;
				break;
			case 13:
				Test.TestEqual(Tag + TEXT(" first torso hit"), FollowUp->GetHealth(), 44.f);
				PC->SetControlRotation((ChestPoint - PC->GetPawn()->GetPawnViewLocation()).Rotation());
				Tap(EKeys::LeftMouseButton);
				Delay = .4f;
				break;
			case 14:
				Test.TestEqual(Tag + TEXT(" two shots"), C.ShotCount, ShotsBefore + 2);
				Test.TestEqual(Tag + TEXT(" two registered"), C.HitCount, HitsBefore + 2);
				Test.TestEqual(Tag + TEXT(" second torso hit"), FollowUp->GetHealth(), 0.f);
				if (Start != 0) break;
				Key(EKeys::W, true);
				Delay = .4f;
				break;
			case 15:
				if (Start != 0) break;
				CheckInView(*Kit, *PC, TEXT("Walk"));
				Key(EKeys::LeftShift, true);
				Delay = .5f;
				break;
			default:
				if (Start == 0)
				{
					CheckInView(*Kit, *PC, TEXT("Sprint"));
					Key(EKeys::LeftShift, false);
					Key(EKeys::W, false);
				}
				if (++Start == 10) return true;
				Step = 1;
				break;
			}
			Next = World->GetTimeSeconds() + Delay;
			return Test.HasAnyErrors();
		}

	private:
		/** The muzzle stays in the picture of the owner, below the crosshair. */
		void CheckInView(UPracticeEquipment& Kit, const APlayerController& PC, const TCHAR* Motion)
		{
			const auto* Pawn = Cast<ACallOfProModCharacter>(PC.GetPawn());
			const auto* Lens = Pawn ? Pawn->GetFirstPersonCameraComponent() : nullptr;
			const auto* View = Kit.GetFieldView();
			const auto* Arms = View ? View->GetDriver() : nullptr;
			if (!Test.TestTrue(TEXT("Moving view"), Lens && Arms && Arms->GetSingleNodeInstance() && View->GetWeapon())) return;
			Test.TestEqual(TEXT("Moving arms"), GetFNameSafe(Arms->GetSingleNodeInstance()->GetCurrentAsset()),
				FName(FString(TEXT("AS_FieldFP_")) + Motion));
			const FVector Muzzle = Lens->GetComponentTransform().InverseTransformPosition(View->GetWeapon()->GetSocketLocation(TEXT("muzzle")));
			const double Edge = FMath::Tan(FMath::DegreesToRadians(FieldTuning::HipLens * .5));
			const double Up = Muzzle.Z / Muzzle.X, Right = Muzzle.Y / Muzzle.X;
			Test.AddInfo(FString::Printf(TEXT("%s muzzle %.2f right, %.2f up, edge %.2f"), Motion, Right, Up, Edge));
			Test.TestTrue(FString(Motion) + TEXT(" keeps the weapon in view"), Muzzle.X > 0. && Up < 0. && Up > -.85 * Edge * 9. / 16. &&
				FMath::Abs(Right) < .85 * Edge);
		}

		FAutomationTestBase& Test;
		const FFieldCombat::FSteady Steady;
		const double Deadline = FPlatformTime::Seconds() + 180.;
		FVector SpawnForward = FVector::ZeroVector;
		int32 Start = 0, Step = 0, Sounds = 0;
		int32 ShotsBefore = 0, HitsBefore = 0;
		FVector ChestPoint = FVector::ZeroVector;
		TWeakObjectPtr<UFieldHealthComponent> FollowUp;
		float Next = 0.f;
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
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldTuningTest, "CallOfProMod.Equipment.FieldTuning",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldTuningTest::RunTest(const FString& Parameters)
{
	using namespace FieldTuning;
	TestEqual(TEXT("Kestrel near torso"), BulletDamage(0, 100, EZone::Torso), 56);
	TestEqual(TEXT("Kestrel near limb at 38.10 m"), BulletDamage(0, 3810, EZone::Limb), 56);
	TestEqual(TEXT("Kestrel halfway"), BulletDamage(0, 4445, EZone::Neck), 49);
	TestEqual(TEXT("Kestrel far torso at 50.80 m"), BulletDamage(0, 5080, EZone::Torso), 42);
	TestEqual(TEXT("Kestrel far limb"), BulletDamage(0, 9900, EZone::Limb), 42);
	TestEqual(TEXT("Kestrel head close, truncate once"), BulletDamage(0, 50, EZone::Head), 78);
	TestEqual(TEXT("Kestrel head far"), BulletDamage(0, 6000, EZone::Head), 58);
	for (const EZone Zone : {EZone::Head, EZone::Neck, EZone::Torso})
	{
		TestEqual(TEXT("Alder vital hit near"), BulletDamage(1, 200, Zone), 441);
		TestEqual(TEXT("Alder vital hit far"), BulletDamage(1, 9999, Zone), 441);
	}
	TestEqual(TEXT("Alder limb leaves 2 HP"), BulletDamage(1, 6000, EZone::Limb), 98);
	TestEqual(TEXT("Unarmed"), BulletDamage(Unarmed, 10, EZone::Head), 0);
	TestEqual(TEXT("Harrier close torso"), BulletDamage(2, 500, EZone::Torso), 36);
	TestEqual(TEXT("Shrike close torso"), BulletDamage(3, 500, EZone::Torso), 33);
	TestEqual(TEXT("Osprey close pellet"), BulletDamage(4, 500, EZone::Torso), 16);
	TestEqual(TEXT("Osprey distant pellet"), BulletDamage(4, 2500, EZone::Torso), 0);
	TestEqual(TEXT("Scoped Alder limb"), BulletDamage(5, 6000, EZone::Limb), 98);
	const auto& Kestrel = Spec(FieldWeapon::Kestrel);
	const auto& Alder = Spec(FieldWeapon::Alder);
	TestTrue(TEXT("Kestrel timing"), Kestrel.Interval == .085f && Kestrel.AimIn == .25f &&
		Kestrel.Reload == 2.5f && Kestrel.EmptyReload == 3.25f);
	TestTrue(TEXT("Alder timing"), Alder.AimIn == .25f && Alder.AimOut == .4f && Alder.Interval == 31.f / 30.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FClassHeadgearTest, "CallOfProMod.Equipment.ClassHeadgear",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FClassHeadgearTest::RunTest(const FString& Parameters)
{
	for (const bool bHeritage : {false, true})
	{
		const FString Outfit = bHeritage ? TEXT("SKM_FieldHeritage_") : TEXT("SKM_FieldModern_");
		auto Load = [&](const FString& Module)
		{
			const FString Name = Outfit + Module;
			return LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/ProMod/Characters/Field/%s.%s"), *Name, *Name));
		};
		const auto* Body = Load(TEXT("Body"));
		if (!TestNotNull(TEXT("Body"), Body)) return false;
		for (int32 Class = INDEX_NONE; Class <= 4; ++Class)
		{
			const TCHAR* Module = UFieldView::Headgear(bHeritage, Class);
			const auto* Mesh = Load(Module);
			if (!TestNotNull(*(Outfit + Module), Mesh)) return false;
			TestTrue(TEXT("Shared skeleton"), Mesh->GetSkeleton() == Body->GetSkeleton());
			TestEqual(TEXT("Detail levels"), Mesh->GetLODNum(), 4);
			TestEqual(TEXT("One material"), Mesh->GetMaterials().Num(), 1);
		}
		TestEqual(TEXT("Unknown class"), FString(UFieldView::Headgear(bHeritage, INDEX_NONE)), FString(TEXT("Helmet")));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldPracticeTest, "CallOfProMod.Equipment.FieldPractice",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWawaFieldPracticeTest, "CallOfProMod.Wawa.FieldPractice",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCrashFieldPracticeTest, "CallOfProMod.Crash.FieldPractice",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCrashArsenalTest, "CallOfProMod.Crash.Arsenal",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

static bool RunFieldPracticeSession(FAutomationTestBase& Test, FieldPracticeTests::ERange Level, bool bArsenal = false)
{
	if (FParse::Param(FCommandLine::Get(), TEXT("FieldScreens")) &&
		!Test.TestTrue(TEXT("Captures require a renderer"), FApp::CanEverRender())) return false;
	TArray<UPackage*> Dirty;
	FEditorFileUtils::GetDirtyWorldPackages(Dirty);
	UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!Test.TestTrue(TEXT("Save current level and stop PIE first"), !GEditor->PlayWorld && Dirty.IsEmpty() && World)) return false;
	const FString DefaultMap = UGameMapsSettings::GetGameDefaultMap();
	FString Expected = DefaultMap;
	if (Level == FieldPracticeTests::ERange::Wawa) Expected = FieldPracticeTests::WawaMap;
	if (Level == FieldPracticeTests::ERange::Crash) Expected = FieldPracticeTests::CrashMap;
	const bool bRestore = Expected != DefaultMap && World->GetPackage()->GetName() == DefaultMap;
	if (bRestore) World = UEditorLoadingAndSavingUtils::LoadMap(Expected);
	if (!Test.TestTrue(TEXT("Open the expected practice map"), World && World->GetPackage()->GetName() == Expected)) return false;

	FRequestPlaySessionParams P;
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
	if (FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio"))) P.EditorPlaySettings->EnableGameSound = true;
	P.EditorPlaySettings->SetPlayNumberOfClients(1);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 1680;
	P.EditorPlaySettings->NewWindowHeight = 1050;
	GEditor->RequestPlaySession(P);
	if (bArsenal)
	{
		ADD_LATENT_AUTOMATION_COMMAND(FieldPracticeTests::FCrashArsenal(Test));
	}
	else
	{
		ADD_LATENT_AUTOMATION_COMMAND(FieldPracticeTests::FSession(Test, Level));
	}
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	if (bRestore)
	{
		ADD_LATENT_AUTOMATION_COMMAND(FieldPracticeTests::FRestore());
	}
	return true;
}

bool FFieldPracticeTest::RunTest(const FString& Parameters)
{
	return RunFieldPracticeSession(*this, FieldPracticeTests::ERange::Training);
}

bool FWawaFieldPracticeTest::RunTest(const FString& Parameters)
{
	return RunFieldPracticeSession(*this, FieldPracticeTests::ERange::Wawa);
}

bool FCrashFieldPracticeTest::RunTest(const FString& Parameters)
{
	return RunFieldPracticeSession(*this, FieldPracticeTests::ERange::Crash);
}

bool FCrashArsenalTest::RunTest(const FString& Parameters)
{
	return RunFieldPracticeSession(*this, FieldPracticeTests::ERange::Crash, true);
}
#endif
