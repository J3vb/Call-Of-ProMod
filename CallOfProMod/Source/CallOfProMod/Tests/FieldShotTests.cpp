#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "AssetCompilingManager.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldShot.h"
#include "Equipment/FieldTuning.h"
#include "Equipment/PracticeEquipment.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"

namespace FieldShotTests
{
	// Reuse the practice capsule and actual imported collision in a clear lane above the PIE world.
	void CheckLayers(FAutomationTestBase& Test, ACharacter& Shooter, AActor& Target)
	{
		Shooter.SetActorLocation(FVector(0,0,5000));
		const FVector Eye = Shooter.GetPawnViewLocation();
		Target.SetActorLocation(Eye + FVector(5500,0,-125));
		auto Trace = [&]() { return FieldShot::Resolve(Shooter, FVector::ForwardVector); };
		const auto Direct = Trace();
		Test.TestTrue(TEXT("Direct far hit is visible in both rulesets"), Direct.Hit.GetActor() == &Target &&
			Direct.AllowsMarker(true) && Direct.AllowsMarker(false) && Direct.Damage(0) == 42);
		Test.TestFalse(TEXT("Reject empty direction"), FieldShot::Resolve(Shooter, FVector::ZeroVector).Hit.bBlockingHit);
		Test.TestFalse(TEXT("Reject scaled direction"), FieldShot::Resolve(Shooter, FVector(2,0,0)).Hit.bBlockingHit);

		auto* Step = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/ProMod/Maps/Wawa/Meshes/SM_PineStep.SM_PineStep"));
		auto* Pallets = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/ProMod/Maps/Crash/Meshes/SM_Pallets.SM_Pallets"));
		auto* Steel = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/ProMod/Maps/Wawa/Meshes/SM_SteelBin.SM_SteelBin"));
		auto* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
		auto* Cover = Shooter.GetWorld()->SpawnActor<AActor>();
		if (!Test.TestTrue(TEXT("Cover fixtures loaded"), Step && Pallets && Steel && Cube && Cover)) return;
		// Wawa does not load the pallets itself. A mesh that the editor still builds has no collision.
		TArray<UObject*> Meshes{ Step, Pallets, Steel, Cube };
		FAssetCompilingManager::Get().FinishCompilationForObjects(Meshes);
		auto Add = [&](UStaticMesh* Mesh, FVector Offset)
		{
			auto* Part = NewObject<UStaticMeshComponent>(Cover, NAME_None, RF_Transient);
			Part->SetStaticMesh(Mesh);
			Part->SetCanEverAffectNavigation(false);
			Part->SetGenerateOverlapEvents(false);
			Part->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			Part->SetCollisionResponseToAllChannels(ECR_Block);
			Part->SetWorldLocation(Eye + Offset);
			Part->RegisterComponent();
			return Part;
		};
		auto* Front = Add(Step, FVector(250,0,-55));
		const auto LongShot = Trace();
		Test.TestTrue(TEXT("Pine step retains distance from eye for falloff"), LongShot.ThroughCover() &&
			LongShot.Hit.GetActor() == &Target && LongShot.Hit.Distance > 5400.f && LongShot.Damage(0) == 21);
		Front->SetStaticMesh(Pallets);
		const auto Through = Trace();
		Test.TestTrue(TEXT("Crash pallets reduce and cap damage"), Through.ThroughCover() &&
			Through.Hit.GetActor() == &Target && Through.Damage(1) == 80 && Through.Damage(FieldTuning::Unarmed) == 0);
		Front->SetWorldScale3D(FVector(2,1,1));
		Test.TestFalse(TEXT("Deep wood blocks"), Trace().Hit.bBlockingHit);
		Front->SetWorldScale3D(FVector::OneVector);
		Front->SetStaticMesh(Steel);
		const auto Blocked = Trace();
		Test.TestTrue(TEXT("Steel blocks and gives no feedback"), Blocked.Contact.GetComponent() == Front &&
			!Blocked.AllowsMarker(false) && !Blocked.AllowsMarker(true) && Blocked.Damage(1) == 0);
		Front->SetStaticMesh(Pallets);
		auto* Second = Add(Step, FVector(500,0,-55));
		Test.TestFalse(TEXT("Two wooden components on the same actor block"), Trace().Hit.bBlockingHit);
		Second->SetStaticMesh(Cube);
		Second->SetWorldLocation(Eye + FVector(250,0,0));
		Test.TestFalse(TEXT("An opaque layer inside wood blocks"), Trace().Hit.bBlockingHit);
		if (Through.Hit.GetComponent())
		{
			Test.TestFalse(TEXT("Receiver rejects stale hit after lane closes"),
				FieldShot::Revalidate(Shooter, *Through.Hit.GetComponent(), Through.Hit.ImpactPoint, 21.f));
		}
		Second->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Target.SetActorLocation(Eye + FVector(10100,0,-125));
		Test.TestFalse(TEXT("Wood does not reset the range budget"), Trace().Hit.bBlockingHit);
		Target.SetActorLocation(Eye + FVector(300,0,-125));
		Test.TestFalse(TEXT("No exit before an embedded capsule"), Trace().Hit.bBlockingHit);
	}

