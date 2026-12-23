#include "Replays/ProModDemoController.h"

#include "CallOfProModCameraManager.h"
#include "CallOfProModCharacter.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/DemoNetDriver.h"
#include "Engine/GameInstance.h"
#include "Engine/Level.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/WorldSettings.h"
#include "InputKeyEventArgs.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyState.h"
#include "Misc/App.h"
#include "Replays/ProModDemos.h"
#include "UI/DemoHud.h"

namespace
{
constexpr float DemoSpeeds[] = { .25f, .5f, 1.f, 2.f, 4.f };
constexpr float DemoSkipSeconds = 10.f;
constexpr double DemoJumpLimit = 20.;
constexpr int32 DemoSlots = 2 * ProMod::PlayersPerTeam;
// Degrees per mouse count at 100%, the same as in play.
constexpr double DemoTurn = .07 * 2.5;
// Enough frames to build the arms and hide the body of another player.
constexpr int32 DemoSettleFrames = 6;
// The speed during those frames, so that the picture stands still.
constexpr float DemoSettleSpeed = .01f;
}

AProModDemoController::AProModDemoController()
{
	PlayerCameraManagerClass = ACallOfProModCameraManager::StaticClass();
}

bool AProModDemoController::IsWatching() const
{
	return Cast<ULocalPlayer>(Player) && GetWorld() && GetWorld()->IsPlayingReplay();
}

UDemoNetDriver* AProModDemoController::Driver() const
{
	return GetWorld() ? GetWorld()->GetDemoNetDriver() : nullptr;
}

UProModDemos* AProModDemoController::Demos() const
{
	return GetGameInstance() ? GetGameInstance()->GetSubsystem<UProModDemos>() : nullptr;
}

float AProModDemoController::GetPosition() const
{
	return Driver() ? Driver()->GetDemoCurrentTime() : 0.f;
}

float AProModDemoController::GetLength() const
{
	return Driver() ? Driver()->GetDemoTotalTime() : 0.f;
}

float AProModDemoController::GetSpeed() const
{
	return DemoSpeeds[Speed];
}

bool AProModDemoController::IsAtEnd() const
{
	return GetLength() > 0.f && GetPosition() >= GetLength() - .1f;
}

void AProModDemoController::ReceivedPlayer()
{
	Super::ReceivedPlayer();
	if (!IsWatching()) return;
	// The camera must still work while the demo is held.
	bShouldPerformFullTickWhenPaused = true;
	ClientSetHUD_Implementation(AProModDemoHUD::StaticClass());
	SetShowMouseCursor(false);
	SetInputMode(FInputModeGameOnly());
	Watched = Demos() ? Demos()->GetStartSlot() : 0;
}

void AProModDemoController::AutoManageActiveCameraTarget(AActor* SuggestedTarget)
{
	// UpdateView chooses.
	if (!IsWatching()) Super::AutoManageActiveCameraTarget(SuggestedTarget);
}

void AProModDemoController::FlushPressedKeys()
{
	Super::FlushPressedKeys();
	Down.Reset();
	if (auto* Display = Cast<AProModHUD>(GetHUD())) Display->ReleaseBoard();
}

