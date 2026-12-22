#pragma once

#include "Diagnostics/ProModDiagnostics.h"
#include "Diagnostics/ProModMatchLog.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "UI/ProModHUD.h"

// Runs inside the existing FrontEnd PIE session with a real local controller.
inline void CheckGameDiagnostics(FAutomationTestBase& Test, APlayerController& PC, AProModHUD& HUD)
{
	const auto* Diagnostics = PC.GetGameInstance()->GetSubsystem<UProModDiagnostics>();
	if (!Test.TestNotNull(TEXT("Local session diagnostics"), Diagnostics)) return;
#if PLATFORM_WINDOWS
	Test.TestTrue(TEXT("Support log is writable in automation Saved"), Diagnostics->LastWriteSucceeded());
#endif
	const auto* MatchLog = PC.GetGameInstance()->GetSubsystem<UProModMatchLog>();
	Test.TestTrue(TEXT("No match log without a network game"), MatchLog && MatchLog->GetPath().IsEmpty());
	Test.TestTrue(TEXT("Match log names"), UProModMatchLog::IsLogName(TEXT("Match-2026-12-22-140501.log")) &&
		UProModMatchLog::IsLogName(TEXT("Match-2026-12-22-140501-2.log")));
	for (const TCHAR* Other : { TEXT("Game-2026-12-22.log"), TEXT("Match-notes.log"), TEXT("Match-2026-12-22-14050.log"),
		TEXT("Match-2026-12-22-140501.log.txt"), TEXT("Match-2026-12-22-140501-copy.log") })
	{
		Test.TestFalse(TEXT("Clean up match logs only"), UProModMatchLog::IsLogName(Other));
	}
	Test.TestNotNull(TEXT("Developer hosting command retained"), IConsoleManager::Get().FindConsoleObject(TEXT("ProMod.Host")));
	Test.TestFalse(TEXT("F6 cannot replace a gameplay bind"), ProMod::FDesktopControls::CanBind(EKeys::F6));
	auto Tap = [&PC](FKey Key)
	{
		PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f));
		PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f));
	};
	const auto& Support = HUD.GetSupportConsole();
	Tap(EKeys::F6);
	Test.TestTrue(TEXT("Support opened"), Support.IsOpen());
	for (FKey Key : { EKeys::V, EKeys::E, EKeys::R, EKeys::S, EKeys::I, EKeys::O, EKeys::N, EKeys::Enter }) Tap(Key);
	Test.TestTrue(TEXT("Compiled product version"), Support.Result().EndsWith(TEXT(PROMOD_GAME_VERSION)));
	for (FKey Key : { EKeys::P, EKeys::I, EKeys::N, EKeys::G, EKeys::Enter }) Tap(Key);
	Test.TestEqual(TEXT("Standalone has no network sample"), Support.Result(), FString(TEXT("No server ping available")));
	for (FKey Key : { EKeys::S, EKeys::T, EKeys::A, EKeys::T, EKeys::U, EKeys::S, EKeys::Enter }) Tap(Key);
	Test.TestTrue(TEXT("Local status"), Support.Result().StartsWith(TEXT("Standalone")));
	for (FKey Key : { EKeys::L, EKeys::O, EKeys::G, EKeys::S, EKeys::Semicolon, EKeys::Enter }) Tap(Key);
	Test.TestTrue(TEXT("Reject extra characters"), Support.Result().StartsWith(TEXT("Unknown command")));
	for (FKey Key : { EKeys::Q, EKeys::U, EKeys::I, EKeys::T, EKeys::Enter }) Tap(Key);
	Test.TestTrue(TEXT("Engine command rejected"), Support.Result().StartsWith(TEXT("Unknown command")));
	Tap(EKeys::Up);
	Tap(EKeys::Enter);
	Test.TestTrue(TEXT("Logs displays portable path"), Support.Result().StartsWith(TEXT("%LOCALAPPDATA%\\")) &&
		Support.Result().Contains(TEXT("Match-")));
	Tap(EKeys::LeftMouseButton);
	Tap(EKeys::M);
	Tap(EKeys::Tab);
	Test.TestTrue(TEXT("Play and menu actions consumed"), Support.IsOpen() && !HUD.IsBoardVisible() &&
		HUD.GetPage() == ProMod::EFrontPage::Home && PC.IsMoveInputIgnored() && PC.IsLookInputIgnored());
	PC.FlushPressedKeys();
	Test.TestTrue(TEXT("Focus loss clears draft and closes console"), !Support.IsOpen() && Support.Prompt().IsEmpty());
	Tap(EKeys::Gamepad_FaceButton_Top);
	Tap(EKeys::Gamepad_DPad_Down);
	Tap(EKeys::Gamepad_FaceButton_Bottom);
	Test.TestTrue(TEXT("Gamepad help"), Support.Result().Contains(TEXT("version")));
	Tap(EKeys::Gamepad_FaceButton_Right);
	Test.TestFalse(TEXT("Back closes console"), Support.IsOpen());
}