	class FSession final : public IAutomationLatentCommand
	{
	public:
		explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Wawa cover test timed out at step %d"), Step));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			auto* Shooter = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
			auto* HUD = PC ? Cast<AProModHUD>(PC->GetHUD()) : nullptr;
			if (!HUD || !Shooter || !Shooter->HasActorBegunPlay() || World->GetTimeSeconds() < Next) return false;
			auto* Kit = PC->FindComponentByClass<UPracticeEquipment>();
			if (!Test.TestTrue(TEXT("Practice controls active"), Kit && Kit->IsFieldRange())) return true;
			auto Tap = [PC](FKey Key)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
			};
			if (Step == 0)
			{
				if (HUD->GetPage() == ProMod::EFrontPage::Home) Tap(EKeys::Enter);
				if (HUD->GetPage() != ProMod::EFrontPage::Play) return false;
				Kit->Equip(0);
				for (TActorIterator<AActor> It(World); It; ++It)
				{
					if (It->ActorHasTag(TEXT("FieldTarget")) && It->GetActorLocation().Equals(FVector(-250,-1090,0), 5.))
						Target = *It;
				}
				if (!Test.TestNotNull(TEXT("South range target"), Target.Get())) return true;
				// Place a real target just behind the existing PineCrate in this PIE copy.
				Shooter->GetCharacterMovement()->DisableMovement();
				Shooter->SetActorLocation(FVector(-760,-809,99));
				Target->SetActorLocation(FVector(-250,-809,0));
				PC->SetControlRotation((FVector(-250,-809,105) - Shooter->GetPawnViewLocation()).Rotation());
				Next = World->GetTimeSeconds() + .8;
				++Step;
				return false;
			}
			auto* Health = Target.IsValid() ? Target->FindComponentByClass<UFieldHealthComponent>() : nullptr;
			if (!Test.TestNotNull(TEXT("Practice receiver"), Health)) return true;
			const auto& Combat = Kit->GetCombat();
			if (Step == 1)
			{
				const FVector Direction = PC->GetControlRotation().Vector();
				const auto Shot = FieldShot::Resolve(*Shooter, Direction);
				const auto* First = Cast<UStaticMeshComponent>(Shot.Contact.GetComponent());
				if (!Test.TestTrue(TEXT("Existing Wawa crate between eye and target"), First &&
					First->GetStaticMesh() && First->GetStaticMesh()->GetFName() == TEXT("SM_PineCrate") &&
					Shot.Hit.GetActor() == Target.Get() && Shot.ThroughCover())) return true;
				Test.TestTrue(TEXT("Only Standard shows the covered hit"), Shot.AllowsMarker(false) && !Shot.AllowsMarker(true));
				Test.TestEqual(TEXT("Reduced Kestrel torso hit"), Shot.Damage(0), 28);
				UGameplayStatics::ApplyPointDamage(Target.Get(), 56, Direction, Shot.Hit, PC, Shooter, nullptr);
				Test.TestEqual(TEXT("Receiver rejects unattenuated hit"), Health->GetHealth(), 100.f);
				Tap(HUD->GetDesktopControls().KeyForAction(EKeys::LeftMouseButton));
				++Step;
				return Test.HasAnyErrors();
			}
			if (Combat.ShotCount == 0) return false;
			Test.TestTrue(TEXT("Single practice shot charges one round and confirms one reduced hit"),
				Combat.ShotCount == 1 && Combat.Ammo == 29 && Combat.HitCount == 1 &&
				Combat.HitFeedback > 0.f && Health->GetHealth() == 72.f);
			CheckLayers(Test, *Shooter, *Target.Get());
			return true;
		}

	private:
		FAutomationTestBase& Test;
		const FFieldCombat::FSteady Steady;
		const double Deadline = FPlatformTime::Seconds() + 90.;
		double Next = 0.;
		int32 Step = 0;
		TWeakObjectPtr<AActor> Target;
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldShotTest, "CallOfProMod.Equipment.FieldShot",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldShotTest::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa.Lvl_Wawa");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
	P.EditorPlaySettings->SetPlayNumberOfClients(1);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(FieldShotTests::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
