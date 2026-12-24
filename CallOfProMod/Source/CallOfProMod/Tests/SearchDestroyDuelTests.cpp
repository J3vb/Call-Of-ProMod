#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "Editor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldArsenal.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Objective/ObjectiveCase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "GameMapsSettings.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyCombat.h"
#include "UI/ProModHUD.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "Tests/OwnLoadoutChoice.h"
#include "Tests/AutomationEditorCommon.h"

namespace SearchDestroyDuel
{
bool AtStart(APawn* Pawn, FName Tag)
{
	if (!Pawn || !Pawn->HasActorBegunPlay()) return false;
	for (TActorIterator<APlayerStart> It(Pawn->GetWorld()); It; ++It)
	{
		if (It->PlayerStartTag == Tag)
		{
			return FVector::Dist(It->GetActorLocation(), Pawn->GetActorLocation()) < 30.;
		}
	}
	return false;
}

// GameState and the two PlayerStates replicate independently. Wait for all three.
bool Agrees(UWorld* World, int32 Score, bool bAlive)
{
	auto* GS = World->GetGameState<ASearchDestroyGameState>();
	if (!GS || GS->Mode != EFieldMode::Duel || GS->bPractice || GS->PlayerArray.Num() != 2) return false;
	const auto View = GS->Snapshot();
	if (View.Phase != ProMod::EMatchPhase::Live || View.BlueScore != uint32(Score) ||
		View.OrangeScore || View.ActiveSite != ProMod::ESite::Inactive || GS->bDropped) return false;
	for (const auto& Player : View.Players)
	{
		if (Player.bAlive != (Player.Id == 1 || (Player.Id == 6 && bAlive))) return false;
	}
	bool bBlue = false, bOrange = false;
	for (const APlayerState* Player : GS->PlayerArray)
	{
		const auto* PS = Cast<ASearchDestroyPlayerState>(Player);
		if (!PS || PS->bCarrier || PS->bHolding) return false;
		if (PS->Slot == 1 && PS->Kills == Score && PS->Deaths == 0) bBlue = true;
		if (PS->Slot == 6 && PS->Kills == 0 && PS->Deaths == Score) bOrange = true;
	}
	return bBlue && bOrange;
}

class FSession final : public IAutomationLatentCommand
{
	FAutomationTestBase& Test;
	const double Deadline = FPlatformTime::Seconds() + 90.;
	int32 Step = 0;
	uint64 DownAt = 0;
	int32 NextWeapon = INDEX_NONE;
	int32 DrawIndex = 0;
	uint64 Next = 0;
	bool bSeenDown[2] = {};

public:
	explicit FSession(FAutomationTestBase& InTest) : Test(InTest) {}

