#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/World.h"
#include "Equipment/FieldGrenadeFlight.h"
#include "Equipment/FieldGrenadeTuning.h"
#include "Tests/AutomationCommon.h"

namespace GrenadeFlightTests
{
	UBoxComponent* Block(UWorld& World, FVector Center, FVector Size, FRotator Turn = FRotator::ZeroRotator)
	{
		AActor* Owner = World.SpawnActor<AActor>();
		auto* Box = NewObject<UBoxComponent>(Owner);
		Owner->SetRootComponent(Box);
		Box->InitBoxExtent(Size * .5);
		Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Box->SetCollisionObjectType(ECC_WorldStatic);
		Box->SetCollisionResponseToAllChannels(ECR_Block);
		Box->SetWorldLocationAndRotation(Center, Turn);
		Box->RegisterComponent();
		return Box;
	}

	/** A ball with the collision and flight settings of a thrown grenade. */
	template<class T>
	T* Throw(UWorld& World, FVector From, FVector Velocity)
	{
		AActor* Owner = World.SpawnActor<AActor>();
		auto* Ball = NewObject<USphereComponent>(Owner);
		Owner->SetRootComponent(Ball);
		Ball->InitSphereRadius(FieldGrenadeTuning::Radius);
		Ball->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Ball->SetCollisionObjectType(ECC_WorldDynamic);
		Ball->SetCollisionResponseToAllChannels(ECR_Ignore);
		Ball->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
		Ball->SetWorldLocation(From);
		Ball->RegisterComponent();
		auto* Flight = NewObject<T>(Owner);
		Flight->SetUpdatedComponent(Ball);
		Flight->bShouldBounce = true;
		Flight->Bounciness = .4f;
		Flight->Friction = .5f;
		Flight->BounceVelocityStopSimulatingThreshold = 70.f;
		Flight->bForceSubStepping = true;
		Flight->MaxSimulationTimeStep = 1.f / 90.f;
		Flight->MaxSimulationIterations = 12;
		Flight->Velocity = Velocity;
		Flight->RegisterComponent();
		return Flight;
	}

