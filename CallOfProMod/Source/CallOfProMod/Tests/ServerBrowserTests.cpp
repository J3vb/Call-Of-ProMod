#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Containers/Ticker.h"
#include "Editor.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/PendingNetGame.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "GameMapsSettings.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Misc/NetworkVersion.h"
#include "Online/NboSerializer.h"
#include "PlayInEditorDataTypes.h"
#include "Servers/ProModGameSession.h"
#include "Servers/ProModLanServers.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/PlayViewportCapture.h"
#include "UI/ProModHUD.h"
#include "UI/TextEntry.h"

// Inject the payload after the beacon header. Automation never opens a discovery socket.
struct FServerBrowserFixture
{
	static void Send(UProModLanServers& Browser, uint32 Preset, uint32 Players, uint32 Port = 7777,
		uint32 Ip = 0xC0A80001, const ANSICHAR* BuildText = PROMOD_GAME_VERSION,
		uint32 NetworkVersion = FNetworkVersion::GetLocalNetworkVersion())
	{
		FNboSerializeToBuffer Packet(64);
		Packet << NetworkVersion << Ip << Port << Players << Preset;
		Packet.WriteBinary(reinterpret_cast<const uint8*>(BuildText), FCStringAnsi::Strlen(BuildText));
		Browser.OnAdvertisement(Packet, Packet.GetByteCount());
	}

	static void SendLegacy(UProModLanServers& Browser)
	{
		FNboSerializeToBuffer Packet(64);
		Packet << FNetworkVersion::GetLocalNetworkVersion() << 0xC0A80001u << 7777u << 1u;
		Browser.OnAdvertisement(Packet, Packet.GetByteCount());
	}

