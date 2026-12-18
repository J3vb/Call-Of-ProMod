#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "CallOfProModCharacter.h"
#include "CallOfProModGameMode.h"
#include "Camera/CameraTypes.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Movement/ClassicMotion.h"
#include "Movement/ClassicMovementComponent.h"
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

#endif
