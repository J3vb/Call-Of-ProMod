#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Audio/BankWave.h"
#include "Audio/CueBank.h"
#include "Audio/Surroundings.h"
#include "Components/BoxComponent.h"
#include "Editor.h"
#include "Engine/World.h"
#include "AssetCompilingManager.h"
#include "FileHelpers.h"
#include "GameMapsSettings.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAudioRoomTest, "CallOfProMod.Audio.Rooms",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

namespace AudioRoomTests
{
	using namespace ProMod::FieldAudio;

	void Cover(FAutomationTestBase& Test)
	{
		FTestWorldWrapper Fixture;
		if (!Fixture.CreateTestWorld(EWorldType::Game) || !Fixture.BeginPlayInTestWorld())
		{
			Fixture.ForwardErrorMessages(&Test);
			return;
		}
		UWorld& World = *Fixture.GetTestWorld();
		auto* Block = World.SpawnActor<AActor>();
		auto Box = [&](FVector Middle, FVector Extent)
		{
			auto* Part = NewObject<UBoxComponent>(Block);
			Part->InitBoxExtent(Extent);
			Part->SetWorldLocation(Middle);
			Part->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			Part->SetCollisionResponseToAllChannels(ECR_Block);
			Part->RegisterComponent();
			return Part;
		};
		const FVector Ear(0, 0, 160), Feet(1000, 0, 6);
		auto Expect = [&](const TCHAR* What, ECover Detailed, ECover Plain)
		{
			Test.TestEqual(What, int32(CoverBetween(World, Feet, Ear, nullptr, true)), int32(Detailed));
			Test.TestEqual(FString(What) + TEXT(" in ProMod"), int32(CoverBetween(World, Feet, Ear, nullptr, false)), int32(Plain));
		};
		Expect(TEXT("Open street"), ECover::Open, ECover::Open);
		auto* Crate = Box({800, 0, 50}, {30, 60, 50});
		Expect(TEXT("Low crate"), ECover::Edge, ECover::Wall);
		Crate->DestroyComponent();
		auto* Corner = Box({500, 480, 200}, {10, 500, 200});
		Expect(TEXT("Corner of a house"), ECover::Edge, ECover::Wall);
		Corner->DestroyComponent();
		auto* First = Box({500, 0, 200}, {10, 2000, 400});
		Expect(TEXT("One wall"), ECover::Wall, ECover::Wall);
		auto* Second = Box({800, 0, 200}, {10, 2000, 400});
		Expect(TEXT("A room in between"), ECover::Deep, ECover::Wall);
		FCoverMemory Memory;
		auto Heard = [&](double Now, FVector From, bool bDetailed) { return int32(Memory.Find(World, Now, From, Ear, nullptr, bDetailed)); };
		Test.TestEqual(TEXT("First bullet"), Heard(1., Feet, true), int32(ECover::Deep));
		Test.TestTrue(TEXT("The next bullet asks nothing new"), Heard(1.1, Feet + FVector(0, 30, 0), true) == int32(ECover::Deep) && Memory.GetLooks() == 0);
		for (int32 I = 1; I <= 8; ++I) Heard(2., Feet + FVector(100 * I, 0, 0), true);
		Test.TestEqual(TEXT("A frame has a limit"), Memory.GetLooks(), FCoverMemory::FrameLimit);
		Test.TestEqual(TEXT("Past the limit there is still a wall"), Heard(2., Feet + FVector(900, 0, 0), true), int32(ECover::Wall));
		Test.TestEqual(TEXT("ProMod never hears the thick wall"), Heard(2., Feet, false), int32(ECover::Wall));
		First->DestroyComponent();
		Second->DestroyComponent();

		Test.TestEqual(TEXT("No room in the open"), RoomWidth(World, Ear), 0.f);
		Box({0, 0, 310}, {320, 220, 10});
		Box({310, 0, 150}, {10, 220, 150});
		Box({-310, 0, 150}, {10, 220, 150});
		Box({0, 210, 150}, {320, 10, 150});
		Box({0, -210, 150}, {320, 10, 150});
		Test.TestTrue(TEXT("A room of six by four metres"), FMath::IsNearlyEqual(RoomWidth(World, Ear), 5.f, .05f));
	}