	virtual bool Update() override
	{
		if (FPlatformTime::Seconds() > Deadline)
		{
			Test.AddError(FString::Printf(TEXT("Wawa duel timed out at step %d, weapon draw %d"), Step, DrawIndex));
			return true;
		}
		UWorld* Server = nullptr;
		UWorld* Clients[2] = {};
		for (const auto& Context : GEditor->GetWorldContexts())
		{
			auto* World = Context.World();
			if (Context.WorldType != EWorldType::PIE || !World || !World->HasBegunPlay() ||
				!World->GetMapName().EndsWith(TEXT("Lvl_Wawa"))) continue;
			if (World->GetNetMode() == NM_DedicatedServer) Server = World;
			if (World->GetNetMode() != NM_Client) continue;
			auto* PC = World->GetFirstPlayerController();
			const auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PC->IsLocalPlayerController() && (PS->Slot == 1 || PS->Slot == 6))
			{
				ChooseOwnLoadout(*PC);
				Clients[PS->Slot == 1 ? 0 : 1] = World;
			}
		}
		if (Step == 4)
		{
			if (!Server || !Clients[0] || Clients[1]) return false;
			const auto* Lobby = Clients[0]->GetGameState<ASearchDestroyGameState>();
			if (!Lobby || Lobby->PlayerArray.Num() != 1 || Lobby->Snapshot().Phase != ProMod::EMatchPhase::Waiting) return false;
			const auto* Remaining = Clients[0]->GetFirstPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
			if (Remaining->Kills != 0) return false;
			Test.TestTrue(TEXT("A replacement starts a fresh duel"),
				Lobby->Snapshot().BlueScore == 0 && Lobby->Snapshot().OrangeScore == 0 && Remaining->Deaths == 0);
			return true;
		}
		if (!Server || !Clients[0] || !Clients[1]) return false;
		auto* Mode = Server->GetAuthGameMode<ASearchDestroyGameMode>();
		if (!Test.TestNotNull(TEXT("Authoritative duel mode"), Mode)) return true;
		APawn* Killer = nullptr;
		APawn* Victim = nullptr;
		for (auto It = Server->GetPlayerControllerIterator(); It; ++It)
		{
			auto* PC = It->Get();
			auto* PS = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (PS && PS->Slot == 1) Killer = PC->GetPawn();
			if (PS && PS->Slot == 6) Victim = PC->GetPawn();
		}
		const uint64 Now = uint64(Server->GetTimeSeconds() * 1000.);
		if (Now < Next) return false;
		if (Step == 0)
		{
			if (!Killer || !Victim || !Agrees(Server, 0, true)) return false;
			for (auto* Client : Clients)
			{
				if (!Agrees(Client, 0, true) || !Client->GetFirstPlayerController()->GetPawn()) return false;
			}
			auto* PC = Clients[1]->GetFirstPlayerController();
			const auto* HUD = Cast<AProModHUD>(PC->GetHUD());
			if (!HUD) return false;
			const auto* Gun = Victim->FindComponentByClass<USearchDestroyCombat>();
			if (NextWeapon == INDEX_NONE)
			{
				Test.TestEqual(TEXT("First life uses the saved preset"), Gun->GetWeaponIndex(), int32(HUD->GetActiveLoadout().Weapon));
				NextWeapon = Gun->GetWeaponIndex() == 5 ? 4 : 5;
				auto* Player = PC->GetPlayerState<ASearchDestroyPlayerState>();
				Player->RequestLoadout(NextWeapon, 1);
				Player->RequestLoadout(255, 0);
				Player->RequestLoadout(0, 2);
				return false;
			}
			const auto* PS = Victim->GetPlayerState<ASearchDestroyPlayerState>();
			if (PS->NextWeapon != NextWeapon || PS->NextOutfit != 1) return false;
			Test.TestTrue(TEXT("Preset changes cannot switch an active weapon"), Gun->GetWeaponIndex() != NextWeapon);
			Test.TestFalse(TEXT("No objective in duel"), bool(TActorIterator<AObjectiveCase>(Server)));
			for (auto* Client : Clients)
			{
				Test.TestFalse(TEXT("No objective on clients"), bool(TActorIterator<AObjectiveCase>(Client)));
			}
			Test.TestTrue(TEXT("Wawa spawns at opposing starts"), AtStart(Killer, TEXT("Yard1")) && AtStart(Victim, TEXT("Yard2")));
			Test.TestTrue(TEXT("Opponents can fight"), Mode->CanDamage(Killer, Victim));
			FCollisionQueryParams Query(SCENE_QUERY_STAT(SearchDestroyWawaSpawns), false, Killer);
			Query.AddIgnoredActor(Victim);
			const bool bCover = Server->LineTraceTestByChannel(Killer->GetPawnViewLocation(),
				Victim->GetPawnViewLocation(), ECC_Visibility, Query);
			Test.TestTrue(TEXT("Wawa spawn line has cover"), bCover);
			// A clear lane at close range. All subsequent equipment changes and
			// damage go through the owning controller's remapped input path.
			for (int32 I = 0; I < 2; ++I)
			{
				APawn* Pawn = I ? Victim : Killer;
				const FRotator Look = I ? FRotator(0,180,0) : FRotator(-10,0,0);
				if (!Test.TestTrue(TEXT("Open duel lane"), Pawn->TeleportTo(
					FVector(I ? -50 : -300,-345,105), FRotator(0,Look.Yaw,0)))) return true;
				auto* Controller = CastChecked<APlayerController>(Pawn->GetController());
				Controller->SetControlRotation(Look);
				Controller->ClientSetLocation(Pawn->GetActorLocation(), Look);
				Clients[I]->GetFirstPlayerController()->SetControlRotation(Look);
			}
			Step = 5;
			Next = Now + 800;
			return Test.HasAnyErrors();
		}
		if (Step >= 5)
		{
			auto* PC = Clients[0]->GetFirstPlayerController();
			const auto* HUD = Cast<AProModHUD>(PC->GetHUD());
			if (!Killer || !PC->GetPawn() || !HUD || HUD->GetPage() != ProMod::EFrontPage::Play) return false;
			const auto* Gun = Killer->FindComponentByClass<USearchDestroyCombat>();
			const auto* Own = PC->GetPawn()->FindComponentByClass<USearchDestroyCombat>();
			auto Key = [&](FKey Button, bool bDown)
			{
				Button = HUD->GetDesktopControls().KeyForAction(Button);
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
			};
			auto Tap = [&](FKey Button) { Key(Button, true); Key(Button, false); };
			if (Step == 9)
			{
				if (Victim || Own->GetAmmo() != 5) return false;
				Test.TestTrue(TEXT("One Osprey shell earns one kill and leaves only slot one alive"),
					Gun->GetAmmo() == 5 && Agrees(Server, 1, false));
				Step = 1;
				return Test.HasAnyErrors();
			}
			struct FDraw { FKey Key; int32 Slot; };
			const FDraw Order[] = {
				{EKeys::One, 0}, {EKeys::Two, 1}, {EKeys::Six, 2}, {EKeys::Seven, 3},
				{EKeys::Nine, 5}, {EKeys::Gamepad_DPad_Left, FieldArsenal::Next(5, 1)}, {EKeys::Eight, 4}
			};
			const int32 Slot = Order[DrawIndex].Slot;
			if (Step == 5)
			{
				Tap(Order[DrawIndex].Key);
				Next = Now + 650;
				Step = 6;
				return false;
			}
			const USearchDestroyCombat* Proxy = nullptr;
			for (TActorIterator<APawn> It(Clients[1]); It; ++It)
			{
				const auto* Player = It->GetPlayerState<ASearchDestroyPlayerState>();
				if (Player && Player->Slot == 1) Proxy = It->FindComponentByClass<USearchDestroyCombat>();
			}
			if (Gun->GetWeaponIndex() != Slot || Own->GetWeaponIndex() != Slot ||
				!Proxy || Proxy->GetWeaponIndex() != Slot) return false;
			if (Step == 6 && Slot == 2)
			{
				Key(EKeys::LeftMouseButton, true);
				Step = 10;
				return false;
			}
			if (Step == 10)
			{
				// The kick turns the real view of the client, so the next shot leaves from there.
				if (PC->GetControlRotation().GetNormalized().Pitch < -9.5) return false;
				Next = Now + 600;
				Step = 7;
				return false;
			}
			if (Step == 7)
			{
				if (Own->GetAmmo() == 12) return false;
				Key(EKeys::LeftMouseButton, false);
				Test.TestTrue(TEXT("Held Harrier fires once and only its owner receives the new ammo"),
					Gun->GetAmmo() == 11 && Own->GetAmmo() == 11 && Proxy->GetAmmo() == 12);
				Tap(EKeys::R);
				Step = 8;
				return Test.HasAnyErrors();
			}
			if (Step == 8)
			{
				if (Own->GetAmmo() != 12 || Own->GetReserve() != FieldTuning::Reserve(2) - 1) return false;
				Test.TestEqual(TEXT("Harrier reserve remains private"), Proxy->GetReserve(), FieldTuning::Reserve(2));
			}
			if (Slot == 4)
			{
				Test.AddInfo(TEXT("Six shortcuts and the D-pad agree on server, owner and opponent. Harrier fired once and reloaded privately."));
				DownAt = Now;
				Tap(EKeys::LeftMouseButton);
				Step = 9;
				return Test.HasAnyErrors();
			}
			++DrawIndex;
			Step = 5;
			return Test.HasAnyErrors();
		}
		if (Step == 1)
		{
			for (int32 I = 0; I < 2; ++I)
			{
				bSeenDown[I] |= Agrees(Clients[I], 1, false);
			}
			if (!Victim) return false;
			Test.TestTrue(TEXT("No early respawn"), Now - DownAt >= 3000);
			Test.TestTrue(TEXT("Respawn within a second of deadline"), Now - DownAt < 4000);
			Test.TestTrue(TEXT("Both clients received death and score"), bSeenDown[0] && bSeenDown[1]);
			bool bCorner = false;
			for (const TCHAR* Tag : { TEXT("Yard1"), TEXT("Yard2"), TEXT("Yard3"), TEXT("Yard4") }) bCorner |= AtStart(Victim, Tag);
			Test.TestTrue(TEXT("Server restores slot six at a yard corner away from its opponent"), bCorner && Agrees(Server, 1, true) &&
				FVector::Dist2D(Victim->GetActorLocation(), Killer->GetActorLocation()) > 800.);
			Test.TestEqual(TEXT("Next spawn honors the last valid preset"),
				Victim->FindComponentByClass<USearchDestroyCombat>()->GetWeaponIndex(), NextWeapon);
			// The next life uses a class with a smoke.
			auto* Player = Clients[1]->GetFirstPlayerController()->GetPlayerState<ASearchDestroyPlayerState>();
			Player->RequestClass(1);
			Player->RequestSpecial(true);
			Test.AddInfo(FString::Printf(TEXT("Wawa duel respawn after %llu server ms"), Now - DownAt));
			++Step;
			return Test.HasAnyErrors();
		}
		if (Step == 3)
		{
			const auto View = Server->GetGameState<ASearchDestroyGameState>()->Snapshot();
			if (!Victim)
			{
				Test.TestFalse(TEXT("Unexpected pawn loss spends a life"), View.Players[5].bAlive);
				return Test.HasAnyErrors();
			}
			Test.TestTrue(TEXT("Unexpected pawn loss still requires the full respawn delay"),
				Now - DownAt >= 3000 && View.BlueScore == 1 && View.OrangeScore == 0);
			const auto* Kit = Victim->FindComponentByClass<USearchDestroyCombat>();
			Test.TestTrue(TEXT("A class chosen in a standard match gives its weapon on the next life"),
				Kit->GetClassId() == 1 && FieldTuning::IsClassWeapon(1, Kit->GetWeaponIndex()));
			Test.TestTrue(TEXT("The smoke chosen with it is there too"),
				Victim->FindComponentByClass<UFieldGrenadeComponent>()->CarriesSmoke());
			UGameplayStatics::OpenLevel(Clients[1], FName(UGameMapsSettings::GetGameDefaultMap()), true);
			++Step;
			return Test.HasAnyErrors();
		}
		for (auto* Client : Clients)
		{
			if (!Agrees(Client, 1, true) || !Client->GetFirstPlayerController()->GetPawn()) return false;
		}
		Test.AddInfo(TEXT("Dedicated server and both Wawa clients agree on 1-0 after respawn"));
		DownAt = Now;
		Victim->Destroy();
		++Step;
		return false;
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSearchDestroyDuelTest, "CallOfProMod.SearchDestroy.DuelPIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSearchDestroyDuelTest::RunTest(const FString& Parameters)
{
	if (!TestNull(TEXT("Outside PIE"), GEditor->PlayWorld)) return false;
	FRequestPlaySessionParams P;
	P.GlobalMapOverride = TEXT("/Game/ProMod/Maps/Wawa/Lvl_Wawa.Lvl_Wawa");
	P.bAllowOnlineSubsystem = false;
	P.EditorPlaySettings = NewObject<ULevelEditorPlaySettings>();
	P.EditorPlaySettings->SetPlayNetMode(PIE_Client);
	P.EditorPlaySettings->SetPlayNumberOfClients(2);
	P.EditorPlaySettings->SetRunUnderOneProcess(true);
	P.EditorPlaySettings->SetServerPort(17953);
	P.EditorPlaySettings->bLaunchSeparateServer = false;
	P.EditorPlaySettings->NewWindowWidth = 640;
	P.EditorPlaySettings->NewWindowHeight = 360;
	P.AdditionalUrlOptions = TEXT("?ProModMode=DM?MaxPlayers=2");
	P.GameModeOverride = ASearchDestroyGameMode::StaticClass();
	GEditor->RequestPlaySession(P);
	ADD_LATENT_AUTOMATION_COMMAND(SearchDestroyDuel::FSession(*this));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
