#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/Physics/FieldCorpse.h"
#include "Effects/Physics/FieldPhysics.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/FieldView.h"
#include "HAL/PlatformTime.h"
#include "Match/SearchDestroyState.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Tests/AutomationCommon.h"

namespace FieldPhysicsTests
{
	void Block(UWorld& World, FVector Center, FVector Size)
	{
		AActor* Owner = World.SpawnActor<AActor>();
		auto* Box = NewObject<UBoxComponent>(Owner);
		Owner->SetRootComponent(Box);
		Box->InitBoxExtent(Size * .5);
		Box->SetCollisionProfileName(TEXT("BlockAll"));
		Box->SetWorldLocation(Center);
		Box->RegisterComponent();
	}

	UStaticMeshComponent* Can(UWorld& World, UStaticMesh* Mesh, FVector At)
	{
		auto* Actor = World.SpawnActor<AStaticMeshActor>(At, FRotator::ZeroRotator);
		Actor->Tags.Add(UFieldPhysics::LooseTag);
		auto* Part = Actor->GetStaticMeshComponent();
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetStaticMesh(Mesh);
		Part->SetWorldScale3D(FVector(.07, .07, .12));
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return Part;
	}

	/** An operator who has just started the clip of a fall. */
	UFieldView* Stand(UWorld& World, FVector At, uint8 Faction)
	{
		AActor* Owner = World.SpawnActor<AActor>();
		auto* Feet = NewObject<USceneComponent>(Owner);
		Owner->SetRootComponent(Feet);
		Feet->SetWorldLocation(At);
		Feet->RegisterComponent();
		auto* View = NewObject<UFieldView>(Owner);
		if (!View->Setup(Owner, Feet, false, Faction, FieldWeapon::Kestrel)) return nullptr;
		View->GetDriver()->TickAnimation(0.f, false);
		View->GetDriver()->RefreshBoneTransforms();
		return View;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFieldPhysicsTest, "CallOfProMod.Field.Physics",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFieldPhysicsTest::RunTest(const FString& Parameters)
{
	using namespace FieldPhysicsTests;
	FTestWorldWrapper Fixture;
	if (!Fixture.CreateTestWorld(EWorldType::Game) || !Fixture.BeginPlayInTestWorld())
	{
		Fixture.ForwardErrorMessages(this);
		return false;
	}
	UWorld* World = Fixture.GetTestWorld();
	auto* Physics = World->GetSubsystem<UFieldPhysics>();
	auto* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (!TestNotNull(TEXT("Physics"), Physics) || !TestNotNull(TEXT("Cube"), Cube)) return false;
	Block(*World, FVector(0, 0, -50), FVector(20000, 20000, 100));
	auto Run = [&](float Seconds)
	{
		for (int32 Frame = 0; Frame < FMath::RoundToInt(Seconds * 60.f); ++Frame) Fixture.TickTestWorld(1.f / 60.f);
	};

	// Loose things.
	auto* Hit = Can(*World, Cube, FVector(0, 0, 6));
	auto* Beside = Can(*World, Cube, FVector(0, 300, 6));
	Block(*World, FVector(2000, 60, 100), FVector(20, 400, 200));
	auto* Open = Can(*World, Cube, FVector(1800, 0, 6));
	auto* Behind = Can(*World, Cube, FVector(2150, 0, 6));
	for (int32 I = 0; I < 30; ++I) Can(*World, Cube, FVector(-3000 + 20 * (I % 6), 20 * (I / 6), 6));
	Physics->Gather();
	const FVector Home = Hit->GetComponentLocation();
	const FVector Still = Beside->GetComponentLocation();
	Physics->Shot(FVector(-500, 0, 6), FVector(-100, 0, 6));
	TestEqual(TEXT("A shot that stops in front of it does nothing"), Physics->CountMoving(), 0);
	Physics->Shot(FVector(-500, 0, 6), FVector(900, 0, 6));
	TestEqual(TEXT("Only the thing in the line of fire moves"), Physics->CountMoving(), 1);
	Run(.25f);
	TestTrue(TEXT("It flies up and away from the shooter"), Hit->GetComponentLocation().X > Home.X + 40. && Hit->GetComponentLocation().Z > Home.Z + 5.);
	FHitResult Seen;
	FCollisionQueryParams Query;
	const FVector Flying = Hit->Bounds.Origin;
	TestFalse(TEXT("Nothing in the game notices it"), World->LineTraceSingleByChannel(Seen, Flying - FVector(0, 40, 0), Flying + FVector(0, 40, 0), ECC_Visibility, Query) ||
		World->LineTraceSingleByChannel(Seen, Flying - FVector(0, 40, 0), Flying + FVector(0, 40, 0), ECC_Pawn, Query));
	Run(7.f);
	TestEqual(TEXT("It costs nothing once it lies still"), Physics->CountMoving(), 0);
	TestTrue(TEXT("It lies on the ground"), Hit->GetComponentLocation().Z > 1. && Hit->GetComponentLocation().Z < 12.);
	TestTrue(TEXT("Its neighbour never moved"), Beside->GetComponentLocation().Equals(Still, .01));
	Physics->Blast(FVector(1900, 0, 5));
	Run(.2f);
	TestTrue(TEXT("An explosion throws what it reaches"), Open->GetComponentLocation().X < 1790.);
	TestTrue(TEXT("A wall protects what is behind it"), Behind->GetComponentLocation().Equals(FVector(2150, 0, 6), .01));
	Physics->Blast(FVector(-2950, 40, 5));
	TestTrue(FString::Printf(TEXT("The budget holds, %d moving"), Physics->CountMoving()),
		Physics->CountMoving() <= UFieldPhysics::MaxLoose && Physics->CountMoving() > 4);
	Physics->Reset();
	TestTrue(TEXT("A new round puts it back"), Hit->GetComponentLocation().Equals(Home, .01) && Physics->CountMoving() == 0);

	// Bodies. Far from the last explosion in time as well.
	Run(1.f);
	for (uint8 Faction = 0; Faction < FieldFaction::Count; ++Faction)
	{
		const TCHAR* Outfit = FieldFaction::Spec(Faction).Outfit;
		const FVector Place(0, 1000. + Faction * 400., 0);
		auto* View = Stand(*World, Place, Faction);
		if (!TestNotNull(*FString::Printf(TEXT("%s operator"), Outfit), View)) continue;
		const auto* Driver = View->GetDriver();
		const FVector HeadBefore = Driver->GetBoneLocation(TEXT("head"));
		const double Thigh = FVector::Dist(Driver->GetBoneLocation(TEXT("thigh_l")), Driver->GetBoneLocation(TEXT("calf_l")));
		FFieldDeath Death;
		Death.Away = FVector::ForwardVector;
		if (!TestTrue(TEXT("The body goes limp"), Physics->Drop(*View, Death))) continue;
		View->Vanish();
		const AFieldCorpse* Corpse = nullptr;
		for (TActorIterator<AFieldCorpse> It(World); It; ++It) if (It->IsMoving()) Corpse = *It;
		if (!TestNotNull(TEXT("Body"), Corpse)) continue;
		const auto* Skin = Corpse->GetSkin();
		TestEqual(TEXT("Capsules"), Skin->Bodies.Num(), 11);
		TestEqual(TEXT("Joints"), Skin->Constraints.Num(), 10);
		TestTrue(TEXT("It starts in the pose that was shown"), Skin->GetBoneLocation(TEXT("head")).Equals(HeadBefore, 1.));
		double Slowest = 0.;
		for (int32 Frame = 0; Frame < 240; ++Frame)
		{
			const double Begin = FPlatformTime::Seconds();
			Fixture.TickTestWorld(1.f / 60.f);
			Slowest = FMath::Max(Slowest, FPlatformTime::Seconds() - Begin);
		}
		AddInfo(FString::Printf(TEXT("%s: slowest frame %.2f ms for this whole test world"), Outfit, Slowest * 1000.));
		for (const TCHAR* Bone : { TEXT("pelvis"), TEXT("head"), TEXT("hand_l"), TEXT("hand_r"), TEXT("foot_l"), TEXT("foot_r") })
		{
			const FVector At = Skin->GetBoneLocation(Bone);
			TestTrue(FString::Printf(TEXT("%s %s lies on the ground, at %s"), Outfit, Bone, *At.ToCompactString()),
				!At.ContainsNaN() && At.Z > -6. && At.Z < 60. && FVector::Dist2D(At, Place) < 350.);
		}
		TestTrue(TEXT("It falls away from the attacker"), Skin->GetBoneLocation(TEXT("head")).X > HeadBefore.X);
		TestTrue(TEXT("Its limbs keep their length"), FMath::Abs(Thigh -
			FVector::Dist(Skin->GetBoneLocation(TEXT("thigh_l")), Skin->GetBoneLocation(TEXT("calf_l")))) < 3.);
		const FVector Middle = Skin->GetBoneLocation(TEXT("spine_02"));
		TestFalse(TEXT("Bullets and players pass through it"),
			World->LineTraceSingleByChannel(Seen, Middle + FVector(0, 0, 80), Middle + FVector(0, 0, 3), ECC_Visibility, Query) ||
			World->LineTraceSingleByChannel(Seen, Middle + FVector(0, 0, 80), Middle + FVector(0, 0, 3), ECC_Pawn, Query));
		Run(1.5f);
		TestFalse(TEXT("It lies still"), Corpse->IsMoving());
		TestTrue(TEXT("No more bodies than the budget"), Physics->CountCorpses() <= UFieldPhysics::MaxCorpses);
	}
	Physics->Reset();
	TestEqual(TEXT("Clearing takes every body"), Physics->CountCorpses(), 0);

	// The replicated round clears the scene by itself, not the end of the round before it.
	auto* State = World->SpawnActor<ASearchDestroyGameState>();
	World->SetGameState(State);
	ProMod::FMatchSnapshot Match;
	Match.Phase = ProMod::EMatchPhase::Live;
	Match.Round = 1;
	State->Publish(Match, FVector::ZeroVector);
	auto* Fallen = Stand(*World, FVector(0, 600, 0), FieldFaction::Marines);
	if (!TestNotNull(TEXT("Operator in a match"), Fallen)) return false;
	TestTrue(TEXT("A body falls in round one"), Physics->Drop(*Fallen, FFieldDeath()));
	Physics->Shot(FVector(-500, 0, 6), FVector(900, 0, 6));
	Run(.5f);
	Match.Phase = ProMod::EMatchPhase::RoundOver;
	State->Publish(Match, FVector::ZeroVector);
	Run(.1f);
	TestTrue(TEXT("Both stay when the round ends"), Physics->CountCorpses() == 1 && !Hit->GetComponentLocation().Equals(Home, 1.));
	Match.Phase = ProMod::EMatchPhase::Strategy;
	Match.Round = 2;
	State->Publish(Match, FVector::ZeroVector);
	Run(.1f);
	TestEqual(TEXT("Round two starts without bodies"), Physics->CountCorpses(), 0);
	TestTrue(TEXT("Round two starts with everything back"), Hit->GetComponentLocation().Equals(Home, .01));
	return !HasAnyErrors();
}

#endif