	void Ring(FAutomationTestBase& Test)
	{
		FCueBank Bank;
		if (!Test.TestTrue(TEXT("Library"), Bank.Load())) return;
		const TCHAR* Cue = TEXT("Movement.Concrete.Walk01");
		auto* Dry = Bank.Draw(Cue, EProfile::Step).Wave;
		auto* Wet = Cast<UProModBankWave>(Bank.Draw(Cue, EProfile::Step).Wave);
		if (!Test.TestTrue(TEXT("Step"), Dry && Wet)) return;
		const int32 Clip = Dry->GetNumFrames();
		const float Longer = Wet->RingIn(6.f, .5f);
		Test.TestTrue(TEXT("The room lasts longer than the step"), Longer > .2f && Longer < .8f &&
			FMath::IsNearlyEqual(Wet->Duration - Dry->Duration, Longer, .001f));
		TArray<int16> Plain, Echo;
		Plain.SetNumZeroed(Wet->GetNumFrames() + 4096);
		Echo.SetNumZeroed(Plain.Num());
		// The mixer asks for blocks. They have to join without a seam.
		for (int32 At = 0; At < Plain.Num(); At += 512)
		{
			const int32 Count = FMath::Min(512, Plain.Num() - At);
			Dry->GeneratePCMData(reinterpret_cast<uint8*>(Plain.GetData() + At), Count);
			Wet->GeneratePCMData(reinterpret_cast<uint8*>(Echo.GetData() + At), Count);
		}
		int32 After = 0, Rest = 0;
		for (int32 I = Clip; I < Echo.Num(); ++I)
		{
			int32& Loudest = I < Clip + int32(Longer * 48000.f) ? After : Rest;
			Loudest = FMath::Max(Loudest, FMath::Abs(int32(Echo[I])));
		}
		Test.TestTrue(TEXT("The step itself starts unchanged"), FMath::Abs(Plain[100] - Echo[100]) < 2);
		Test.TestTrue(TEXT("Echo after the step, then silence"), After > 30 && After < 3300 && Rest <= 1);
		auto* Loop = Cast<UProModBankWave>(Bank.Draw(TEXT("Environment.Training.Room"), EProfile::Ambience).Wave);
		Test.TestTrue(TEXT("A loop never rings"), Loop && Loop->RingIn(6.f, .5f) == 0.f);

		constexpr int32 Second = 48000;
		TArray<int16> Buffer;
		Buffer.SetNumUninitialized(Second);
		double Seconds = 0.;
		for (int32 I = 0; I < 20; ++I)
		{
			auto* Voice = CastChecked<UProModBankWave>(Bank.Draw(TEXT("Movement.Concrete.Sprint"), EProfile::Heavy).Wave);
			Voice->RingIn(8.f, .5f);
			const int32 Frames = FMath::Min(int32(Voice->GetNumFrames()), Second);
			const double Start = FPlatformTime::Seconds();
			Voice->GeneratePCMData(reinterpret_cast<uint8*>(Buffer.GetData()), Frames);
			Seconds += (FPlatformTime::Seconds() - Start) * Second / Frames;
		}
		Test.AddInfo(FString::Printf(TEXT("One echoing voice takes %.3f%% of one core"), Seconds / 20. * 100.));
	}

