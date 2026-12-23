#pragma once

#include "CoreMinimal.h"

namespace ProMod
{
/**
 * NVIDIA DLSS super resolution through NVIDIA's own plugin. The plugin is not part of
 * this repository, so it is found by name at run time and the game builds without it.
 */
struct FDlss
{
	enum EMode : int32 { Off, Quality, Balanced, Performance, Dlaa, Count };

	/** False without the plugin, without an NVIDIA RTX card or with a driver that is too old. */
	static bool IsAvailable();

	/** 3D resolution in percent. The plugin picks its quality mode from this number. */
	static float RenderScale(int32 Mode);
	static const TCHAR* Name(int32 Mode);

	/** OwnScale is the player's render scale, to return to when DLSS is off. */
	static void Load(int32& Mode, float& OwnScale);
	static void Save(int32 Mode, float OwnScale);
	static void Enable(bool bOn);

	/** Once per launch: turn DLSS on or off as saved, or return to the player's scale if it is gone. */
	static void Restore();
};
}
