#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "CallOfProModCharacter.h"
#include "CallOfProModGameMode.h"
#include "Camera/CameraTypes.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Match/SearchDestroyState.h"
#include "Movement/ClassicMotion.h"
#include "Movement/ClassicMovementComponent.h"
#include "Movement/MatchMotion.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FClassicGroundResponseTest, "CallOfProMod.Movement.GroundResponse",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FClassicGroundResponseTest::RunTest(const FString& Parameters)
{
	FClassicMotionSettings Motion;
	const FVector Forward = FVector::ForwardVector;
	const FVector Right = FVector::RightVector;
	const FVector Diagonal = (Forward + Right).GetSafeNormal();
	auto Sprint = [&](const FVector& Input) { return Motion.GroundSpeed(Input, Forward, true, false, false); };
	TestTrue(TEXT("Sprint adds at least 35% over walking"), Sprint(Forward) >= 1.35f * Motion.WalkSpeed);
	TestEqual(TEXT("Forward diagonal permits sprint"), Sprint(Diagonal), Motion.SprintSpeed);
	TestEqual(TEXT("No backward sprint"), Sprint(-Forward), Motion.WalkSpeed);
	TestEqual(TEXT("No sideways sprint"), Sprint(Right), Motion.WalkSpeed);
	TestEqual(TEXT("Crouch overrides sprint"), Motion.GroundSpeed(Forward, Forward, true, true, false), Motion.CrouchSpeed);
	TestEqual(TEXT("Prone takes precedence"), Motion.GroundSpeed(Forward, Forward, true, true, true), Motion.ProneSpeed);
	Motion.bEnableSprint = false;
	TestEqual(TEXT("Disabling sprint restores walking"), Sprint(Forward), Motion.WalkSpeed);
	Motion.bEnableSprint = true;

	for (const int32 Hz : {30, 60, 120})
	{
		const FString Label = FString::Printf(TEXT("%d Hz: "), Hz);
		auto Simulate = [&](FVector Velocity, const FVector& Input, int32 Frames)
		{
			for (int32 Frame = 0; Frame < Frames; ++Frame)
			{
				Velocity = Motion.GroundStep(Velocity, Input, Sprint(Input), 1.f / Hz);
			}
			return Velocity;
		};
		// These intervals fall exactly on frame boundaries at all three rates.
		const FVector Running = Simulate(FVector::ZeroVector, Forward, Hz / 6);
		TestEqual(Label + TEXT("full sprint within 167 ms"), Running.X, 695.0, 5.0);
		TestEqual(Label + TEXT("diagonal speed stays bounded"),
			Simulate(FVector::ZeroVector, Forward + Right, Hz / 6).Size2D(), Running.X, 0.1);
		TestEqual(Label + TEXT("release stops sprint within 100 ms"),
			Simulate(Running, FVector::ZeroVector, Hz / 10).Size2D(), 0.0, 0.1);
		TestTrue(Label + TEXT("counter-input beats coasting"),
			Simulate(Forward * Motion.WalkSpeed, -Forward, Hz / 15).X < 0.0);
	}
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FClassicStrafeJumpTest, "CallOfProMod.Movement.StrafeJump",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FClassicStrafeJumpTest::RunTest(const FString& Parameters)
{
	const FClassicMotionSettings Motion;
	for (const int32 Hz : {30, 60, 120})
	{
		const FString Label = FString::Printf(TEXT("%d Hz: "), Hz);
		const float Dt = 1.f / Hz;
		FVector Launch = FVector::ZeroVector;
		for (int32 Frame = 1; Frame <= Hz / 6; ++Frame)
		{
			Launch = Motion.GroundStep(Launch, FVector::ForwardVector, Motion.SprintSpeed, Dt);
			if (Frame == Hz / 15)
			{
				const FVector Early = Motion.AirStep(Launch, FVector::ForwardVector, Dt);
				TestEqual(Label + TEXT("early takeoff carries only the speed earned in 67 ms"), Early.X, 320.0, 5.0);
			}
		}
		Launch.Z = Motion.JumpSpeed;
		TestEqual(Label + TEXT("holding forward cannot boost a full sprint"),
			Motion.AirStep(Launch, FVector::ForwardVector, Dt), Launch);
		FVector Strafe = Launch;
		for (int32 Frame = 0; Frame < Hz / 3; ++Frame)
		{
			Strafe = Motion.AirStep(Strafe, FVector::RightVector, Dt);
		}
		TestEqual(Label + TEXT("strafe retains forward momentum"), Strafe.X, Launch.X, 0.1);
		TestEqual(Label + TEXT("side gain stops at projection limit"), Strafe.Y, 200.0, 1.0);
		TestEqual(Label + TEXT("steering leaves gravity to the character component"), Strafe.Z, Launch.Z);

		// Steer just inside the projection limit as the velocity rotates.
		double Peak = 0;
		for (int32 Frame = 0; Frame < Hz; ++Frame)
		{
			const FVector Heading = Strafe.GetSafeNormal2D();
			const FVector Wish = (0.18 * Heading + FVector::CrossProduct(FVector::UpVector, Heading)).GetSafeNormal();
			Strafe = Motion.AirStep(Strafe, Wish, Dt);
			Peak = FMath::Max(Peak, Strafe.Size2D());
		}
		TestEqual(Label + TEXT("timed steering reaches a bounded peak"), Peak, 790.0, 1.0);
		Strafe.Z = -300.0;
		const FVector Landed = Motion.Land(Strafe);
		TestEqual(Label + TEXT("landing damps horizontal momentum once"),
			Landed, FVector(Strafe.X * 0.79, Strafe.Y * 0.79, Strafe.Z), 0.1f);
		TestTrue(Label + TEXT("successive jumps cannot bank unlimited speed"), Landed.Size2D() < Motion.SprintSpeed);
	}
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FClassicPawnIntegrationTest, "CallOfProMod.Movement.PawnIntegration",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FClassicPawnIntegrationTest::RunTest(const FString& Parameters)
{
	// Exercise the project's configured Blueprint pawn without touching the editor level.
	FTestWorldWrapper Fixture;
	if (!Fixture.CreateTestWorld(EWorldType::Game) || !Fixture.BeginPlayInTestWorld())
	{
		Fixture.ForwardErrorMessages(this);
		return false;
	}
	UWorld* World = Fixture.GetTestWorld();
	auto AddBlocker = [World](FVector Center, FVector Extent)
	{
		AActor* Owner = World->SpawnActor<AActor>();
		UBoxComponent* Box = NewObject<UBoxComponent>(Owner);
		Owner->SetRootComponent(Box);
		Box->InitBoxExtent(Extent);
		Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Box->SetCollisionResponseToAllChannels(ECR_Block);
		Box->SetWorldLocation(Center);
		Box->RegisterComponent();
		return Box;
	};
	AddBlocker(FVector(0, 0, -5), FVector(2000, 2000, 5));
	const auto* Mode = World->GetAuthGameMode<ACallOfProModGameMode>();
	if (!TestTrue(TEXT("Active game mode supplies a first-person pawn"),
		Mode && Mode->DefaultPawnClass && Mode->DefaultPawnClass->IsChildOf(ACallOfProModCharacter::StaticClass())))
	{
		return false;
	}
	auto* Pawn = World->SpawnActor<ACallOfProModCharacter>(Mode->DefaultPawnClass, FVector(0, 0, 115), FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("Pawn spawns"), Pawn))
	{
		return false;
	}
	auto* Move = Cast<UClassicMovementComponent>(Pawn->GetCharacterMovement());
	if (!TestTrue(TEXT("Configured pawn runs classic movement"), Move && Move->bUseClassicMovement))
	{
		return false;
	}

	constexpr float Dt = 1.f / 60.f;
	Move->bRunPhysicsWithNoController = true;
	Move->SetMovementMode(MOVE_Falling);
	for (int32 Frame = 0; Frame < 30; ++Frame)
	{
		Fixture.TickTestWorld(Dt);
	}
	if (!TestTrue(TEXT("Pawn settles onto the test floor"), Move->IsMovingOnGround()))
	{
		return false;
	}

	// Compare actual displacement, including CMC's acceleration substeps, from the same start.
	const FVector Start = Pawn->GetActorLocation();
	double Shortest = TNumericLimits<double>::Max();
	double Longest = 0;
	for (const int32 Hz : {30, 60, 120, 240})
	{
		Move->SetSprintHeld(true);
		for (int32 Frame = 0; Frame < Hz; ++Frame)
		{
			Pawn->AddMovementInput(FVector::ForwardVector, 1.f, true);
			Fixture.TickTestWorld(1.f / Hz);
		}
		const double Distance = Pawn->GetActorLocation().X - Start.X;
		AddInfo(FString::Printf(TEXT("One-second sprint at %d Hz travelled %.2f cm"), Hz, Distance));
		TestEqual(FString::Printf(TEXT("%d Hz sprint distance from rest"), Hz), Distance, 647.0, 4.0);
		Shortest = FMath::Min(Shortest, Distance);
		Longest = FMath::Max(Longest, Distance);
		Move->SetSprintHeld(false);
		Move->StopMovementImmediately();
		Pawn->SetActorLocation(Start, false, nullptr, ETeleportType::TeleportPhysics);
		Fixture.TickTestWorld(Dt);
	}
	TestTrue(TEXT("Sprint distance varies by at most 3 cm across frame rates"), Longest - Shortest <= 3.0);

	// Capture and replay through UE's real saved-move allocation and compressed flags.
	auto* Prediction = static_cast<FNetworkPredictionData_Client_Character*>(Move->GetPredictionData_Client());
	const FSavedMovePtr Saved = Prediction->AllocateNewMove();
	Move->SetSprintHeld(true);
	Saved->SetMoveFor(Pawn, Dt, FVector::ForwardVector, *Prediction);
	Move->UpdateFromCompressedFlags(0);
	Move->UpdateFromCompressedFlags(Saved->GetCompressedFlags());
	TestTrue(TEXT("Saved move restores sprint request"), Move->WantsSprint());
	Move->SetLowStance(false, true);
	Move->SetLeanInput(-1);
	Saved->SetMoveFor(Pawn, Dt, FVector::ZeroVector, *Prediction);
	Move->UpdateFromCompressedFlags(0);
	Move->UpdateFromCompressedFlags(Saved->GetCompressedFlags());
	TestTrue(TEXT("Saved move restores prone and left lean"), Move->WantsProne() && Move->GetLeanDirection() == -1);
	TestFalse(TEXT("Leaning cancels sprint"), Move->WantsSprint());
	Move->UpdateFromCompressedFlags(0);

	const UCapsuleComponent* Capsule = Pawn->GetCapsuleComponent();
	const float StandingHeight = Capsule->GetScaledCapsuleHalfHeight();
	const double Floor = Pawn->GetActorLocation().Z - StandingHeight;
	auto SetStance = [&](bool bCrouch, bool bProne)
	{
		Move->SetLowStance(bCrouch, bProne);
		Fixture.TickTestWorld(Dt);
		TestEqual(TEXT("Feet stay planted"), Pawn->GetActorLocation().Z - Capsule->GetScaledCapsuleHalfHeight(), Floor, 1.0);
	};
	SetStance(true, false);
	const float CrouchHeight = Capsule->GetScaledCapsuleHalfHeight();
	TestTrue(TEXT("Crouching shrinks the capsule"), Move->IsCrouching() && !Move->IsProne() && CrouchHeight < StandingHeight);
	TestEqual(TEXT("Crouched gameplay eye height"), Pawn->GetPawnViewLocation().Z - Floor, 104.0, 1.0);
	SetStance(false, true);
	const float ProneHeight = Capsule->GetScaledCapsuleHalfHeight();
	TestTrue(TEXT("Prone is lower than crouch"), Move->IsProne() && ProneHeight < CrouchHeight);
	TestEqual(TEXT("Prone gameplay eye height"), Pawn->GetPawnViewLocation().Z - Floor, 48.0, 1.0);
	TestFalse(TEXT("Prone cannot jump"), Pawn->CanJump());

	// Clearance between the two capsule heights allows prone only.
	UBoxComponent* Ceiling = AddBlocker(FVector(0, 0, Floor + ProneHeight + CrouchHeight + 5), FVector(90, 90, 5));
	FMinimalViewInfo Transition;
	Pawn->CalcCamera(Dt, Transition);
	TestTrue(TEXT("Camera cannot pass through a ceiling during stance smoothing"),
		Transition.Location.Z < Floor + ProneHeight + CrouchHeight);
	SetStance(true, false);
	TestTrue(TEXT("Cannot expand to crouch through the ceiling"), Move->IsProne());
	SetStance(false, false);
	TestEqual(TEXT("Cannot stand through the ceiling"), Capsule->GetScaledCapsuleHalfHeight(), ProneHeight);
	Ceiling->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetStance(false, false);
	TestEqual(TEXT("Standing clearance restored"), Capsule->GetScaledCapsuleHalfHeight(), StandingHeight);

	// A body that rests against a wall may overlap it by a hair. Only a real obstruction keeps it down.
	{
		const FVector Before = Pawn->GetActorLocation();
		const double Radius = Capsule->GetScaledCapsuleRadius();
		auto Rise = [&](const FString& Name, bool bProne, double Depth, bool bCorner, bool bRises)
		{
			Pawn->SetActorLocation(Before, false, nullptr, ETeleportType::TeleportPhysics);
			SetStance(!bProne, bProne);
			const FVector Low = Pawn->GetActorLocation();
			UBoxComponent* Front = AddBlocker(FVector(Low.X + Radius - Depth + 20., Low.Y, Floor + 100.), FVector(20, 200, 100));
			UBoxComponent* Beside = AddBlocker(FVector(Low.X, Low.Y + Radius - Depth + 20., Floor + 100.), FVector(200, 20, 100));
			if (!bCorner) Beside->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			// Straight to the resize. A move would push the body out first.
			Move->SetLowStance(false, false);
			Move->UnCrouch(false);
			TestTrue(Name, Move->IsCrouching() != bRises);
			TestTrue(Name + TEXT(": hardly moves"), FVector::Dist2D(Pawn->GetActorLocation(), Low) < .6);
			Front->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Beside->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			SetStance(false, false);
		};
		Rise(TEXT("Stands up from a crouch against a wall"), false, .2, false, true);
		// The dumpster on Crash: contact without any depth.
		Rise(TEXT("Stands up from a crouch that only touches a wall"), false, 0., false, true);
		Rise(TEXT("Stands up from prone against a wall"), true, .2, false, true);
		Rise(TEXT("Stands up from a crouch in a corner"), false, .2, true, true);
		Rise(TEXT("Does not stand up inside a wall"), false, 3., false, false);

		Pawn->SetActorLocation(Before, false, nullptr, ETeleportType::TeleportPhysics);
		SetStance(false, true);
		const FVector Low = Pawn->GetActorLocation();
		UBoxComponent* Front = AddBlocker(FVector(Low.X + Radius - .2 + 20., Low.Y, Floor + 100.), FVector(20, 200, 100));
		Move->SetLowStance(true, false);
		Move->Crouch(false);
		TestTrue(TEXT("Rises from prone to a crouch against a wall"), Move->IsCrouching() && !Move->IsProne());
		Front->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SetStance(false, false);
		Pawn->SetActorLocation(Before, false, nullptr, ETeleportType::TeleportPhysics);
		Fixture.TickTestWorld(Dt);
	}

	auto View = [&]()
	{
		FMinimalViewInfo Camera;
		for (int32 Frame = 0; Frame < 30; ++Frame)
		{
			Pawn->CalcCamera(Dt, Camera);
		}
		return Camera;
	};
	const FVector Center = View().Location;
	TestEqual(TEXT("Standing camera returns to eye height"), Center.Z - Floor, 164.0, 1.0);
	Move->SetLeanInput(1);
	Fixture.TickTestWorld(Dt);
	const FMinimalViewInfo Open = View();
	TestTrue(TEXT("Right lean moves the camera and rolls the view"),
		Open.Location.Y > Center.Y + 25 && FMath::Abs(Open.Rotation.Roll) > 4);
	TestEqual(TEXT("Gameplay and settled camera positions agree"), Pawn->GetPawnViewLocation(), Open.Location, 0.1f);
	// A camera-only obstruction can sit inside the horizontal capsule radius.
	UBoxComponent* Wall = AddBlocker(Center + FVector(0, 18, 0), FVector(100, 2, 100));
	Wall->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	TestTrue(TEXT("Camera stays on the near side of the wall"), View().Location.Y < Center.Y + 16);
	TestTrue(TEXT("Gameplay view obeys the same wall"), Pawn->GetPawnViewLocation().Y < Center.Y + 16);
	Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Move->SetLeanInput(0);

	Move->SetSprintHeld(true);
	for (int32 Frame = 0; Frame < 12; ++Frame)
	{
		Pawn->AddMovementInput(FVector::ForwardVector, 1.f, true);
		Fixture.TickTestWorld(Dt);
	}
	TestTrue(TEXT("Forward input actually accelerates the pawn into sprint"), Move->IsSprinting() && Move->Velocity.X > 680);
	const double LaunchZ = Pawn->GetActorLocation().Z;
	Pawn->Jump();
	Fixture.TickTestWorld(Dt);
	Pawn->StopJumping();
	TestTrue(TEXT("Ground jump retains sprint momentum"), Move->IsFalling() && Move->Velocity.X > 680 && Move->Velocity.Z > 350);
	const double FirstVerticalSpeed = Move->Velocity.Z;
	Pawn->Jump();
	Fixture.TickTestWorld(Dt);
	Pawn->StopJumping();
	TestTrue(TEXT("Midair jump cannot renew the impulse"), Move->Velocity.Z < FirstVerticalSpeed);
	double Apex = 0;
	int32 FlightFrames = 2;
	while (Move->IsFalling() && FlightFrames < 90)
	{
		// Gain sideways speed, then hold forward so the landing frame accelerates towards sprint.
		Pawn->AddMovementInput(FlightFrames < 14 ? FVector::RightVector : FVector::ForwardVector, 1.f, true);
		Fixture.TickTestWorld(Dt);
		if (FlightFrames == 13)
		{
			TestEqual(TEXT("Air control reaches the sideways limit after 200 ms"), Move->Velocity.Y, 200.0, 1.0);
			TestEqual(TEXT("Air control preserves the run-up"), Move->Velocity.X, 695.0, 5.0);
		}
		Apex = FMath::Max(Apex, Pawn->GetActorLocation().Z - LaunchZ);
		++FlightFrames;
	}
	TestTrue(TEXT("Pawn lands and is ready to jump again"), Move->IsMovingOnGround() && Pawn->CanJump());
	TestTrue(TEXT("Landing retains 79% plus at most one frame of ground acceleration"),
		Move->Velocity.Size2D() > 568 && Move->Velocity.Size2D() < 655);
	TestEqual(TEXT("Jump arc matches configured height"), Apex, double(Move->GetMaxJumpHeight()), 3.0);
	TestEqual(TEXT("Air time matches launch and gravity"), FlightFrames * Dt,
		2.f * Move->Motion.JumpSpeed / FMath::Abs(Move->GetGravityZ()), 2.f * Dt);

	// The crouch toggle (C) is remembered in flight without shrinking the airborne hitbox.
	Pawn->Jump();
	Fixture.TickTestWorld(Dt);
	Pawn->StopJumping();
	TestTrue(TEXT("Second ground jump takes off"), Move->IsFalling());
	Move->SetLowStance(true, false);
	for (int32 Frame = 0; Frame < 90 && Move->IsFalling(); ++Frame)
	{
		Fixture.TickTestWorld(Dt);
		if (Move->IsFalling() && !TestTrue(TEXT("Airborne crouch waits for the floor"),
			!Move->IsCrouching() && Capsule->GetScaledCapsuleHalfHeight() == StandingHeight))
		{
			return false;
		}
	}
	Fixture.TickTestWorld(Dt);
	TestTrue(TEXT("Queued crouch applies on landing"), Move->IsMovingOnGround() && Move->IsCrouching() && !Move->IsProne());
	Fixture.ForwardErrorMessages(this);
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMatchMotionTest, "CallOfProMod.Movement.MatchMotion",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FMatchMotionTest::RunTest(const FString& Parameters)
{
	namespace Rules = MatchMotion;
	using EStance = Rules::EStance;
	const FVector Forward = FVector::ForwardVector;
	const FVector Right = FVector::RightVector;
	const FVector Diagonal = (Forward + Right).GetSafeNormal();
	auto Walk = [&](const FVector& Input, EStance Stance) { return Rules::Speed(Input, Forward, Stance, false); };
	auto Run = [&](const FVector& Input) { return Rules::Speed(Input, Forward, EStance::Stand, true); };
	TestEqual(TEXT("Walk"), Walk(Forward, EStance::Stand), 482.6, .1);
	TestEqual(TEXT("Strafe"), Walk(Right, EStance::Stand), 386.1, .1);
	TestEqual(TEXT("Backwards"), Walk(-Forward, EStance::Stand), 337.8, .1);
	TestEqual(TEXT("Diagonal"), Walk(Diagonal, EStance::Stand), 482.6, .1);
	TestEqual(TEXT("Crouch"), Walk(Forward, EStance::Crouch), 313.7, .1);
	TestEqual(TEXT("Prone"), Walk(Forward, EStance::Prone), 72.4, .1);
	TestEqual(TEXT("Sprint"), Run(Forward), 723.9, .1);
	TestEqual(TEXT("Light input keeps the top speed of its direction"), Walk(Forward * .3, EStance::Stand), 482.6, .1);

	for (const int32 Hz : {30, 60, 120, 240})
	{
		const FString Label = FString::Printf(TEXT("%d Hz: "), Hz);
		const float Dt = 1.f / Hz;
		auto Simulate = [&](FVector Velocity, const FVector& Wish, float Heavy, double Seconds)
		{
			for (int32 Frame = 0; Frame < FMath::RoundToInt32(Seconds * Hz); ++Frame)
			{
				Velocity = Rules::GroundStep(Velocity, Wish, EStance::Stand, Heavy, Dt);
			}
			return Velocity;
		};
		const FVector Running = Simulate(FVector::ZeroVector, Forward * Run(Forward), 0.f, .5);
		TestEqual(Label + TEXT("full sprint within half a second"), Running.X, 723.9, .5);
		TestEqual(Label + TEXT("release stops a sprint within half a second"), Simulate(Running, FVector::ZeroVector, 0.f, .5).Size2D(), 0., .1);
		TestTrue(Label + TEXT("heavy legs brake harder"), Simulate(Running, FVector::ZeroVector, Rules::HeavySeconds, .1).X + 50. <
			Simulate(Running, FVector::ZeroVector, 0.f, .1).X);

		const FVector Straight = Rules::AirStep(Running, Forward * Walk(Forward, EStance::Stand), Dt);
		TestTrue(Label + TEXT("holding forward in the air adds nothing to a sprint"), Straight == Running);
		// Keep the wish just inside the limit, as a player does by turning with the strafe.
		FVector Strafe = Running;
		const double Wish = Walk(Diagonal, EStance::Stand);
		const double Flight = 2. * Rules::JumpSpeed(0.f) / Rules::Gravity;
		for (int32 Frame = 0; Frame < FMath::RoundToInt32(Flight * Hz); ++Frame)
		{
			const FVector Heading = Strafe.GetSafeNormal2D();
			const double Along = FMath::Min(1., (Wish - Wish * Dt) / Strafe.Size2D());
			const FVector Side = FVector(-Heading.Y, Heading.X, 0.);
			Strafe = Rules::AirStep(Strafe, (Heading * Along + Side * FMath::Sqrt(1. - Along * Along)) * Wish, Dt);
		}
		AddInfo(Label + FString::Printf(TEXT("perfect strafe jump from sprint reaches %.1f cm/s"), Strafe.Size2D()));
		TestTrue(Label + TEXT("a strafe jump gains some speed"), Strafe.Size2D() > Running.X + 100. && Strafe.Size2D() < Running.X + 250.);

		Rules::FStamina Stamina;
		TestTrue(Label + TEXT("walking off a ledge has no landing penalty"), Rules::Land(Stamina, Strafe) == Strafe && !Stamina.Heavy);
		Stamina.bJumped = true;
		const FVector Landed = Rules::Land(Stamina, Strafe);
		TestTrue(Label + TEXT("a jump leaves heavy legs"), Landed.Size2D() < Rules::WalkSpeed * 1.4 && Stamina.Heavy == Rules::HeavySeconds &&
			Rules::JumpSpeed(Stamina.Heavy) < .7 * Rules::JumpSpeed(0.f));

		Stamina = {};
		auto Advance = [&](bool bWanted, bool bGrounded, double Seconds)
		{
			double Sprinted = 0.;
			for (int32 Frame = 0; Frame < FMath::RoundToInt32(Seconds * Hz); ++Frame)
			{
				Rules::Advance(Stamina, bWanted, true, bGrounded, Dt);
				if (Stamina.bSprinting) Sprinted += Dt;
			}
			return Sprinted;
		};
		TestEqual(Label + TEXT("no sprint starts in the air"), Advance(true, false, .1), 0., 1.e-4);
		TestEqual(Label + TEXT("four seconds of sprint, once per key press"), Advance(true, true, 6.), 4., 2.1 / Hz);
		Advance(false, true, .1);
		Stamina.Breath = 0.f;
		Advance(false, true, .5);
		TestEqual(Label + TEXT("too tired after half a second"), Advance(true, true, 1.), 0., 1.e-4);
		Advance(false, true, 1.);
		TestTrue(Label + TEXT("rested enough"), Advance(true, true, .5) > .4);
	}
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMatchPawnTest, "CallOfProMod.Movement.MatchPawn",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FMatchPawnTest::RunTest(const FString& Parameters)
{
	FTestWorldWrapper Fixture;
	if (!Fixture.CreateTestWorld(EWorldType::Game) || !Fixture.BeginPlayInTestWorld())
	{
		Fixture.ForwardErrorMessages(this);
		return false;
	}
	UWorld* World = Fixture.GetTestWorld();
	AActor* Ground = World->SpawnActor<AActor>();
	UBoxComponent* Box = NewObject<UBoxComponent>(Ground);
	Ground->SetRootComponent(Box);
	Box->InitBoxExtent(FVector(20000, 20000, 5));
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionResponseToAllChannels(ECR_Block);
	Box->SetWorldLocation(FVector(0, 0, -5));
	Box->RegisterComponent();
	const auto* Mode = World->GetAuthGameMode<ACallOfProModGameMode>();
	auto* Pawn = Mode && Mode->DefaultPawnClass ?
		World->SpawnActor<ACallOfProModCharacter>(Mode->DefaultPawnClass, FVector(0, 0, 115), FRotator::ZeroRotator) : nullptr;
	auto* Move = Pawn ? Cast<UClassicMovementComponent>(Pawn->GetCharacterMovement()) : nullptr;
	if (!TestNotNull(TEXT("Pawn with classic movement"), Move)) return false;
	TestFalse(TEXT("Solo keeps the standard movement"), Move->UsesMatchMotion());
	const float StandardGravity = Move->GetGravityZ();

	// The pawn already plays, so its match weapon stays off and only the movement follows the rules.
	auto* State = World->SpawnActor<ASearchDestroyGameState>();
	if (!TestTrue(TEXT("Match state in place"), State && World->GetGameState() == State)) return false;
	TestFalse(TEXT("A standard match keeps the standard movement"), Move->UsesMatchMotion());
	State->bProMod = true;
	TestTrue(TEXT("ProMod gravity"), Move->UsesMatchMotion() && Move->GetGravityZ() < 2.f * StandardGravity);

	constexpr float Dt = 1.f / 60.f;
	Move->bRunPhysicsWithNoController = true;
	Move->SetMovementMode(MOVE_Falling);
	auto Tick = [&](const FVector& Input, int32 Frames)
	{
		for (int32 Frame = 0; Frame < Frames; ++Frame)
		{
			if (!Input.IsZero()) Pawn->AddMovementInput(Input, 1.f, true);
			Fixture.TickTestWorld(Dt);
		}
	};
	Tick(FVector::ZeroVector, 30);
	if (!TestTrue(TEXT("Pawn settles onto the test floor"), Move->IsMovingOnGround())) return false;
	Tick(FVector::ForwardVector, 40);
	TestEqual(TEXT("Walk"), Move->Velocity.X, 482.6, 1.);
	Tick(FVector::RightVector, 60);
	TestEqual(TEXT("Strafe"), Move->Velocity.Y, 386.1, 1.);
	Tick(-FVector::ForwardVector, 60);
	TestEqual(TEXT("Backwards"), Move->Velocity.X, -337.8, 1.);
	Move->SetClassPace(.95f);
	Tick(FVector::ForwardVector, 60);
	TestEqual(TEXT("Assault is slower"), Move->Velocity.X, 458.5, 1.);
	Move->SetClassPace(1.f);
	Move->SetAimPace(.4f);
	Tick(FVector::ForwardVector, 60);
	TestEqual(TEXT("Raised sights"), Move->Velocity.X, 193., 2.);
	Move->SetAimPace(1.f);

	Move->SetSprintHeld(true);
	Tick(FVector::ForwardVector, 2);
	Move->SetSprintHeld(false);
	Tick(FVector::ForwardVector, 40);
	TestTrue(TEXT("One tap keeps the sprint going"), Move->IsSprinting());
	TestEqual(TEXT("Sprint"), Move->Velocity.X, 723.9, 1.);

	auto* Prediction = static_cast<FNetworkPredictionData_Client_Character*>(Move->GetPredictionData_Client());
	const FSavedMovePtr Saved = Prediction->AllocateNewMove();
	Saved->SetMoveFor(Pawn, Dt, FVector::ForwardVector, *Prediction);
	Move->EndSprint();
	TestFalse(TEXT("The weapon ends the sprint"), Move->IsSprinting());
	Saved->PrepMoveFor(Pawn);
	TestTrue(TEXT("A replayed move starts with the stamina of that moment"), Move->IsSprinting());

	auto Jump = [&]()
	{
		const double LaunchZ = Pawn->GetActorLocation().Z;
		double Apex = 0.;
		Pawn->Jump();
		Tick(FVector::ForwardVector, 1);
		Pawn->StopJumping();
		TestTrue(TEXT("Takes off"), Move->IsFalling());
		for (int32 Frame = 0; Frame < 90 && Move->IsFalling(); ++Frame)
		{
			Apex = FMath::Max(Apex, Pawn->GetActorLocation().Z - LaunchZ);
			Tick(FVector::ForwardVector, 1);
		}
		TestEqual(TEXT("The drop is measured from the highest point"), Move->GetDrop(), Apex, 3.);
		return Apex;
	};
	TestEqual(TEXT("Jump height"), Jump(), 99.06, 3.);
	TestTrue(TEXT("Lands slower than the sprint"), Move->IsMovingOnGround() && !Move->IsSprinting() && Move->Velocity.X < 520.);
	TestEqual(TEXT("The next jump is lower"), Jump(), 39.6, 3.);
	Tick(FVector::ZeroVector, 120);
	TestTrue(TEXT("Stands still"), Move->IsMovingOnGround() && Move->Velocity.Size2D() < 1. && Move->GetDrop() < 1.);

	State->bProMod = false;
	Move->SetSprintHeld(false);
	Tick(FVector::ForwardVector, 60);
	TestEqual(TEXT("Standard walk returns with the standard rules"), Move->Velocity.X, 490., 1.);
	Fixture.ForwardErrorMessages(this);
	return !HasAnyErrors();
}

#endif
