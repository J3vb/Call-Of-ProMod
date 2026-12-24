#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Audio/Footsteps.h"
#include "CallOfProModCharacter.h"
#include "CallOfProModGameMode.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Movement/ClassicMovementComponent.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAudioFootstepTest, "CallOfProMod.Audio.Footsteps",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FAudioFootstepTest::RunTest(const FString& Parameters)
{
	using namespace ProMod::FieldAudio;
	FTestWorldWrapper Fixture;
	if (!Fixture.CreateTestWorld(EWorldType::Game) || !Fixture.BeginPlayInTestWorld())
	{
		Fixture.ForwardErrorMessages(this);
		return false;
	}
	UWorld* World = Fixture.GetTestWorld();
	auto* Ground = World->SpawnActor<AActor>();
	auto* Floor = NewObject<UBoxComponent>(Ground);
	Ground->SetRootComponent(Floor);
	Floor->InitBoxExtent(FVector(3500,3500,5));
	Floor->SetWorldLocation(FVector(0,0,-5));
	Floor->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Floor->SetCollisionResponseToAllChannels(ECR_Block);
	Floor->RegisterComponent();

	// Match simple collision hits, including meshes with several material slots.
	auto* Probe = NewObject<UStaticMeshComponent>(Ground);
	auto Surface = [&](const TCHAR* Map, const TCHAR* Mesh, const TCHAR* Expected)
	{
		const FString Path = FString::Printf(TEXT("/Game/ProMod/Maps/%s/Meshes/%s.%s"), Map, Mesh, Mesh);
		auto* Asset = LoadObject<UStaticMesh>(nullptr, *Path);
		if (!TestNotNull(Mesh, Asset)) return;
		Probe->SetStaticMesh(Asset);
		FHitResult Hit(Ground, Probe, FVector::ZeroVector, FVector::UpVector);
		TestEqual(Mesh, FString(StepSurface(Hit)), FString(Expected));
		if (Asset->GetFName() == TEXT("SM_Court"))
		{
			Hit.ImpactNormal = FVector::ForwardVector;
			TestEqual(TEXT("Court wall is not loose sand"), FString(StepSurface(Hit)), FString(TEXT("Concrete")));
		}
	};
	Surface(TEXT("Crash"), TEXT("SM_Roads"), TEXT("Concrete"));
	Surface(TEXT("Crash"), TEXT("SM_Tail"), TEXT("Metal"));
	Surface(TEXT("Wawa"), TEXT("SM_Court"), TEXT("Sand"));
	Surface(TEXT("Wawa"), TEXT("SM_PineStep"), TEXT("Wood"));
	Surface(TEXT("Wawa"), TEXT("SM_PineCrate"), TEXT("Wood"));
	Surface(TEXT("Crash"), TEXT("SM_Pallets"), TEXT("Wood"));
	Surface(TEXT("Wawa"), TEXT("SM_SteelBin"), TEXT("Metal"));

	const auto* Mode = World->GetAuthGameMode<ACallOfProModGameMode>();
	if (!TestNotNull(TEXT("Test game mode"), Mode)) return false;
	auto* Pawn = World->SpawnActor<ACallOfProModCharacter>(Mode->DefaultPawnClass, FVector(0,0,230), FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("Configured player pawn"), Pawn)) return false;
	auto* Move = Pawn->GetClassicMovement();
	Move->bRunPhysicsWithNoController = true;
	Move->SetMovementMode(MOVE_Falling);

	FFootsteps Listener;
	TArray<FString> Calls;
	double Highest = 15.;
	auto Receive = [&](ACallOfProModCharacter& Source, const FString& Cue, EProfile Profile, FVector Origin)
	{
		TestTrue(TEXT("One source at the player's feet"), &Source == Pawn &&
			FVector::Dist2D(Origin, Pawn->GetActorLocation()) < 1. && Origin.Z > -15. && Origin.Z < Highest);
		const EProfile Expected = Cue.EndsWith(TEXT("Soft")) || Cue.EndsWith(TEXT("Crawl")) ? EProfile::Soft :
			Cue.EndsWith(TEXT("Sprint")) || Cue.EndsWith(TEXT("Land")) ? EProfile::Heavy : EProfile::Step;
		TestTrue(TEXT("Contact uses the intended distance profile"), Profile == Expected);
		Calls.Add(Cue);
	};
	constexpr float Dt = 1.f / 60.f;
	auto Run = [&](int32 Frames, bool bMove = false)
	{
		for (int32 Frame = 0; Frame < Frames; ++Frame)
		{
			if (bMove) Pawn->AddMovementInput(FVector::ForwardVector, 1.f, true);
			Fixture.TickTestWorld(Dt);
			Listener.Update(*World, Dt, Receive);
		}
	};
	Run(60);
	TestTrue(TEXT("Spawn lands silently"), Move->IsMovingOnGround() && Calls.IsEmpty());
	auto Gait = [&](const TCHAR* Cue, int32 Count)
	{
		Calls.Reset();
		Listener.Reset();
		Run(1);
		Run(60, true);
		TestEqual(Cue, Calls.Num(), Count);
		for (const FString& Call : Calls) TestEqual(TEXT("Resolved gait"), Call, FString(Cue));
		Move->StopMovementImmediately();
		Calls.Reset();
		Run(15);
		TestTrue(TEXT("Stopped pawn stays silent"), Calls.IsEmpty());
	};
	Gait(TEXT("Movement.Concrete.Walk"), 3);
	Move->SetSprintHeld(true);
	Gait(TEXT("Movement.Concrete.Sprint"), 4);
	Move->SetLowStance(true, false);
	Gait(TEXT("Movement.Concrete.Soft"), 3);
	Move->SetLowStance(false, true);
	Gait(TEXT("Movement.Stance.Crawl"), 2);
	Move->SetLowStance(false, false);
	Move->SetSprintHeld(false);
	Run(3);
	Pawn->Jump();
	Run(1);
	Pawn->StopJumping();
	Run(65);
	TestEqual(TEXT("One takeoff and one landing"), Calls.Num(), 2);
	if (Calls.Num() == 2)
	{
		TestEqual(TEXT("Jump"), Calls[0], FString(TEXT("Movement.Concrete.Jump")));
		TestEqual(TEXT("Land"), Calls[1], FString(TEXT("Movement.Concrete.Land")));
	}
	Calls.Reset();
	Move->Velocity = FVector(695,0,0);
	Pawn->SetActorLocation(Pawn->GetActorLocation() + FVector(650,0,0), false, nullptr, ETeleportType::TeleportPhysics);
	for (int32 Frame = 0; Frame < 20; ++Frame) Listener.Update(*World, Dt, Receive);
	TestTrue(TEXT("Teleport and stale velocity produce no contacts"), Calls.IsEmpty());

	// Only level geometry can be climbed.
	Floor->SetCollisionObjectType(ECC_WorldStatic);
	auto* Block = NewObject<UBoxComponent>(Ground);
	Block->InitBoxExtent(FVector(150,150,60));
	Block->SetWorldLocation(FVector(-750,0,60));
	Block->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Block->SetCollisionObjectType(ECC_WorldStatic);
	Block->SetCollisionResponseToAllChannels(ECR_Block);
	Block->RegisterComponent();
	Move->StopMovementImmediately();
	Pawn->SetActorLocation(FVector(-954,0,98.2), false, nullptr, ETeleportType::TeleportPhysics);
	Listener.Reset();
	Run(30);
	Calls.Reset();
	Highest = 140.;
	Pawn->Jump();
	Run(1, true);
	Pawn->StopJumping();
	TestTrue(TEXT("Climbs the block"), Move->IsMantling());
	for (int32 Frame = 0; Frame < 90; ++Frame) Run(1, Move->IsMantling());
	TestTrue(TEXT("Stands on the block"), Move->IsMovingOnGround() && Pawn->GetActorLocation().Z > 200.);
	TestEqual(TEXT("Climb contacts"), FString::Join(Calls, TEXT(" ")),
		FString(TEXT("Movement.Climb.Grab Movement.Climb.Over Movement.Concrete.Land")));
	return !HasAnyErrors();
}
#endif
