#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Components/StaticMeshComponent.h"
#include "Editor.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldSmoke.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Misc/ScopeExit.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/OwnLoadoutChoice.h"
#include "UI/ProModHUD.h"
#include "UnrealClient.h"

namespace SmokeGapTests
{
void Tap(APlayerController* PC, FKey Key)
{
	if (const auto* HUD = Cast<AProModHUD>(PC->GetHUD())) Key = HUD->GetDesktopControls().KeyForAction(Key);
	PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
	PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
}

UFieldGrenadeComponent* Gear(const APlayerController* PC)
{
	return PC && PC->GetPawn() ? PC->GetPawn()->FindComponentByClass<UFieldGrenadeComponent>() : nullptr;
}

const AFieldGrenade* Smoke(UWorld* World)
{
	for (TActorIterator<AFieldGrenade> It(World); It; ++It) if (It->IsSmoke()) return *It;
	return nullptr;
}

FieldSmoke::FGaps Gaps(UWorld* World)
{
	FieldSmoke::FGaps Out;
	if (const auto* Can = Smoke(World)) Can->GetGaps(Out);
	return Out;
}

/** The drawn cloud, only if its material has room for every gap. */
UStaticMeshComponent* FindHaze(UWorld* World, UMaterialInstanceDynamic*& Look)
{
	const AFieldGrenade* Can = Smoke(World);
	if (!Can) return nullptr;
	TArray<UStaticMeshComponent*> Meshes;
	Can->GetComponents(Meshes);
	for (auto* Mesh : Meshes)
	{
		Look = Cast<UMaterialInstanceDynamic>(Mesh->GetMaterial(0));
		FLinearColor Value;
		if (Look && Look->Parent && Look->Parent->GetOutermost()->GetName() == FieldSmoke::MaterialPackage &&
			Look->Parent->GetVectorParameterValue(FMaterialParameterInfo(FName(TEXT("GapTo"), FieldSmoke::MaxGaps)), Value)) return Mesh;
	}
	return nullptr;
}

class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("SmokeGapScreens"));
	double Deadline = FPlatformTime::Seconds() + 120.;
	double Next = 0.;
	double ShotAt = 0.;
	int32 Step = 0;
	FVector Spot = FVector::ZeroVector;
	FVector Line[2];
	FString Pending;
	FDateTime Previous;

	// Arm the request during this client's draw only, as in the smoke and melee test.
	void Capture(APlayerController* PC, const TCHAR* Name)
	{
		if (!bScreens) return;
		UGameViewportClient* Game = PC->GetWorld()->GetGameViewport();
		if (!Test.TestTrue(TEXT("Client viewport ready"), Game && Game->Viewport &&
			!FScreenshotRequest::IsScreenshotRequested())) return;
		Pending = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("SmokeGaps") / Name);
		auto& Files = IFileManager::Get();
		Files.MakeDirectory(*FPaths::GetPath(Pending), true);
		Previous = Files.GetTimeStamp(*Pending);
		const FDelegateHandle Handle = UGameViewportClient::OnViewportRendered().AddLambda([this, Game](FViewport* Viewport)
		{
			if (Viewport == Game->Viewport) FScreenshotRequest::RequestScreenshot(Pending, false, false);
		});
		Game->Viewport->Draw(false);
		UGameViewportClient::OnViewportRendered().Remove(Handle);
	}

	/**
	 * The same view without a cloud, with a whole cloud and with every gap open, in turns. An offscreen window
	 * cannot be larger than its display, so a render scale in percent stands in for a larger screen.
	 */
	void Measure(APlayerController* PC, int32 Percent)
	{
		auto& Console = IConsoleManager::Get();
		IConsoleVariable* Scale = Console.FindConsoleVariable(TEXT("r.ScreenPercentage"));
		// Without this the editor ignores the scale of the game in PIE.
		IConsoleVariable* Editor = Console.FindConsoleVariable(TEXT("r.Editor.Viewport.OverridePIEScreenPercentage"));
		const float OldScale = Scale->GetFloat();
		const int32 OldEditor = Editor ? Editor->GetInt() : 0;
		Scale->SetWithCurrentPriority(float(Percent));
		if (Editor) Editor->SetWithCurrentPriority(0);
		ON_SCOPE_EXIT
		{
			Scale->SetWithCurrentPriority(OldScale);
			if (Editor) Editor->SetWithCurrentPriority(OldEditor);
		};
		UWorld* World = PC->GetWorld();
		FViewport* Viewport = World->GetGameViewport()->Viewport;
		UMaterialInstanceDynamic* Look = nullptr;
		UStaticMeshComponent* Haze = FindHaze(World, Look);
		if (!Test.TestNotNull(TEXT("A cloud to measure"), Haze)) return;
		const int32 Count = Gaps(World).Num();
		TArray<double> Times[3];
		TArray<FColor> Pixels;
		for (int32 Block = 0; Block < 15; ++Block)
		{
			const int32 Kind = Block % 3;
			Haze->SetVisibility(Kind > 0);
			Look->SetScalarParameterValue(TEXT("Gaps"), Kind == 2 ? float(Count) : 0.f);
			World->SendAllEndOfFrameUpdates();
			for (int32 I = -8; I < 20; ++I)
			{
				const double Start = FPlatformTime::Seconds();
				Viewport->Draw(false);
				Viewport->ReadPixels(Pixels);
				if (I >= 0) Times[Kind].Add((FPlatformTime::Seconds() - Start) * 1000.);
			}
		}
		for (auto& List : Times) List.Sort();
		const auto Middle = [&Times](int32 I) { return Times[I][Times[I].Num() / 2]; };
		Test.AddInfo(FString::Printf(TEXT("Smoke cost at %d x %d and %d%% render scale: %.2f ms per frame without smoke, %.2f with a cloud, %.2f with %d gaps"),
			Viewport->GetSizeXY().X, Viewport->GetSizeXY().Y, Percent, Middle(0), Middle(1), Middle(2), Count));
	}

