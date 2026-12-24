#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Effects/Breaking/FieldBreakables.h"
#include "Effects/Breaking/FieldFragments.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldShot.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyGameMode.h"
#include "Misc/PackageName.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"

namespace BreakingTests
{
	/** A level shot through the middle of a pane, from this side. */
	FHitResult Through(const UWorld& World, const FVector& Eye, const FVector& Direction, const AActor* Shooter = nullptr)
	{
		FHitResult Hit;
		World.LineTraceSingleByChannel(Hit, Eye, Eye + Direction * 10000., ECC_Visibility, FCollisionQueryParams(NAME_None, false, Shooter));
		return Hit;
	}

	bool IsClear(const UWorld& World, const FVector& From, const FVector& To, const AActor* Shooter = nullptr)
	{
		return !World.LineTraceTestByChannel(From, To, ECC_Visibility, FCollisionQueryParams(NAME_None, false, Shooter));
	}

	/** The host breaks things in every way, and the client has to show the same. */
	class FMatch final : public IAutomationLatentCommand
	{
		FAutomationTestBase& Test;
		double Deadline = FPlatformTime::Seconds() + 150.;
		double Next = 0.;
		int32 Step = 0;
		int32 Prop = INDEX_NONE;
		FVector Start = FVector::ZeroVector;

		bool Same(const AFieldBreakables& Host, const AFieldBreakables& Client) const
		{
			if (Host.GetItems().Num() != Client.GetItems().Num()) return false;
			for (int32 I = 0; I < Host.GetItems().Num(); ++I)
			{
				if (Host.GetItems()[I].Stage != Client.GetItems()[I].Stage) return false;
			}
			return true;
		}

		void CheckProp(const AFieldBreakables& Things, const TCHAR* Who, bool bWhole)
		{
			const auto* Crate = Things.GetProp(Prop);
			if (!Test.TestNotNull(TEXT("The crate"), Crate)) return;
			Test.TestEqual(FString::Printf(TEXT("%s sees the crate"), Who), !Crate->IsHidden(), bWhole);
			Test.TestEqual(FString::Printf(TEXT("%s can be stopped by the crate"), Who), Crate->GetActorEnableCollision(), bWhole);
		}

