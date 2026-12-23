#include "UI/Dlss.h"

#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "Misc/ConfigCacheIni.h"
#include "UObject/Class.h"
#include "UObject/StructOnScope.h"
#include "UObject/UnrealType.h"

namespace ProMod
{
namespace
{
constexpr const TCHAR* DlssSection = TEXT("CallOfProMod.Dlss");

struct FDlssMode
{
	const TCHAR* Name;
	float Scale;
};

constexpr FDlssMode DlssModes[] = {
	{TEXT("OFF"), 0.f},
	{TEXT("QUALITY"), 66.7f},
	{TEXT("BALANCED"), 58.f},
	{TEXT("PERFORMANCE"), 50.f},
	{TEXT("DLAA"), 100.f},
};
static_assert(UE_ARRAY_COUNT(DlssModes) == FDlss::Count);
}

bool FDlss::IsAvailable()
{
	UClass* Library = FindObject<UClass>(nullptr, TEXT("/Script/DLSSBlueprint.DLSSLibrary"));
	UFunction* Query = Library ? Library->FindFunctionByName(TEXT("IsDLSSSupported")) : nullptr;
	const FBoolProperty* Result = Query ? CastField<FBoolProperty>(Query->GetReturnProperty()) : nullptr;
	if (!Result || Query->NumParms != 1) return false;
	FStructOnScope Frame(Query);
	Library->GetDefaultObject()->ProcessEvent(Query, Frame.GetStructMemory());
	return Result->GetPropertyValue_InContainer(Frame.GetStructMemory());
}

float FDlss::RenderScale(int32 Mode) { return Mode > Off && Mode < Count ? DlssModes[Mode].Scale : 0.f; }

const TCHAR* FDlss::Name(int32 Mode) { return DlssModes[Mode > Off && Mode < Count ? Mode : Off].Name; }

void FDlss::Load(int32& Mode, float& OwnScale)
{
	if (!GConfig) return;
	GConfig->GetInt(DlssSection, TEXT("Mode"), Mode, GGameUserSettingsIni);
	if (Mode < Off || Mode >= Count) Mode = Off;
	if (Mode == Off) return;
	GConfig->GetFloat(DlssSection, TEXT("OwnScale"), OwnScale, GGameUserSettingsIni);
	OwnScale = FMath::IsFinite(OwnScale) ? FMath::Clamp(OwnScale, 0.f, 100.f) : 0.f;
}

void FDlss::Save(int32 Mode, float OwnScale)
{
	if (!GConfig) return;
	GConfig->SetInt(DlssSection, TEXT("Mode"), Mode, GGameUserSettingsIni);
	GConfig->SetFloat(DlssSection, TEXT("OwnScale"), OwnScale, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}

void FDlss::Enable(bool bOn)
{
	if (auto* Variable = IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")))
	{
		Variable->Set(bOn ? 1 : 0, ECVF_SetByGameSetting);
	}
}

void FDlss::Restore()
{
	static bool bDone = false;
	auto* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (bDone || GIsEditor || GIsAutomationTesting || !FApp::CanEverRender() || !Settings) return;
	bDone = true;
	int32 Mode = Off;
	float OwnScale = 0.f;
	Load(Mode, OwnScale);
	const bool bAvailable = IsAvailable();
	// The plugin starts switched on, so an unset choice has to switch it off.
	Enable(bAvailable && Mode != Off);
	if (bAvailable || Mode == Off) return;
	Settings->ScalabilityQuality.ResolutionQuality = OwnScale;
	Settings->ApplyNonResolutionSettings();
	Settings->SaveSettings();
	Save(Off, OwnScale);
}
}
