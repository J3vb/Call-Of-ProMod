#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Audio/CueBank.h"
#include "Audio/HandlingPlan.h"
#include "Audio/ShotSounds.h"
#include "Audio/WorldSounds.h"
#include "Effects/Impacts/FieldImpactSubsystem.h"
#include "Equipment/FieldTuning.h"
#include "Misc/Crc.h"
#include "Sound/SoundWave.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FProModBankTest, "CallOfProMod.Audio.Bank",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FProModBankTest::RunTest(const FString& Parameters)
{
	using namespace ProMod::FieldAudio;
	FCueBank Bank;
	if (!TestTrue(TEXT("All six staged manifests and PCM payloads load"), Bank.Load())) return false;
	TestNull(TEXT("Missing cues stay silent"), Bank.Draw(TEXT("../missing"), EProfile::Menu).Wave);

	// Generate in memory. No mixer or output device is required.
	for (const TCHAR* Id : {TEXT("Environment.Training.Room"), TEXT("Environment.Rooftops.Traffic"),
		TEXT("Environment.Courtyard.Air")})
	{
		const FClip Bed = Bank.Draw(Id, EProfile::Ambience);
		if (!TestTrue(Id, Bed.Wave && Bed.bLoop && Bed.Wave->bLooping && !Bed.bSpatial &&
			Bed.Wave->NumChannels == 2 && Bed.Wave->GetSampleRateForCurrentPlatform() == 48000.f)) return false;
		const int32 Bytes = int32(Bed.Wave->GetNumFrames()) * 4;
		TArray<uint8> Data;
		Data.SetNumUninitialized(Bytes + 2048);
		const int32 Generated = Bed.Wave->GeneratePCMData(Data.GetData(), Data.Num() / 2);
		TestTrue(TEXT("Stereo loop wraps within a render block"), Generated == Data.Num() && Bytes > 2048 &&
			FMemory::Memcmp(Data.GetData(), Data.GetData() + Bytes, 2048) == 0);
	}

	const FClip Fire = Bank.Draw(TEXT("Environment.Wreck.Fire"), EProfile::Blaze);
	TestTrue(TEXT("The fire is a mono loop with a place"), Fire.Wave && Fire.bLoop && Fire.bSpatial && Fire.Wave->bLooping &&
		Fire.Wave->NumChannels == 1);

	const auto Key = Bank.Draw(TEXT("Match.Case.Key06"), EProfile::Objective);
	const auto Repeat = Bank.Draw(TEXT("Match.Case.Key06"), EProfile::Objective);
	if (!TestTrue(TEXT("Exact private pad has independent cursors"),
		Key.Wave && Repeat.Wave && Key.Wave != Repeat.Wave && !Key.bSpatial && !Key.bLoop &&
		Key.Wave->NumChannels == 1 && Key.Wave->GetNumFrames() > 1024)) return false;
	uint8 First[2048], Other[2048];
	const uint8 Silence[2048]{};
	TestTrue(TEXT("Overlapping voices start on the same samples"),
		Key.Wave->GeneratePCMData(First, 1024) == 2048 && Repeat.Wave->GeneratePCMData(Other, 1024) == 2048 &&
		FMemory::Memcmp(First, Other, 2048) == 0 && FMemory::Memcmp(First, Silence, 2048) != 0);
	TArray<uint8> Tail;
	Tail.Init(255, Key.Wave->GetNumFrames() * 2);
	TestTrue(TEXT("One-shot does not wrap"), Key.Wave->GeneratePCMData(Tail.GetData(), Tail.Num() / 2) == Tail.Num() &&
		FMemory::Memcmp(Tail.GetData() + Tail.Num() - 2048, Silence, 2048) == 0);

	uint32 Previous = 0;
	for (int32 Cycle = 0; Cycle < 3; ++Cycle)
	{
		TSet<uint32> Heard;
		for (int32 I = 0; I < 8; ++I)
		{
			const auto Step = Bank.Draw(TEXT("Movement.Concrete.Sprint"), EProfile::Heavy);
			if (!TestTrue(TEXT("Spatial sprint"), Step.Wave && Step.bSpatial && !Step.bLoop &&
				Step.Wave->NumChannels == 1 && Step.Wave->GeneratePCMData(First, 1024) == 2048)) return false;
			const uint32 Signature = FCrc::MemCrc32(First, 2048);
			if (Cycle || I) TestTrue(TEXT("No adjacent repeat across refills"), Signature != Previous);
			Heard.Add(Signature);
			Previous = Signature;
		}
		TestEqual(TEXT("All takes before refill"), Heard.Num(), 8);
	}
	auto CheckSpatial = [&](const FString& Family)
	{
		const FClip Clip = Bank.Draw(Family, EProfile::Impact);
		TestTrue(Family, Clip.Wave && Clip.bSpatial && Clip.Wave->NumChannels == 1);
	};
	for (const TCHAR* Surface : {TEXT("Concrete"), TEXT("Wood"), TEXT("Metal"), TEXT("Gravel"), TEXT("Sand"), TEXT("Dirt"), TEXT("Snow")})
	{
		for (const TCHAR* Action : {TEXT("Walk"), TEXT("Sprint"), TEXT("Soft"), TEXT("Jump"), TEXT("Land")})
		{
			CheckSpatial(FString::Printf(TEXT("Movement.%s.%s"), Surface, Action));
		}
	}
	for (const TCHAR* Family : {TEXT("Movement.Ladder.Mount"), TEXT("Movement.Ladder.Rung"),
		TEXT("Movement.Climb.Grab"), TEXT("Movement.Climb.Over"), TEXT("Movement.Stance.Crouch"),
		TEXT("Movement.Stance.Prone"), TEXT("Movement.Stance.Rise"), TEXT("Movement.Stance.Crawl"), TEXT("Movement.Gear.Shift"),
		TEXT("Movement.Body.Hit"), TEXT("Movement.Body.Fall"), TEXT("Movement.Body.HardLand"), TEXT("Movement.Melee.Swing"),
		TEXT("Environment.Frag.Burst"), TEXT("Environment.Frag.Far"), TEXT("Environment.Flash.Burst"), TEXT("Environment.Flash.Far"),
		TEXT("Environment.Flash.Ringing"), TEXT("Environment.Smoke.Release"), TEXT("Environment.Grenade.Throw"), TEXT("Environment.Grenade.BounceHard"),
		TEXT("Environment.Grenade.BounceMetal"), TEXT("Environment.Grenade.BounceWood"), TEXT("Environment.Grenade.BounceSoft"),
		TEXT("Environment.Bullet.Crack"), TEXT("Environment.Bullet.Whiz"), TEXT("Environment.Bullet.Ricochet"),
		TEXT("Environment.Training.Vent"), TEXT("Environment.Rooftops.Canvas"), TEXT("Environment.Courtyard.Bird")}) CheckSpatial(Family);
	using FieldImpacts::EFinish;
	for (EFinish Finish : {EFinish::Stone, EFinish::Wood, EFinish::Metal, EFinish::Earth}) CheckSpatial(ImpactFamily(TEXT("M_Plain"), Finish));
	for (const TCHAR* Material : {TEXT("window_glass"), TEXT("blue_tarp"), TEXT("snow_deep")}) CheckSpatial(ImpactFamily(Material, EFinish::Stone));
	FVector Point;
	TestTrue(TEXT("A near miss passes at its closest point"),
		PassesBy({0, 0, 160}, {3000, 0, 160}, {1500, 100, 160}, Point) && Point.Equals({1500, 0, 160}, .1));
	TestFalse(TEXT("A wide miss is silent"), PassesBy({0, 0, 160}, {3000, 0, 160}, {1500, 900, 160}, Point));
	TestFalse(TEXT("A bullet that stops short is silent"), PassesBy({0, 0, 160}, {1400, 0, 160}, {1500, 100, 160}, Point));
	TestFalse(TEXT("The muzzle covers its own bullet"), PassesBy({0, 0, 160}, {3000, 0, 160}, {200, 100, 160}, Point));
	TestFalse(TEXT("A hit is no miss"), PassesBy({0, 0, 160}, {3000, 0, 160}, {1500, 10, 160}, Point));
	for (int32 Slot = 0; Slot < FieldTuning::WeaponCount; ++Slot)
	{
		const FShotSounds Shot = ShotSounds(Bank, Slot);
		const FString Tag = ANSI_TO_TCHAR(FieldTuning::Label(Slot));
		for (const FString& Family : { Shot.World, Shot.Far, Shot.Tail + TEXT("Outdoor"), Shot.Tail + TEXT("Indoor") })
		{
			const FClip Clip = Bank.Draw(Family, EProfile::Fire);
			TestTrue(Tag + TEXT(" ") + Family, Clip.Wave && Clip.bSpatial && Clip.Wave->NumChannels == 1);
		}
		for (const FString& Family : { Shot.Local, Shot.Dry, Shot.Tail + TEXT("OutdoorOwn"), Shot.Tail + TEXT("IndoorOwn") })
		{
			const FClip Clip = Bank.Draw(Family, EProfile::Fire);
			TestTrue(Tag + TEXT(" ") + Family, Clip.Wave && !Clip.bSpatial);
		}
	}
	TestEqual(TEXT("Close by there is no far report"), FarTurn(2400.f), 0.f);
	TestEqual(TEXT("A street away there is only the far report"), FarTurn(6100.f), UE_HALF_PI);
	for (int32 Slot = 0; Slot < FieldTuning::WeaponCount; ++Slot)
	{
		for (int32 Kind = 0; Kind < 6; ++Kind)
		{
			FHandling Action{ .Slot = Slot, .bCycle = Kind % 3 == 2, .bEmpty = Kind % 3 == 1, .bProMod = Kind > 2 };
			const auto& Spec = FieldTuning::Spec(Slot, Action.bProMod);
			Action.Seconds = Action.bCycle ? FieldTuning::CycleSeconds(Slot, Action.bProMod) : Spec.ReloadSeconds(Action.bEmpty, 3);
			const TArray<FContact> Plan = PlanHandling(Action);
			const FString Tag = FString::Printf(TEXT("%s, action %d"), ANSI_TO_TCHAR(FieldTuning::Label(Slot)), Kind);
			TestTrue(Tag + TEXT(" has contacts"), Plan.IsEmpty() != (Action.Seconds > 0.f));
			float Last = 0.f;
			for (const FContact& Contact : Plan)
			{
				TestTrue(Tag + TEXT(" keeps its order"), Contact.At > Last && Contact.At < Action.Seconds);
				Last = Contact.At;
				const FClip Clip = Bank.Draw(ContactFamily(Bank, Slot, Contact.Sound), EProfile::Handling);
				if (!TestNotNull(*(Tag + TEXT(" sound")), Clip.Wave)) return false;
				TestTrue(Tag + TEXT(" reaches its contact"), Clip.Wave->Duration > ContactLead);
			}
		}
	}
	for (int32 Slot = 0; Slot < FieldTuning::WeaponCount; ++Slot)
	{
		const FString Tag = ANSI_TO_TCHAR(FieldTuning::Label(Slot));
		const FString Family = ContactFamily(Bank, Slot, EContact::Draw);
		TestEqual(Tag + TEXT(" is raised with its own sound"), Family,
			FString::Printf(TEXT("Weapons.%s.Draw"), FieldTuning::Weapon(Slot).Model));
		TestNotNull(*(Tag + TEXT(" draw")), Bank.Draw(Family, EProfile::Handling).Wave);
	}
	const auto Raise = PlanDraw(false);
	const auto Swap = PlanDraw(true);
	TestTrue(TEXT("The last weapon goes down before the next comes up"), Raise.Num() == 1 && Swap.Num() == 2 &&
		Swap[0].Sound == EContact::Holster && Swap[1].Sound == EContact::Draw && Swap[1].At > Swap[0].At);
	TestNotNull(TEXT("Holster"), Bank.Draw(ContactFamily(Bank, 0, EContact::Holster), EProfile::Handling).Wave);
	const FClip Whole = Bank.Draw(TEXT("Weapons.Kestrel.MagazineIn"), EProfile::Handling);
	const FClip Late = Bank.Draw(TEXT("Weapons.Kestrel.MagazineIn"), EProfile::Handling, ContactLead);
	if (!TestTrue(TEXT("Late clip"), Whole.Wave && Late.Wave)) return false;
	TestTrue(TEXT("A late clip leaves out its start"), FMath::IsNearlyEqual(Whole.Wave->Duration - Late.Wave->Duration, ContactLead, .001f));
	int16 Strike[960];
	Late.Wave->GeneratePCMData(reinterpret_cast<uint8*>(Strike), 960);
	int32 Loudest = 0;
	for (const int16 Sample : Strike) Loudest = FMath::Max(Loudest, FMath::Abs(int32(Sample)));
	TestTrue(TEXT("The contact comes right after the lead"), Loudest > 4000);
	// A slower action moves the contacts and leaves every sound at its own speed.
	const auto Quick = PlanHandling({ .Slot = FieldWeapon::Kestrel, .bEmpty = true, .Seconds = 2.f });
	const auto Slow = PlanHandling({ .Slot = FieldWeapon::Kestrel, .bEmpty = true, .Seconds = 4.f });
	if (TestTrue(TEXT("Same steps"), Quick.Num() > 2 && Quick.Num() == Slow.Num()))
	{
		for (int32 I = 0; I < Quick.Num(); ++I)
		{
			TestTrue(TEXT("Contacts follow the length"), Quick[I].Sound == Slow[I].Sound &&
				FMath::IsNearlyEqual(Quick[I].At * 2.f, Slow[I].At, .001f));
		}
	}
	const auto& Shells = FieldTuning::Spec(FieldWeapon::Osprey, true).Rounds;
	auto Loaded = [&](int32 Shots)
	{
		int32 Count = 0;
		for (const FContact& Contact : PlanHandling({ .Slot = FieldWeapon::Osprey, .bProMod = true,
			.Seconds = Shells.Seconds(Shots) })) Count += Contact.Sound == EContact::RoundIn;
		return Count;
	};
	TestTrue(TEXT("One sound per shell"), Loaded(1) == 1 && Loaded(4) == 4 && Loaded(7) == 7);
	TestNotNull(TEXT("Menu group"), Bank.Draw(TEXT("Interface.Menu.Select"), EProfile::Menu).Wave);
	const FClip Music = Bank.Draw(TEXT("Interface.Music.Staging"), EProfile::Menu);
	TestTrue(TEXT("Menu music loops in stereo"), Music.Wave && Music.bLoop && Music.Wave->NumChannels == 2);
	return true;
}

#endif
