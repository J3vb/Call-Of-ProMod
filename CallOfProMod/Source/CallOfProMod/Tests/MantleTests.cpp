#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "CallOfProModCharacter.h"
#include "CallOfProModGameMode.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Editor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Movement/ClassicMovementComponent.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationCommon.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMantleTest, "CallOfProMod.Movement.Mantle",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FMantleTest::RunTest(const FString& Parameters)
{
	FTestWorldWrapper Fixture;
	if (!Fixture.CreateTestWorld(EWorldType::Game) || !Fixture.BeginPlayInTestWorld())
	{
		Fixture.ForwardErrorMessages(this);
		return false;
	}
	UWorld* World = Fixture.GetTestWorld();
	auto AddBlock = [World](FVector Center, FVector Size)
	{
		AActor* Owner = World->SpawnActor<AActor>();
		UBoxComponent* Box = NewObject<UBoxComponent>(Owner);
		Owner->SetRootComponent(Box);
		Box->InitBoxExtent(Size * .5);
		Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Box->SetCollisionObjectType(ECC_WorldStatic);
		Box->SetCollisionResponseToAllChannels(ECR_Block);
		Box->SetWorldLocation(Center);
		Box->RegisterComponent();
		return Box;
	};
	AddBlock(FVector(0, 0, -5), FVector(8000, 8000, 10));
	const auto* Mode = World->GetAuthGameMode<ACallOfProModGameMode>();
	auto* Pawn = Mode && Mode->DefaultPawnClass ?
		World->SpawnActor<ACallOfProModCharacter>(Mode->DefaultPawnClass, FVector(0, 0, 115), FRotator::ZeroRotator) : nullptr;
	auto* Move = Pawn ? Pawn->GetClassicMovement() : nullptr;
	if (!TestNotNull(TEXT("Pawn with classic movement"), Move)) return false;
	Move->bRunPhysicsWithNoController = true;
	Move->SetMovementMode(MOVE_Falling);

	struct FResult
	{
		bool bClimbed = false;
		bool bOver = false;
		double Edge = 0.;
		double Seconds = 0.;
		double Top = 0.;
		double Lowest = UE_BIG_NUMBER;
		FVector At = FVector::ZeroVector;
	};
	// Stand 20 cm in front of a wall at X = 100, press jump and keep the same input until the pawn rests.
	auto Try = [&](const FVector& Input, int32 Hz = 60, int32 SecondPress = 0, double Floor = 0.)
	{
		const float Dt = 1.f / Hz;
		Move->StopMovementImmediately();
		Move->SetMovementMode(MOVE_Falling);
		Pawn->SetActorLocation(FVector(46, 0, Floor + 98.2), false, nullptr, ETeleportType::TeleportPhysics);
		for (int32 Frame = 0; Frame < Hz / 2; ++Frame) Fixture.TickTestWorld(Dt);
		TestTrue(TEXT("Starts on the ground"), Move->IsMovingOnGround());
		FResult Result;
		for (int32 Frame = 0; Frame < 2 * Hz; ++Frame)
		{
			if (Frame == 0 || (SecondPress && Frame == SecondPress)) Pawn->Jump();
			// Let go after the climb, so the pawn stays where it ended.
			if (!Input.IsZero() && (Move->IsMantling() || !Result.bClimbed)) Pawn->AddMovementInput(Input, 1.f, true);
			Fixture.TickTestWorld(Dt);
			Pawn->StopJumping();
			if (Move->IsMantling())
			{
				Result.Edge = Move->GetMantleEdge();
				Result.bOver = Move->IsMantlingOver();
				Result.bClimbed = true;
				Result.Seconds += Dt;
				Result.Lowest = FMath::Min(Result.Lowest, Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
				TestFalse(TEXT("No sprint, lean or ladder during a climb"),
					Move->IsSprinting() || Move->GetLeanDirection() || Move->IsClimbing());
			}
			Result.Top = FMath::Max(Result.Top, Pawn->GetActorLocation().Z - 96.);
		}
		Result.At = Pawn->GetActorLocation() - FVector(0, 0, 96);
		return Result;
	};
	auto Remove = [](UBoxComponent* Box) { Box->GetOwner()->Destroy(); };
	const FVector Forward = FVector::ForwardVector;

	for (const int32 Hz : { 30, 60, 144 })
	{
		const FString Rate = FString::Printf(TEXT("%d Hz: "), Hz);
		UBoxComponent* Block = AddBlock(FVector(250, 0, 60), FVector(300, 300, 120));
		const FResult Up = Try(Forward, Hz);
		TestTrue(Rate + TEXT("climbs onto a deep block"), Up.bClimbed && Move->IsMovingOnGround());
		TestEqual(Rate + TEXT("stands on top"), Up.At.Z, 122., 3.);
		TestTrue(Rate + TEXT("reports the block"), !Up.bOver && FMath::IsNearlyEqual(Up.Edge, 120., .5));
		TestTrue(Rate + TEXT("stays near the edge"), Up.At.X > 130. && Up.At.X < 220.);
		TestTrue(Rate + TEXT("takes well under a second"), Up.Seconds > .5 && Up.Seconds < .95);
		Remove(Block);

		Block = AddBlock(FVector(112, 0, 55), FVector(24, 300, 110));
		const FResult Over = Try(Forward, Hz);
		TestTrue(Rate + TEXT("swings over a thin wall"), Over.bClimbed && Over.At.X > 150. && Over.At.Z < 5.);
		TestTrue(Rate + TEXT("reports the wall"), Over.bOver && FMath::IsNearlyEqual(Over.Edge, 110., .5));
		TestTrue(Rate + TEXT("passes just above it"), Over.Top > 109. && Over.Top < 120.);
		Remove(Block);
	}

	UBoxComponent* Block = AddBlock(FVector(250, 0, 60), FVector(300, 300, 120));
	TestFalse(TEXT("A jump without forward stays a jump"), Try(FVector::ZeroVector).bClimbed);
	TestFalse(TEXT("Moving away stays a jump"), Try(-Forward).bClimbed);
	Remove(Block);
	Block = AddBlock(FVector(250, 0, 76), FVector(300, 300, 152));
	TestTrue(TEXT("Climbs what a standing player looks over"), Try(Forward).bClimbed);
	Remove(Block);
	Block = AddBlock(FVector(250, 0, 80), FVector(300, 300, 160));
	TestFalse(TEXT("Too high from the ground"), Try(Forward).bClimbed);
	TestFalse(TEXT("A jump does not raise the limit"), Try(Forward, 60, 20).bClimbed);
	Remove(Block);
	Block = AddBlock(FVector(1600, 0, 30), FVector(3000, 300, 60));
	const FResult Low = Try(Forward);
	TestTrue(TEXT("A low block takes an ordinary jump"), !Low.bClimbed && Low.At.Z > 55.);
	Remove(Block);
	Block = AddBlock(FVector(115, 0, 65), FVector(30, 30, 130));
	TestFalse(TEXT("A post is too narrow"), Try(Forward).bClimbed);
	Remove(Block);

	// Obstacles that look climbable next to the plain walls above.
	Block = AddBlock(FVector(127.5, 0, 46), FVector(55, 55, 92));
	const FResult Drum = Try(Forward);
	TestTrue(TEXT("Climbs onto a drum"), Drum.bClimbed && Drum.At.Z > 85.);
	Remove(Block);
	Block = AddBlock(FVector(112, 145, 55), FVector(24, 300, 110));
	TestTrue(TEXT("Swings over the last bit of a wall"), Try(Forward).bOver);
	Remove(Block);
	Block = AddBlock(FVector(112, 145, 51), FVector(24, 300, 102));
	UBoxComponent* Step = AddBlock(FVector(112, -155, 67), FVector(24, 300, 134));
	const FResult Broken = Try(Forward);
	TestTrue(TEXT("Swings over the step of a broken wall"), Broken.bOver && FMath::IsNearlyEqual(Broken.Edge, 134., .5));
	Remove(Step);
	Remove(Block);
	Block = AddBlock(FVector(185, 0, 43.5), FVector(170, 430, 87));
	Step = AddBlock(FVector(185, 0, 113), FVector(142, 214, 52));
	const FResult Car = Try(Forward);
	TestTrue(TEXT("Climbs a car from its side"), Car.bClimbed && !Car.bOver && Car.At.Z > 135.);
	Remove(Step);
	Remove(Block);

	// A window of the houses of Crash: sill at 97 cm, 163 cm open, 180 cm wide, with a ceiling behind it.
	auto Window = [&](double Middle, double Top)
	{
		return TArray<UBoxComponent*>{
			AddBlock(FVector(114, 0, 48.5), FVector(28, 800, 97)),
			AddBlock(FVector(114, 0, .5 * (Top + 320.)), FVector(28, 800, 320. - Top)),
			AddBlock(FVector(114, Middle - 290., 160), FVector(28, 400, 320)),
			AddBlock(FVector(114, Middle + 290., 160), FVector(28, 400, 320)),
			AddBlock(FVector(328, 0, 331), FVector(400, 800, 22)) };
	};
	for (const int32 Hz : { 30, 60, 144 })
	{
		for (const double Middle : { 0., 45., -75. })
		{
			const FString Name = FString::Printf(TEXT("%d Hz, window %.0f cm aside: "), Hz, Middle);
			const TArray<UBoxComponent*> Opening = Window(Middle, 260.);
			const FResult In = Try(Forward, Hz);
			TestTrue(Name + TEXT("goes through"), In.bClimbed && In.bOver && In.At.X > 150. && In.At.Z < 5.);
			TestEqual(Name + TEXT("crouches in the opening"), In.Lowest, 58., .5);
			TestTrue(Name + TEXT("stands up behind it"), Move->IsMovingOnGround() && !Move->IsCrouching() &&
				FMath::IsNearlyEqual(double(Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()), 96., .5));
			TestTrue(Name + TEXT("stays close to the sill"), In.Seconds < 1. && FMath::IsNearlyEqual(In.Edge, 97., .5));
			for (UBoxComponent* Part : Opening) Remove(Part);
		}
	}
	TArray<UBoxComponent*> Opening = Window(0., 205.);
	TestFalse(TEXT("Too low for a crouch"), Try(Forward).bClimbed);
	for (UBoxComponent* Part : Opening) Remove(Part);
	Opening = Window(0., 260.);
	Block = AddBlock(FVector(180, 0, 100), FVector(60, 300, 200));
	TestFalse(TEXT("Something stands behind the window"), Try(Forward).bClimbed);
	Remove(Block);

	// A correction in the opening replays moves of a standing and of a crouched body.
	{
		constexpr float Dt = 1.f / 60.f;
		Move->StopMovementImmediately();
		Pawn->SetActorLocation(FVector(46, 0, 98.2), false, nullptr, ETeleportType::TeleportPhysics);
		Move->SetMovementMode(MOVE_Falling);
		for (int32 I = 0; I < 30; ++I) Fixture.TickTestWorld(Dt);
		auto* Prediction = static_cast<FNetworkPredictionData_Client_Character*>(Move->GetPredictionData_Client());
		FSavedMovePtr Before, Inside;
		FVector BeforeAt = FVector::ZeroVector, InsideAt = FVector::ZeroVector;
		Pawn->Jump();
		for (int32 I = 0; I < 120 && !Inside.IsValid(); ++I)
		{
			Pawn->AddMovementInput(Forward, 1.f, true);
			Fixture.TickTestWorld(Dt);
			Pawn->StopJumping();
			if (!Move->IsMantling()) continue;
			FSavedMovePtr& Saved = Move->IsCrouching() ? Inside : Before;
			if (Saved.IsValid()) continue;
			Saved = Prediction->AllocateNewMove();
			Saved->SetMoveFor(Pawn, Dt, Forward, *Prediction);
			(Move->IsCrouching() ? InsideAt : BeforeAt) = Pawn->GetActorLocation();
		}
		auto Finish = [&]()
		{
			for (int32 I = 0; I < 60 && Move->IsMantling(); ++I) Fixture.TickTestWorld(Dt);
			return Pawn->GetActorLocation();
		};
		if (TestTrue(TEXT("Saved a move before and inside the opening"), Before.IsValid() && Inside.IsValid()))
		{
			TestFalse(TEXT("A combined move never changes size"), Before->CanCombineWith(Inside, Pawn, 1.f));
			// The first replay starts while the body is still low, the second while it stands.
			Pawn->SetActorLocation(BeforeAt, false, nullptr, ETeleportType::TeleportPhysics);
			Before->PrepMoveFor(Pawn);
			TestTrue(TEXT("Stands again for an earlier move"), !Move->IsCrouching() && Pawn->GetActorLocation().Equals(BeforeAt, .5));
			const FVector First = Finish();
			TestFalse(TEXT("Stands after the window"), Move->IsCrouching());
			Pawn->SetActorLocation(InsideAt, false, nullptr, ETeleportType::TeleportPhysics);
			Move->SetMovementMode(MOVE_Custom, 2);
			Inside->PrepMoveFor(Pawn);
			TestTrue(TEXT("Crouches again for a later move"), Move->IsCrouching() && Pawn->GetActorLocation().Equals(InsideAt, .5));
			TestEqual(TEXT("Both replays end in the same place"), Finish(), First, 6.f);
			TestFalse(TEXT("Stands after the second replay"), Move->IsCrouching());
		}
	}
	for (UBoxComponent* Part : Opening) Remove(Part);

	// The start of every try stands on this wall, 200 cm up. The next edge is 150 cm higher.
	Block = AddBlock(FVector(46, 0, 100), FVector(32, 300, 200));
	Step = AddBlock(FVector(250, 0, 175), FVector(300, 300, 350));
	TestFalse(TEXT("The top of a wall is no floor for the highest climb"), Try(Forward, 60, 0, 200.).bClimbed);
	Remove(Block);
	Block = AddBlock(FVector(-100, 0, 100), FVector(324, 300, 200));
	TestTrue(TEXT("A real floor at the same height is"), Try(Forward, 60, 0, 200.).bClimbed);
	Remove(Step);
	Remove(Block);
	Block = AddBlock(FVector(250, 0, 60), FVector(300, 300, 120));
	UBoxComponent* Ceiling = AddBlock(FVector(250, 0, 275), FVector(300, 300, 10));
	TestFalse(TEXT("The body has to fit under the ceiling"), Try(Forward).bClimbed);
	Remove(Ceiling);
	Block->SetCollisionObjectType(ECC_Pawn);
	TestFalse(TEXT("Players are not a ledge"), Try(Forward).bClimbed);
	Block->SetCollisionObjectType(ECC_WorldStatic);

	// Halfway up a replayed move has to find the way of that moment again.
	Move->StopMovementImmediately();
	Pawn->SetActorLocation(FVector(46, 0, 98.2), false, nullptr, ETeleportType::TeleportPhysics);
	Move->SetMovementMode(MOVE_Falling);
	constexpr float Dt = 1.f / 60.f;
	for (int32 Frame = 0; Frame < 30; ++Frame) Fixture.TickTestWorld(Dt);
	Pawn->Jump();
	for (int32 Frame = 0; Frame < 20; ++Frame)
	{
		Pawn->AddMovementInput(Forward, 1.f, true);
		Fixture.TickTestWorld(Dt);
		Pawn->StopJumping();
	}
	if (TestTrue(TEXT("Halfway a climb"), Move->IsMantling()))
	{
		auto* Prediction = static_cast<FNetworkPredictionData_Client_Character*>(Move->GetPredictionData_Client());
		const FSavedMovePtr Saved = Prediction->AllocateNewMove();
		Saved->SetMoveFor(Pawn, Dt, Forward, *Prediction);
		const FVector Middle = Pawn->GetActorLocation();
		auto Finish = [&]()
		{
			for (int32 Frame = 0; Frame < 60 && Move->IsMantling(); ++Frame) Fixture.TickTestWorld(Dt);
			return Pawn->GetActorLocation();
		};
		const FVector First = Finish();
		TestFalse(TEXT("The climb ends without input"), Move->IsMantling());
		Pawn->SetActorLocation(Middle, false, nullptr, ETeleportType::TeleportPhysics);
		Move->SetMovementMode(MOVE_Custom, 2);
		Saved->PrepMoveFor(Pawn);
		TestEqual(TEXT("A replay ends in the same place"), Finish(), First, 1.f);
	}
	Fixture.ForwardErrorMessages(this);
	return !HasAnyErrors();
}

namespace CrashMantle
{
class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	int32 Step = 0;
	double Deadline = FPlatformTime::Seconds() + 150.;
	double Next = 0.;
	bool bSeen[3] = {};

public:
	explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Mantle PIE timeout at step %d"), Step));
			return true;
		}
		// One remote player on the server, the owning client and an observing client.
		ACallOfProModCharacter* Climber[3] = {};
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
			for (TActorIterator<ACallOfProModCharacter> It(World); It; ++It)
			{
				const auto* PS = It->GetPlayerState<ASearchDestroyPlayerState>();
				if (PS && PS->Slot == 6)
					Climber[It->HasAuthority() ? 0 : It->IsLocallyControlled() ? 1 : 2] = *It;
			}
		}
		if (!Climber[0] || !Climber[1] || !Climber[2]) return false;
		auto* Server = Cast<APlayerController>(Climber[0]->GetController());
		auto* PC = Cast<APlayerController>(Climber[1]->GetController());
		if (!Server || !PC || PC->IsMoveInputIgnored()) return false;
		for (int32 I = 0; I < 3; ++I)
		{
			const auto* Seen = Climber[I]->GetClassicMovement();
			bSeen[I] |= Seen->IsMantling() && Seen->IsMantlingOver() && FMath::IsNearlyEqual(Seen->GetMantleEdge(), 142., 3.);
		}
		const double Now = Server->GetWorld()->GetTimeSeconds();
		if (Now < Next) return false;
		const auto Key = [&](FKey Button, bool bDown)
		{
			if (const auto* HUD = Cast<AProModHUD>(PC->GetHUD())) Button = HUD->GetDesktopControls().KeyForAction(Button);
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
		};
		const FVector At = Climber[1]->GetActorLocation();
		const FRotator Facing(0, 90, 0);
		switch (Step)
		{
		case 0:
			// The lattice wall in the south: 142 cm high and 25 cm thick, with road on both sides.
			if (!Test.TestTrue(TEXT("Approach clear"), Climber[0]->TeleportTo(FVector(-4300, -2220, 102), Facing))) return true;
			Server->SetControlRotation(Facing);
			Server->ClientSetLocation(Climber[0]->GetActorLocation(), Facing);
			Next = Now + .6;
			break;
		case 1:
			if (!Climber[1]->GetClassicMovement()->IsMovingOnGround() || FMath::Abs(At.Y + 2220.) > 10.) return false;
			PC->SetControlRotation(Facing);
			Key(EKeys::W, true);
			break;
		case 2:
			if (At.Y < -2125.) return false;
			Key(EKeys::SpaceBar, true);
			Next = Now + .1;
			break;
		case 3:
			Key(EKeys::SpaceBar, false);
			break;
		case 4:
			if (At.Y < -2000.) return false;
			Key(EKeys::W, false);
			Next = Now + 1.;
			break;
		default:
			for (int32 I = 0; I < 3; ++I)
			{
				Test.TestTrue(FString::Printf(TEXT("Peer %d sees the climb"), I), bSeen[I]);
				const FVector End = Climber[I]->GetActorLocation();
				Test.TestTrue(FString::Printf(TEXT("Peer %d sees the player behind the wall"), I),
					Climber[I]->GetClassicMovement()->IsMovingOnGround() && End.Y > -2010. && End.Z < 115. &&
					FVector::Dist(End, Climber[0]->GetActorLocation()) < 8.);
			}
			return true;
		}
		++Step;
		Deadline = FPlatformTime::Seconds() + 20.;
		return Test.HasAnyErrors();
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCrashMantleTest, "CallOfProMod.Crash.Mantle",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FCrashMantleTest::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_ListenServer);
	P.EditorPlaySettings->SetPlayNumberOfClients(3);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17967);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 640;
	P.EditorPlaySettings->NewWindowHeight = 360;
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	P.AdditionalUrlOptions = TEXT("?Practice=1?ProModMode=SD?ProModRules=0");
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(CrashMantle::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
