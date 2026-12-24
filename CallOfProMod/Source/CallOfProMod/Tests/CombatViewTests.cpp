#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Editor.h"
#include "Audio/GameAudio.h"
#include "CallOfProModPlayerController.h"
#include "Components/AudioComponent.h"
#include "Components/DecalComponent.h"
#include "EngineUtils.h"
#include "Equipment/FieldShot.h"
#include "Materials/MaterialInterface.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Equipment/FieldFeedback.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldTuning.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "InputKeyEventArgs.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/AutomationEditorCommon.h"
#include "UI/FieldMatchHud.h"
#include "UI/ProModHUD.h"
#include "UnrealClient.h"

namespace CombatView
{
// Observe the production layout separately from the screenshots. The real HUD
// still draws every frame, including both players' actual names and weapons.
struct FLabels
{
	bool bFoe = false;
	void Rect(float, float, float, float, unsigned) {}
	void Line(float, float, float, float, float, unsigned) {}
	void Shade(float, float, float, float, unsigned) {}
	float LabelRight(float, float, float, float, unsigned, std::string_view) { return 0.f; }
	float Label(float, float, float, float, unsigned, std::string_view Text, bool, bool)
	{
		bFoe |= Text == "FOE";
		return 0.f;
	}
};

class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("CombatScreens"));
	const bool bAudio = FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio"));
	double Deadline = FPlatformTime::Seconds() + 150.;
	double Next = 0.;
	double ShootAt = 0.;
	int32 Step = 0;
	FString Pending;
	FDateTime Previous;

	// Arm the request during this client's draw only. The first PIE viewport
	// may belong to a different player or the editor.
	void Capture(APlayerController* PC, const TCHAR* Name)
	{
		if (!bScreens) return;
		UGameViewportClient* Game = PC->GetWorld()->GetGameViewport();
		if (!Test.TestTrue(TEXT("Client viewport ready"), Game && Game->Viewport &&
			!FScreenshotRequest::IsScreenshotRequested())) return;
		Pending = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("CombatView") / Name);
		auto& Files = IFileManager::Get();
		Files.MakeDirectory(*FPaths::GetPath(Pending), true);
		Previous = Files.GetTimeStamp(*Pending);
		auto& Rendered = UGameViewportClient::OnViewportRendered();
		const FDelegateHandle Handle = Rendered.AddLambda([this, Game](FViewport* Viewport)
		{
			if (Viewport == Game->Viewport) FScreenshotRequest::RequestScreenshot(Pending, false, false);
		});
		Game->Viewport->Draw(false);
		Rendered.Remove(Handle);
	}

	void CheckLabels(APlayerController* PC, bool bClear, bool bFoe)
	{
		const auto* HUD = CastChecked<AProModHUD>(PC->GetHUD());
		const auto* State = PC->GetWorld()->GetGameState<ASearchDestroyGameState>();
		FLabels Labels;
		const bool bReticle = ProMod::RenderFieldMatch(Labels, *PC, *State, {}, HUD->GetDesktopControls(),
			false, 1.f, 1280.f, 720.f);
		Test.TestEqual(TEXT("Flash gates the reticle"), bReticle, bClear);
		// Projecting a positive control requires a rendered client viewport.
		if (bScreens || !bFoe) Test.TestEqual(TEXT("Opponent label only under a clear crosshair"), Labels.bFoe, bFoe);
	}

