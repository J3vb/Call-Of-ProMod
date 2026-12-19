#include "Audio/ListenerMix.h"

#if WITH_EDITOR
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Sound/SoundWave.h"
#include "TimerManager.h"

namespace ProMod::FieldAudio
{
// Explicit opt-in only. No project content dependency, startup load or live match command.
static void PreviewStep(const TArray<FString>& Args, UWorld* World)
{
	static TWeakPtr<FListenerMix> Pending;
	if (!World || World->WorldType != EWorldType::PIE || World->GetNetMode() != NM_Standalone ||
		Args.Num() != 1 || Pending.IsValid()) return;
	auto* PC = World->GetFirstPlayerController();
	if (!PC || !PC->IsLocalPlayerController()) return;

	FVector Ear, Front, Right;
	PC->GetAudioListenerPosition(Ear, Front, Right);
	FVector Origin;
	if (Args[0] == TEXT("left")) Origin = Ear - Right * 200.;
	else if (Args[0] == TEXT("right")) Origin = Ear + Right * 200.;
	else if (Args[0] == TEXT("near")) Origin = Ear + Front * 200.;
	else if (Args[0] == TEXT("far")) Origin = Ear + Front * 1500.;
	else return;

	auto* Wave = LoadObject<USoundWave>(nullptr, TEXT("/Game/Developers/AudioReview/Movement/Concrete/Walk01.Walk01"));
	if (!Wave) return;
	const auto Mix = MakeShared<FListenerMix>(*PC);
	Mix->Reset(1);
	const FClip Clip{Wave, EProfile::Step, true, false};
	const FAudioEvent Step{1, 1, 1};
	if (!Mix->Play(Step, ERecipient::Other, ERoute::Public3D, Clip, Origin)) return;
	const bool bDuplicate = Mix->Play(Step, ERecipient::Other, ERoute::Public3D, Clip, Origin);
	ensureAlwaysMsgf(!bDuplicate, TEXT("Repeated step reached playback"));
	Pending = Mix;
	FTimerHandle Handle;
	World->GetTimerManager().SetTimer(Handle, [Mix]() { Mix->Reset(2); }, 1.f, false);
}

static FAutoConsoleCommandWithWorldAndArgs PreviewStepCommand(
	TEXT("ProMod.Audio.Step"), TEXT("Solo PIE only. Play one imported test step: left, right, near or far."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&PreviewStep));
}
#endif