	FVector At(const UProjectileMovementComponent* Flight) { return Flight->GetOwner()->GetActorLocation(); }
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrenadeFlightTest, "CallOfProMod.Field.GrenadeFlight",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGrenadeFlightTest::RunTest(const FString& Parameters)
{
	using namespace FieldGrenadePhysics;
	using namespace GrenadeFlightTests;
	const FVector Up = FVector::UpVector;
	const FVector Falling(600., 0., -500.);
	const FVector OffStone = Rebound(Falling, Up, SurfaceOf(EFieldBounce::Hard), BallGrip);
	const FVector OffSteel = Rebound(Falling, Up, SurfaceOf(EFieldBounce::Metal), BallGrip);
	const FVector OffWood = Rebound(Falling, Up, SurfaceOf(EFieldBounce::Wood), BallGrip);
	const FVector OffSand = Rebound(Falling, Up, SurfaceOf(EFieldBounce::Loose), BallGrip);
	TestTrue(TEXT("Steel throws a grenade up most, then stone, wood and loose ground"),
		OffSteel.Z > OffStone.Z && OffStone.Z > OffWood.Z && OffWood.Z > OffSand.Z && OffSand.Z > 0.);
	TestTrue(TEXT("Steel carries a grenade no further than stone"), OffSteel.X <= OffStone.X &&
		SurfaceOf(EFieldBounce::Metal).Roll >= SurfaceOf(EFieldBounce::Hard).Roll);
	for (const FVector& Out : { OffStone, OffSteel, OffWood, OffSand })
		TestTrue(TEXT("A hit takes speed and never turns the grenade back"), Out.X > 0. && Out.Size() < Falling.Size());
	TestEqual(TEXT("A slow hit rolls on"), Rebound(FVector(200., 0., -30.), Up, SurfaceOf(EFieldBounce::Hard), BallGrip), FVector(200., 0., 0.));
	TestEqual(TEXT("Speed away from the surface stays"), Rebound(FVector(200., 0., 30.), Up, SurfaceOf(EFieldBounce::Hard), BallGrip), FVector(200., 0., 30.));
	TestTrue(TEXT("A can stops sooner than a ball"), Rebound(Falling, Up, SurfaceOf(EFieldBounce::Hard), CanGrip).X < OffStone.X);
	TestTrue(TEXT("Lies still on a floor, not on a steep slope or a wall"), Holds(Up, .42) &&
		!Holds(FVector(.5, 0., .866), .42) && !Holds(FVector::ForwardVector, .42) && !Holds(-Up, .42));

	for (const int32 Rate : { 30, 60, 144 })
	{
		const double Dt = 1. / Rate;
		const FShape Can{ 3., 5.4 };
		FTumble Tumble;
		Tumble.Reset(FQuat::Identity, FVector::ForwardVector);
		for (int32 Frame = 0; Frame < Rate / 2; ++Frame) Tumble.Step(FVector(900. * Dt, 0., 0.), FVector::ZeroVector, Can, Dt);
		TestTrue(TEXT("It turns head over heels in the air"), FMath::Abs(Tumble.Turn.GetAxisY().Y - 1.) < .001 && !Tumble.Turn.Equals(FQuat::Identity, .1));
		for (int32 Frame = 0; Frame < Rate; ++Frame) Tumble.Step(FVector(80. * Dt, 0., 0.), Up, Can, Dt);
		TestTrue(TEXT("It rolls on its side, across the way it goes"), FMath::Abs(Tumble.Turn.GetAxisZ().Y) > .99);
		const FVector Side = Tumble.Turn.GetAxisX();
		Tumble.Step(FVector(80. * Dt, 0., 0.), Up, Can, Dt);
		const FVector Turned = Side ^ Tumble.Turn.GetAxisX();
		TestTrue(TEXT("It rolls forward without slipping"), FMath::IsNearlyEqual(FMath::Asin(Turned.Y), 80. * Dt / Can.Radius, .02));
		for (int32 Frame = 0; Frame < Rate; ++Frame) Tumble.Step(FVector::ZeroVector, Up, Can, Dt);
		const FQuat Rest = Tumble.Turn;
		Tumble.Step(FVector::ZeroVector, Up, Can, Dt);
		TestTrue(TEXT("At rest it lies on the ground and stays"), FMath::IsNearlyEqual(Tumble.Depth, Can.Radius, .05) && Tumble.Turn.Equals(Rest, .001));
	}

	FTestWorldWrapper Fixture;
	if (!Fixture.CreateTestWorld(EWorldType::Game) || !Fixture.BeginPlayInTestWorld())
	{
		Fixture.ForwardErrorMessages(this);
		return false;
	}
	UWorld* World = Fixture.GetTestWorld();
	Block(*World, FVector(0, 0, -5), FVector(8000, 8000, 10));
	Block(*World, FVector(300, 2000, 150), FVector(20, 400, 600));
	const FVector From(0, 0, 150);
	const FVector Speed(1120, 0, 180);
	auto* Ball = Throw<UFieldGrenadeFlight>(*World, From, Speed);
	Ball->UseSurfaces(true);
	auto* Twin = Throw<UFieldGrenadeFlight>(*World, From + FVector(0, 100, 0), Speed);
	Twin->UseSurfaces(true);
	auto* Tin = Throw<UFieldGrenadeFlight>(*World, From + FVector(0, 200, 0), Speed);
	Tin->UseSurfaces(false);
	// A slow touch against a wall may not leave the grenade hanging there.
	auto* Touch = Throw<UFieldGrenadeFlight>(*World, FVector(270, 2000, 300), FVector(60, 0, 0));
	Touch->UseSurfaces(true);
	const FVector Hard(2387.6 * .8, 0, 304.8);
	auto* Match = Throw<UFieldGrenadeFlight>(*World, From - FVector(0, 100, 0), Hard);
	auto* Engine = Throw<UProjectileMovementComponent>(*World, From - FVector(0, 200, 0), Hard);
	bool bSame = true;
	double Rolled = 0.;
	FVector Last = At(Ball);
	for (int32 Frame = 0; Frame < 240; ++Frame)
	{
		Fixture.TickTestWorld(1.f / 60.f);
		bSame &= (At(Match) - At(Engine)).Equals(FVector(0, 100, 0), .01);
		const FVector Now = At(Ball);
		if (Now.Z < 7. && Last.Z < 7.) Rolled += FVector::Dist2D(Now, Last);
		Last = Now;
	}
	TestTrue(TEXT("A ProMod throw keeps the bounce of the engine"), bSame && At(Match).X > 500.);
	TestTrue(TEXT("Equal throws land at the same place"), (At(Twin) - At(Ball)).Equals(FVector(0, 100, 0), .01));
	TestTrue(FString::Printf(TEXT("It rolls before it stops, %.0f cm"), Rolled), Rolled > 40. && Rolled < 500.);
	TestTrue(TEXT("It lies still on the floor"), Ball->Velocity.IsNearlyZero() && FMath::Abs(Last.Z - FieldGrenadeTuning::Radius) < 1.);
	TestTrue(FString::Printf(TEXT("It ends within reach of the old throw, at %.0f cm"), Last.X), Last.X > 1100. && Last.X < 1600.);
	TestTrue(TEXT("A can ends closer"), At(Tin).X < Last.X);
	TestTrue(TEXT("It falls down a wall"), At(Touch).Z < 10. && At(Touch).X < 290.);
	return true;
}

#endif
