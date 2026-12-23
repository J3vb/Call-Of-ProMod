#include "UI/PictureOptions.h"

#include "CallOfProMod.h"
#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "Misc/ConfigCacheIni.h"

namespace ProMod
{
namespace
{
constexpr const TCHAR* PictureSection = TEXT("CallOfProMod.Picture");
constexpr float PictureBlur = .35f;
// Centimetres. Everything a player shoots at is sharp from here on.
constexpr float PictureFocus = 3000.f;
constexpr float PictureOpenStop = 128.f;
constexpr float PictureAimStop = 32.f;

struct FPictureSwitch
{
	bool FPictureOptions::*Option;
	const TCHAR* Variable;
	int32 On;
};

constexpr FPictureSwitch PictureSwitches[] = {
	// Lumen shades corners itself. The second one is for quality levels without Lumen, where -1 is automatic.
	{&FPictureOptions::bAmbientOcclusion, TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO"), 1},
	{&FPictureOptions::bAmbientOcclusion, TEXT("r.AmbientOcclusionLevels"), -1},
	{&FPictureOptions::bFog, TEXT("r.VolumetricFog"), 1},
	{&FPictureOptions::bFog, TEXT("r.LightShaftQuality"), 1},
	{&FPictureOptions::bMotionBlur, TEXT("r.MotionBlurQuality"), 3},
	{&FPictureOptions::bDepthOfField, TEXT("r.DepthOfFieldQuality"), 2},
};

constexpr struct { bool FPictureOptions::*Option; const TCHAR* Name; } PictureKeys[] = {
	{&FPictureOptions::bAmbientOcclusion, TEXT("AmbientOcclusion")},
	{&FPictureOptions::bFog, TEXT("Fog")},
	{&FPictureOptions::bMotionBlur, TEXT("MotionBlur")},
	{&FPictureOptions::bDepthOfField, TEXT("DepthOfField")},
};

FPictureOptions CurrentPicture;
}

void FPictureOptions::FollowPreset(int32 Level)
{
	bAmbientOcclusion = Level >= 1;
	bFog = Level >= 2;
}

FPictureOptions FPictureOptions::Load(const Scalability::FQualityLevels& Quality)
{
	FPictureOptions Result;
	Result.bAmbientOcclusion = Quality.PostProcessQuality >= 1;
	Result.bFog = Quality.ShadowQuality >= 2;
	if (GConfig)
	{
		for (const auto& Key : PictureKeys) GConfig->GetBool(PictureSection, Key.Name, Result.*Key.Option, GGameUserSettingsIni);
	}
	return Result;
}

void FPictureOptions::Save() const
{
	if (!GConfig) return;
	for (const auto& Key : PictureKeys) GConfig->SetBool(PictureSection, Key.Name, this->*Key.Option, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}

void FPictureOptions::Apply() const
{
	CurrentPicture = *this;
	for (const auto& Switch : PictureSwitches)
	{
		auto* Variable = IConsoleManager::Get().FindConsoleVariable(Switch.Variable);
		// Above the quality groups, which set some of these too. The console still wins.
		if (Variable) Variable->Set(this->*Switch.Option ? Switch.On : 0, ECVF_SetByCode);
		else UE_LOG(LogCallOfProMod, Warning, TEXT("Graphics: %s is not in this engine"), Switch.Variable);
	}
}

void FPictureOptions::Restore()
{
	const auto* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (GIsEditor || GIsAutomationTesting || !FApp::CanEverRender() || !Settings) return;
	Load(Settings->ScalabilityQuality).Apply();
}

void FPictureOptions::Lens(UCameraComponent& Camera, float Aim, bool bScope)
{
	auto& Post = Camera.PostProcessSettings;
	// The maps set motion blur to zero. The camera comes after them.
	Post.bOverride_MotionBlurAmount = true;
	Post.MotionBlurAmount = CurrentPicture.bMotionBlur ? PictureBlur : 0.f;

	const bool bBlur = CurrentPicture.bDepthOfField && !bScope && Aim > 0.f;
	Post.bOverride_DepthOfFieldFocalDistance = bBlur;
	Post.bOverride_DepthOfFieldFstop = bBlur;
	if (!bBlur) return;
	Post.DepthOfFieldFocalDistance = PictureFocus;
	Post.DepthOfFieldFstop = FMath::Lerp(PictureOpenStop, PictureAimStop, FMath::SmoothStep(0.f, 1.f, Aim));
}

TArray<const TCHAR*> FPictureOptions::Variables()
{
	TArray<const TCHAR*> Names;
	for (const auto& Switch : PictureSwitches) Names.Add(Switch.Variable);
	return Names;
}
}