bool AProModDemoController::InputKey(const FInputKeyEventArgs& Params)
{
	if (!IsWatching()) return Super::InputKey(Params);
	auto* Display = Cast<AProModHUD>(GetHUD());
	if (Params.Event == IE_Axis)
	{
		if (!bFree) return true;
		const auto Keys = Display ? Display->GetDesktopControls() : ProMod::FDesktopControls();
		const double Turn = Params.AmountDepressed * DemoTurn * Keys.Sensitivity * .01;
		if (Params.Key == EKeys::MouseX) Look.Yaw = FRotator::NormalizeAxis(Look.Yaw + Turn);
		if (Params.Key == EKeys::MouseY) Look.Pitch = FMath::Clamp(Look.Pitch + (Keys.bInvertY ? -Turn : Turn), -89., 89.);
		return true;
	}
	FInputKeyEventArgs Routed = Params;
	const bool bPress = Params.Event == IE_Pressed || Params.Event == IE_DoubleClick;
	if (bPress && bLeaving)
	{
		bLeaving = false;
		if (Routed.Key != EKeys::Escape) return true;
		if (Demos()) Demos()->Leave();
		return true;
	}
	// These keys are fixed. Only flying follows the player's own key bindings.
	static const FKey Fixed[] = { EKeys::Escape, EKeys::SpaceBar, EKeys::Enter, EKeys::Left, EKeys::Right, EKeys::Up, EKeys::Down,
		EKeys::LeftMouseButton, EKeys::RightMouseButton };
	for (const FKey& Key : Fixed)
	{
		if (Routed.Key != Key) continue;
		if (bPress) Press(Key);
		return true;
	}
	if (Routed.Key == EKeys::Tab)
	{
		if (Display) Display->HandleInput(Routed);
		return true;
	}
	if (Display && !Params.IsGamepad() && !Display->GetDesktopControls().Route(Routed.Key)) return true;
	if (bPress) Down.Add(Routed.Key);
	else if (Params.Event == IE_Released) Down.Remove(Routed.Key);
	return true;
}

void AProModDemoController::Press(const FKey& Key)
{
	if (Key == EKeys::Escape) bLeaving = true;
	else if (Key == EKeys::SpaceBar) ToggleHeld();
	else if (Key == EKeys::Left) Jump(GetPosition() - DemoSkipSeconds);
	else if (Key == EKeys::Right) Jump(GetPosition() + DemoSkipSeconds);
	else if (Key == EKeys::Up) Speed = FMath::Min(Speed + 1, int32(UE_ARRAY_COUNT(DemoSpeeds)) - 1);
	else if (Key == EKeys::Down) Speed = FMath::Max(Speed - 1, 0);
	else if (Key == EKeys::LeftMouseButton) Step(1);
	else if (Key == EKeys::RightMouseButton) Step(-1);
	else if (Key == EKeys::Enter)
	{
		if (!bFree) PlaceCamera();
		bFree = !bFree;
		Settle = DemoSettleFrames;
	}
}

void AProModDemoController::ToggleHeld()
{
	if (bJumping) return;
	if (IsAtEnd()) Jump(0.f);
	else bHeld = !bHeld;
}

void AProModDemoController::Jump(float To)
{
	if (bJumping || !Driver()) return;
	if (IsAtEnd()) bHeld = false;
	bJumping = true;
	JumpedAt = FPlatformTime::Seconds();
	Driver()->GotoTimeInSeconds(FMath::Clamp(To, 0.f, FMath::Max(0.f, GetLength() - .5f)),
		FOnGotoTimeDelegate::CreateUObject(this, &AProModDemoController::OnJumped));
}

void AProModDemoController::OnJumped(bool bDone)
{
	bJumping = false;
	Settle = DemoSettleFrames;
}

void AProModDemoController::PlayerTick(float DeltaSeconds)
{
	Super::PlayerTick(DeltaSeconds);
	if (!IsWatching()) return;
	RelinkBodies();
	UpdateClock();
	// The viewer moves in real time at any demo speed.
	UpdateView(FMath::Min(float(FApp::GetDeltaTime()), .1f));
	if (auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>(); State && FApp::CanEverRender())
	{
		State->UpdateCasePresentation(*this);
	}
}

void AProModDemoController::RelinkBodies()
{
	// After a jump the engine reports all bodies in any order. One of the round before can then take the seat
	// of its player and leave it empty when it goes.
	const auto& Actors = GetWorld()->PersistentLevel->Actors;
	TMap<APlayerState*, ACallOfProModCharacter*> Newest;
	for (TActorIterator<ACallOfProModCharacter> It(GetWorld()); It; ++It)
	{
		APlayerState* Seat = It->GetPlayerState();
		const auto* Combat = It->FindComponentByClass<USearchDestroyCombat>();
		if (!IsValid(Seat) || !Combat || Combat->IsEliminated()) continue;
		ACallOfProModCharacter*& Found = Newest.FindOrAdd(Seat, nullptr);
		// A level lists its actors in the order in which they came.
		if (!Found || Actors.Find(*It) > Actors.Find(Found)) Found = *It;
	}
	for (const auto& Entry : Newest)
	{
		if (Entry.Key->GetPawn() != Entry.Value) Entry.Value->SetPlayerState(Entry.Key);
	}
}