	// The traces of ten players that all walk and shoot, between random places on the real map.
	void Cost(FAutomationTestBase& Test, const UWorld& World)
	{
		constexpr int32 Count = 2000;
		FRandomStream Random(7);
		TArray<TPair<FVector, FVector>> Ways;
		while (Ways.Num() < Count)
		{
			const FVector From(Random.FRandRange(-5500., 1500.), Random.FRandRange(-3000., 3500.), Random.FRandRange(20., 160.));
			const FVector To(Random.FRandRange(-5500., 1500.), Random.FRandRange(-3000., 3500.), Random.FRandRange(100., 160.));
			if (FVector::Dist(From, To) < 3200.) Ways.Emplace(From, To);
		}
		int32 Kinds[int32(ECover::Count)]{};
		int32 Rooms = 0;
		auto Time = [&](TFunctionRef<void(const TPair<FVector, FVector>&)> Work)
		{
			const double Start = FPlatformTime::Seconds();
			for (const auto& Way : Ways) Work(Way);
			return (FPlatformTime::Seconds() - Start) * 1000. / Count;
		};
		int32 Sink = 0;
		Time([&](const auto& Way) { Sink += int32(CoverBetween(World, Way.Key, Way.Value, nullptr, true)); }); // Warm the caches.
		const double Plain = Time([&](const auto& Way) { Sink += int32(CoverBetween(World, Way.Key, Way.Value, nullptr, false)); });
		const double Detailed = Time([&](const auto& Way) { ++Kinds[int32(CoverBetween(World, Way.Key, Way.Value, nullptr, true))]; });
		const double Room = Time([&](const auto& Way) { Rooms += RoomWidth(World, Way.Key + FVector(0, 0, 100)) > 0.f; });
		Test.AddInfo(FString::Printf(TEXT("Crash, %d places: open %d, edge %d, wall %d, deep %d, indoors %d"),
			Count, Kinds[0], Kinds[1], Kinds[2], Kinds[3], Rooms));
		Test.AddInfo(FString::Printf(TEXT("Microseconds each: plain cover %.1f, detailed cover %.1f, room %.1f"),
			Plain * 1000., Detailed * 1000., Room * 1000.));

		// Ten seconds of ten players that fire on, half of them on the move, heard by one listener that walks as well.
		struct FPlayer { FVector At; double Shot; double Step; };
		TArray<FPlayer> Players;
		for (int32 I = 0; I < 10; ++I) Players.Add({Ways[I].Key, Random.FRandRange(0., .08), Random.FRandRange(0., .27)});
		FVector Ear = Ways[0].Value;
		double Total = 0., Worst = 0.;
		constexpr int32 Frames = 600;
		FCoverMemory Memory;
		for (int32 Frame = 0; Frame < Frames; ++Frame)
		{
			const double Now = Frame / 60.;
			Ear.X += 490. / 60. * (Frame / 120 % 2 ? 1. : -1.);
			const double Start = FPlatformTime::Seconds();
			for (int32 I = 0; I < Players.Num(); ++I)
			{
				FPlayer& Player = Players[I];
				if (I % 2) Player.At.Y += 490. / 60. * (Frame / 120 % 2 ? 1. : -1.);
				if (Now >= Player.Shot)
				{
					Player.Shot += 1. / 12.;
					for (int32 Layer = 0; Layer < 3; ++Layer) Sink += int32(Memory.Find(World, Now, Player.At, Ear, nullptr, true));
				}
				if (I % 2 && Now >= Player.Step)
				{
					Player.Step += 1. / 3.75;
					Sink += int32(Memory.Find(World, Now, Player.At - FVector(0, 0, 100), Ear, nullptr, true));
					Sink += RoomWidth(World, Player.At) > 0.f;
				}
			}
			const double Spent = (FPlatformTime::Seconds() - Start) * 1000.;
			Total += Spent;
			Worst = FMath::Max(Worst, Spent);
		}
		Test.AddInfo(FString::Printf(TEXT("Ten players, 600 frames: %.3f ms per frame on average, %.3f ms in the worst frame"),
			Total / Frames, Worst));
		Test.TestTrue(TEXT("Every kind of place was met"), Kinds[0] && Kinds[1] && Kinds[3] && Rooms && Sink);
		Test.TestTrue(TEXT("A small part of a frame"), Total / Frames < .2);
	}
}

bool FAudioRoomTest::RunTest(const FString& Parameters)
{
	AudioRoomTests::Cover(*this);
	AudioRoomTests::Ring(*this);

	TArray<UPackage*> Dirty;
	FEditorFileUtils::GetDirtyWorldPackages(Dirty);
	const FString DefaultMap = UGameMapsSettings::GetGameDefaultMap();
	const UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Save edits and open the default map first"), !GEditor->PlayWorld && Dirty.IsEmpty() && World &&
		World->GetPackage()->GetName() == DefaultMap)) return false;
	World = UEditorLoadingAndSavingUtils::LoadMap(TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash"));
	// The traces need the collision of every mesh, and a map that just loaded still builds it.
	FAssetCompilingManager::Get().FinishAllCompilation();
	if (TestNotNull(TEXT("Crash loads"), World)) AudioRoomTests::Cost(*this, *World);
	UEditorLoadingAndSavingUtils::LoadMap(DefaultMap);
	return !HasAnyErrors();
}

#endif
