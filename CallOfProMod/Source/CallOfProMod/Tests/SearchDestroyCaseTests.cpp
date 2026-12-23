#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Components/StaticMeshComponent.h"
#include "Audio/GameAudio.h"
#include "Diagnostics/ProModMatchLog.h"
#include "Editor.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/FieldTuning.h"
#include "Equipment/FieldView.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Misc/FileHelper.h"
#include "Objective/ObjectiveCase.h"
#include "PlayInEditorDataTypes.h"
#include "Servers/ProModLanServers.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/ProModHUD.h"
#include "UnrealClient.h"

namespace SearchDestroyCase
{
using namespace ProMod;

// Other teams than the default prove that the choice of the host reaches every client.
int32 TestPairing()
{
	return FieldFaction::Next(0, -1);
}

// Multiplayer version of Tests/PlayViewportCapture.h. The default PIE viewport can
// belong to a different player. Only arm the screenshot on the requested draw.
class FPlayViewportCapture : private FNoncopyable
{
	TWeakObjectPtr<UGameViewportClient> Target;
	FDelegateHandle Handle;
	FString Path;
	FDateTime Previous;

	void OnRendered(FViewport* Viewport)
	{
		if (!Target.IsValid() || Target->Viewport != Viewport || FScreenshotRequest::IsScreenshotRequested()) return;
		UGameViewportClient::OnViewportRendered().Remove(Handle);
		Handle.Reset();
		FScreenshotRequest::RequestScreenshot(Path, false, false);
	}

public:
	~FPlayViewportCapture() { UGameViewportClient::OnViewportRendered().Remove(Handle); }

	void Request(UWorld* World, const TCHAR* Name)
	{
		if (!FApp::CanEverRender() || !FParse::Param(FCommandLine::Get(), TEXT("SearchScreens"))) return;
		Target = World->GetGameViewport();
		Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("SearchDestroy/Case") / Name);
		IFileManager::Get().MakeDirectory(*FPaths::GetPath(Path), true);
		Previous = IFileManager::Get().GetTimeStamp(*Path);
		Handle = UGameViewportClient::OnViewportRendered().AddRaw(this, &FPlayViewportCapture::OnRendered);
	}

	bool IsPending()
	{
		if (Path.IsEmpty()) return false;
		if (Handle.IsValid() && Target.IsValid() && Target->Viewport) Target->Viewport->Draw(false);
		if (Handle.IsValid() || FScreenshotRequest::IsScreenshotRequested() ||
			IFileManager::Get().GetTimeStamp(*Path) == Previous || IFileManager::Get().FileSize(*Path) < 3000) return true;
		Path.Reset();
		return false;
	}
};