	static void Finish(UProModLanServers& Browser)
	{
		Browser.OnTimeout();
	}
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FProModServerBrowserTest, "CallOfProMod.Servers.Browser",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FProModServerBrowserTest::RunTest(const FString& Parameters)
{
	// Change only the last digit, leaving a valid version of the same length.
	ANSICHAR OtherBuild[] = PROMOD_GAME_VERSION;
	ANSICHAR& Last = OtherBuild[UE_ARRAY_COUNT(OtherBuild) - 2];
	Last = Last == '1' ? '2' : '1';
	const FString Exact = FString(TEXT("?ProModBuild=")) + TEXT(PROMOD_GAME_VERSION);
	TestTrue(TEXT("Exact build among other login options"),
		AProModGameSession::HasMatchingBuild(TEXT("?Name=ROOK") + Exact + TEXT("?SplitscreenCount=1")));
	TestFalse(TEXT("No version"), AProModGameSession::HasMatchingBuild(TEXT("?Name=ROOK")));
	TestFalse(TEXT("Empty version"), AProModGameSession::HasMatchingBuild(TEXT("?ProModBuild=")));
	TestFalse(TEXT("No latest alias"), AProModGameSession::HasMatchingBuild(TEXT("?ProModBuild=latest")));
	TestFalse(TEXT("No prefix matching"), AProModGameSession::HasMatchingBuild(Exact + TEXT("0")));
	TestFalse(TEXT("Different build"), AProModGameSession::HasMatchingBuild(
		FString(TEXT("?ProModBuild=")) + ANSI_TO_TCHAR(OtherBuild)));
	TestFalse(TEXT("Direct address cannot supply login options"),
		UProModLanServers::IsValidAddress(TEXT("127.0.0.1?x=1")));
	using ProMod::FTextEntry;
	TestEqual(TEXT("Pasted address with line ending"), FTextEntry::Address(TEXT("  192.168.1.5:7777\r\n")), FString(TEXT("192.168.1.5:7777")));
	TestEqual(TEXT("Address inside a message"), FTextEntry::Address(TEXT("Join 10.0.0.2.")), FString(TEXT("10.0.0.2")));
	TestTrue(TEXT("No address to paste"), FTextEntry::Address(TEXT("hello")).IsEmpty());
	TestEqual(TEXT("Pasted callsign"), FTextEntry::Name(TEXT(" rook one?\nnext"), FTextEntry::CallsignCharacters()), FString(TEXT("ROOK_ONE")));

	auto* Browser = NewObject<UProModLanServers>(NewObject<UGameInstance>(GEngine));
	using FReply = FServerBrowserFixture;
	FReply::SendLegacy(*Browser);
	FReply::Send(*Browser, 2, 1, 7777, 0xC0A80001, "");
	FReply::Send(*Browser, 2, 1, 7777, 0xC0A80001, OtherBuild);
	FReply::Send(*Browser, 2, 1, 7777, 0xC0A80001, PROMOD_GAME_VERSION "0");
	FReply::Send(*Browser, 2, 1, 7777, 0xC0A80001, PROMOD_GAME_VERSION, FNetworkVersion::GetLocalNetworkVersion() ^ 1u);
	TestEqual(TEXT("Both the exact game build and Unreal version are required"), Browser->NumServers(), 0);

	FReply::Send(*Browser, 0, 1);
	FReply::Send(*Browser, 5, 1);
	FReply::Send(*Browser, 0x80, 1);
	FReply::Send(*Browser, 0x101, 1);
	FReply::Send(*Browser, 1, 0);
	FReply::Send(*Browser, 1, 3);
	FReply::Send(*Browser, 2, 11);
	FReply::Send(*Browser, 2, 1, 0);
	FReply::Send(*Browser, 2, 1, 65536);
	FReply::Send(*Browser, 2, 1, 7777, 0xCB007101);
	TestEqual(TEXT("Invalid presets, populations and endpoints are rejected"), Browser->NumServers(), 0);

	FReply::Send(*Browser, 1, 1);
	FReply::Send(*Browser, 1, 2);
	TestEqual(TEXT("One row per endpoint"), Browser->NumServers(), 1);
	TestTrue(TEXT("Retry updates population"), Browser->ServerLabel(0).Contains(TEXT("2/2")));
	Browser->Join(0);
	TestTrue(TEXT("A full duel explains why it cannot be joined"),
		!Browser->IsBusy() && Browser->GetStatus().Contains(TEXT("full")));
	FReply::Send(*Browser, 0x82, 4, 7778);
	FReply::Send(*Browser, 3, 5, 7779);
	FReply::Send(*Browser, 4, 6, 7780);
	TestEqual(TEXT("Distinct ports are distinct hosts"), Browser->NumServers(), 4);
	auto CheckRow = [&](int32 Index, const TCHAR* Map, const TCHAR* Mode, const TCHAR* Count, const TCHAR* Endpoint)
	{
		const FString Label = Browser->ServerLabel(Index);
		TestTrue(FString::Printf(TEXT("Expected %s %s %s at %s, got %s"), Map, Mode, Count, Endpoint, *Label),
			Label.Contains(Map) && Label.Contains(Mode) && Label.Contains(Count) && Label.Contains(Endpoint));
	};
	CheckRow(0, TEXT("Wawa"), TEXT("DM"), TEXT("2/2"), TEXT("192.168.0.1:7777"));
	CheckRow(1, TEXT("Crash"), TEXT("SD"), TEXT("4/10"), TEXT("192.168.0.1:7778"));
	CheckRow(2, TEXT("Crash"), TEXT("TDM"), TEXT("5/10"), TEXT("192.168.0.1:7779"));
	CheckRow(3, TEXT("Crash"), TEXT("DM"), TEXT("6/10"), TEXT("192.168.0.1:7780"));
	TestTrue(TEXT("ProMod toggles independently of the mode"), Browser->ServerLabel(1).Contains(TEXT("ProMod ON"))
		&& Browser->ServerLabel(0).Contains(TEXT("ProMod OFF")));
	TestFalse(TEXT("Crash DM is distinct from TDM"), Browser->ServerLabel(3).Contains(TEXT("TDM")));
	FReply::Send(*Browser, 1, 1, 7781);
	FReply::Send(*Browser, 1, 1, 7782);
	TestEqual(TEXT("Results fit the five menu slots"), Browser->NumServers(), 5);
	TestTrue(TEXT("Stale row is empty"), Browser->ServerLabel(5).IsEmpty());
	Browser->Join(INDEX_NONE);
	Browser->Join(5);
	TestFalse(TEXT("Out-of-range joins cannot start travel"), Browser->IsBusy());
	TestTrue(TEXT("Only a running host can change maps"), !Browser->OpenNextMap() && !Browser->IsBusy());
	Browser->NoteRemoval();
	TestTrue(TEXT("A removal explains itself"), Browser->GetLastError().Contains(TEXT("Removed by the host")));

	constexpr uint32 Home = 0xC0A80114, Office = 0x0A000005, Hypervisor = 0xAC1C6001, VirtualBox = 0xC0A83801, Tailnet = 0x64400001;
	const auto Pick = [](const TArray<uint32>& Addresses) { return UProModLanServers::PickLanAddress(Addresses); };
	TestTrue(TEXT("Home network over a virtual switch"), Pick({ Hypervisor, Home }) == Home);
	TestTrue(TEXT("Home network over the VirtualBox default"), Pick({ VirtualBox, Home }) == Home);
	TestTrue(TEXT("Home network over a VPN default route"), Pick({ Tailnet, Office, Home }) == Home);
	TestTrue(TEXT("The system choice wins between equals"), Pick({ Office, Office + 1 }) == Office);
	TestTrue(TEXT("A lone virtual switch still counts"), Pick({ Hypervisor }) == Hypervisor);
	TestTrue(TEXT("No LAN address"), Pick({ 0u, 0x7F000001u, Tailnet }) == 0u);
	return !HasAnyErrors();
}

namespace ServerBrowserTests
{
	class FLobbySession final : public IAutomationLatentCommand
	{
	public:
		explicit FLobbySession(FAutomationTestBase& InTest) : Test(InTest) {}

