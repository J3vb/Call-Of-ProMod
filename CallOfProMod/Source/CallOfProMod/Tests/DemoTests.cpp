#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Match/SearchDestroyGameMode.h"
#include "Replays/ProModDemoController.h"
#include "Replays/ProModDemos.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDemoFilesTest, "CallOfProMod.Replays.Files",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FDemoFilesTest::RunTest(const FString& Parameters)
{
	using namespace ProMod;
	FDemoInfo Info;
	Info.Version = TEXT("0.1.0.11");
	Info.Map = TEXT("Lvl_Crash");
	Info.bProMod = true;
	Info.Slot = 7;
	Info.ServerTime = 1234.5;
	FDemoInfo Read;
	TestTrue(TEXT("A demo reads its own description"), FDemoInfo::Read(Info.Write(), Read));
	TestTrue(TEXT("Nothing changes on the way"), Read.Version == Info.Version && Read.Map == Info.Map && Read.Mode == Info.Mode &&
		Read.bProMod && Read.Slot == 7 && FMath::IsNearlyEqual(Read.ServerTime, 1234.5, .001));
	TestEqual(TEXT("Map label"), Read.MapLabel(), FString(TEXT("Crash")));
	TestEqual(TEXT("Mode label"), Read.ModeLabel(), FString(TEXT("Search and Destroy, ProMod")));
	for (const TCHAR* Bad : { TEXT(""), TEXT("hello"), TEXT("2;0.1.0.11;Lvl_Crash;0;1;7;1.0"), TEXT("1;0.1.0.11;../Other;0;1;7;1.0"),
		TEXT("1;0.1.0.11;Lvl_Crash;9;1;7;1.0"), TEXT("1;0.1.0.11;Lvl_Crash;0;1;11;1.0"), TEXT("1;0.1.0.11;Lvl_Crash;0;1;7;soon"),
		TEXT("1;;Lvl_Crash;0;1;7;1.0"), TEXT("1;0.1.0.11;Lvl_Crash;0;1;7;1.0;more") })
	{
		TestFalse(FString(TEXT("Refused: ")) + Bad, FDemoInfo::Read(Bad, Read));
	}

	const FString Name = FDemoInfo::FileName(FDateTime(2026, 12, 23, 9, 5, 7));
	TestEqual(TEXT("Name"), Name, FString(TEXT("Demo-20261223-090507")));
	TestTrue(TEXT("Own name"), FDemoInfo::IsFileName(Name));
	TestFalse(TEXT("Other names stay out of the list"), FDemoInfo::IsFileName(TEXT("Demo-20261223-09050x")) ||
		FDemoInfo::IsFileName(Name + TEXT("1")) || FDemoInfo::IsFileName(TEXT("Holiday")));

	TArray<FString> Names = { TEXT("Holiday") };
	for (int32 I = 0; I < UProModDemos::KeepFiles + 1; ++I) Names.Insert(FDemoInfo::FileName(FDateTime(2026, 12, 1 + I)), 0);
	const TArray<FString> Old = UProModDemos::Surplus(Names);
	TestTrue(TEXT("The oldest demos make room for one more, and nothing else does"), Old.Num() == 2 &&
		Old[0] == FDemoInfo::FileName(FDateTime(2026, 12, 1)) && Old[1] == FDemoInfo::FileName(FDateTime(2026, 12, 2)));
	TestEqual(TEXT("A short list stays"), UProModDemos::Surplus({ Name }).Num(), 0);

	using EPhase = EMatchPhase;
	TestTrue(TEXT("Rounds are recorded"), FDemoInfo::Records(EPhase::Strategy, false) && FDemoInfo::Records(EPhase::Live, false) &&
		FDemoInfo::Records(EPhase::Planted, false) && FDemoInfo::Records(EPhase::RoundOver, false));
	TestTrue(TEXT("The knife round is recorded"), FDemoInfo::Records(EPhase::Knife, false) && FDemoInfo::Records(EPhase::Knife, true));
	TestTrue(TEXT("A pause belongs to the match, the wait before it does not"),
		FDemoInfo::Records(EPhase::Waiting, true) && !FDemoInfo::Records(EPhase::Waiting, false) && !FDemoInfo::Records(EPhase::MatchOver, false) &&
		!FDemoInfo::Records(EPhase::WarmUp, true) && !FDemoInfo::Records(EPhase::WarmUp, false));
	TestEqual(TEXT("Clock"), DemoClock(754.9f), FString(TEXT("12:34")));

	const auto* Mode = GetDefault<ASearchDestroyGameMode>();
	TestTrue(TEXT("Demos use their own viewer"), Mode->ReplaySpectatorPlayerControllerClass == AProModDemoController::StaticClass() &&
		Mode->PlayerControllerClass != AProModDemoController::StaticClass());
	return true;
}

#endif
