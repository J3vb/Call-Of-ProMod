#pragma once

#include "CoreMinimal.h"
#include "Engine/HitResult.h"

class APawn;
class ASearchDestroyGameMode;
class USceneComponent;

/** The ProMod knife attack. Only the server looks for a victim. */
namespace FieldMelee
{
	constexpr float Damage = 135.f;
	/** From the start of one attack until the weapon is ready again. */
	constexpr double Seconds = .8;
	constexpr float Reach = 162.56f;
	/** Half the width and height of the attack at full reach. */
	constexpr float HalfWidth = 12.7f;

	/** The middle first, then the four corners. */
	CALLOFPROMOD_API void Directions(const FVector& Look, FVector (&Out)[5]);
	/** Presentation from 0 at rest to 1 at full stretch. */
	CALLOFPROMOD_API float Swing(double Age);
	/** The chest during a slash, from -1 wound up to the left to 1 at the end on the right. */
	CALLOFPROMOD_API float Turn(double Age);

	/** Server only. The first opponent within reach without cover in between. */
	bool Find(const APawn& Attacker, const FVector& Look, ASearchDestroyGameMode& Mode, FHitResult& Out);

	/** A plain thrust of arms and weapon, for a weapon without clips of its own. */
	void PoseArms(USceneComponent& Arms, float Amount);
	void PlaySwing(const APawn& Attacker);
}