		virtual bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (Now > Deadline)
			{
				Test.AddError(FString::Printf(TEXT("Lobby timed out at step %d, pending %s"), Step, *Shot.PendingPath()));
				return true;
			}
			if (Now < Next || Shot.IsPending()) return false;
			UWorld* World = GEditor->PlayWorld;
			auto* PC = World ? World->GetFirstPlayerController() : nullptr;
			if (!PC || !PC->IsLocalPlayerController() || !PC->GetPawn() || !PC->GetPawn()->HasActorBegunPlay()) return false;
			auto* Browser = World->GetGameInstance()->GetSubsystem<UProModLanServers>();
			auto* HUD = Cast<AProModHUD>(PC->GetHUD());
			if (!Test.TestNotNull(TEXT("Browser service"), Browser) || !Test.TestNotNull(TEXT("Menu HUD"), HUD)) return true;
			if (!Test.TestTrue(TEXT("Lobby test stays offline"), World->GetNetMode() == NM_Standalone)) return true;

			using EPage = ProMod::EFrontPage;
			auto Tap = [&](FKey Key)
			{
				if (Test.HasAnyErrors()) return;
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
			};
			auto Check = [&](EPage Page, int32 Selection)
			{
				Test.TestEqual(TEXT("Menu page"), int32(HUD->GetPage()), int32(Page));
				Test.TestEqual(TEXT("Menu selection"), HUD->GetSelection(), Selection);
				Test.TestTrue(TEXT("Menu blocks movement and look"), PC->IsMoveInputIgnored() && PC->IsLookInputIgnored());
				Test.TestFalse(TEXT("No network travel in progress"), Browser->IsBusy());
			};
			switch (Step++)
			{
			case 0:
			{
				const auto* Mode = World->GetAuthGameMode();
				Test.TestTrue(TEXT("Startup game mode installed build validation"),
					Mode && Mode->GameSession && Mode->GameSession->IsA<AProModGameSession>());
				Browser->Host(TEXT("Wawa"), TEXT("SD"));
				Test.TestFalse(TEXT("Wawa cannot host SD"), Browser->IsBusy());
				Browser->Host(TEXT("Training"), TEXT("DM"));
				Test.TestFalse(TEXT("Training stays offline"), Browser->IsBusy());
				Browser->Host(TEXT("Crash"), TEXT("DM?MaxPlayers=99"));
				Test.TestFalse(TEXT("No URL options in mode"), Browser->IsBusy());
				Browser->Host(TEXT("Crash"), TEXT("SD"), false, 99);
				Test.TestTrue(TEXT("Unknown teams cannot be hosted"),
					!Browser->IsBusy() && Browser->GetStatus().Contains(TEXT("Soldiers missing")));
				Check(EPage::Home, 0);
				Tap(EKeys::Down);
				Tap(EKeys::Down);
				Check(EPage::Home, 2);
				Tap(EKeys::Enter);
				Check(EPage::Servers, 0);
				FServerBrowserFixture::Send(*Browser, 2, 1, 7777, 0xC0A8000A, PROMOD_GAME_VERSION "0");
				FServerBrowserFixture::Finish(*Browser);
				Test.TestEqual(TEXT("Mismatched server hidden"), Browser->NumServers(), 0);
				Test.TestTrue(TEXT("Update guidance includes the local version"),
					Browser->GetStatus().Contains(TEXT("Update")) && Browser->GetStatus().Contains(TEXT(PROMOD_GAME_VERSION)));
				if (bScreens) Next = Now + 2.0;
				break;
			}
			case 1:
				if (bScreens) Shot.Request(TEXT("Servers/VersionMismatch.png"));
				break;
			case 2:
				FServerBrowserFixture::Send(*Browser, 0x82, 4, 7777, 0xC0A8000A);
				FServerBrowserFixture::Send(*Browser, 1, 2, 7777, 0xC0A8000B);
				FServerBrowserFixture::Send(*Browser, 3, 7, 7780, 0xC0A8000C);
				FServerBrowserFixture::Send(*Browser, 4, 3, 7781, 0xC0A8000C);
				FServerBrowserFixture::Finish(*Browser);
				Test.TestEqual(TEXT("All match types visible"), Browser->NumServers(), 4);
				for (int32 I = 0; I < 4; ++I) Tap(EKeys::Down);
				Check(EPage::Servers, 4);
				break;
			case 3:
				Check(EPage::Servers, 4);
				if (bScreens) Shot.Request(TEXT("Servers/LanResults.png"));
				break;
			case 4:
				Tap(EKeys::Up);
				Tap(EKeys::Up);
				Check(EPage::Servers, 2);
				Tap(EKeys::Enter);
				for (const FKey& Key : { EKeys::One, EKeys::Two, EKeys::Seven, EKeys::Period, EKeys::Zero,
					EKeys::Period, EKeys::Zero, EKeys::Period, EKeys::One, EKeys::Colon, EKeys::Seven,
					EKeys::Seven, EKeys::Seven, EKeys::Seven }) Tap(Key);
				Check(EPage::Servers, 2);
				if (bScreens) Shot.Request(TEXT("Servers/DirectConnect.png"));
				break;
			default:
				Tap(EKeys::Escape);
				Check(EPage::Servers, 2);
				Tap(EKeys::Down);
				Check(EPage::Servers, 3);
				Tap(EKeys::Enter);
				Check(EPage::Home, 2);
				return true;
			}
			return Test.HasAnyErrors();
		}

