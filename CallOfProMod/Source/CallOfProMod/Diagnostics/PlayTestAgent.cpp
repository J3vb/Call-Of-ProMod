// The hands and eyes of tools/playtest.py inside one running game. It does nothing without -PlayTest=<folder> -unattended.
// The script appends one command per line to commands.txt. The agent answers with one JSON line per tenth of a second
// in state.jsonl. See docs/multiplayer/playtest.md.
#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING

#include "CallOfProModCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldArsenal.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldTuning.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformFile.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformFileManager.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Movement/ClassicMovementComponent.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonWriter.h"
#include "Servers/ProModLanServers.h"
#include "UI/ProModHUD.h"
#include "UnrealClient.h"

namespace PlayTestAgent
{
constexpr double StateSeconds = .1;

struct FHeldKey
{
	FKey Key;
	double Until = 0.;
};

class FAgent
{
public:
	explicit FAgent(const FString& InFolder) : Folder(InFolder) {}

	bool Tick()
	{
		UWorld* World = GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		++Frames;
		const double Now = FPlatformTime::Seconds();
		for (int32 I = Held.Num() - 1; I >= 0; --I)
		{
			if (Now < Held[I].Until) continue;
			if (PC) Send(*PC, Held[I].Key, false);
			Held.RemoveAt(I);
		}
		// Commands wait until a map with a player is there.
		if (PC) ReadCommands(*World, *PC);
		if (Now >= NextState)
		{
			NextState = Now + StateSeconds;
			// A command can have started a new map.
			World = GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
			if (World) WriteState(*World, Now);
		}
		return true;
	}

private:
	static void Send(APlayerController& PC, const FKey& Key, bool bDown)
	{
		PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
	}

