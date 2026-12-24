#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldMelee.h"
#include "Equipment/FieldSmoke.h"
#include "Equipment/FieldView.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "InputKeyEventArgs.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PlayInEditorDataTypes.h"
#include "Scalability.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"
#include "UnrealClient.h"

namespace SmokeMeleeTests
{
void Tap(APlayerController* PC, FKey Key)
{
	if (const auto* HUD = Cast<AProModHUD>(PC->GetHUD())) Key = HUD->GetDesktopControls().KeyForAction(Key);
	PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
	PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
}

template<class T>
T* Part(APlayerController* PC)
{
	return PC && PC->GetPawn() ? PC->GetPawn()->FindComponentByClass<T>() : nullptr;
}

const AFieldGrenade* Smoke(UWorld* World)
{
	const AFieldGrenade* Found = nullptr;
	for (TActorIterator<AFieldGrenade> It(World); It; ++It) if (It->IsSmoke()) Found = *It;
	return Found;
}

/** The drawn cloud, only if its material knows every puff. */
UStaticMeshComponent* FindHaze(UWorld* World)
{
	const AFieldGrenade* Can = Smoke(World);
	if (!Can) return nullptr;
	TArray<UStaticMeshComponent*> Meshes;
	Can->GetComponents(Meshes);
	const FMaterialParameterInfo Last(*FString::Printf(TEXT("Puff%d"), FieldSmoke::PuffCount - 1));
	for (auto* Mesh : Meshes)
	{
		const auto* Look = Cast<UMaterialInstanceDynamic>(Mesh->GetMaterial(0));
		FLinearColor Value;
		if (Look && Look->Parent && Look->Parent->GetOutermost()->GetName() == FieldSmoke::MaterialPackage &&
			Look->Parent->GetVectorParameterValue(Last, Value)) return Mesh;
	}
	return nullptr;
}

struct FPatch
{
	double Mean[3] = {};
	double Contrast = 0.;

