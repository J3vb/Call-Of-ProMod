#pragma once

#include "CoreMinimal.h"

class APlayerController;
struct FInputKeyEventArgs;

namespace ProMod
{
// A modal part of Home. It never acquires focus, changes input mode or calls Exec.
class FSupportConsole
{
public:
	bool Handle(const FInputKeyEventArgs& Input, APlayerController& Player);
	void Close() { *this = {}; }
	bool IsOpen() const { return bOpen; }
	const FString& Prompt() const { return Draft; }
	const FString& Result() const { return Reply; }

private:
	void Run(APlayerController& Player);
	FString Draft;
	FString Reply;
	int32 Selection = INDEX_NONE;
	bool bOpen = false;
};
}