class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	FPlayViewportCapture Capture;
	double Deadline = FPlatformTime::Seconds() + 150.;
	double Next = 0.;
	double FuseEnd = 0.;
	TWeakObjectPtr<APawn> Fallen;
	int32 Step = 0;
	bool bAudioShot = false;
	bool bLateObserverHasPawn = false;
	int32 PlantKeys = 0;
	TWeakObjectPtr<UProModLanServers> Removed;
	double RemovedAt = 0.;

	void CheckMatchLog(const UGameInstance& Game, std::initializer_list<const TCHAR*> Expected)
	{
		const auto* Output = Game.GetSubsystem<UProModMatchLog>();
		FString Text;
		if (!Test.TestTrue(TEXT("Match log is readable during play"), Output && FFileHelper::LoadFileToString(
			Text, *Output->GetPath(), FFileHelper::EHashOptions::None, FILEREAD_AllowWrite))) return;
		for (const TCHAR* Part : Expected)
		{
			Test.TestTrue(FString::Printf(TEXT("Match log holds: %s"), Part), Text.Contains(Part, ESearchCase::CaseSensitive));
		}
		Test.TestFalse(TEXT("No address in the match log"), Text.Contains(TEXT("127.0.0.1")));
	}

	bool RemoveGuest(UWorld* Host, APlayerController* Guest)
	{
		auto* Mode = Host->GetAuthGameMode<ASearchDestroyGameMode>();
		Test.TestFalse(TEXT("The host cannot remove itself"), Mode->RemovePlayer(
			Host->GetFirstPlayerController()->GetPlayerState<ASearchDestroyPlayerState>()));
		// Unreal logs the closed connection of the removed player as an error.
		Test.AddExpectedError(TEXT("FailureType = ConnectionLost"), EAutomationExpectedErrorFlags::Contains, 0);
		Removed = Guest->GetGameInstance()->GetSubsystem<UProModLanServers>();
		for (APlayerState* Player : Host->GetGameState()->PlayerArray)
		{
			auto* PS = Cast<ASearchDestroyPlayerState>(Player);
			if (PS && PS->Slot == 2) return Mode->RemovePlayer(PS);
		}
		return false;
	}

	static FName Uniform(bool bBlue, const TCHAR* Module)
	{
		return FName(*FString::Printf(TEXT("SKM_%s_%s"), FieldFaction::Spec(FieldFaction::Side(TestPairing(), bBlue)).Outfit, Module));
	}

	bool CheckUniforms(APlayerController* const* Local)
	{
		if (!FApp::CanEverRender()) return true;
		// Every viewer sees the same faction on the same player. Slot 2 may still wait without a pawn.
		for (const uint32 Viewer : {1u, 2u, 6u})
		{
			const auto* Rules = Local[Viewer]->GetWorld()->GetGameState<ASearchDestroyGameState>();
			if (!Rules || Rules->Pairing != TestPairing()) return false;
			int32 Checked = 0;
			for (TActorIterator<APawn> It(Local[Viewer]->GetWorld()); It; ++It)
			{
				const auto* PS = It->GetPlayerState<ASearchDestroyPlayerState>();
				if (!PS || (PS->Slot != 1 && PS->Slot != 6)) continue;
				const bool bOwner = PS->Slot == Viewer;
				const bool bOrange = PS->Slot == 6;
				const FName ExpectedBody = Uniform(!bOrange, TEXT("Body"));
				const FName ExpectedArms = Uniform(!bOrange, TEXT("Arms"));
				TInlineComponentArray<UFieldPoseDriver*> Drivers(*It);
				// The undrawn take that only feeds the hands of the world body.
				Drivers.RemoveAll([](const UFieldPoseDriver* Driver) { return Driver->ComponentHasTag(TEXT("Take")); });
				if (Drivers.Num() < (bOwner ? 2 : 1)) return false;
				int32 Bodies = 0, Arms = 0;
				for (const auto* Driver : Drivers)
				{
					const FName Mesh = GetFNameSafe(Driver->GetSkeletalMeshAsset());
					if (Mesh == ExpectedBody) ++Bodies;
					if (Mesh == ExpectedArms) ++Arms;
				}
				Test.TestTrue(FString::Printf(TEXT("Viewer %u sees slot %u as %s with matching owner-only arms"),
					Viewer, PS->Slot, *ExpectedBody.ToString()),
					Bodies == 1 && Arms == int32(bOwner) && Drivers.Num() == Bodies + Arms);
				++Checked;
			}
			if (Checked != 2) return false;
		}
		Test.AddInfo(TEXT("Crash uniforms checked from the host, allied client and opposing client"));
		return true;
	}

	void Check(UWorld* World, const TCHAR* Expected, float Progress = 0.f, bool bCarried = false)
	{
		if (!FApp::CanEverRender()) return;
		auto* GS = World->GetGameState<ASearchDestroyGameState>();
		const FString Context = FString::Printf(TEXT("Step %d %s "), Step, *World->GetMapName());
		const bool bHand = Progress > 0;
		Test.TestEqual(Context + TEXT("local camera"), GS->IsCaseViewActive(), bHand);
		AObjectiveCase* Case = nullptr;
		int32 Count = 0;
		for (TActorIterator<AObjectiveCase> It(World); It; ++It)
		{
			if (It->IsHidden()) continue;
			Case = *It;
			++Count;
		}
		Test.TestEqual(Context + TEXT("visible cases"), Count, Expected ? 1 : 0);
		if (!Expected || !Case) return;
		Test.TestFalse(Context + TEXT("local actor"), Case->GetIsReplicated());
		const auto* Glove = Cast<UStaticMeshComponent>(Case->GetDefaultSubobjectByName(TEXT("Glove")));
		if (Test.TestNotNull(Context + TEXT("glove"), Glove)) Test.TestEqual(Context + TEXT("hand"), Glove->IsVisible(), bHand);
		const auto Panel = Case->GetReadout();
		const FString Label(Expected);
		Test.TestEqual(Context + TEXT("label"), FString(Panel.Label), Label);
		if (Label == TEXT("IDLE"))
		{
			// A cancelled plant must put the case back on the carrier, not leave it at A.
			const FVector Floor = GS->bDropped ? GS->CaseLocation : GS->SiteA;
			const FVector At = Case->GetActorLocation();
			Test.TestTrue(Context + TEXT("case placement"), bCarried ? At.Z > Floor.Z + 40. : At.Equals(Floor, 20.));
			const auto* Body = Cast<UFieldPoseDriver>(Case->GetRootComponent()->GetAttachParent());
			Test.TestEqual(Context + TEXT("case hangs on the body"), Body != nullptr, bCarried);
			if (Body)
			{
				const double Gap = FVector::Dist(At, Body->GetSocketLocation(TEXT("spine_03")));
				const auto* Combat = Body->GetOwner()->FindComponentByClass<USearchDestroyCombat>();
				if (Test.TestNotNull(Context + TEXT("carrier"), Combat))
				{
					const FVector Place = FieldFaction::Spec(Combat->GetFaction()).Back.Place().GetLocation();
					Test.TestNearlyEqual(Context + TEXT("case to the chest bone"), Gap, FVector::Dist(Place, FVector(0, 0, 130)), 1.);
				}
			}
		}
		if (bHand)
		{
			Test.TestTrue(Context + TEXT("hold tracks input"), Panel.Percent > 0 && Panel.Percent < 100 &&
				FMath::Abs(Panel.Percent - Progress * 100.f) < 10.f);
		}
		else Test.TestEqual(Context + TEXT("resting percent"), Panel.Percent, Label == TEXT("IDLE") ? 0 : 100);
		if (Label == TEXT("ARMED") || Label == TEXT("DEFUSE"))
		{
			const int32 Seconds = FMath::CeilToInt(GS->Snapshot().RemainingMs * .001);
			Test.TestTrue(Context + TEXT("fuse tracks server clock"), FMath::Abs(Panel.Seconds - Seconds) <= 1);
		}
		else Test.TestEqual(Context + TEXT("no countdown"), Panel.Seconds, INDEX_NONE);
	}