	public:
		explicit FMatch(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Breaking timed out at step %d"), Step));
				return true;
			}
			if (FPlatformTime::Seconds() < Next) return false;
			AFieldBreakables* Host = nullptr;
			AFieldBreakables* Client = nullptr;
			for (const auto& Context : GEditor->GetWorldContexts())
			{
				UWorld* World = Context.World();
				if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
				if (auto* Things = AFieldBreakables::Find(World)) (Things->HasAuthority() ? Host : Client) = Things;
			}
			if (!Host || !Client || !Client->HasActorBegunPlay() || Client->GetItems().IsEmpty()) return false;
			UWorld* World = Host->GetWorld();
			auto* PC = World->GetFirstPlayerController();
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (!Pawn) return false;
			const auto Panes = FieldBreaking::Panes(*World);
			auto* Pieces = Client->GetWorld()->GetSubsystem<UFieldFragments>();
			switch (Step)
			{
			case 0:
			{
				Test.TestTrue(TEXT("Crash has windows"), Panes.Num() > 50 && Host->CountPanes() == Panes.Num());
				Test.TestTrue(TEXT("Crash has small crates"), Host->CountProps() > 10);
				Test.TestEqual(TEXT("The same things on both sides"), Client->CountProps(), Host->CountProps());
				AFieldBreakables::Restore(World);
				// A real shot from a place that looks through a window.
				int32 Pane = INDEX_NONE;
				FVector Eye, Direction;
				for (int32 I = 0; I < Panes.Num() && Pane == INDEX_NONE; ++I)
				{
					for (const double Side : { 1., -1. })
					{
						Eye = Panes[I].Middle + Panes[I].Normal() * Side * 150.;
						if (!IsClear(*World, Eye, Panes[I].Middle - Panes[I].Normal() * Side * 60.)) continue;
						Pane = I;
						Direction = -Panes[I].Normal() * Side;
						break;
					}
				}
				if (!Test.TestTrue(TEXT("A window with a view"), Pane != INDEX_NONE)) return true;
				Start = Pawn->GetActorLocation();
				Pawn->SetActorLocation(Eye + Pawn->GetActorLocation() - Pawn->GetPawnViewLocation(), false, nullptr, ETeleportType::TeleportPhysics);
				const FHitResult Before = Through(*World, Eye, Direction, Pawn);
				TArray<FieldShot::FResult, TInlineAllocator<8>> Shots;
				FieldShot::Fire(*Pawn, Direction, 0, Shots);
				Test.TestEqual(TEXT("The first bullet cracks the glass"), int32(Host->GetItems()[Pane].Stage), 1);
				Test.TestTrue(TEXT("Glass does not stop a bullet"), Shots.Num() == 1 &&
					FVector::Dist(Shots[0].Contact.ImpactPoint, Before.ImpactPoint) < 1.);
				FieldShot::Fire(*Pawn, Direction, 0, Shots);
				Test.TestEqual(TEXT("The second one breaks it"), int32(Host->GetItems()[Pane].Stage), 2);
				Test.TestTrue(TEXT("Glass never collides"), IsClear(*World, Eye, Panes[Pane].Middle + Direction * 20., Pawn));
				// Somebody climbs through another window.
				const int32 Other = Panes.Num() - 1;
				Pawn->SetActorLocation(Panes[Other].Middle, false, nullptr, ETeleportType::TeleportPhysics);
				break;
			}
			case 1:
				Test.TestEqual(TEXT("A body goes through the glass"), int32(Host->GetItems()[Panes.Num() - 1].Stage), 2);
				Test.TestTrue(TEXT("The client knows"), Same(*Host, *Client));
				if (FApp::CanEverRender() && FPackageName::DoesPackageExist(TEXT("/Game/ProMod/Weapons/Field/Breaking/M_FieldShard")))
					Test.TestTrue(TEXT("Glass falls at the client"), Pieces && Pieces->CountLive(EFieldFragment::Glass) > 0);
				for (int32 I = 0; I < Host->CountProps(); ++I)
				{
					const auto* Kind = FieldBreaking::FindProp(Host->GetProp(I)->GetStaticMeshComponent());
					if (Kind && Kind->bWood) Prop = I;
				}
				if (!Test.TestTrue(TEXT("A wooden crate"), Prop != INDEX_NONE)) return true;
				{
					const auto* Crate = Host->GetProp(Prop);
					const FBox Box = Crate->GetStaticMeshComponent()->Bounds.GetBox();
					const FVector Top(Box.GetCenter().X, Box.GetCenter().Y, Box.Max.Z + 40.);
					const auto Hit = Through(*World, Top, FVector::DownVector);
					Test.TestTrue(TEXT("The shot reaches the crate"), Hit.GetActor() == Crate);
					const int32 Strength = FieldBreaking::FindProp(Crate->GetStaticMeshComponent())->Strength;
					for (int32 I = 1; I < Strength; ++I) AFieldBreakables::Shot(World, Hit);
					CheckProp(*Host, TEXT("The host"), true);
					AFieldBreakables::Shot(World, Hit);
					CheckProp(*Host, TEXT("The host"), false);
					Test.TestTrue(TEXT("Nothing is left to shoot at"), Through(*World, Top, FVector::DownVector).GetActor() != Crate);
				}
				break;
			case 2:
				CheckProp(*Client, TEXT("The client"), false);
				// Nobody stands in a window when a round starts. A body there breaks it again.
				Pawn->SetActorLocation(Start, false, nullptr, ETeleportType::TeleportPhysics);
				AFieldBreakables::Restore(World);
				break;
			case 3:
				for (const auto& Item : Host->GetItems()) Test.TestEqual(TEXT("Whole for the next round"), int32(Item.Stage), 0);
				Test.TestTrue(TEXT("Whole at the client too"), Same(*Host, *Client));
				CheckProp(*Host, TEXT("The host"), true);
				CheckProp(*Client, TEXT("The client"), true);
				if (Pieces) Test.TestEqual(TEXT("No pieces left"), Pieces->CountLive(EFieldFragment::Glass), 0);
				{
					const FBox Box = Host->GetProp(Prop)->GetStaticMeshComponent()->Bounds.GetBox();
					AFieldBreakables::Blast(World, FVector(Box.GetCenter().X, Box.GetCenter().Y, Box.Max.Z + 40.),
						FieldBreaking::FlashGlass, 0.);
					CheckProp(*Host, TEXT("After a flash the host"), true);
					AFieldBreakables::Blast(World, FVector(Box.GetCenter().X, Box.GetCenter().Y, Box.Max.Z + 40.),
						FieldBreaking::FragGlass, FieldBreaking::FragProps);
					CheckProp(*Host, TEXT("After a frag the host"), false);
				}
				AFieldBreakables::Restore(World);
				return true;
			default:
				return true;
			}
			++Step;
			Next = FPlatformTime::Seconds() + 1.2;
			return Test.HasAnyErrors();
		}
	};

	/** Pictures and frame times, with the world slowed down to catch the pieces in the air. */
	class FPictures final : public IAutomationLatentCommand
	{
		struct FScene
		{
			FString Name;
			FVector From;
			FVector At;
			TFunction<void(int32)> Act;
		};
		FAutomationTestBase& Test;
		double Deadline = FPlatformTime::Seconds() + 420.;
		double Next = 0.;
		int32 Step = 0;
		int32 Index = 0;
		int32 Moment = 0;
		TArray<FScene> Scenes;
		TWeakObjectPtr<ACameraActor> Camera;
		FPlayViewportCapture Shot;

		void Look(const FScene& Scene)
		{
			Camera->SetActorLocationAndRotation(Scene.From, (Scene.At - Scene.From).Rotation());
		}

		void AddPane(UWorld& World, int32 I)
		{
			const auto& Pane = FieldBreaking::Panes(World)[I];
			for (const double Side : { 1., -1. })
			{
				const FVector From = Pane.Middle + Pane.Normal() * Side * 330. + Pane.Along * 130.;
				if (!IsClear(World, From, Pane.Middle)) continue;
				Scenes.Add({ FString::Printf(TEXT("Pane%d%s"), I, Side > 0. ? TEXT("A") : TEXT("B")), From, Pane.Middle,
					[&World, Pane, Side](int32)
					{
						const FVector Way = -Pane.Normal() * Side;
						AFieldBreakables::Shot(&World, Through(World, Pane.Middle - Way * 100. + Pane.Along * 25. + FVector(0, 0, 18), Way));
					} });
				if (Scenes.Num() > 3) return;
				// The wall beside this window, with a burst of holes in it.
				const FVector Wall = Pane.Middle + Pane.Along * (Pane.Width * .5 + 55.);
				if (!IsClear(World, From, Wall + Pane.Normal() * Side * 40.)) continue;
				Scenes.Add({ FString::Printf(TEXT("Wall%d%s"), I, Side > 0. ? TEXT("A") : TEXT("B")),
					Wall + Pane.Normal() * Side * 230. - Pane.Along * 60., Wall,
					[&World, Pane, Side, Wall](int32 Time)
					{
						FRandomStream Random(7 + Time);
						for (int32 Hole = 0; Hole < 6; ++Hole)
						{
							UFieldImpactSubsystem::Show(Through(World, Wall + Pane.Normal() * Side * 200. +
								Pane.Along * Random.FRandRange(-22.f, 22.f) + FVector(0, 0, Random.FRandRange(-30.f, 30.f)), -Pane.Normal() * Side));
						}
					} });
			}
		}

		void AddProp(UWorld& World, const AFieldBreakables& Things, bool bWood)
		{
			for (int32 I = 0; I < Things.CountProps(); ++I)
			{
				const auto* Crate = Things.GetProp(I);
				const auto* Kind = FieldBreaking::FindProp(Crate->GetStaticMeshComponent());
				if (!Kind || Kind->bWood != bWood) continue;
				const FBox Box = Crate->GetStaticMeshComponent()->Bounds.GetBox();
				for (int32 Turn = 0; Turn < 12; ++Turn)
				{
					const FVector From = Box.GetCenter() + FRotator(0., Turn * 30., 0.).Vector() * 230. + FVector(0, 0, 90);
					FHitResult Hit;
					World.LineTraceSingleByChannel(Hit, From, Box.GetCenter(), ECC_Visibility);
					if (Hit.GetActor() != Crate) continue;
					Scenes.Add({ bWood ? TEXT("Crate") : TEXT("Carton"), From, Box.GetCenter(),
						[&World, From, At = Box.GetCenter()](int32)
						{
							for (int32 Hits = 0; Hits < 2; ++Hits) AFieldBreakables::Shot(&World, Through(World, From, (At - From).GetSafeNormal()));
						} });
					return;
				}
			}
		}

		/** With and without everything of this feature in turns. Reading the picture waits for the graphics card. */
		void Measure(UWorld& World, AFieldBreakables& Things, const TCHAR* Name)
		{
			FViewport* Viewport = World.GetGameViewport()->Viewport;
			TInlineComponentArray<UPrimitiveComponent*> Parts(&Things);
			for (TActorIterator<AActor> It(&World); It; ++It)
			{
				if (It->GetClass() != AActor::StaticClass()) continue;
				for (auto* Part : TInlineComponentArray<UPrimitiveComponent*>(*It))
				{
					const auto* Paint = Part->GetMaterial(0);
					if (Paint && Paint->GetPathName().Contains(TEXT("/Field/Breaking/")) && Part->IsVisible()) Parts.Add(Part);
				}
			}
			TArray<double> Times[2];
			TArray<FColor> Pixels;
			for (int32 Round = 0; Round < 6; ++Round)
			{
				const int32 On = Round % 2;
				for (auto* Part : Parts) Part->SetHiddenInGame(!On);
				World.SendAllEndOfFrameUpdates();
				for (int32 I = -5; I < 15; ++I)
				{
					const double Start = FPlatformTime::Seconds();
					Viewport->Draw(false);
					Viewport->ReadPixels(Pixels);
					if (I >= 0) Times[On].Add((FPlatformTime::Seconds() - Start) * 1000.);
				}
			}
			for (auto& List : Times) List.Sort();
			Test.AddInfo(FString::Printf(TEXT("%s: %.2f ms per frame with glass and pieces, %.2f ms without, at %d x %d"),
				Name, Times[1][Times[1].Num() / 2], Times[0][Times[0].Num() / 2], Viewport->GetSizeXY().X, Viewport->GetSizeXY().Y));
		}

	public:
		explicit FPictures(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			if (FPlatformTime::Seconds() > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Breaking pictures timed out at step %d"), Step));
				return true;
			}
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			auto* Things = AFieldBreakables::Find(World);
			if (!Pawn || !Things || !Things->HasActorBegunPlay() || World->GetTimeSeconds() < Next || Shot.IsPending()) return false;
			switch (Step)
			{
			case 0:
				// Leave the menu, which pauses the world.
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, IE_Pressed, 1.f));
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, IE_Released, 0.f));
				Next = World->GetTimeSeconds() + .5;
				break;
			case 1:
				if (auto* HUD = PC->GetHUD()) HUD->bShowHUD = false;
				Pawn->SetActorHiddenInGame(true);
				Camera = World->SpawnActor<ACameraActor>();
				Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
				Camera->GetCameraComponent()->SetFieldOfView(80.f);
				PC->SetViewTarget(Camera.Get());
				AddPane(*World, 20);
				AddPane(*World, 0);
				AddProp(*World, *Things, true);
				AddProp(*World, *Things, false);
				if (!Test.TestTrue(TEXT("Something to look at"), Scenes.Num() > 2)) return true;
				Look(Scenes[0]);
				Next = World->GetTimeSeconds() + 6.;
				break;
			case 2:
			{
				// Whole, after the first hits, twice in the air and at rest.
				if (Moment == 5)
				{
					Moment = 0;
					AFieldBreakables::Restore(World);
					if (++Index == Scenes.Num())
					{
						Step = 4;
						return false;
					}
					Look(Scenes[Index]);
					Next = World->GetTimeSeconds() + 1.5;
					return false;
				}
				Shot.Request(FString::Printf(TEXT("Breaking/%s_%d.png"), *Scenes[Index].Name, Moment));
				++Moment;
				++Step;
				return false;
			}
			case 3:
				// The picture is on disk. Only now the world may go on.
				--Step;
				if (Moment <= 2) Scenes[Index].Act(Moment);
				if (Moment <= 4)
				{
					static const float Later[] = { .03f, .13f, .25f, 2.5f };
					UGameplayStatics::SetGlobalTimeDilation(World, Moment == 4 ? 1.f : .1f);
					Next = World->GetTimeSeconds() + Later[Moment - 1];
				}
				return false;
			case 4:
			{
				Look(Scenes[0]);
				Measure(*World, *Things, TEXT("Whole windows"));
				const auto Panes = FieldBreaking::Panes(*World);
				const double Start = FPlatformTime::Seconds();
				AFieldBreakables::Blast(World, Scenes[0].From, FieldBreaking::FragGlass, FieldBreaking::FragProps);
				const double Burst = (FPlatformTime::Seconds() - Start) * 1000.;
				auto* Pieces = World->GetSubsystem<UFieldFragments>();
				const double Before = FPlatformTime::Seconds();
				for (int32 I = 0; I < 20; ++I) Pieces->Tick(.01f);
				const double Fly = (FPlatformTime::Seconds() - Before) * 50.;
				int32 Broken = 0;
				for (int32 I = 0; I < Panes.Num(); ++I) Broken += Things->GetItems()[I].Stage == 2;
				Test.AddInfo(FString::Printf(TEXT("A frag at %d windows: %.2f ms once, then %.3f ms per frame for %d pieces of glass"),
					Broken, Burst, Fly, Pieces->CountLive(EFieldFragment::Glass)));
				Measure(*World, *Things, TEXT("Pieces in the air"));
				return true;
			}
			default:
				return true;
			}
			++Step;
			return Test.HasAnyErrors();
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FBreakingTest, "CallOfProMod.Crash.Breaking",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FBreakingTest::RunTest(const FString& Parameters)
{
	using namespace FieldBreaking;
	const FPane Pane{ {100, 0, 150}, {0, 1, 0}, 120.f, 100.f };
	FVector2D Place;
	TestTrue(TEXT("A shot through the glass"), Crosses(Pane, {0, 20, 150}, {500, 20, 150}, Place) && Place.Equals({20, 0}, .01));
	TestTrue(TEXT("From the other side"), Crosses(Pane, {200, 0, 150}, {0, 0, 170}, Place) && Place.Equals({0, 10}, .01));
	TestFalse(TEXT("Stops before the glass"), Crosses(Pane, {0, 0, 150}, {90, 0, 150}, Place));
	TestFalse(TEXT("Beside the glass"), Crosses(Pane, {0, 65, 150}, {500, 65, 150}, Place));
	TestFalse(TEXT("Under the glass"), Crosses(Pane, {0, 0, 95}, {500, 0, 95}, Place));
	TestTrue(TEXT("A body in the window"), Touches(Pane, {95, 0, 180}, {95, 0, 180}, 60.));
	TestTrue(TEXT("A fast body"), Touches(Pane, {60, 0, 180}, {150, 0, 180}, 60.));
	TestFalse(TEXT("Leaning on the wall below"), Touches(Pane, {45, 0, 96}, {47, 0, 96}, 96.));
	TestFalse(TEXT("A new spawn is no jump"), Touches(Pane, {-900, 0, 180}, {900, 0, 180}, 60.));

	FFieldFragment Piece;
	Piece.Start = { 0, 0, 200 };
	Piece.Land = { 80, 0, 1 };
	Piece.Rise = 100.f;
	Piece.Size = { 20, 10, 1 };
	Piece.SpinAxis = FVector::ForwardVector;
	Piece.Spin = 5.f;
	Piece.Life = 10.f;
	const float Fall = FieldFragments::Fall(Piece);
	TestTrue(TEXT("Falls like a real thing"), Fall > .6f && Fall < .9f);
	double Highest = 0.;
	FVector Last = Piece.Start;
	for (float Age = 0.f; Age < 3.f; Age += .01f)
	{
		Piece.Age = Age;
		const FTransform At = FieldFragments::At(Piece);
		Highest = FMath::Max(Highest, At.GetLocation().Z);
		TestTrue(TEXT("Never through the floor"), At.GetLocation().Z > .99);
		TestTrue(TEXT("No jumps"), FVector::Dist(At.GetLocation(), Last) < 9.);
		Last = At.GetLocation();
	}
	TestTrue(TEXT("Goes up first"), Highest > 204. && Highest < 206.);
	TestTrue(TEXT("Lies flat"), FieldFragments::At(Piece).GetUnitAxis(EAxis::Z).Z > .999);
	Piece.Age = 10.f;
	TestTrue(TEXT("Gone in the end"), FieldFragments::At(Piece).GetScale3D().IsNearlyZero());

	const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("BreakScreens"));
	if (bScreens && !TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->SetPlayNetMode(bScreens ? PIE_Standalone : PIE_ListenServer);
	P.EditorPlaySettings->SetPlayNumberOfClients(bScreens ? 1 : 2);
	P.EditorPlaySettings->SetServerPort(17969);
	P.EditorPlaySettings->NewWindowWidth = bScreens ? 1920 : 640;
	P.EditorPlaySettings->NewWindowHeight = bScreens ? 1080 : 360;
	if (!bScreens)
	{
		P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
		// The same in both modes. This is the one that copies ProMod in everything else.
		P.AdditionalUrlOptions = TEXT("?Practice=1?ProModMode=SD?ProModRules=1");
	}
	GEditor->RequestPlaySession(P);
	if (bScreens)
	{
		ADD_LATENT_AUTOMATION_COMMAND(BreakingTests::FPictures(*this));
	}
	else
	{
		ADD_LATENT_AUTOMATION_COMMAND(BreakingTests::FMatch(*this));
	}
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