	/** Area in percent of the picture. */
	void Read(const TArray<FColor>& Pixels, FIntPoint Size, FIntRect Area)
	{
		*this = {};
		double Light = 0., Square = 0.;
		int32 Count = 0;
		for (int32 Y = Size.Y * Area.Min.Y / 100; Y < Size.Y * Area.Max.Y / 100; ++Y)
		{
			for (int32 X = Size.X * Area.Min.X / 100; X < Size.X * Area.Max.X / 100; ++X, ++Count)
			{
				const FColor& Pixel = Pixels[Y * Size.X + X];
				Mean[0] += Pixel.R;
				Mean[1] += Pixel.G;
				Mean[2] += Pixel.B;
				const double Value = (Pixel.R + Pixel.G + Pixel.B) / 3.;
				Light += Value;
				Square += Value * Value;
			}
		}
		if (!Count) return;
		for (double& Value : Mean) Value /= Count;
		Contrast = FMath::Sqrt(FMath::Max(0., Square / Count - FMath::Square(Light / Count)));
	}
	double Difference(const FPatch& Other) const
	{
		double Largest = 0.;
		for (int32 I = 0; I < 3; ++I) Largest = FMath::Max(Largest, FMath::Abs(Mean[I] - Other.Mean[I]));
		return Largest;
	}
};

struct FPicture
{
	FString Name;
	// The strip where the opponent stands, beside the crosshair, and the player's own weapon.
	FPatch Opponent;
	FPatch Weapon;
};

/** The left hand of the other player from the weapon and whether it shows the knife, as this client sees it. */
bool FindHand(const APlayerController* Viewer, FVector& Out, float& Swing, bool& bKnife)
{
	for (TActorIterator<APawn> It(Viewer->GetWorld()); It; ++It)
	{
		const auto* Combat = It->FindComponentByClass<USearchDestroyCombat>();
		if (!Combat || It->IsLocallyControlled() || !It->GetPlayerState()) continue;
		Swing = Combat->GetSwing();
		TInlineComponentArray<UFieldPoseDriver*> Drivers(*It);
		// The hidden pose source behind the body does not count.
		Drivers.RemoveAll([](const UFieldPoseDriver* Driver) { return Driver->ComponentHasTag(TEXT("Take")); });
		const auto* Body = Drivers.IsEmpty() ? nullptr : Drivers[0];
		// The body turns into the slash, so the place in the world says little about the hand.
		if (Body) Out = Body->GetSocketTransform(TEXT("weapon_r")).InverseTransformPosition(Body->GetSocketLocation(TEXT("hand_l")));
		bKnife = false;
		for (const auto* Part : TInlineComponentArray<UStaticMeshComponent*>(*It))
		{
			bKnife |= Part->GetAttachParent() == Body && Part->GetAttachSocketName() == TEXT("hand_l") && Part->IsVisible();
		}
		return Body || !FApp::CanEverRender();
	}
	return false;
}

class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("SmokeScreens"));
	const Scalability::FQualityLevels Quality = Scalability::GetQualityLevels();
	double Deadline = FPlatformTime::Seconds() + 120.;
	double Next = 0.;
	int32 Step = 0;
	int32 Level = 0;
	bool bLevelSet = false;
	bool bPlaced = false;
	bool bMeleeShown = false;
	bool bSlashSeen = false;
	bool bHitMarked = false;
	bool bKillMarked = false;
	float LastSwing = 0.f;
	TArray<FPicture> Views;
	FPicture Seen;
	bool bSeen = false;
	FVector Spot = FVector::ZeroVector;
	FVector RestHand = FVector::ZeroVector;
	double Farthest = 0.;
	FString Pending;
	FDateTime Previous;

	// Arm the request during this client's draw only, as in the combat view test.
	void Capture(APlayerController* PC, const FString& Name)
	{
		UGameViewportClient* Game = PC->GetWorld()->GetGameViewport();
		if (!Test.TestTrue(TEXT("Client viewport ready"), Game && Game->Viewport &&
			!FScreenshotRequest::IsScreenshotRequested())) return;
		Pending = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("SmokeMelee") / Name);
		auto& Files = IFileManager::Get();
		Files.MakeDirectory(*FPaths::GetPath(Pending), true);
		Previous = Files.GetTimeStamp(*Pending);
		bSeen = false;
		Seen.Name = Name;
		const FDelegateHandle Handle = UGameViewportClient::OnViewportRendered().AddLambda([this, Game](FViewport* Viewport)
		{
			if (Viewport != Game->Viewport) return;
			TArray<FColor> Pixels;
			const FIntPoint Size = Viewport->GetSizeXY();
			bSeen = Viewport->ReadPixels(Pixels) && Size.X > 0 && Pixels.Num() == Size.X * Size.Y;
			if (bSeen)
			{
				Seen.Opponent.Read(Pixels, Size, FIntRect(44, 56, 54, 72));
				Seen.Weapon.Read(Pixels, Size, FIntRect(70, 68, 84, 80));
			}
			FScreenshotRequest::RequestScreenshot(Pending, false, false);
		});
		Game->Viewport->Draw(false);
		UGameViewportClient::OnViewportRendered().Remove(Handle);
		Test.TestTrue(TEXT("Read the picture"), bSeen);
	}

	/** The same view with and without the drawn cloud, in turns. Reading waits for the graphics card. */
	void Measure(APlayerController* PC, const TCHAR* Name)
	{
		UWorld* World = PC->GetWorld();
		FViewport* Viewport = World->GetGameViewport()->Viewport;
		UStaticMeshComponent* Haze = FindHaze(World);
		if (!Test.TestNotNull(TEXT("A cloud to measure"), Haze)) return;
		TArray<double> Times[2];
		TArray<FColor> Pixels;
		for (int32 Block = 0; Block < 8; ++Block)
		{
			const int32 Shown = Block % 2;
			Haze->SetVisibility(Shown == 1);
			World->SendAllEndOfFrameUpdates();
			for (int32 I = -3; I < 10; ++I)
			{
				const double Start = FPlatformTime::Seconds();
				Viewport->Draw(false);
				Viewport->ReadPixels(Pixels);
				if (I >= 0) Times[Shown].Add((FPlatformTime::Seconds() - Start) * 1000.);
			}
		}
		for (auto& List : Times) List.Sort();
		const double Without = Times[0][Times[0].Num() / 2], With = Times[1][Times[1].Num() / 2];
		Test.AddInfo(FString::Printf(TEXT("%s: %.2f ms per frame with smoke, %.2f without, at %d x %d"), Name,
			With, Without, Viewport->GetSizeXY().X, Viewport->GetSizeXY().Y));
	}

	/** The pictures decide, not the state of a component. */
	void CompareViews(const FPicture& Clear)
	{
		Test.TestTrue(TEXT("The opponent stands out without smoke"), Clear.Opponent.Contrast > 10.);
		for (const FPicture& View : Views)
		{
			const bool bInside = View.Name == TEXT("Inside.png");
			Test.AddInfo(FString::Printf(TEXT("%s: opponent contrast %.1f, clear %.1f, colour %.0f %.0f %.0f, weapon contrast %.1f, clear %.1f"),
				*View.Name, View.Opponent.Contrast, Clear.Opponent.Contrast, View.Opponent.Mean[0], View.Opponent.Mean[1],
				View.Opponent.Mean[2], View.Weapon.Contrast, Clear.Weapon.Contrast));
			Test.TestTrue(FString::Printf(TEXT("%s hides the opponent"), *View.Name), View.Opponent.Contrast < Clear.Opponent.Contrast * .35);
			if (bInside) continue;
			// The lumps move between the pictures, so the same view differs a little.
			Test.TestTrue(FString::Printf(TEXT("%s looks like Low"), *View.Name), View.Opponent.Difference(Views[0].Opponent) < 35.);
			Test.TestTrue(FString::Printf(TEXT("%s keeps the own weapon clear"), *View.Name),
				View.Weapon.Contrast > Clear.Weapon.Contrast * .5);
		}
	}

