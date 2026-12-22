#include "Diagnostics/SupportConsole.h"

#include "Diagnostics/ProModDiagnostics.h"
#include "Diagnostics/ProModMatchLog.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "InputKeyEventArgs.h"

namespace ProMod
{
namespace
{
constexpr const TCHAR* Commands[] = {
	TEXT("help"), TEXT("version"), TEXT("status"), TEXT("ping"), TEXT("logs")
};
constexpr int32 CommandCount = UE_ARRAY_COUNT(Commands);
constexpr const TCHAR* SupportCommandList = TEXT("help     version     status     ping     logs");
}

bool FSupportConsole::Handle(const FInputKeyEventArgs& Input, APlayerController& Player)
{
	const FKey Key = Input.Key;
	const bool bToggle = Key == EKeys::F6 || Key == EKeys::Gamepad_FaceButton_Top;
	if (!Player.IsLocalPlayerController()) return false;
	if (Input.Event != IE_Pressed) return bOpen || bToggle;
	if (!bOpen)
	{
		if (!bToggle) return false;
		Player.FlushPressedKeys();
		bOpen = true;
		Reply = SupportCommandList;
		return true;
	}
	if (bToggle || Key == EKeys::Escape || Key == EKeys::RightMouseButton || Key == EKeys::Gamepad_FaceButton_Right)
	{
		Close();
		Player.FlushPressedKeys();
	}
	else if (Key == EKeys::Enter || Key == EKeys::Gamepad_FaceButton_Bottom)
	{
		Run(Player);
		Draft.Reset();
		Selection = INDEX_NONE;
	}
	else if (Key == EKeys::Up || Key == EKeys::Down || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_DPad_Down)
	{
		const bool bUp = Key == EKeys::Up || Key == EKeys::Gamepad_DPad_Up;
		if (Selection == INDEX_NONE) Selection = bUp ? CommandCount - 1 : 0;
		else Selection = (Selection + CommandCount + (bUp ? -1 : 1)) % CommandCount;
		Draft = Commands[Selection];
	}
	else if (Key == EKeys::BackSpace)
	{
		if (!Draft.IsEmpty()) Draft.LeftChopInline(1);
		Selection = INDEX_NONE;
	}
	else if (!Key.IsGamepadKey() && !Key.IsMouseButton() && !Key.IsModifierKey())
	{
		// Accept a bounded word only. Extra keys invalidate a command instead
		// of accidentally submitting an allowed prefix. No history or clipboard.
		const FString Letter = Key.GetFName().ToString().ToLower();
		if (Draft.Len() < 8)
		{
			Draft.AppendChar(Letter.Len() == 1 && Letter[0] >= 'a' && Letter[0] <= 'z' ? Letter[0] : '?');
		}
		Selection = INDEX_NONE;
	}
	return true;
}

void FSupportConsole::Run(APlayerController& Player)
{
	if (Draft == TEXT("help")) Reply = SupportCommandList;
	else if (Draft == TEXT("version")) Reply = TEXT("Call Of ProMod  ") TEXT(PROMOD_GAME_VERSION);
	else if (Draft == TEXT("status"))
	{
		const TCHAR* Mode = Player.GetNetMode() == NM_Client ? TEXT("Client") :
			Player.GetNetMode() == NM_ListenServer ? TEXT("Host") : TEXT("Standalone");
		const auto* Diagnostics = Player.GetGameInstance()->GetSubsystem<UProModDiagnostics>();
		Reply = FString(Mode) + (Diagnostics && Diagnostics->LastWriteSucceeded()
			? TEXT("    /    Last log entry saved") : TEXT("    /    Last log entry unavailable"));
	}
	else if (Draft == TEXT("ping"))
	{
		const auto* State = Player.GetPlayerState<APlayerState>();
		const float Ms = State && Player.GetNetMode() == NM_Client ? State->GetPingInMilliseconds() : 0.f;
		Reply = Ms > 0.f ? FString::Printf(TEXT("Server ping    %d ms"), FMath::RoundToInt(Ms))
			: TEXT("No server ping available");
	}
	else if (Draft == TEXT("logs"))
	{
		UProModMatchLog::OpenFolder();
		Reply = TEXT("%LOCALAPPDATA%\\CallOfProMod\\Saved\\Diagnostics\\Match-*.log");
	}
	else Reply = TEXT("Unknown command. Type help or use the arrow keys.");
}
}