	private:
		FAutomationTestBase& Test;
		const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("ServerScreens"));
		const double Deadline = FPlatformTime::Seconds() + 90;
		double Next = 0;
		int32 Step = 0;
		FPlayViewportCapture Shot;
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FProModServerLobbyTest, "CallOfProMod.Servers.Lobby",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FProModServerLobbyTest::RunTest(const FString& Parameters)
{
	const UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!TestTrue(TEXT("Open the default map and stop any active Play session first"),
		!GEditor->PlayWorld && World && World->GetPackage()->GetName() == UGameMapsSettings::GetGameDefaultMap())) return false;
	if (FParse::Param(FCommandLine::Get(), TEXT("ServerScreens")) &&
		!TestTrue(TEXT("Screenshots require a renderer"), FApp::CanEverRender())) return false;

	FRequestPlaySessionParams Session;
	Session.bAllowOnlineSubsystem = false;
	Session.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	Session.EditorPlaySettings->SetPlayNetMode(PIE_Standalone);
	Session.EditorPlaySettings->SetPlayNumberOfClients(1);
	Session.EditorPlaySettings->SetRunUnderOneProcess(true);
	Session.EditorPlaySettings->bLaunchSeparateServer = false;
	Session.EditorPlaySettings->NewWindowWidth = 1600;
	Session.EditorPlaySettings->NewWindowHeight = 900;
	GEditor->RequestPlaySession(Session);
	ADD_LATENT_AUTOMATION_COMMAND(ServerBrowserTests::FLobbySession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

// Opt-in local process probe. Keep real network traffic out of the default editor automation run.
namespace ServerBrowserTests
{
	FAutoConsoleCommandWithWorldAndArgs Probe(TEXT("ProMod.LanProbe"),
		TEXT("Local test only: role, game port, lifetime in seconds. Requires -game -unattended -LanProbe."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (!World || !World->IsGameWorld() || !World->GetGameInstance() || Args.Num() != 3 ||
			!FParse::Param(FCommandLine::Get(), TEXT("LanProbe")) || !FApp::IsUnattended() || !IsRunningGame()) return;
		auto* Browser = World->GetGameInstance()->GetSubsystem<UProModLanServers>();
		const FString Role = Args[0];
		const FString Loopback = TEXT("127.0.0.1:") + Args[1];
		if (!Browser || !UProModLanServers::IsValidAddress(Loopback)) return;
		const double End = FPlatformTime::Seconds() + FMath::Clamp(FCString::Atoi(*Args[2]), 5, 180);
		const uint32 Lan = UProModLanServers::FindLanAddress();
		const FString Local = FString::Printf(TEXT("%u.%u.%u.%u:%s"), Lan >> 24, (Lan >> 16) & 255u, (Lan >> 8) & 255u, Lan & 255u, *Args[1]);
		if (Role == TEXT("Browser") || Role == TEXT("Scan")) Browser->Refresh();
		else if (Role == TEXT("Direct")) Browser->Connect(Loopback);
		else if (Role == TEXT("Console")) GEngine->Exec(World, *(TEXT("open ") + Loopback));
		else if (Role == TEXT("Missing") || Role == TEXT("Wrong"))
		{
			// Simulate a nonparticipating client, without weakening server or shipping code.
			FNetDelegates::OnPendingNetGameConnectionCreated.RemoveAll(Browser);
			if (Role == TEXT("Wrong"))
			{
				FNetDelegates::OnPendingNetGameConnectionCreated.AddWeakLambda(Browser, [](UPendingNetGame* Pending)
				{
					Pending->URL.AddOption(TEXT("ProModBuild=") TEXT(PROMOD_GAME_VERSION) TEXT("0"));
				});
			}
			Browser->Connect(Loopback);
		}
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(Browser,
			[Browser, End, Local, Role, Previous = FString(), bScanned = false, bLeft = false](float) mutable
		{
			const double Remaining = End - FPlatformTime::Seconds();
			if (Remaining <= 0)
			{
				FPlatformMisc::RequestExit(false);
				return false;
			}
			UWorld* Active = Browser->GetWorld();
			if (!Active || Browser->IsBusy()) return true;
			const auto* PC = Active->GetFirstPlayerController();
			const auto* State = Active->GetGameState();
			int32 Pawns = 0;
			if (State)
			{
				for (const APlayerState* Player : State->PlayerArray)
				{
					if (IsValid(Player) && Player->GetPawn()) ++Pawns;
				}
			}
			const FString Current = FString::Printf(TEXT("net=%d local=%d pawns=%d %s"), int32(Active->GetNetMode()),
				PC && PC->IsLocalPlayerController() && PC->GetPawn() ? 1 : 0, Pawns, *Browser->GetStatus());
			if (Current != Previous)
			{
				UE_LOG(LogTemp, Display, TEXT("LAN probe %s %s"), *Role, *Current);
				Previous = Current;
			}
			if (!bScanned && (Role == TEXT("Scan") || Role == TEXT("Browser")))
			{
				bScanned = true;
				for (int32 I = 0; I < Browser->NumServers(); ++I)
				{
					const FString Row = Browser->ServerLabel(I);
					if (!Row.EndsWith(TEXT(" ") + Local)) continue;
					UE_LOG(LogTemp, Display, TEXT("LAN probe discovered %s"), *Row);
					if (Role == TEXT("Browser")) Browser->Join(I);
					break;
				}
			}
			if (!bLeft && Remaining < 3 && Active->GetNetMode() != NM_Standalone)
			{
				bLeft = true;
				Browser->Leave();
			}
			return true;
		}), 0.2f);
	}));
}

#endif
