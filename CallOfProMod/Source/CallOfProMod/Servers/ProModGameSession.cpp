#include "Servers/ProModGameSession.h"

#include "Diagnostics/ProModMatchLog.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "Kismet/GameplayStatics.h"

void UProModSessionPolicy::OnWorldComponentsUpdated(UWorld& World)
{
	Super::OnWorldComponentsUpdated(World);
	// InitializeActorsForPlay updates components after SetGameMode and before InitGame spawns the session.
	AGameModeBase* Mode = World.GetAuthGameMode();
	if (Mode && !Mode->GameSession && Mode->GameSessionClass == AGameSession::StaticClass())
	{
		Mode->GameSessionClass = AProModGameSession::StaticClass();
	}
}

bool AProModGameSession::HasMatchingBuild(const FString& Options)
{
	return UGameplayStatics::ParseOption(Options, TEXT("ProModBuild")).Equals(TEXT(PROMOD_GAME_VERSION));
}

FString AProModGameSession::ApproveLogin(const FString& Options)
{
	// Local listen players spawn before BeginPlay. UE adds SplitscreenCount itself on every
	// network login (including the first connection) before passing its URL to PreLogin.
	const bool bLocalStartup = GetNetMode() == NM_ListenServer && !GetWorld()->HasBegunPlay()
		&& !UGameplayStatics::HasOption(Options, TEXT("SplitscreenCount"));
	const FString Refusal = GetNetMode() != NM_Standalone && !bLocalStartup && !HasMatchingBuild(Options)
		? FString(TEXT("Game build mismatch. Update to ") TEXT(PROMOD_GAME_VERSION) TEXT("."))
		: Super::ApproveLogin(Options);
	if (!Refusal.IsEmpty()) UProModMatchLog::Note(this, TEXT("join"), TEXT("a player is refused: ") + Refusal);
	return Refusal;
}