void AProModDemoController::UpdateClock()
{
	auto* Settings = GetWorld()->GetWorldSettings();
	if (!Settings) return;
	if (bJumping && FPlatformTime::Seconds() - JumpedAt > DemoJumpLimit) bJumping = false;
	if (!bJumping && IsAtEnd()) bHeld = true;
	Settings->DemoPlayTimeDilation = bHeld && !bJumping ? DemoSettleSpeed : GetSpeed();
	const bool bStop = bHeld && !bJumping && Settle <= 0;
	if (Settle > 0) --Settle;
	// The engine stops a demo in the name of any player.
	const auto* State = GetWorld()->GetGameState();
	APlayerState* Anyone = nullptr;
	if (bStop && State)
	{
		for (APlayerState* Entry : State->PlayerArray) if (!Anyone && IsValid(Entry)) Anyone = Entry;
	}
	Settings->SetPauserPlayerState(Anyone);
}

APawn* AProModDemoController::PawnOf(int32 Slot) const
{
	const auto* State = Slot > 0 ? GetWorld()->GetGameState() : nullptr;
	if (!State) return nullptr;
	for (const APlayerState* Entry : State->PlayerArray)
	{
		const auto* Seat = Cast<ASearchDestroyPlayerState>(Entry);
		if (IsValid(Seat) && int32(Seat->Slot) == Slot) return IsValid(Seat->GetPawn()) ? Seat->GetPawn() : nullptr;
	}
	return nullptr;
}

void AProModDemoController::Watch(int32 Slot)
{
	Watched = Slot;
	bFree = false;
	Settle = DemoSettleFrames;
}

void AProModDemoController::Step(int32 Direction)
{
	for (int32 I = 1; I <= DemoSlots; ++I)
	{
		const int32 Slot = ((FMath::Max(Watched, 1) - 1 + Direction * I) % DemoSlots + DemoSlots) % DemoSlots + 1;
		if (!PawnOf(Slot)) continue;
		Watch(Slot);
		return;
	}
}

void AProModDemoController::PlaceCamera()
{
	if (GetViewTarget() != FreeCamera) GetPlayerViewPoint(Eye, Look);
	Look.Roll = 0.;
}

void AProModDemoController::UpdateView(float Seconds)
{
	if (!IsValid(FreeCamera))
	{
		// Owned by this controller, so a jump in time leaves it alone.
		FActorSpawnParameters Spawn;
		Spawn.Owner = this;
		Spawn.ObjectFlags |= RF_Transient;
		FreeCamera = GetWorld()->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FTransform::Identity, Spawn);
		if (!FreeCamera) return;
		FreeCamera->GetCameraComponent()->SetConstraintAspectRatio(false);
	}
	if (!bFree)
	{
		if (!Watched) Step(1);
		if (APawn* Target = PawnOf(Watched))
		{
			if (GetViewTarget() != Target) SetViewTarget(Target);
			else GetPlayerViewPoint(Eye, Look);
			return;
		}
		// Between two lives the view stays where the player fell.
		Look.Roll = 0.;
	}
	else
	{
		const auto Axis = [this](const FKey& More, const FKey& Less) { return (Down.Contains(More) ? 1. : 0.) - (Down.Contains(Less) ? 1. : 0.); };
		const FVector Way = Look.Vector() * Axis(EKeys::W, EKeys::S) +
			FRotationMatrix(Look).GetUnitAxis(EAxis::Y) * Axis(EKeys::D, EKeys::A) + FVector::UpVector * Axis(EKeys::E, EKeys::Q);
		Eye += Way.GetClampedToMaxSize(1.) * (Down.Contains(EKeys::LeftShift) ? 1800. : 600.) * Seconds;
	}
	FreeCamera->SetActorLocationAndRotation(Eye, Look);
	if (GetViewTarget() != FreeCamera) SetViewTarget(FreeCamera);
}
