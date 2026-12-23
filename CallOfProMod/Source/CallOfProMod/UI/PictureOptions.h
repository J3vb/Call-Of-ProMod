#pragma once

#include "CoreMinimal.h"
#include "Scalability.h"

class UCameraComponent;

namespace ProMod
{
/** Image effects that a player switches on or off apart from the quality groups. */
struct FPictureOptions
{
	bool bAmbientOcclusion = true;
	bool bFog = true;
	bool bMotionBlur = false;
	bool bDepthOfField = false;

	bool operator==(const FPictureOptions&) const = default;

	/** Ambient occlusion and fog follow a preset. Blur stays the player's choice. */
	void FollowPreset(int32 Level);

	/** Without a saved choice the effects follow the saved quality. */
	static FPictureOptions Load(const Scalability::FQualityLevels& Quality);
	void Save() const;

	/** Sets the engine's variables and becomes the choice that Lens uses. */
	void Apply() const;

	/** Loads and applies the saved choice. Does nothing in the editor and in automated tests. */
	static void Restore();

	/** Call after each change of aim. Only blurs the weapon, and never behind a scope. */
	static void Lens(UCameraComponent& Camera, float Aim, bool bScope);

	/** Every engine variable that Apply sets. */
	static TArray<const TCHAR*> Variables();
};
}