public:
	explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}
	virtual ~FSession() override
	{
		if (bScreens) Scalability::SetQualityLevels(Quality);
	}

	virtual bool Update() override
	{
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Smoke and melee duel timed out at step %d, left hand at most %.0f cm off the weapon"), Step, Farthest));
			return true;
		}
		if (!Pending.IsEmpty())
		{
			auto& Files = IFileManager::Get();
			if (FScreenshotRequest::IsScreenshotRequested() || Files.GetTimeStamp(*Pending) == Previous ||
				Files.FileSize(*Pending) < 3000) return false;
			Pending.Reset();
		}
		UWorld* Server = nullptr;
		APlayerController* Client[2] = {};
		APlayerController* Owner[2] = {};
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
			if (World->GetNetMode() == NM_DedicatedServer) Server = World;
			if (World->GetNetMode() != NM_Client) continue;
			auto* PC = World->GetFirstPlayerController();
			const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && (PS->Slot == 1 || PS->Slot == 6)) Client[PS->Slot == 1 ? 0 : 1] = PC;
		}
		if (!Server || !Client[0] || !Client[1] || Server->GetTimeSeconds() < Next) return false;
		for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
		{
			auto* PC = It->Get();
			const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && (PS->Slot == 1 || PS->Slot == 6)) Owner[PS->Slot == 1 ? 0 : 1] = PC;
		}
		const auto* State = Server->GetGameState<ASearchDestroyGameState>();
		if (!State || !Owner[0] || !Owner[1]) return false;
		const double Now = Server->GetTimeSeconds();
		UWorld* const Worlds[] = { Server, Client[0]->GetWorld(), Client[1]->GetWorld() };
		auto* Attacker = Client[0]->GetPlayerState<ASearchDestroyPlayerState>();
		auto* Victim = Client[1]->GetPlayerState<ASearchDestroyPlayerState>();
		const auto Place = [&](int32 I, const FVector& At, const FRotator& Look)
		{
			APawn* Pawn = Owner[I]->GetPawn();
			Test.TestTrue(TEXT("Open Wawa floor"), Pawn->TeleportTo(At, FRotator(0, Look.Yaw, 0)));
			Owner[I]->SetControlRotation(Look);
			Owner[I]->ClientSetLocation(Pawn->GetActorLocation(), Look);
			Client[I]->SetControlRotation(Look);
		};
		if (Step > 2 && Step < 10)
		{
			for (int32 I = 0; I < 2; ++I) if (!Owner[I]->GetPawn() || !Client[I]->GetPawn()) return false;
		}
		if (const auto* Combat = Part<USearchDestroyCombat>(Client[0]))
		{
			bHitMarked |= Combat->GetHitFeedback() > 0.f;
			bKillMarked |= Combat->IsHitKill();
		}
		switch (Step)
		{
		case 0:
			if (!Attacker->CanSelectClass(0) || !Victim->CanSelectClass(0)) return false;
			if (!Test.TestTrue(TEXT("ProMod duel"), State->Mode == EFieldMode::Duel && State->bProMod)) return true;
			for (auto* World : Worlds) World->GetWorldSettings()->MaxUndilatedFrameTime = .05f;
			// Let both menus send the saved choice of this PC first.
			Next = Now + .5;
			break;
		case 1:
			Attacker->RequestSpecial(true);
			Victim->RequestSpecial(false);
			Attacker->RequestClass(0);
			Victim->RequestClass(0);
			break;
		case 2:
			for (int32 I = 0; I < 2; ++I)
			{
				const auto* HUD = Cast<AProModHUD>(Client[I]->GetHUD());
				if (!Owner[I]->GetPawn() || !Part<UFieldGrenadeComponent>(Client[I]) || !HUD || HUD->GetPage() != ProMod::EFrontPage::Play ||
					Client[I]->GetWorld()->GetGameState<ASearchDestroyGameState>()->Snapshot().Phase != ProMod::EMatchPhase::Live) return false;
			}
			// This line is free of cover over the whole yard.
			Place(0, FVector(-700, -345, 105), FRotator(-80, 0, 0));
			Place(1, FVector(300, -345, 105), FRotator(0, 180, 0));
			Next = Now + (bScreens ? 2. : .8);
			break;
		case 3:
		{
			const auto* Mine = Part<UFieldGrenadeComponent>(Client[0]);
			const auto* Other = Part<UFieldGrenadeComponent>(Client[1]);
			Test.TestTrue(TEXT("The choice reaches the new life"), Mine->CarriesSmoke() && !Other->CarriesSmoke() &&
				Mine->GetFlashCount() == 1 && Other->GetFlashCount() == 1 && Mine->GetFragCount() == 1);
			Tap(Client[0], EKeys::Five);
			Tap(Client[0], EKeys::Five);
			break;
		}
		case 4:
		{
			FVector Origin[3];
			double Age[3];
			for (int32 I = 0; I < 3; ++I)
			{
				const auto* Can = Smoke(Worlds[I]);
				if (!Can || !Can->GetCloud(Origin[I], Age[I]) || Age[I] < FieldSmoke::GrowSeconds + .2) return false;
			}
			int32 Count = 0;
			for (TActorIterator<AFieldGrenade> It(Server); It; ++It) ++Count;
			Test.TestEqual(TEXT("One smoke per life"), Count, 1);
			Test.TestEqual(TEXT("The charge is gone"), Part<UFieldGrenadeComponent>(Client[0])->GetFlashCount(), 0);
			FieldSmoke::Pierce(*Server, Origin[0] + FVector(0, -700, 100), Origin[0] + FVector(0, 700, 100));
			FieldSmoke::Blow(*Server, Origin[0] + FVector(0, 0, 20));
			FieldSmoke::FGaps Gaps;
			Smoke(Server)->GetGaps(Gaps);
			Test.TestTrue(TEXT("ProMod smoke never opens"), Gaps.IsEmpty());
			for (int32 I = 0; I < 3; ++I)
			{
				Test.TestTrue(TEXT("Same cloud in every world"), Origin[I].Equals(Origin[0], .01) && FMath::Abs(Age[I] - Age[0]) < .25);
				const FVector Side(0, 700, 100);
				Test.TestTrue(TEXT("Smoke blocks the view through the middle"),
					FieldSmoke::Hides(*Worlds[I], Origin[0] - Side, Origin[0] + FVector(0, 700, 100)));
				Test.TestFalse(TEXT("The view beside the cloud stays free"),
					FieldSmoke::Hides(*Worlds[I], Origin[0] + FVector(700, -700, 100), Origin[0] + FVector(700, 700, 100)));
			}
			if (FApp::CanEverRender())
			{
				for (int32 I = 1; I < 3; ++I)
				{
					const UStaticMeshComponent* Haze = FindHaze(Worlds[I]);
					Test.TestTrue(TEXT("Every client draws the full cloud"), Haze && Haze->IsRegistered() && Haze->IsVisible() &&
						Haze->GetComponentScale().Equals(FVector(FieldSmoke::CubeScale), .01) && Haze->Bounds.SphereRadius > 400.);
				}
			}
			Test.AddInfo(FString::Printf(TEXT("Cloud opened at %s"), *Origin[0].ToCompactString()));
			Level = 0;
			bLevelSet = false;
			if (bScreens)
			{
				// Look from outside at an opponent in the middle of the cloud.
				Spot = Origin[0];
				Place(0, FVector(Spot.X - 50, -345, 105), FRotator::ZeroRotator);
				Place(1, FVector(Spot.X + 650, -345, 105), FRotator(0, 180, 0));
			}
			break;
		}
		case 5:
			if (bScreens && Level < 6)
			{
				FVector Origin;
				double Age;
				const auto* Can = Smoke(Client[1]->GetWorld());
				if (!Test.TestTrue(TEXT("The cloud lasts for all pictures"), Can && Can->GetCloud(Origin, Age) &&
					Age < FieldSmoke::Seconds - FieldSmoke::FadeSeconds)) return true;
				if (!bLevelSet)
				{
					bLevelSet = true;
					Next = Now + .5;
					if (Level < 4)
					{
						// The same view on Low, Medium, High and Epic.
						Scalability::FQualityLevels Levels;
						Levels.SetFromSingleQualityLevel(Level);
						Scalability::SetQualityLevels(Levels, true);
					}
					// Then the whole cloud from 15 m, and the view from within.
					else Place(1, FVector(Spot.X + (Level == 4 ? FMath::Min(1500., 1150. - Spot.X) : 150.), -345, 105), FRotator(0, 180, 0));
					return false;
				}
				const FString Name = Level < 4 ? FString::Printf(TEXT("Smoke%d.png"), Level) : Level == 4 ? TEXT("Wide.png") : TEXT("Inside.png");
				if (Level == 3 || Level == 5) Measure(Client[1], *Name);
				Capture(Client[1], Name);
				if (Level != 4) Views.Add(Seen);
				else Test.AddInfo(FString::Printf(TEXT("Wide.png from %.1f m"), (Client[1]->GetPawn()->GetActorLocation() - Spot).Size2D() / 100.));
				++Level;
				bLevelSet = false;
				return Test.HasAnyErrors();
			}
			break;
		case 6:
			for (auto* World : Worlds) if (Smoke(World)) return false;
			if (bScreens && !bPlaced)
			{
				// The first view again, now without smoke.
				bPlaced = true;
				Place(1, FVector(Spot.X + 650, -345, 105), FRotator(0, 180, 0));
				Next = Now + .6;
				return false;
			}
			if (bScreens)
			{
				Capture(Client[1], TEXT("Clear.png"));
				CompareViews(Seen);
			}
			// The attacker from the side, left of the viewer's own weapon.
			Place(0, FVector(-300, -345, 105), FRotator(-8, 90, 0));
			Place(1, FVector(-20, -345, 105), FRotator(-6, -162, 0));
			Next = Now + .6;
			break;
		case 7:
		{
			float Swing = 0.f;
			bool bKnife = false;
			if (!FindHand(Client[1], RestHand, Swing, bKnife)) return false;
			Test.TestFalse(TEXT("No knife before the attack"), bKnife);
			Test.TestEqual(TEXT("At rest before the attack"), Swing, 0.f);
			Tap(Client[0], EKeys::V);
			break;
		}
		case 8:
		{
			// Wait for the full stretch on the screen of the opponent.
			FVector Hand = RestHand;
			float Swing = 0.f;
			bool bKnife = false;
			if (!FindHand(Client[1], Hand, Swing, bKnife)) return false;
			if (bSlashSeen)
			{
				// A second picture at the end of the slash. Attack again when the first picture took too long.
				const bool bEnds = Swing < LastSwing && Swing < .75f && Swing > .4f;
				LastSwing = Swing;
				if (Swing == 0.f) Tap(Client[0], EKeys::V);
				if (!bEnds) return false;
				Capture(Client[1], TEXT("MeleeEnd.png"));
			}
			else
			{
				if (Swing < .85f) return false;
				const double Travel = FVector::Dist(Hand, RestHand);
				Farthest = FMath::Max(Farthest, Travel);
				if (FApp::CanEverRender() && Travel < 20.) return false;
				Test.AddInfo(FString::Printf(TEXT("The opponent sees the left hand leave the weapon by %.0f cm"), Travel));
				if (FApp::CanEverRender()) Test.TestTrue(TEXT("The opponent sees the knife"), bKnife);
				Test.TestEqual(TEXT("Nothing happens out of reach"), Part<UFieldHealthComponent>(Owner[1])->GetHealth(), 100.f);
				Test.TestTrue(TEXT("Everybody knows about the attack"), Part<USearchDestroyCombat>(Owner[0])->IsStriking());
				if (bScreens)
				{
					bSlashSeen = true;
					Capture(Client[1], TEXT("MeleeSeen.png"));
					return Test.HasAnyErrors();
				}
			}
			Place(0, FVector(-300, -345, 105), FRotator(-8, 0, 0));
			Place(1, FVector(-190, -345, 105), FRotator(0, 180, 0));
			Tap(Client[0], EKeys::V);
			Tap(Client[0], EKeys::LeftMouseButton);
			Next = Now + .25;
			break;
		}
		case 9:
			Test.TestEqual(TEXT("No second attack or shot before the first is over"),
				Part<UFieldHealthComponent>(Owner[1])->GetHealth(), 100.f);
			Next = Now + 1.;
			break;
		case 10:
			Tap(Client[0], EKeys::V);
			Next = Now + .18;
			break;
		default:
			if (bScreens && !bMeleeShown)
			{
				bMeleeShown = true;
				Capture(Client[0], TEXT("Melee.png"));
				return Test.HasAnyErrors();
			}
			if (Attacker->Kills != 1 || Victim->Deaths != 1) return false;
			Test.TestTrue(TEXT("One attack within reach kills and scores"), State->Snapshot().BlueScore == 1 &&
				State->Snapshot().OrangeScore == 0);
			if (!bHitMarked) return false;
			Test.TestFalse(TEXT("ProMod does not mark a kill differently from a hit"), bKillMarked);
			Test.TestTrue(TEXT("The kill list names the knife"), State->Kills.Num() == 1 &&
				State->Kills[0].Cause == FFieldKill::Knife && State->Kills[0].KillerSlot == Attacker->Slot);
			Test.AddInfo(TEXT("Dedicated Wawa ProMod duel: smoke choice, shared cloud, reach, pace and kill of the knife"));
			return true;
		}
		++Step;
		Deadline = FPlatformTime::Seconds() + 45.;
		return Test.HasAnyErrors();
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSmokeMeleeTest, "CallOfProMod.Field.SmokeMelee",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSmokeMeleeTest::RunTest(const FString& Parameters)
{
	using namespace FieldSmoke;
	const FVector Origin(100, 200, 300);
	const FVector Left = Origin + FVector(0, -900, 120), Right = Origin + FVector(0, 900, 120);
	TestTrue(TEXT("A grown cloud is opaque and the same in both directions"), Depth(Origin, 5., Left, Right) > 5.f &&
		FMath::IsNearlyEqual(Depth(Origin, 5., Left, Right), Depth(Origin, 5., Right, Left), .001f));
	TestTrue(TEXT("Two halves add up to the whole view"), FMath::IsNearlyEqual(Depth(Origin, 5., Left, Right),
		Depth(Origin, 5., Left, Origin + FVector(0, 40, 120)) + Depth(Origin, 5., Origin + FVector(0, 40, 120), Right), .001f));
	TestTrue(TEXT("Nothing before the start, after the end, above or in front"), Depth(Origin, 0., Left, Right) == 0.f &&
		Depth(Origin, Seconds, Left, Right) == 0.f &&
		Depth(Origin, 5., Left + FVector(0, 0, 600), Right + FVector(0, 0, 600)) == 0.f &&
		Depth(Origin, 5., Left, Left + FVector(0, 200, 0)) == 0.f && Depth(Origin, 5., Left, Left) == 0.f);
	TestTrue(TEXT("The cloud grows, stays and fades"), Growth(.3) < Growth(1.) && Growth(GrowSeconds) == 1.f && Density(5.) == 1.f &&
		Density(Seconds - 1.) < 1.f && Density(Seconds - 1.) > 0.f && Density(Seconds) == 0.f);

	bool bFits = true;
	for (int32 I = 0; I < PuffCount; ++I) bFits &= (Puff(I).Offset - Middle).GetAbsMax() + Puff(I).Radius * Swell < 50. * CubeScale;
	TestTrue(TEXT("The drawn cube holds the whole cloud"), bFits);

	FVector Rays[5];
	FieldMelee::Directions(FVector::ForwardVector, Rays);
	bool bNarrow = Rays[0] == FVector::ForwardVector;
	for (const FVector& Ray : Rays) bNarrow &= Ray.IsNormalized() && Ray.X > .99;
	TestTrue(TEXT("A knife attack is a narrow bundle"), bNarrow);
	TestTrue(TEXT("The swing starts and ends at rest"), FieldMelee::Swing(0.) == 0.f && FieldMelee::Swing(.13) > .95f &&
		FieldMelee::Swing(.6) == 0.f && FieldMelee::Swing(FieldMelee::Seconds) == 0.f);

	TestTrue(TEXT("The chest winds up, follows the slash and returns"), FieldMelee::Turn(0.) == 0.f && FieldMelee::Turn(.05) < -.95f &&
		FieldMelee::Turn(.27) > .95f && FMath::IsNearlyZero(FieldMelee::Turn(.5), .001f));

	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("SmokeScreens"));
	if (bScreens && !TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa.Lvl_Wawa");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(2);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17967);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = bScreens ? 1280 : 640;
	P.EditorPlaySettings->NewWindowHeight = bScreens ? 720 : 360;
	P.AdditionalUrlOptions = TEXT("?ProModMode=DM?MaxPlayers=2?ProModRules=1");
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(SmokeMeleeTests::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