public:
	explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Wawa combat view timeout, step %d, capture %s"),
				Step, *FPaths::GetCleanFilename(Pending)));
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
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay() ||
				!World->GetMapName().EndsWith(TEXT("Lvl_Wawa")) || !World->GetGameState<ASearchDestroyGameState>()) continue;
			if (World->GetNetMode() == NM_DedicatedServer) Server = World;
			if (World->GetNetMode() != NM_Client) continue;
			auto* PC = World->GetFirstPlayerController();
			auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PC->IsLocalPlayerController() && (PS->Slot == 1 || PS->Slot == 6)) Client[PS->Slot == 1 ? 0 : 1] = PC;
		}
		if (!Server || !Client[0] || !Client[1] || Server->GetTimeSeconds() < Next) return false;
		for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
		{
			auto* PC = It->Get();
			auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && (PS->Slot == 1 || PS->Slot == 6)) Owner[PS->Slot == 1 ? 0 : 1] = PC;
		}
		const auto* State = Server->GetGameState<ASearchDestroyGameState>();
		const double Now = Server->GetTimeSeconds();
		auto* Shooter = Client[0]->GetPlayerState<ASearchDestroyPlayerState>();
		auto* Target = Client[1]->GetPlayerState<ASearchDestroyPlayerState>();
		auto Press = [&](FKey Key, bool bDown)
		{
			Key = CastChecked<AProModHUD>(Client[0]->GetHUD())->GetDesktopControls().KeyForAction(Key);
			Client[0]->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
		};
		if (ShootAt > 0.)
		{
			if (Now < ShootAt) return false;
			Press(EKeys::LeftMouseButton, true);
			Press(EKeys::LeftMouseButton, false);
			Press(EKeys::RightMouseButton, false);
			ShootAt = 0.;
			Next = Now + .15;
			return false;
		}
		if (Step == 0)
		{
			if (!Shooter->CanSelectClass(0) || !Target->CanSelectClass(0)) return false;
			if (!Test.TestTrue(TEXT("ProMod duel"), State->Mode == EFieldMode::Duel && State->bProMod)) return true;
			for (auto* World : {Server, Client[0]->GetWorld(), Client[1]->GetWorld()})
				World->GetWorldSettings()->MaxUndilatedFrameTime = .05f;
			// This test needs a flash, whatever this PC has saved.
			Shooter->RequestSpecial(false);
			Shooter->RequestClass(0);
			Target->RequestClass(0);
			Step = 10;
			return false;
		}
		if (Step == 8)
		{
			float Alpha = 0.f;
			const int32 Points = Shooter->ScorePopup(Alpha);
			if (!Points || Shooter->Kills != 1 || Shooter->GetScore() != 5.f) return false;
			Test.TestTrue(TEXT("Shooter receives +5 in a 1-0 duel"), Points == 5 && Alpha > 0.f &&
				State->Snapshot().BlueScore == 1 && State->Snapshot().OrangeScore == 0);
			Test.TestEqual(TEXT("No points on victim HUD"), Target->ScorePopup(Alpha), 0);
			// Wait through one roster refresh interval so both counters appear in the same frame.
			Next = Now + .14;
			Step = 15;
			return Test.HasAnyErrors();
		}
		if (Step == 15)
		{
			if (bAudio)
				Test.TestFalse(TEXT("Breath released after elimination"),
					CastChecked<ACallOfProModPlayerController>(Client[1])->InjuryVoice.IsValid());
			if (bAudio) for (auto* PC : Client)
				PC->GetWorld()->GetSubsystem<UGameAudio>()->bMuteAmbienceForTest = true;
			Capture(Client[0], TEXT("04_Kill.png"));
			Next = Now + 1.4;
			Step = 9;
			return Test.HasAnyErrors();
		}
		if (Step == 9)
		{
			float Alpha = 0.f;
			Test.TestTrue(TEXT("Popup fades, standing remains"), Shooter->ScorePopup(Alpha) == 0 &&
				Alpha == 0.f && Shooter->GetScore() == 5.f && Target->Deaths == 1);
			Test.AddInfo(TEXT("Dedicated Wawa ProMod duel, flash, 22 HP, bearing and +5 on two clients"));
			return true;
		}
		for (int32 I = 0; I < 2; ++I)
		{
			const auto* HUD = Cast<AProModHUD>(Client[I]->GetHUD());
			if (!Owner[I] || !Owner[I]->GetPawn() || !Client[I]->GetPawn() || !HUD ||
				HUD->GetPage() != ProMod::EFrontPage::Play ||
				Client[I]->GetWorld()->GetGameState<ASearchDestroyGameState>()->Snapshot().Phase != ProMod::EMatchPhase::Live) return false;
		}
		auto* Gear = Client[0]->GetPawn()->FindComponentByClass<UFieldGrenadeComponent>();
		auto* Exposed = Client[1]->GetPawn()->FindComponentByClass<UFieldGrenadeComponent>();
		auto* Health = Client[1]->GetPawn()->FindComponentByClass<UFieldHealthComponent>();
		if (!Gear || !Exposed || !Health) return false;
		auto Tap = [&](FKey Key)
		{
			if (Key == EKeys::LeftMouseButton)
			{
				// Exact zones need raised sights. A hip shot lands anywhere in its cone.
				Press(EKeys::RightMouseButton, true);
				ShootAt = Now + .45;
				return;
			}
			Press(Key, true);
			Press(Key, false);
		};
		// The class hands out the rifle, so ask the shooter which one it is.
		auto Model = [&]()
		{
			const auto* Rifle = Client[0]->GetPawn()->FindComponentByClass<USearchDestroyCombat>();
			return FieldTuning::Weapon(Rifle->GetWeaponIndex()).Model;
		};
		switch (Step)
		{
		case 10:
			// Shoot across the pine crate before moving to the open lane.
			for (int32 I = 0; I < 2; ++I)
			{
				APawn* Pawn = Owner[I]->GetPawn();
				const FVector At(I ? -250 : -760, -809, 99);
				const FRotator Look = I ? FRotator(0,180,0) : FVector(510,0,-60).Rotation();
				if (!Test.TestTrue(TEXT("Place at crate"), Pawn->TeleportTo(At, FRotator(0, Look.Yaw, 0)))) return true;
				Owner[I]->SetControlRotation(Look);
				Owner[I]->ClientSetLocation(Pawn->GetActorLocation(), Look);
				Client[I]->SetControlRotation(Look);
			}
			Next = Now + .9;
			break;
		case 11:
		{
			const auto Shot = FieldShot::Resolve(*Owner[0]->GetPawn(), Owner[0]->GetControlRotation().Vector());
			if (!Test.TestTrue(TEXT("Real cover lane"), Shot.ThroughCover() &&
				Shot.Hit.GetActor() == Owner[1]->GetPawn() && Shot.Damage(0) == 28)) return true;
			Tap(EKeys::LeftMouseButton);
			break;
		}
		case 12:
		{
			const auto* Gun = Client[0]->GetPawn()->FindComponentByClass<USearchDestroyCombat>();
			if (!Test.TestTrue(TEXT("No ProMod marker through wood"), Gun && Gun->GetHitFeedback() == 0.f)) return true;
			if (Health->GetHealth() == 100.f) return false;
			if (!Test.TestEqual(TEXT("Replicated reduced damage"), Health->GetHealth(), 72.f)) return true;
			for (auto* PC : Client)
			{
				// The shot runs along +X. A mark projects into its face.
				int32 In = 0, Out = 0, Count = 0;
				for (TActorIterator<AActor> It(PC->GetWorld()); It; ++It)
				{
					for (const auto* Mark : TInlineComponentArray<UDecalComponent*>(*It))
					{
						if (!Mark->GetDecalMaterial() || Mark->GetDecalMaterial()->GetFName() != TEXT("M_FieldImpacts")) continue;
						++Count;
						In += Mark->GetForwardVector().X > .9;
						Out += Mark->GetForwardVector().X < -.9;
					}
				}
				if (Count == 0) return false;
				if (!Test.TestTrue(TEXT("One way in and one way out on observer and shooter"),
					Count == 2 && In == 1 && Out == 1)) return true;
			}
			Test.AddInfo(TEXT("Both clients received the way in and out of the pine. Victim has 72 HP without a ProMod marker."));
			Capture(Client[0], TEXT("00_FirstContact.png"));
			Next = Now + .4;
			Step = 14;
			return false;
		}
		case 14:
			if (bAudio)
			{
				const FString Report = FString(TEXT("Shots.")) + Model();
				for (int32 I = 0; I < 2; ++I)
				{
					const auto& Started = Client[I]->GetWorld()->GetSubsystem<UGameAudio>()->Started;
					Test.TestEqual(TEXT("One report across pine"), Started.FindRef(Report + TEXT(".World")), 1);
					Test.TestEqual(TEXT("The public wood impact, in and out"), Started.FindRef(TEXT("Environment.Wood.Impact")), 2);
					Test.TestEqual(TEXT("Mechanism stays private"), Started.FindRef(Report + TEXT(".Local")), int32(I == 0));
					Test.TestEqual(TEXT("No audible ProMod hit through wood"), Started.FindRef(TEXT("Match.Combat.Hit")), 0);
					Test.TestEqual(TEXT("Only victim receives injury cue"), Started.FindRef(TEXT("Match.Combat.Damage")), I);
				}
			}
			Capture(Client[0], TEXT("00_Cover.png"));
			Step = 13;
			return false;
		case 13:
			if (Health->GetHealth() != 100.f) return false;
			Step = 1;
			return false;
		case 1:
			// The open lane between the central stack and the southern crates.
			for (int32 I = 0; I < 2; ++I)
			{
				APawn* Pawn = Owner[I]->GetPawn();
				Owner[I]->GetPlayerState<ASearchDestroyPlayerState>()->SetPlayerName(I ? TEXT("Orange 01") : TEXT("Blue 01"));
				const FVector At(I ? 300 : -300, -345, 105);
				const FRotator Look = I ? FRotator(-5, 155, 0) : FRotator::ZeroRotator;
				if (!Test.TestTrue(TEXT("Unobstructed Wawa floor"), Pawn->TeleportTo(At, FRotator(0, Look.Yaw, 0)))) return true;
				Owner[I]->SetControlRotation(Look);
				Owner[I]->ClientSetLocation(Pawn->GetActorLocation(), Look);
				Client[I]->SetControlRotation(Look);
			}
			Next = Now + (bScreens ? 2. : .6);
			break;
		case 2:
			Test.TestTrue(TEXT("Full health and both grenades"), Health->GetHealth() == 100.f &&
				Gear->GetFragCount() == 1 && Gear->GetFlashCount() == 1);
			// The first player aims at the second, who looks 25 degrees past the first.
			CheckLabels(Client[0], true, true);
			CheckLabels(Client[1], true, false);
			Capture(Client[0], TEXT("01_Ready.png"));
			if (bAudio)
			{
				Tap(EKeys::R);
				Next = Now + 2.8;
				Step = 16;
				return Test.HasAnyErrors();
			}
			break;
		case 16:
			for (int32 I = 0; I < 2; ++I)
			{
				const auto& Started = Client[I]->GetWorld()->GetSubsystem<UGameAudio>()->Started;
				const FString Rifle = FString(TEXT("Weapons.")) + Model();
				Test.TestEqual(TEXT("Both hear the magazine come out"), Started.FindRef(Rifle + TEXT(".MagazineOut")), 1);
				Test.TestEqual(TEXT("Both hear the magazine go in"), Started.FindRef(Rifle + TEXT(".MagazineIn")), 1);
			}
			Step = 3;
			return Test.HasAnyErrors();
		case 3:
			Client[0]->SetControlRotation(FRotator(-69, 0, 0));
			Next = Now + .25;
			break;
		case 4:
			if (!Owner[0]->GetControlRotation().Equals(FRotator(-69, 0, 0), 1.)) return false;
			Tap(EKeys::Five);
			break;
		case 5:
			if (Exposed->GetFlashAlpha() < .5f) return false;
			Test.TestTrue(TEXT("Only flash consumed"), !Gear->GetFlashCount() && Gear->GetFragCount());
			CheckLabels(Client[1], false, false);
			Capture(Client[1], TEXT("02_Flash.png"));
			Client[0]->SetControlRotation(FRotator::ZeroRotator);
			break;
		case 6:
			if (Gear->GetFlashAlpha() > 0.f || Exposed->GetFlashAlpha() > 0.f ||
				!Owner[0]->GetControlRotation().Equals(FRotator::ZeroRotator, .1)) return false;
			// The first player aims at the second, who looks 25 degrees past the first.
			CheckLabels(Client[0], true, true);
			CheckLabels(Client[1], true, false);
			Tap(EKeys::LeftMouseButton);
			Next = Now + .15;
			break;
		case 7:
			if (Health->GetHealth() == 100.f || Health->GetDamageAge() == MAX_flt) return false;
			Test.TestTrue(TEXT("One close Kestrel headshot triggers critical injury"), Health->GetHealth() == 22.f &&
				FieldFeedback::NeedsBreath(Health->GetHealth()) && FieldFeedback::EdgeOpacity(22.f, Health->GetDamageAge()) > 0.f);
			Test.TestTrue(TEXT("Incoming shot from the right"), FieldFeedback::DirectionOpacity(Health->GetDamageAge()) > 0.f &&
				FMath::Abs(FRotator::NormalizeAxis(Health->GetDamageYaw() - Client[1]->GetControlRotation().Yaw) - 25.f) < 2.f);
			if (bAudio)
			{
				for (int32 I = 0; I < 2; ++I)
				{
					const auto& Started = Client[I]->GetWorld()->GetSubsystem<UGameAudio>()->Started;
					Test.TestEqual(TEXT("Direct hit heard only by shooter"), Started.FindRef(TEXT("Match.Combat.Hit")), int32(I == 0));
					Test.TestEqual(TEXT("One flash sound per client"), Started.FindRef(TEXT("Environment.Flash.Burst")), 1);
					const auto* Voice = CastChecked<ACallOfProModPlayerController>(Client[I])->InjuryVoice.Get();
					Test.TestEqual(TEXT("Only victim has a playing critical breath"), Voice && Voice->IsPlaying(), I == 1);
				}
				Test.AddInfo(TEXT("Direct hit tone only. Both clients started wood and flash audio. Only victim started breathing."));
			}
			Capture(Client[1], TEXT("03_Wounded.png"));
			// The chest is a larger target than the head and enough at 22 HP.
			Client[0]->SetControlRotation(FRotator(-4, 0, 0));
			Tap(EKeys::LeftMouseButton);
			break;
		}
		++Step;
		Deadline = FPlatformTime::Seconds() + 45.;
		return Test.HasAnyErrors();
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCombatViewTest, "CallOfProMod.Match.CombatView",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FCombatViewTest::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	const bool bScreens = FParse::Param(FCommandLine::Get(), TEXT("CombatScreens"));
	if (bScreens && !TestTrue(TEXT("Capture needs a renderer"), FApp::CanEverRender())) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa.Lvl_Wawa");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	if (FParse::Param(FCommandLine::Get(), TEXT("DeterministicAudio")))
	{
		P.EditorPlaySettings->EnableGameSound = true;
		P.EditorPlaySettings->SoloAudioInFirstPIEClient = false;
	}
	P.EditorPlaySettings->SetPlayNumberOfClients(2);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17959);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = bScreens ? 1280 : 640;
	P.EditorPlaySettings->NewWindowHeight = bScreens ? 720 : 360;
	P.AdditionalUrlOptions = TEXT("?ProModMode=DM?MaxPlayers=2?ProModRules=1");
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(CombatView::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