	void ReadCommands(UWorld& World, APlayerController& PC)
	{
		const FString Path = Folder / TEXT("commands.txt");
		const int64 Size = IFileManager::Get().FileSize(*Path);
		if (Size <= SeenBytes) return;
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *Path, FFileHelper::EHashOptions::None, FILEREAD_AllowWrite)) return;
		TArray<FString> Lines;
		Text.ParseIntoArray(Lines, TEXT("\n"), false);
		// The part after the last line end is empty, or a line that is still being written.
		const int32 Complete = Lines.Num() - 1;
		while (Done < Complete)
		{
			const FString Line = Lines[Done++].TrimStartAndEnd();
			if (!Line.IsEmpty()) Run(World, PC, Line);
		}
		if (Text.EndsWith(TEXT("\n"))) SeenBytes = Size;
	}

	static APlayerController* FindSeat(UWorld& World, int32 Slot)
	{
		for (auto It = World.GetPlayerControllerIterator(); It; ++It)
		{
			APlayerController* PC = It->Get();
			const auto* Player = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
			if (Player && Slot > 0 && int32(Player->Slot) == Slot) return PC;
		}
		return nullptr;
	}

	void Run(UWorld& World, APlayerController& PC, const FString& Line)
	{
		TArray<FString> Args;
		Line.ParseIntoArrayWS(Args);
		const FString Verb = Args[0];
		const auto Number = [&Args](int32 I) { return Args.IsValidIndex(I) ? FCString::Atod(*Args[I]) : 0.; };
		const auto Whole = [&Args](int32 I) { return Args.IsValidIndex(I) ? FCString::Atoi(*Args[I]) : 0; };
		auto* Player = PC.GetPlayerState<ASearchDestroyPlayerState>();
		auto* Servers = World.GetGameInstance() ? World.GetGameInstance()->GetSubsystem<UProModLanServers>() : nullptr;

		if (Verb == TEXT("key") && Args.Num() == 3)
		{
			// key <name> <seconds>, by the action it has in the default profile. A key that is down only gets a new end.
			FKey Key(*Args[1]);
			const auto* Display = Cast<AProModHUD>(PC.GetHUD());
			if (Display && Display->GetPage() == ProMod::EFrontPage::Play) Key = Display->GetDesktopControls().KeyForAction(Key);
			FHeldKey* Entry = Held.FindByPredicate([&Key](const FHeldKey& Other) { return Other.Key == Key; });
			if (!Entry)
			{
				Send(PC, Key, true);
				Entry = &Held.AddDefaulted_GetRef();
				Entry->Key = Key;
			}
			Entry->Until = FPlatformTime::Seconds() + Number(2);
		}
		else if (Verb == TEXT("look")) PC.SetControlRotation(FRotator(Number(1), Number(2), 0.));
		else if (Verb == TEXT("place")) Place(World, Whole(1), FVector(Number(2), Number(3), Number(4)), Number(5));
		else if (Verb == TEXT("remove"))
		{
			auto* Mode = World.GetAuthGameMode<ASearchDestroyGameMode>();
			APlayerController* Seat = FindSeat(World, Whole(1));
			if (Mode && Seat && Seat->GetPawn()) Mode->Eliminate(Seat->GetPawn(), nullptr);
		}
		else if (Verb == TEXT("team") && Player) Player->RequestTeam(uint8(Whole(1)));
		else if (Verb == TEXT("class") && Player) Player->RequestClass(uint8(Whole(1)));
		else if (Verb == TEXT("arms") && Player) Player->RequestArms(uint8(Whole(1)), uint8(Whole(2)), uint8(Whole(3)));
		else if (Verb == TEXT("loadout") && Player) Player->RequestLoadout(uint8(Whole(1)), uint8(Whole(2)));
		else if (Verb == TEXT("timeout") && Player) Player->RequestTimeout();
		else if (Verb == TEXT("name") && Args.Num() == 2) PC.SetName(Args[1]);
		else if (Verb == TEXT("connect") && Args.Num() == 2 && Servers) Servers->Connect(Args[1]);
		else if (Verb == TEXT("leave") && Servers) Servers->Leave();
		else if (Verb == TEXT("exec")) GEngine->Exec(&World, *Line.Mid(5));
		else if (Verb == TEXT("quit")) FPlatformMisc::RequestExit(false);
		else if (Verb == TEXT("shot") && Args.Num() == 2)
		{
			if (FApp::CanEverRender()) FScreenshotRequest::RequestScreenshot(Folder / FPaths::GetCleanFilename(Args[1]), false, false);
		}
		else UE_LOG(LogTemp, Warning, TEXT("Play test: no such command, %s"), *Line);
	}

	/** Host only. Puts a living player on a spot of the test, so nobody has to walk across the map. */
	static void Place(UWorld& World, int32 Slot, const FVector& At, double Yaw)
	{
		APlayerController* Seat = World.GetAuthGameMode() ? FindSeat(World, Slot) : nullptr;
		APawn* Pawn = Seat ? Seat->GetPawn().Get() : nullptr;
		if (!Pawn) return;
		const FRotator Turn(0., Yaw, 0.);
		const bool bPlaced = Pawn->TeleportTo(At, Turn);
		Seat->SetControlRotation(Turn);
		Seat->ClientSetLocation(Pawn->GetActorLocation(), Turn);
		UE_LOG(LogTemp, Display, TEXT("Play test: slot %d placed %d"), Slot, bPlaced ? 1 : 0);
	}

	using FWriter = TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>;

	static void Point(FWriter& Json, const TCHAR* Name, const FVector& At)
	{
		Json.WriteArrayStart(Name);
		Json.WriteValue(FMath::RoundToDouble(At.X));
		Json.WriteValue(FMath::RoundToDouble(At.Y));
		Json.WriteValue(FMath::RoundToDouble(At.Z));
		Json.WriteArrayEnd();
	}

	void WriteState(UWorld& World, double Now)
	{
		FString Line;
		const TSharedRef<FWriter> Writer = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Line);
		FWriter& Json = *Writer;
		const APlayerController* PC = World.GetFirstPlayerController();
		const auto* Local = PC ? PC->GetPlayerState<ASearchDestroyPlayerState>() : nullptr;
		const auto* Display = PC ? Cast<AProModHUD>(PC->GetHUD()) : nullptr;
		const auto* Servers = World.GetGameInstance() ? World.GetGameInstance()->GetSubsystem<UProModLanServers>() : nullptr;
		const ENetMode Net = World.GetNetMode();

		Json.WriteObjectStart();
		Json.WriteValue(TEXT("t"), Now);
		Json.WriteValue(TEXT("frame"), Frames);
		Json.WriteValue(TEXT("map"), UGameplayStatics::GetCurrentLevelName(&World, true));
		Json.WriteValue(TEXT("net"), FString(Net == NM_Client ? TEXT("client") : Net == NM_ListenServer ? TEXT("host") : TEXT("alone")));
		Json.WriteValue(TEXT("page"), FString(Display ? PageName(Display->GetPage()) : TEXT("none")));
		Json.WriteValue(TEXT("busy"), Servers ? Servers->IsBusy() : true);
		Json.WriteValue(TEXT("status"), Servers ? Servers->GetStatus() : FString());
		Json.WriteValue(TEXT("draws"), FApp::CanEverRender());
		Json.WriteArrayStart(TEXT("models"));
		for (int32 I = 0; I < FieldTuning::WeaponCount; ++I) if (FieldArsenal::HasModel(I)) Json.WriteValue(I);
		Json.WriteArrayEnd();
		Json.WriteArrayStart(TEXT("weapons"));
		for (int32 I = 0; I < FieldTuning::WeaponCount; ++I) Json.WriteValue(FString(UTF8_TO_TCHAR(FieldTuning::Label(I))));
		Json.WriteArrayEnd();
		Json.WriteArrayStart(TEXT("classes"));
		for (int32 Id = 0; Id < FieldTuning::ClassCount; ++Id)
		{
			Json.WriteArrayStart();
			for (const int32 Weapon : FieldArsenal::Primaries(Id)) Json.WriteValue(Weapon);
			Json.WriteArrayEnd();
		}
		Json.WriteArrayEnd();
		Json.WriteArrayStart(TEXT("sidearms"));
		for (const int32 Weapon : FieldArsenal::Sidearms()) Json.WriteValue(Weapon);
		Json.WriteArrayEnd();
		if (Local)
		{
			Json.WriteValue(TEXT("slot"), int32(Local->Slot));
			Json.WriteValue(TEXT("pick"), bool(Local->bPickTeam));
			Json.WriteValue(TEXT("holding"), bool(Local->bHolding));
			Json.WriteValue(TEXT("carrier"), bool(Local->bCarrier));
		}
		if (const auto* State = World.GetGameState<ASearchDestroyGameState>()) WriteMatch(Json, World, *State);
		Json.WriteObjectEnd();
		Writer->Close();

		if (!Output)
		{
			Output.Reset(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*(Folder / TEXT("state.jsonl")), true, true));
			if (!Output) return;
		}
		Line.AppendChar(TEXT('\n'));
		const FTCHARToUTF8 Bytes(*Line);
		// The script can read the line at once. A Flush would make the game wait until a busy disk is done.
		Output->Write(reinterpret_cast<const uint8*>(Bytes.Get()), Bytes.Length());
	}

	static const TCHAR* PageName(ProMod::EFrontPage Page)
	{
		switch (Page)
		{
		case ProMod::EFrontPage::Play: return TEXT("play");
		case ProMod::EFrontPage::Home: return TEXT("home");
		case ProMod::EFrontPage::Servers: return TEXT("servers");
		case ProMod::EFrontPage::Classes: return TEXT("classes");
		case ProMod::EFrontPage::Team: return TEXT("team");
		case ProMod::EFrontPage::Demos: return TEXT("demos");
		case ProMod::EFrontPage::Leave: return TEXT("leave");
		default: return TEXT("other");
		}
	}

	static void WriteMatch(FWriter& Json, UWorld& World, const ASearchDestroyGameState& State)
	{
		const ProMod::FMatchSnapshot View = State.Snapshot();
		Json.WriteObjectStart(TEXT("match"));
		Json.WriteValue(TEXT("phase"), int32(View.Phase));
		Json.WriteValue(TEXT("round"), int32(View.Round));
		Json.WriteValue(TEXT("left"), double(View.RemainingMs) * .001);
		Json.WriteValue(TEXT("blue"), int32(View.BlueScore));
		Json.WriteValue(TEXT("orange"), int32(View.OrangeScore));
		Json.WriteValue(TEXT("attackers"), int32(View.Attackers));
		Json.WriteValue(TEXT("site"), int32(View.ActiveSite));
		Json.WriteValue(TEXT("result"), int32(View.Result));
		Json.WriteValue(TEXT("winner"), int32(View.Winner));
		Json.WriteValue(TEXT("paused"), bool(State.bPaused));
		Json.WriteValue(TEXT("timeout"), int32(State.TimeoutTeam));
		Json.WriteValue(TEXT("starts"), State.SecondsToStart());
		Json.WriteValue(TEXT("promod"), bool(State.bProMod));
		Json.WriteValue(TEXT("dropped"), bool(State.bDropped));
		Point(Json, TEXT("case"), State.CaseLocation);
		Point(Json, TEXT("a"), State.SiteA);
		Point(Json, TEXT("b"), State.SiteB);
		Json.WriteArrayStart(TEXT("players"));
		for (const APlayerState* Entry : State.PlayerArray)
		{
			if (const auto* Player = Cast<ASearchDestroyPlayerState>(Entry)) WritePlayer(Json, *Player);
		}
		Json.WriteArrayEnd();
		Json.WriteArrayStart(TEXT("grenades"));
		for (TActorIterator<AFieldGrenade> It(&World); It; ++It)
		{
			Json.WriteObjectStart();
			Json.WriteValue(TEXT("frag"), It->IsFrag());
			Point(Json, TEXT("at"), It->GetActorLocation());
			Json.WriteObjectEnd();
		}
		Json.WriteArrayEnd();
		Json.WriteObjectEnd();
	}

	static void WritePlayer(FWriter& Json, const ASearchDestroyPlayerState& Player)
	{
		const auto* Pawn = Cast<ACallOfProModCharacter>(Player.GetPawn());
		Json.WriteObjectStart();
		Json.WriteValue(TEXT("slot"), int32(Player.Slot));
		Json.WriteValue(TEXT("name"), Player.GetPlayerName());
		Json.WriteValue(TEXT("class"), int32(Player.SelectedClass));
		Json.WriteValue(TEXT("spawns"), bool(Player.bReadyForSpawn));
		Json.WriteValue(TEXT("ready"), bool(Player.bReadyUp));
		Json.WriteValue(TEXT("kills"), Player.Kills);
		Json.WriteValue(TEXT("deaths"), Player.Deaths);
		Json.WriteValue(TEXT("ping"), double(Player.GetPingInMilliseconds()));
		Json.WriteValue(TEXT("alive"), Pawn != nullptr);
		if (Pawn)
		{
			Point(Json, TEXT("at"), Pawn->GetActorLocation());
			Json.WriteValue(TEXT("yaw"), Pawn->GetActorRotation().Yaw);
			const UClassicMovementComponent* Move = Pawn->GetClassicMovement();
			Json.WriteValue(TEXT("sprint"), Move->IsSprinting());
			Json.WriteValue(TEXT("crouch"), bool(Pawn->bIsCrouched));
			Json.WriteValue(TEXT("prone"), Move->IsProne());
			Json.WriteValue(TEXT("lean"), int32(Move->GetLeanDirection()));
			if (const auto* Health = Pawn->FindComponentByClass<UFieldHealthComponent>())
			{
				Json.WriteValue(TEXT("health"), double(Health->GetHealth()));
			}
			if (const auto* Kit = Pawn->FindComponentByClass<UFieldGrenadeComponent>())
			{
				Json.WriteValue(TEXT("frags"), Kit->GetFragCount());
				Json.WriteValue(TEXT("flashes"), Kit->GetFlashCount());
				Json.WriteValue(TEXT("blind"), double(Kit->GetFlashAlpha()));
			}
			const auto* Gun = Pawn->FindComponentByClass<USearchDestroyCombat>();
			const int32 Index = Gun ? Gun->GetWeaponIndex() : INDEX_NONE;
			if (FieldTuning::IsWeapon(Index))
			{
				Json.WriteValue(TEXT("gun"), Index);
				Json.WriteValue(TEXT("ammo"), Gun->GetAmmo());
				Json.WriteValue(TEXT("reserve"), Gun->GetReserve());
				Json.WriteValue(TEXT("size"), FieldTuning::Spec(Index, IsProMod(Player)).Capacity);
				Json.WriteValue(TEXT("reloading"), Gun->IsReloading());
				Json.WriteValue(TEXT("aim"), double(Gun->GetAim()));
			}
		}
		Json.WriteObjectEnd();
	}

	static bool IsProMod(const ASearchDestroyPlayerState& Player)
	{
		const auto* State = Player.GetWorld()->GetGameState<ASearchDestroyGameState>();
		return State && State->bProMod;
	}

	FString Folder;
	TUniquePtr<IFileHandle> Output;
	TArray<FHeldKey> Held;
	int64 SeenBytes = 0;
	int32 Done = 0;
	int32 Frames = 0;
	double NextState = 0.;
};

static FDelayedAutoRegisterHelper Start(EDelayedRegisterRunPhase::EndOfEngineInit, []
{
	FString Folder;
	if (!FParse::Value(FCommandLine::Get(), TEXT("PlayTest="), Folder) || Folder.IsEmpty() || !FApp::IsUnattended()) return;
	UE_LOG(LogTemp, Display, TEXT("Play test agent is on"));
	const TSharedRef<FAgent> Agent = MakeShared<FAgent>(Folder);
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Agent](float) { return Agent->Tick(); }), 0.f);
});
}

#endif