public:
	explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Smoke gap duel timed out at step %d"), Step));
			return true;
		}
		if (!Pending.IsEmpty())
		{
			auto& Files = IFileManager::Get();
			if (FScreenshotRequest::IsScreenshotRequested() || Files.GetTimeStamp(*Pending) == Previous ||
				Files.FileSize(*Pending) < 3000) return false;
			Pending.Reset();
		}
		UWorld* Server = nullptr;
		APlayerController* Client[2] = {};
		APlayerController* Owner[2] = {};
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			UWorld* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay()) continue;
			if (World->GetNetMode() == NM_DedicatedServer) Server = World;
			if (World->GetNetMode() != NM_Client) continue;
			auto* PC = World->GetFirstPlayerController();
			const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (!PS || (PS->Slot != 1 && PS->Slot != 6)) continue;
			ChooseOwnLoadout(*PC);
			Client[PS->Slot == 1 ? 0 : 1] = PC;
		}
		if (!Server || !Client[0] || !Client[1] || Server->GetTimeSeconds() < Next) return false;
		for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
		{
			auto* PC = It->Get();
			const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && (PS->Slot == 1 || PS->Slot == 6)) Owner[PS->Slot == 1 ? 0 : 1] = PC;
		}
		const auto* State = Server->GetGameState<ASearchDestroyGameState>();
		if (!State || !Owner[0] || !Owner[1]) return false;
		for (int32 I = 0; I < 2; ++I) if (!Gear(Owner[I]) || !Gear(Client[I])) return false;
		const double Now = Server->GetTimeSeconds();
		UWorld* const Worlds[] = { Server, Client[0]->GetWorld(), Client[1]->GetWorld() };
		const auto Place = [&](int32 I, const FVector& At, const FRotator& Look)
		{
			APawn* Pawn = Owner[I]->GetPawn();
			Test.TestTrue(TEXT("Open Wawa floor"), Pawn->TeleportTo(At, FRotator(0, Look.Yaw, 0)));
			Owner[I]->SetControlRotation(Look);
			Owner[I]->ClientSetLocation(Pawn->GetActorLocation(), Look);
			Client[I]->SetControlRotation(Look);
		};
		switch (Step)
		{
		case 0:
			if (State->Snapshot().Phase != ProMod::EMatchPhase::Live) return false;
			if (!Test.TestFalse(TEXT("Standard duel"), State->bProMod)) return true;
			for (auto* World : Worlds) World->GetWorldSettings()->MaxUndilatedFrameTime = .05f;
			Gear(Owner[0])->Issue(true);
			Test.TestTrue(TEXT("The standard mode has smoke too"), Gear(Owner[0])->CarriesSmoke());
			// This line is free of cover over the whole yard.
			Place(0, FVector(-700, -345, 105), FRotator(-80, 0, 0));
			Place(1, FVector(900, -345, 105), FRotator(0, 180, 0));
			Next = Now + .8;
			break;
		case 1:
			Tap(Client[0], EKeys::Five);
			break;
		case 2:
			for (auto* World : Worlds)
			{
				FVector Origin;
				double Age;
				const auto* Can = Smoke(World);
				if (!Can || !Can->GetCloud(Origin, Age) || Age < FieldSmoke::GrowSeconds) return false;
				Spot = Origin;
			}
			Place(0, FVector(Spot.X + 700, -345, 105), FRotator(0, 180, 0));
			Next = Now + .4;
			break;
		case 3:
			Capture(Client[0], TEXT("Whole.png"));
			Tap(Client[0], EKeys::LeftMouseButton);
			ShotAt = Now;
			break;
		case 4:
		{
			// Every world must have the tunnel of this one shot, open at the same moment.
			FieldSmoke::FGaps Open[3];
			const double Full = FieldSmoke::GapRadius(FieldSmoke::ECut::Bullet, FieldSmoke::OpenSeconds(FieldSmoke::ECut::Bullet));
			for (int32 I = 0; I < 3; ++I)
			{
				Open[I] = Gaps(Worlds[I]);
				if (Open[I].Num() == 1 && Open[I][0].Radius > Full * .7) continue;
				if (Now > ShotAt + 2.)
				{
					Tap(Client[0], EKeys::LeftMouseButton);
					ShotAt = Now;
				}
				return false;
			}
			Line[0] = Open[0][0].From;
			Line[1] = Open[0][0].To;
			for (int32 I = 0; I < 3; ++I)
			{
				Test.TestTrue(TEXT("Same tunnel in every world"), Open[I][0].From.Equals(Line[0], 1.) && Open[I][0].To.Equals(Line[1], 1.) &&
					FMath::Abs(Open[I][0].Radius - Open[0][0].Radius) < 8.);
				Test.TestFalse(TEXT("The view through the tunnel is free"), FieldSmoke::Hides(*Worlds[I], Line[0], Line[1]));
				Test.TestTrue(TEXT("The view across stays blocked"),
					FieldSmoke::Hides(*Worlds[I], Spot + FVector(0, -700, 100), Spot + FVector(0, 700, 100)));
			}
			Capture(Client[0], TEXT("Shot.png"));
			break;
		}
		case 5:
			for (auto* World : Worlds) if (Gaps(World).Num()) return false;
			for (auto* World : Worlds) Test.TestTrue(TEXT("The smoke closes the tunnel"), FieldSmoke::Hides(*World, Line[0], Line[1]));
			FieldSmoke::Blow(*Server, Spot + FVector(0, 0, 20));
			break;
		case 6:
		{
			const FVector Side(250, 0, 0), Middle = Spot + FVector(0, 0, 100);
			for (auto* World : Worlds)
			{
				const auto Open = Gaps(World);
				if (Open.Num() != 1 || Open[0].Radius < 310.) return false;
			}
			for (auto* World : Worlds) Test.TestFalse(TEXT("A frag clears the middle"), FieldSmoke::Hides(*World, Middle - Side, Middle + Side));
			if (!bScreens) return true;
			Capture(Client[0], TEXT("Blast.png"));
			break;
		}
		case 7:
			for (int32 I = 0; I < FieldSmoke::MaxGaps + 4; ++I)
			{
				const FVector Way(0, -240 + 32 * I, 60 + 40 * (I % 4));
				FieldSmoke::Pierce(*Server, Spot + Way + FVector(700, 0, 0), Spot + Way - FVector(700, 0, 0));
			}
			break;
		case 8:
			if (Gaps(Client[0]->GetWorld()).Num() < FieldSmoke::MaxGaps) return false;
			Test.TestEqual(TEXT("Never more gaps than the material holds"), Gaps(Server).Num(), FieldSmoke::MaxGaps);
			Measure(Client[0], 100);
			Measure(Client[0], 200);
			Capture(Client[0], TEXT("Many.png"));
			break;
		default:
			// The last picture is on disk.
			return true;
		}
		++Step;
		Deadline = FPlatformTime::Seconds() + 45.;
		return Test.HasAnyErrors();
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSmokeGapTest, "CallOfProMod.Field.SmokeGaps",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSmokeGapTest::RunTest(const FString& Parameters)
{
	using namespace FieldSmoke;
	const FVector Origin(100, 200, 300);
	const FVector Left = Origin + FVector(0, -900, 120), Right = Origin + FVector(0, 900, 120);
	const float Whole = Depth(Origin, 5., Left, Right);
	FGaps One;
	One.Add({ Left, Right, 26. });
	TestEqual(TEXT("No smoke along a tunnel"), Depth(Origin, 5., Left, Right, 1.f, One), 0.f);
	TestTrue(TEXT("Beside the tunnel nothing changes"), Depth(Origin, 5., Left + FVector(40, 0, 0), Right + FVector(40, 0, 0), 1.f, One) ==
		Depth(Origin, 5., Left + FVector(40, 0, 0), Right + FVector(40, 0, 0)));
	const FVector Front = Origin + FVector(-900, 0, 120), Back = Origin + FVector(900, 0, 120);
	const float Across = Depth(Origin, 5., Front, Back, 1.f, One);
	TestTrue(TEXT("Across the tunnel most smoke is left"), Across < Depth(Origin, 5., Front, Back) && Across > 5.f);
	FGaps Two = One;
	Two.Add(One[0]);
	TestTrue(TEXT("Two gaps in one place count once"), FMath::IsNearlyEqual(Depth(Origin, 5., Front, Back, 1.f, Two), Across, .001f));
	FGaps Ball;
	Ball.Add({ Origin + FVector(0, 0, 120), Origin + FVector(0, 0, 120), 150. });
	const FVector Low = Origin + FVector(0, -150, 120), High = Origin + FVector(0, 150, 120);
	TestTrue(TEXT("A ball takes away exactly the smoke inside it"), FMath::IsNearlyEqual(Depth(Origin, 5., Left, Right, 1.f, Ball),
		Whole - Depth(Origin, 5., Low, High), .001f));
	for (const ECut Cut : { ECut::Bullet, ECut::Pellets, ECut::Blast })
	{
		TestTrue(TEXT("A gap opens fast, stays and closes"), GapRadius(Cut, 0.) == 0. && GapRadius(Cut, -.1) == 0. &&
			GapRadius(Cut, OpenSeconds(Cut) * .5) > GapRadius(Cut, OpenSeconds(Cut)) * .8 &&
			GapRadius(Cut, GapSeconds(Cut) * .8) < GapRadius(Cut, OpenSeconds(Cut)) * .5 && GapRadius(Cut, GapSeconds(Cut)) == 0.);
	}
	bool bNear = true;
	for (int32 I = 0; I < PuffCount; ++I) bNear &= FVector::Dist(Puff(I).Offset, Middle) + Puff(I).Radius * Swell <= Reach;
	TestTrue(TEXT("No smoke outside the reach of a shot"), bNear);

	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("SmokeGapScreens"));
	if (bScreens && !TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa.Lvl_Wawa");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(2);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17973);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = bScreens ? 1280 : 640;
	P.EditorPlaySettings->NewWindowHeight = bScreens ? 720 : 360;
	P.AdditionalUrlOptions = TEXT("?ProModMode=DM?MaxPlayers=2");
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(SmokeGapTests::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
