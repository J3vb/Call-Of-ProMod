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
			const bool bSpatial = Name.EndsWith(TEXT("Tick")) || Name.EndsWith(TEXT("Urgent"));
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
		FString(TEXT("Match.Round.Start Match.Case.Key06 Match.Case.Armed Match.Case.Tick Match.Case.Urgent Match.Case.Key04 Match.Case.Defused")));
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
	return true;
}
#endif
