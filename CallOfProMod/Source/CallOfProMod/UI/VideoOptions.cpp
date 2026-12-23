#include "UI/VideoOptions.h"

#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "UnrealEngine.h"

namespace ProMod
{
namespace Video
{
using FQuality = Scalability::FQualityLevels;
enum ERow { Overall, Mode, Resolution, Scale, VSync, FrameLimit };

struct FRow
{
	const TCHAR* Title;
	const TCHAR* Help;
	int32 FQuality::*Group = nullptr;
	bool FPictureOptions::*Effect = nullptr;
};

constexpr FRow Rows[] = {
	{TEXT("QUALITY PRESET"), TEXT("Set all quality groups, ambient occlusion and fog. Blur stays as it is.")},
	{TEXT("DISPLAY MODE"), TEXT("Try the new display mode for 15 seconds.")},
	{TEXT("RESOLUTION"), TEXT("Choose a supported display size.")},
	{TEXT("RENDER SCALE"), TEXT("Lower the 3D resolution without scaling the menus.")},
	{TEXT("V-SYNC"), TEXT("Reduce screen tearing. May increase input delay.")},
	{TEXT("FRAME LIMIT"), TEXT("Cap frame rate to reduce power use and heat.")},
	{TEXT("TEXTURES"), TEXT("Surface detail and texture memory."), &FQuality::TextureQuality},
	{TEXT("SHADOWS"), TEXT("Shadow detail and draw distance."), &FQuality::ShadowQuality},
	{TEXT("ANTI-ALIASING"), TEXT("Reduce jagged edges and flicker in motion."), &FQuality::AntiAliasingQuality},
	{TEXT("VIEW DISTANCE"), TEXT("How far away scenery stays visible."), &FQuality::ViewDistanceQuality},
	{TEXT("EFFECTS"), TEXT("Particle and visual effect detail."), &FQuality::EffectsQuality},
	{TEXT("POST PROCESSING"), TEXT("Bloom and the detail of image effects."), &FQuality::PostProcessQuality},
	{TEXT("GLOBAL ILLUMINATION"), TEXT("Light that bounces off walls and floors."), &FQuality::GlobalIlluminationQuality},
	{TEXT("REFLECTIONS"), TEXT("Reflected detail on glossy surfaces."), &FQuality::ReflectionQuality},
	{TEXT("FOLIAGE"), TEXT("Density of grass and vegetation."), &FQuality::FoliageQuality},
	{TEXT("SHADING"), TEXT("Surface lighting and material detail."), &FQuality::ShadingQuality},
	{TEXT("LANDSCAPE"), TEXT("Terrain detail at a distance."), &FQuality::LandscapeQuality},
	{TEXT("AMBIENT OCCLUSION"), TEXT("Soft shade in corners and under objects."), nullptr, &FPictureOptions::bAmbientOcclusion},
	{TEXT("FOG AND LIGHT RAYS"), TEXT("Light in dust and haze, on maps that have it."), nullptr, &FPictureOptions::bFog},
	{TEXT("MOTION BLUR"), TEXT("Smears fast movement. Off shows enemies more clearly."), nullptr, &FPictureOptions::bMotionBlur},
	{TEXT("DEPTH OF FIELD"), TEXT("Blurs your weapon a little while you aim."), nullptr, &FPictureOptions::bDepthOfField},
	{TEXT("NVIDIA DLSS"), TEXT("Quality to Performance raise frame rate. DLAA is sharpest.")},
};

static_assert(UE_ARRAY_COUNT(Rows) == FVideoOptions::MaxRows);
constexpr int32 Dlss = FVideoOptions::MaxRows - 1;

constexpr const TCHAR* Levels[] = { TEXT("LOW"), TEXT("MEDIUM"), TEXT("HIGH"), TEXT("EPIC") };
constexpr int32 LevelCount = UE_ARRAY_COUNT(Levels);
constexpr const TCHAR* Modes[] = { TEXT("FULLSCREEN"), TEXT("BORDERLESS"), TEXT("WINDOWED") };
static_assert(UE_ARRAY_COUNT(Modes) == EWindowMode::NumWindowModes);

int32 Cycle(int32 Current, int32 Direction, int32 Count)
{
	if (Current < 0 || Current >= Count) return Direction < 0 ? Count - 1 : 0;
	return (Current + Direction + Count) % Count;
}

// Keep custom values from ini files intact until their row is changed.
float Step(float Current, int32 Direction, TConstArrayView<int32> Steps)
{
	if (Direction > 0)
	{
		for (int32 Value : Steps) if (Value > Current) return float(Value);
		return float(Steps[0]);
	}
	for (int32 I = Steps.Num() - 1; I >= 0; --I) if (Steps[I] < Current) return float(Steps[I]);
	return float(Steps.Last());
}

}

void FVideoOptions::PreviewDisplay(const FState& State) const
{
	UGameUserSettings::RequestResolutionChange(State.Size.X, State.Size.Y, State.Mode, false, GSystemResolution.MonitorIndex);
	IConsoleManager::Get().CallAllConsoleVariableSinks();

	// UGameEngine::OnViewportResized auto-confirms window sizes. Keep both a
	// temporary preview and any launch flags out of settings saved on shutdown.
	auto* Settings = GEngine->GetGameUserSettings();
	if (Settings->GetScreenResolution() != ConfiguredSize || Settings->GetFullscreenMode() != ConfiguredMode)
	{
		Settings->SetFullscreenMode(ConfiguredMode);
		Settings->SetScreenResolution(ConfiguredSize);
		Settings->ConfirmVideoMode();
		Settings->ScalabilityQuality.ResolutionQuality = Initial.RenderScale();
	}
}

bool FVideoOptions::CanApply() const
{
	return !GIsEditor && !GIsAutomationTesting && !FApp::IsUnattended() && FApp::CanEverRender() &&
		GEngine && GEngine->GetGameUserSettings() && GSystemResolution.ResX > 0 && GSystemResolution.ResY > 0;
}

void FVideoOptions::Begin(bool bWithDlss)
{
	if (bConfirming) Revert();
	const auto* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (!Settings) return;
	bOfferDlss = bWithDlss;
	Initial.Quality = Settings->ScalabilityQuality;
	Initial.Picture = FPictureOptions::Load(Initial.Quality);
	Initial.Dlss = FDlss::Off;
	if (bOfferDlss && CanApply()) FDlss::Load(Initial.Dlss, Initial.Quality.ResolutionQuality);
	Initial.bVSync = Settings->IsVSyncEnabled();
	Initial.Limit = Settings->GetFrameRateLimit();
	Desktop = Settings->GetDesktopResolution();
	if (Desktop.X <= 0 || Desktop.Y <= 0) Desktop = FIntPoint(1280, 720);
	// Command line switches and manual window resizes can differ from the saved mode.
	Initial.Mode = CanApply() ? GSystemResolution.WindowMode : Settings->GetFullscreenMode();
	Initial.Size = CanApply() ? FIntPoint(GSystemResolution.ResX, GSystemResolution.ResY) : Settings->GetScreenResolution();
	if (Initial.Size.X <= 0 || Initial.Size.Y <= 0 || Initial.Mode == EWindowMode::WindowedFullscreen) Initial.Size = Desktop;
	Draft = Initial;

	Windowed.Reset();
	Fullscreen.Reset();
	if (CanApply())
	{
		UKismetSystemLibrary::GetConvenientWindowedResolutions(Windowed);
		UKismetSystemLibrary::GetSupportedFullscreenResolutions(Fullscreen);
	}
	Windowed.RemoveAll([this](FIntPoint Size) { return Size.X >= Desktop.X || Size.Y >= Desktop.Y; });
	if (Windowed.IsEmpty()) Windowed.Add(FIntPoint(Desktop.X * 4 / 5, Desktop.Y * 4 / 5));
	if (Fullscreen.IsEmpty()) Fullscreen.Add(Desktop);
	if (Initial.Mode == EWindowMode::Windowed) Windowed.AddUnique(Initial.Size);
	if (Initial.Mode == EWindowMode::Fullscreen) Fullscreen.AddUnique(Initial.Size);
	const auto SortSizes = [](FIntPoint A, FIntPoint B) { return A.X != B.X ? A.X < B.X : A.Y < B.Y; };
	Windowed.Sort(SortSizes);
	Fullscreen.Sort(SortSizes);
}

int32 FVideoOptions::Count() const { return bOfferDlss ? MaxRows : MaxRows - 1; }

FString FVideoOptions::Label(int32 Row) const
{
	return Row >= 0 && Row < Count() ? Video::Rows[Row].Title : TEXT("");
}

FString FVideoOptions::Hint(int32 Row) const
{
	if (Row == Video::Resolution && Draft.Mode == EWindowMode::WindowedFullscreen)
		return TEXT("Borderless uses the desktop size. Adjust render scale instead.");
	if (Row == Video::Scale && Draft.Dlss != FDlss::Off) return TEXT("DLSS sets the render scale. Turn DLSS off to choose your own.");
	return Row >= 0 && Row < Count() ? Video::Rows[Row].Help : TEXT("");
}

int32 FVideoOptions::Preset() const
{
	const int32 Level = Draft.Quality.TextureQuality;
	for (const auto& Row : Video::Rows)
	{
		if (Row.Group && Draft.Quality.*Row.Group != Level) return INDEX_NONE;
	}
	return Level;
}

FString FVideoOptions::Value(int32 Row) const
{
	using namespace Video;
	if (Row < 0 || Row >= Count()) return {};
	if (const auto Effect = Rows[Row].Effect) return Draft.Picture.*Effect ? TEXT("ON") : TEXT("OFF");
	switch (Row)
	{
	case Mode: return Modes[Draft.Mode];
	case Resolution: return FString::Printf(TEXT("%d x %d"), Draft.Size.X, Draft.Size.Y);
	case Scale: return Draft.RenderScale() > 0 ? FString::Printf(TEXT("%.0f%%"), Draft.RenderScale()) : TEXT("AUTO");
	case Dlss: return FDlss::Name(Draft.Dlss);
	case VSync: return Draft.bVSync ? TEXT("ON") : TEXT("OFF");
	case FrameLimit: return Draft.Limit > 0 ? FString::Printf(TEXT("%.0f FPS"), Draft.Limit) : TEXT("UNLIMITED");
	default:
		const int32 Level = Row == Overall ? Preset() : Draft.Quality.*Rows[Row].Group;
		if (Level == 4) return TEXT("CINEMATIC");
		return Level >= 0 && Level < LevelCount ? Levels[Level] : TEXT("CUSTOM");
	}
}

void FVideoOptions::Change(int32 Row, int32 Direction)
{
	using namespace Video;
	if (bConfirming || Row < 0 || Row >= Count() || Direction == 0) return;
	Direction = Direction < 0 ? -1 : 1;
	if (const auto Effect = Rows[Row].Effect)
	{
		Draft.Picture.*Effect = !(Draft.Picture.*Effect);
		return;
	}
	constexpr int32 Rates[] = {0, 30, 60, 75, 90, 120, 125, 144, 165, 180, 200, 240, 250, 300, 360, 500};
	constexpr int32 Scales[] = {0, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100};
	switch (Row)
	{
	case Overall:
	{
		const int32 Level = Cycle(Preset(), Direction, LevelCount);
		for (const auto& Option : Rows) if (Option.Group) Draft.Quality.*Option.Group = Level;
		Draft.Picture.FollowPreset(Level);
		break;
	}
	case Mode:
	case Resolution:
	{
		if (Row == Mode) Draft.Mode = EWindowMode::Type(Cycle(Draft.Mode, Direction, EWindowMode::NumWindowModes));
		const auto& Sizes = Draft.Mode == EWindowMode::Windowed ? Windowed : Fullscreen;
		if (Draft.Mode == EWindowMode::WindowedFullscreen) Draft.Size = Desktop;
		else if (!Sizes.IsEmpty())
		{
			if (Row == Resolution) Draft.Size = Sizes[Cycle(Sizes.IndexOfByKey(Draft.Size), Direction, Sizes.Num())];
			else if (Draft.Mode == Initial.Mode) Draft.Size = Initial.Size;
			else if (!Sizes.Contains(Draft.Size)) Draft.Size = Sizes.Contains(Desktop) ? Desktop : Sizes.Last();
		}
		break;
	}
	case VSync: Draft.bVSync = !Draft.bVSync; break;
	case Scale:
		if (Draft.Dlss == FDlss::Off) Draft.Quality.ResolutionQuality = Step(Draft.Quality.ResolutionQuality, Direction, Scales);
		break;
	case Dlss: Draft.Dlss = Cycle(Draft.Dlss, Direction, FDlss::Count); break;
	case FrameLimit: Draft.Limit = Step(Draft.Limit, Direction, Rates); break;
	default:
		int32& Level = Draft.Quality.*Rows[Row].Group;
		Level = Cycle(Level, Direction, LevelCount);
	}
}

bool FVideoOptions::IsDirty() const
{
	return Draft.Quality != Initial.Quality || Draft.Mode != Initial.Mode || Draft.Size != Initial.Size ||
		Draft.bVSync != Initial.bVSync || Draft.Limit != Initial.Limit ||
		Draft.Dlss != Initial.Dlss || !(Draft.Picture == Initial.Picture);
}

bool FVideoOptions::Apply()
{
	if (bConfirming) return true;
	if (!IsDirty()) return false;
	if (!CanApply())
	{
		Revert();
		return false;
	}
	if (Draft.Mode != Initial.Mode || Draft.Size != Initial.Size)
	{
		const auto* Settings = GEngine->GetGameUserSettings();
		ConfiguredSize = Settings->GetScreenResolution();
		ConfiguredMode = Settings->GetFullscreenMode();
		Initial.Size = FIntPoint(GSystemResolution.ResX, GSystemResolution.ResY);
		Initial.Mode = GSystemResolution.WindowMode;
		bConfirming = true;
		PreviewDisplay(Draft);
		return true;
	}
	Commit();
	return false;
}

void FVideoOptions::Commit()
{
	auto* Settings = GEngine->GetGameUserSettings();
	if (bConfirming)
	{
		// The OS may have adjusted a requested size. Save the actual preview.
		Draft.Size = FIntPoint(GSystemResolution.ResX, GSystemResolution.ResY);
		Draft.Mode = GSystemResolution.WindowMode;
		Settings->SetFullscreenMode(Draft.Mode);
		Settings->SetScreenResolution(Draft.Size);
		Settings->ConfirmVideoMode();
	}
	Settings->ScalabilityQuality = Draft.Quality;
	Draft.Picture.Save();
	Draft.Picture.Apply();
	Settings->ScalabilityQuality.ResolutionQuality = Draft.RenderScale();
	if (bOfferDlss)
	{
		FDlss::Save(Draft.Dlss, Draft.Quality.ResolutionQuality);
		FDlss::Enable(Draft.Dlss != FDlss::Off);
	}
	Settings->SetVSyncEnabled(Draft.bVSync);
	Settings->SetFrameRateLimit(Draft.Limit);
	if (bConfirming) Settings->ApplySettings(false);
	else
	{
		Settings->ApplyNonResolutionSettings();
		Settings->SaveSettings();
	}
	bConfirming = false;
	Initial = Draft;
}

void FVideoOptions::Confirm()
{
	if (bConfirming && CanApply()) Commit();
}

void FVideoOptions::Revert()
{
	if (bConfirming && GEngine && GEngine->GetGameUserSettings()) PreviewDisplay(Initial);
	bConfirming = false;
	Draft = Initial;
}
}
