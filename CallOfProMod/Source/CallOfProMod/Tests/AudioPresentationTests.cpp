#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Audio/RoundAudio.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FAudioPresentation, "CallOfProMod.Audio.Presentation",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FAudioPresentation::RunTest(const FString& Parameters)
{
	using namespace ProMod;
	using namespace ProMod::FieldAudio;
	FRoundAudio Events;
	FRoundView View;
	TArray<FString> Heard;
	const FVector Planted(123,456,7);
	auto Update = [&](double Now)
	{
		Events.Update(View, Now, [&](const FString& Name, TOptional<FVector> At)
		{
			const bool bSpatial = Name.EndsWith(TEXT("Tick")) ||
				Name.EndsWith(TEXT("Urgent")) || Name.EndsWith(TEXT("Critical"));
			TestTrue(TEXT("Only public case beats use a position"), bSpatial == At.IsSet() && (!At || *At == Planted));
			Heard.Add(Name);
		});
	};
	Update(0);
	View.Round = 1;
	View.Phase = EMatchPhase::Live;
	Update(1);
	Update(1);
	View.LocalHold = .12f;
	Update(2);
	Update(2.1);
	View.LocalHold = -1.f;
	View.Phase = EMatchPhase::Planted;
	View.RemainingMs = 11000;
	Update(3);
	View.RemainingMs = 10000;
	Update(4); // no public location yet
	View.PublicCase = Planted;
	View.RemainingMs = 9000;
	Update(5);
	View.RemainingMs = 10000;
	Update(5.1);
	View.RemainingMs = 9000;
	Update(5.2);
	View.RemainingMs = 3000;
	View.LocalHold = .12f;
	Update(11);
	View.Phase = EMatchPhase::MatchOver;
	View.Result = ERoundResult::Defused;
	View.LocalWin = false;
	Update(12);
	Update(12.5);
	TestEqual(TEXT("One contact and beat, with delayed ending"), FString::Join(Heard,TEXT(" ")),
		FString(TEXT("Match.Round.Start Match.Case.Key06 Match.Case.Armed Match.Case.Urgent Match.Case.Critical Match.Case.Key04 Match.Case.Defused")));
	Update(13);
	Update(14);
	TestTrue(TEXT("Only the listener's settled outcome"), Heard.Num() == 8 && Heard.Last() == TEXT("Match.Result.Loss"));

	Heard.Reset();
	Events = {};
	View.Phase = EMatchPhase::Planted;
	Update(15);
	TestTrue(TEXT("Late join is silent"), Heard.IsEmpty());
	View.Mode = EMode::Team;
	View.Phase = EMatchPhase::Live;
	Update(16);
	View.RemainingMs = 2000;
	Update(17);
	TestTrue(TEXT("No objective in a respawn mode"), Heard.Num() == 1 && Heard[0] == TEXT("Match.TeamDeathmatch.Start"));
	Heard.Reset();
	for (const bool bAlive : {false, true, false, true})
	{
		View.Alive = bAlive;
		Update(18);
		Update(18.1);
	}
	TestTrue(TEXT("Respawn cue only after a death"), Heard.Num() == 1 && Heard[0] == TEXT("Match.Respawn.Ready"));

	Heard.Reset();
	Events = {};
	View = {};
	View.Round = 1;
	View.Phase = EMatchPhase::Live;
	View.bCarrier = true;
	View.Alive = true;
	View.Kills = 2;
	Update(20);
	Update(20.1);
	TestTrue(TEXT("Assigned case and earlier kills are silent"), Heard.IsEmpty());
	View.bCarrier = false;
	Update(21); // The public drop can arrive after the private carrier flag.
	View.bDropped = true;
	Update(22);
	Update(22.1);
	View.bDropped = false;
	View.bCarrier = true;
	Update(23);
	View.LocalHold = .05f;
	Update(24);
	View.LocalHold = -1.f;
	Update(25);
	Update(25.1);
	View.Kills = 3;
	Update(26);
	Update(26.1);
	TestEqual(TEXT("Own case and elimination cues play once"), FString::Join(Heard,TEXT(" ")),
		FString(TEXT("Match.Case.Drop Match.Case.Pickup Match.Case.Cancel Match.Combat.Elimination")));

	Heard.Reset();
	View.LocalHold = .97f;
	Update(27);
	View.LocalHold = -1.f;
	View.bCarrier = false;
	Update(28); // A finished plant can clear the private flags before the phase changes.
	View.Phase = EMatchPhase::Planted;
	Update(29);
	TestEqual(TEXT("A finished plant is no drop or cancel"), FString::Join(Heard,TEXT(" ")),
		FString(TEXT("Match.Case.Key04 Match.Case.Armed")));
	View.LocalHold = .98f;
	Update(30);
	Heard.Reset();
	View.LocalHold = -1.f;
	Update(31); // The same order at the end of a defuse.
	View.Alive = false;
	View.Round = 2;
	View.Phase = EMatchPhase::Live;
	View.bCarrier = true;
	View.Kills = 4;
	Update(32);
	TestTrue(TEXT("New rounds start without private cues"), Heard.Num() == 1 && Heard[0] == TEXT("Match.Round.Start"));

	auto Sounds = [&](const TCHAR* What, const TCHAR* Expected)
	{
		TestEqual(What, FString::Join(Heard,TEXT(" ")), FString(Expected));
		Heard.Reset();
	};
	Heard.Reset();
	Events = {};
	View = {};
	View.Round = 1;
	View.bProMod = true;
	View.Alive = true;
	View.LivingMates = 1;
	Update(40);
	View.bReady = true;
	Update(41);
	Update(41.1);
	for (const int32 Seconds : {5, 4, 3, 3, 2, 3, 1, 0})
	{
		View.StartSeconds = Seconds;
		Update(42);
	}
	Sounds(TEXT("Ready once and three seconds counted once"),
		TEXT("Match.Round.Ready Match.Round.Countdown Match.Round.Countdown Match.Round.Countdown"));
	View.bReady = false;
	View.StartSeconds = INDEX_NONE;
	View.Phase = EMatchPhase::Strategy;
	for (const uint32 Left : {6000u, 3100u, 3000u, 2900u, 2000u, 1000u, 10u})
	{
		View.RemainingMs = Left;
		Update(43);
	}
	Sounds(TEXT("The frozen start counts down too"),
		TEXT("Match.Round.Countdown Match.Round.Countdown Match.Round.Countdown"));
	View.Phase = EMatchPhase::Live;
	for (const uint32 Left : {105000u, 30100u, 30000u, 29000u})
	{
		View.RemainingMs = Left;
		Update(44);
	}
	Sounds(TEXT("One warning with thirty seconds left"), TEXT("Match.Round.Start Match.Round.Warning"));
	View.LivingMates = 0;
	Update(45);
	Sounds(TEXT("ProMod does not announce the last player"), TEXT(""));
	View.bProMod = false;
	View.LivingMates = 1;
	Update(46);
	View.LivingMates = 0;
	Update(46.1);
	Update(46.2);
	Sounds(TEXT("Standard rules tell the last player once"), TEXT("Match.Round.LastAlive"));
	View.Phase = EMatchPhase::RoundOver;
	View.LocalWin = true;
	Update(47);
	View.Round = 2;
	View.Phase = EMatchPhase::Live;
	View.LocalWin.Reset();
	Update(48);
	View.Phase = EMatchPhase::RoundOver;
	Update(49);
	View.Round = 3;
	View.Phase = EMatchPhase::Live;
	Update(50);
	View.bProMod = true;
	View.Phase = EMatchPhase::MatchOver;
	View.LocalWin = false;
	Update(51);
	Sounds(TEXT("Rounds have a winner and a ProMod match ends without music"),
		TEXT("Match.Round.Won Match.Round.Start Match.Round.End Match.Round.Start Match.Round.Lost"));

	Events = {};
	View = {};
	View.Round = 1;
	View.Phase = EMatchPhase::Planted;
	View.PublicCase = Planted;
	View.RemainingMs = 12000;
	Update(60);
	for (int32 Left = 11900; Left >= 0; Left -= 50)
	{
		View.RemainingMs = uint32(Left);
		Update(61);
	}
	int32 Beats[3]{};
	for (const FString& Name : Heard)
	{
		++Beats[Name.EndsWith(TEXT("Tick")) ? 0 : Name.EndsWith(TEXT("Urgent")) ? 1 : 2];
	}
	TestTrue(TEXT("The fuse doubles its pace at ten and at five seconds"),
		Beats[0] == 1 && Beats[1] == 10 && Beats[2] == 20);
	return true;
}
#endif
