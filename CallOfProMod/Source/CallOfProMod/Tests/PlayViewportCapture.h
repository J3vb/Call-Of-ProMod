#pragma once

#include "Editor.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "UnrealClient.h"

// A global request made in a latent command can be consumed by the level editor.
// Arm it only between the PIE viewport's draw and its screenshot processing.
class FPlayViewportCapture : private FNoncopyable
{
public:
	~FPlayViewportCapture() { UGameViewportClient::OnViewportRendered().Remove(Handle); }

	void Request(const FString& RelativePath)
	{
		Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / RelativePath);
		auto& Files = IFileManager::Get();
		Files.MakeDirectory(*FPaths::GetPath(Path), true);
		Previous = Files.GetTimeStamp(*Path);
		Handle = UGameViewportClient::OnViewportRendered().AddRaw(this, &FPlayViewportCapture::OnRendered);
	}

	bool IsPending()
	{
		if (Path.IsEmpty()) return false;
		auto& Files = IFileManager::Get();
		if (Handle.IsValid() || FScreenshotRequest::IsScreenshotRequested() ||
			Files.GetTimeStamp(*Path) == Previous || Files.FileSize(*Path) < 3000) return true;
		Path.Reset();
		return false;
	}

	const FString& PendingPath() const { return Path; }

private:
	void OnRendered(FViewport* Viewport)
	{
		auto* Game = GEditor && GEditor->PlayWorld ? GEditor->PlayWorld->GetGameViewport() : nullptr;
		if (!Game || Viewport != Game->Viewport || FScreenshotRequest::IsScreenshotRequested()) return;
		UGameViewportClient::OnViewportRendered().Remove(Handle);
		Handle.Reset();
		FScreenshotRequest::RequestScreenshot(Path, false, false);
	}

	FDelegateHandle Handle;
	FString Path;
	FDateTime Previous;
};