public:
	explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Case PIE timeout at step %d"), Step));
			return true;
		}
		if (Capture.IsPending()) return false;
		UWorld* Host = nullptr;
		APlayerController* Local[7] = {};
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			auto* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay() ||
				!World->GetMapName().EndsWith(TEXT("Lvl_Crash")) || !World->GetGameState<ASearchDestroyGameState>()) continue;
			if (World->GetNetMode() == NM_ListenServer) Host = World;
			else if (World->GetNetMode() != NM_Client) continue;
			auto* PC = World->GetFirstPlayerController();
			const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PC->IsLocalPlayerController() && PS->Slot <= 6) Local[PS->Slot] = PC;
		}
		if (Removed.IsValid())
		{
			if (!Host || Host->GetGameState()->PlayerArray.Num() != 2 || Removed->GetLastError().IsEmpty()) return false;
			// The lost connection can follow the reason. It must not replace it.
			if (!RemovedAt) RemovedAt = Host->GetTimeSeconds();
			if (Host->GetTimeSeconds() < RemovedAt + 1.) return false;
			Test.TestTrue(TEXT("A removed player leaves with a clear reason"), !Local[2] && Local[6] &&
				Removed->GetLastError().Contains(TEXT("Removed by the host")));
			CheckMatchLog(*Host->GetGameInstance(), {TEXT("Lvl_Crash, Search and Destroy, ProMod OFF, practice"),
				TEXT(" is the host"), TEXT(" joined"), TEXT(" takes a seat"), TEXT("on the ground"), TEXT(" has the case"),
				TEXT(" starts to plant at A"), TEXT(" stops"), TEXT("armed at A by [01]"), TEXT(" starts to defuse"),
				TEXT("won by Orange by defuse of [06]"), TEXT(" killed [01]"), TEXT("won by Blue by explosion, Blue 1 - 1 Orange"),
				TEXT(" is removed by the host"), TEXT(" left, last ping"), TEXT(" ms, packets lost in "), TEXT("this PC ")});
			CheckMatchLog(*Removed->GetGameInstance(), {TEXT("are [02]"), TEXT("armed at A"),
				TEXT("won by Orange by defuse, Blue 0 - 1 Orange"), TEXT(" ms, packets lost in "), TEXT("Removed by the host.")});
			return true;
		}
		// Slot two can join after the two-player practice round has already begun.
		if (!Host || !Local[1] || !Local[2] || !Local[6] || (Step < 20 && !Local[1]->GetPawn()) || !Local[6]->GetPawn()) return false;
		const double Now = Host->GetTimeSeconds();
		if (Now < Next) return false;
		auto State = [&](int32 Id) { return Local[Id]->GetWorld()->GetGameState<ASearchDestroyGameState>(); };
		auto Player = [&](int32 Id) { return Local[Id]->GetPlayerState<ASearchDestroyPlayerState>(); };
		auto Cues = [&](int32 Id, const TCHAR* Prefix)
		{
			int32 Count = 0;
			for (auto& Pair : Local[Id]->GetWorld()->GetSubsystem<UGameAudio>()->Started)
				if (Pair.Key.StartsWith(Prefix)) Count += Pair.Value;
			return Count;
		};
		const bool bAudio = FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio"));
		auto Key = [&](int32 Id, bool bDown, FKey Button = EKeys::F)
		{
			if (const auto* HUD = Cast<AProModHUD>(Local[Id]->GetHUD())) Button = HUD->GetDesktopControls().KeyForAction(Button);
			Local[Id]->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
		};
		// Whether this viewer sees the player on one knee at the case.
		auto Kneels = [&](int32 Viewer, uint32 Worker)
		{
			for (TActorIterator<APawn> It(Local[Viewer]->GetWorld()); It; ++It)
			{
				const auto* PS = It->GetPlayerState<ASearchDestroyPlayerState>();
				const auto* Combat = It->FindComponentByClass<USearchDestroyCombat>();
				if (PS && Combat && PS->Slot == Worker) return Combat->GetGait().Mode == FFieldGait::EMode::Kneel;
			}
			return false;
		};
		const auto* GS = State(1);
		const auto View = GS->Snapshot();
		for (int32 Id : {2, 6})
		{
			const auto* Other = State(Id);
			const auto Remote = Other->Snapshot();
			if (Remote.Round != View.Round || Remote.Phase != View.Phase || Remote.Result != View.Result ||
				Remote.ActiveSite != View.ActiveSite || Remote.BlueScore != View.BlueScore || Remote.OrangeScore != View.OrangeScore ||
				Other->bDropped != GS->bDropped || !Other->CaseLocation.Equals(GS->CaseLocation, 1.)) return false;
		}
		auto Move = [&](int32 Id, FVector Offset, FVector Focus)
		{
			const FVector At = GS->SiteA + Offset + FVector(0,0,105);
			const FRotator Look = (Focus - Offset - FVector(0,0,160)).Rotation();
			for (auto It = Host->GetPlayerControllerIterator(); It; ++It)
			{
				auto* PC = It->Get();
				const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
				if (!PS || PS->Slot != uint32(Id) || !PC->GetPawn()) continue;
				Test.TestTrue(TEXT("Clear approach to A"), PC->GetPawn()->TeleportTo(At, FRotator(0, Look.Yaw, 0)));
				PC->SetControlRotation(Look);
				PC->ClientSetLocation(PC->GetPawn()->GetActorLocation(), Look);
				return;
			}
			Test.AddError(TEXT("Missing server pawn"));
		};
		const FVector Approach(-120,0,0), Panel(0,0,15);
		auto Carried = [&]()
		{
			Test.TestTrue(TEXT("Single carrier"), Player(1)->bCarrier && !Player(2)->bCarrier && !Player(6)->bCarrier && !GS->bDropped);
			Check(Host, nullptr);
			if (View.Round == 1) Check(Local[6]->GetWorld(), TEXT("IDLE"), 0.f, true);
		};
		auto All = [&](const TCHAR* Label)
		{
			for (int32 Id : {1, 2, 6}) Check(Local[Id]->GetWorld(), Label);
		};
		Next = Now + .12;
		switch (Step)
		{
		case 0:
			if (!View.Round || !Player(1)->bCarrier) return false;
			Test.TestTrue(TEXT("Standard Crash practice"), GS->bPractice && !GS->bProMod && Local[1]->GetWorld() == Host);
			Move(1, Approach, Panel);
			Move(6, FVector(-310,0,0), Approach + FVector(0,0,110));
			Next = Now + .8;
			break;
		case 1:
			if (!bAudioShot && !CheckUniforms(Local)) return false;
			if (bAudio && !bAudioShot)
			{
				bLateObserverHasPawn = Local[2]->GetPawn() != nullptr;
				Key(6, true, EKeys::LeftMouseButton);
				Key(6, false, EKeys::LeftMouseButton);
				bAudioShot = true;
				Next = Now + .55;
				return false;
			}
			if (bAudio)
			{
				const auto* Rifle = Local[6]->GetPawn()->FindComponentByClass<USearchDestroyCombat>();
				const FString Report = FString(TEXT("Shots.")) + FieldTuning::Weapon(Rifle->GetWeaponIndex()).Model;
				for (int32 Id : {1,2,6})
				{
					// Slot two is still at the attackers' start, 62 m away. From 60 m only the far report is left.
					const bool bFar = Id == 2;
					const int32 WorldShots = Cues(Id,*(Report + TEXT(".World")));
					const int32 FarShots = Cues(Id,*(Report + TEXT(".Far")));
					const int32 Close = Cues(Id,*(Report + TEXT(".Local")));
					const int32 Hits = Cues(Id,TEXT("Match.Combat.Hit"));
					const int32 Damage = Cues(Id,TEXT("Match.Combat.Damage"));
					Test.AddInfo(FString::Printf(TEXT("Slot %d world %d far %d local %d hits %d damage %d"),
						Id,WorldShots,FarShots,Close,Hits,Damage));
					Test.TestTrue(TEXT("One confirmed report and private feedback"), WorldShots == int32(!bFar) &&
						FarShots == int32(bFar && bLateObserverHasPawn) &&
						Close == (Id == 6) && Hits == (Id == 6) && Damage == (Id == 1));
				}
			}
			Key(1, true, EKeys::G);
			Key(1, false, EKeys::G);
			Move(1, FVector(-215,0,0), Approach);
			Next = Now + .7;
			break;
		case 2:
			Test.TestTrue(TEXT("Drop replicated at carrier feet"), !Player(1)->bCarrier && GS->bDropped &&
				FVector::Dist2D(GS->CaseLocation, GS->SiteA + Approach) < 10.);
			All(TEXT("IDLE"));
			Capture.Request(Host, TEXT("01_Drop.png"));
			break;
		case 3:
			Key(1, true);
			Key(1, false);
			Move(1, Approach, Panel);
			Next = Now + .5;
			break;
		case 4:
			Carried();
			Key(1, true);
			break;
		case 5:
			if (Player(1)->HoldProgress() < .32f) return false;
			Check(Host, TEXT("PLANT"), Player(1)->HoldProgress());
			Check(Local[6]->GetWorld(), TEXT("IDLE"));
			Check(Local[2]->GetWorld(), nullptr);
			Test.TestTrue(TEXT("No public plant location before confirmation"),
				GS->CaseLocation.IsZero() && !Player(2)->PlacementSite && !Player(2)->VisibleCarrier &&
				Player(6)->PlacementSite == uint8(ESite::A));
			Test.TestTrue(TEXT("Host and enemy in sight see the planter kneel"), Kneels(1, 1) && Kneels(6, 1));
			Test.TestFalse(TEXT("A client without a clear view does not learn about the plant"), Kneels(2, 1));
			Key(1, false);
			Next = Now + .7;
			break;
		case 6:
			Test.TestFalse(TEXT("The planter stands up again"), Kneels(1, 1) || Kneels(6, 1));
			Test.TestTrue(TEXT("Plant released"), !Player(1)->bHolding && View.Phase == EMatchPhase::Live);
			Carried();
			Capture.Request(Local[6]->GetWorld(), TEXT("02_Carry.png"));
			break;
		case 7:
			// Put the same observer behind real level geometry for the next hold.
			for (TActorIterator<APlayerStart> It(Host); It; ++It)
			{
				const FVector Offset = It->GetActorLocation() - GS->SiteA;
				if (!Host->LineTraceTestByObjectType(It->GetActorLocation() + FVector(0,0,60),
					Local[1]->GetPawn()->GetActorLocation(), FCollisionObjectQueryParams(ECC_WorldStatic))) continue;
				Move(6, FVector(Offset.X, Offset.Y, 0), Approach);
				break;
			}
			Key(1, true);
			break;
		case 8:
			if (Player(1)->HoldProgress() < .5f) return false;
			if (bAudio)
			{
				Test.TestTrue(TEXT("Only planter hears keys"), Cues(1,TEXT("Match.Case.Key")) >= 5 &&
					!Cues(6,TEXT("Match.Case.")) && !Cues(2,TEXT("Match.Case.")));
			}
			Check(Host, TEXT("PLANT"), Player(1)->HoldProgress());
			Check(Local[6]->GetWorld(), nullptr);
			Test.TestTrue(TEXT("Cover revokes carrier and site on the observing client"),
				!Player(6)->PlacementSite && !Player(6)->VisibleCarrier && State(6)->CaseLocation.IsZero() &&
				State(6)->Snapshot().ActiveSite == ESite::Inactive);
			Capture.Request(Host, TEXT("03_Plant.png"));
			break;
		case 9:
			if (View.Phase == EMatchPhase::Live) return false;
			Key(1, false);
			Test.TestTrue(TEXT("Replicated armed A"), View.ActiveSite == ESite::A && !Player(1)->bCarrier &&
				View.RemainingMs > 42500 && View.RemainingMs <= 45000);
			Move(1, FVector(-120,-210,0), Panel);
			Move(6, Approach, Panel);
			Next = Now + .8;
			break;
		case 10:
			All(TEXT("ARMED"));
			if (bAudio)
			{
				PlantKeys = Cues(1, TEXT("Match.Case.Key"));
				Test.AddInfo(FString::Printf(TEXT("Private plant contacts %d"), PlantKeys));
				Test.TestTrue(TEXT("Plant keys remain with the planter"), PlantKeys >= 8 &&
					!Cues(6, TEXT("Match.Case.Key")) && !Cues(2, TEXT("Match.Case.Key")));
			}
			for (int32 Id : {2, 6})
			{
				Test.TestTrue(TEXT("Client fuse agrees with host"),
					FMath::Abs(int32(State(Id)->Snapshot().RemainingMs) - int32(View.RemainingMs)) < 1000);
			}
			Key(6, true);
			break;
		case 11:
			if (Player(6)->HoldProgress() < .32f) return false;
			Check(Local[6]->GetWorld(), TEXT("DEFUSE"), Player(6)->HoldProgress());
			Check(Host, TEXT("ARMED"));
			Check(Local[2]->GetWorld(), TEXT("ARMED"));
			Test.TestTrue(TEXT("The defuser kneels"), Kneels(1, 6) && Kneels(6, 6));
			Capture.Request(Host, TEXT("04_Observer.png"));
			break;
		case 12:
			Key(6, false);
			Next = Now + .7;
			break;
		case 13:
			if (Player(6)->bHolding) return false;
			Test.TestTrue(TEXT("Defuse release keeps fuse running"), View.Phase == EMatchPhase::Planted);
			All(TEXT("ARMED"));
			Key(6, true);
			break;
		case 14:
			if (Player(6)->HoldProgress() < .5f) return false;
			Check(Local[6]->GetWorld(), TEXT("DEFUSE"), Player(6)->HoldProgress());
			Capture.Request(Local[6]->GetWorld(), TEXT("05_Defuse.png"));
			break;
		case 15:
			if (View.Phase == EMatchPhase::Planted) return false;
			Key(6, false);
			Test.TestTrue(TEXT("Defuse confirmed"), View.Result == ERoundResult::Defused && View.OrangeScore == 1);
			Next = Now + .6;
			break;
		case 16:
			if (bAudio)
			{
				for (int32 Id : {1,2,6})
				{
					const int32 Armed = Cues(Id,TEXT("Match.Case.Armed"));
					const int32 Defused = Cues(Id,TEXT("Match.Case.Defused"));
					const int32 Keys = Cues(Id,TEXT("Match.Case.Key"));
					const int32 Ticks = Cues(Id,TEXT("Match.Case.Tick"));
					Test.AddInfo(FString::Printf(TEXT("Slot %d armed %d defused %d keys %d ticks %d"), Id, Armed, Defused, Keys, Ticks));
					Test.TestEqual(TEXT("No expiry on defuse"), Cues(Id, TEXT("Match.Case.Expired")), 0);
					Test.TestTrue(TEXT("Drop, pickup and cancel stay with the player who acted"),
						Cues(Id, TEXT("Match.Case.Drop")) == int32(Id == 1) && Cues(Id, TEXT("Match.Case.Pickup")) == int32(Id == 1) &&
						Cues(Id, TEXT("Match.Case.Cancel")) == int32(Id != 2));
					Test.TestTrue(TEXT("One public result and only private defuse keys"), Armed == 1 && Defused == 1 &&
						(Id == 6 ? Keys >= 8 : Keys == (Id == 1 ? PlantKeys : 0)) && (Id == 2 || Ticks > 0));
				}
			}
			All(TEXT("SAFE"));
			Capture.Request(Local[6]->GetWorld(), TEXT("06_Safe.png"));
			break;
		case 17:
			if (View.Round != 2 || !Player(1)->bCarrier) return false;
			Move(1, Approach, Panel);
			Next = Now + .7;
			break;
		case 18:
			if (!CheckUniforms(Local)) return false;
			Carried();
			Key(1, true);
			break;
		case 19:
			if (View.Phase == EMatchPhase::Live) return false;
			Key(1, false);
			Test.TestTrue(TEXT("Second fresh fuse"), View.ActiveSite == ESite::A && View.RemainingMs > 42500 && View.RemainingMs <= 45000);
			FuseEnd = Now + View.RemainingMs * .001;
			Move(1, FVector(-120,0,110), Panel);
			Fallen = Local[1]->GetPawn();
			for (auto It = Host->GetPlayerControllerIterator(); It; ++It)
			{
				const auto* PS = It->Get()->GetPlayerState<ASearchDestroyPlayerState>();
				if (PS && PS->Slot == 6) Host->GetAuthGameMode<ASearchDestroyGameMode>()->Eliminate(Fallen.Get(), It->Get()->GetPawn());
			}
			Test.TestTrue(TEXT("Midair elimination immediately frees collision"), Fallen.IsValid() && !Fallen->GetActorEnableCollision());
			Next = Now + .9;
			break;
		case 20:
			if (bAudio) for (int32 Id : {1, 2, 6})
				Local[Id]->GetWorld()->GetSubsystem<UGameAudio>()->bMuteAmbienceForTest = true;
			if (FApp::CanEverRender())
			{
				const auto* Body = Fallen.IsValid() ? Fallen->FindComponentByClass<UFieldPoseDriver>() : nullptr;
				Test.TestTrue(TEXT("Local fall retains the team uniform after unpossession"),
					Body && GetFNameSafe(Body->GetSkeletalMeshAsset()) == Uniform(true, TEXT("Body")));
				Test.TestTrue(TEXT("Airborne body settles on the ground"), Body && Body->GetAttachParent() &&
					FMath::Abs(Body->GetAttachParent()->GetComponentLocation().Z - GS->SiteA.Z) < 10.);
			}
			UGameplayStatics::SetGlobalTimeDilation(Host, 3.f);
			break;
		case 21:
			if (View.Phase == EMatchPhase::Planted) return false;
			UGameplayStatics::SetGlobalTimeDilation(Host, 1.f);
			Test.TestTrue(TEXT("Detonation at deadline for 1-1"), Now + .01 >= FuseEnd && Now - FuseEnd < 2.5 &&
				View.Result == ERoundResult::Detonation && View.BlueScore == 1 && View.OrangeScore == 1);
			All(nullptr);
			Test.AddInfo(TEXT("Listen host and both Crash clients agree on drop, recovery, defuse, restart and explosion"));
			if (!bAudio)
			{
				Test.TestTrue(TEXT("Host removes slot two"), RemoveGuest(Host, Local[2]));
				return Test.HasAnyErrors();
			}
			// Drain expiry and the delayed round ending before offline mixer teardown.
			Next = Now + 1.85;
			break;
		default:
			for (int32 Id : {1, 2, 6})
			{
				const int32 Expired = Cues(Id, TEXT("Match.Case.Expired"));
				Test.AddInfo(FString::Printf(TEXT("Slot %d expired %d"), Id, Expired));
				Test.TestTrue(TEXT("Fresh fuse emits one expiry"), Expired == 1 &&
					Cues(Id, TEXT("Match.Case.Armed")) == 2 && Cues(Id, TEXT("Match.Case.Defused")) == 1);
				Test.TestEqual(TEXT("Only the shooter hears an elimination"), Cues(Id, TEXT("Match.Combat.Elimination")), int32(Id == 6));
			}
			return true;
		}
		++Step;
		Deadline = FPlatformTime::Seconds() + (Step == 21 ? 100. : 45.);
		return Test.HasAnyErrors();
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyCaseTest, "CallOfProMod.SearchDestroy.CasePIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyCaseTest::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Crash/Lvl_Crash.Lvl_Crash");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_ListenServer);
	if (FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio")))
	{
		P.EditorPlaySettings->EnableGameSound = true;
		P.EditorPlaySettings->SoloAudioInFirstPIEClient = false;
	}
	P.EditorPlaySettings->SetPlayNumberOfClients(3);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17956);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = FApp::CanEverRender() ? 1280 : 640;
	P.EditorPlaySettings->NewWindowHeight = FApp::CanEverRender() ? 720 : 360;
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	P.AdditionalUrlOptions = FString::Printf(TEXT("?Practice=1?ProModMode=SD?ProModRules=0?ProModTeams=%d"),
		SearchDestroyCase::TestPairing());
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(SearchDestroyCase::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
