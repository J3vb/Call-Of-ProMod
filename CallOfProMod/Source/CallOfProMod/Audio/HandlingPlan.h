#pragma once

#include "CoreMinimal.h"

namespace ProMod::FieldAudio
{
class FCueBank;

// What the hands do to the weapon. Each has its own short clip in the bank.
enum class EContact : uint8
{
	MagazineOut, MagazineIn, BoltOpen, BoltClosed, ClipIn, ClipOut, RoundIn, RoundsIn, BoxOut, BoxIn, CoverOpen, CoverShut,
	BarrelOpen, CasesOut, BarrelShut, Draw, Holster, Count
};

struct FContact
{
	EContact Sound = EContact::Count;
	float At = 0.f; // Seconds from the start of the action.
};

/** A reload, or the bolt or pump stroke between two shots. */
struct FHandling
{
	int32 Slot = 0;
	bool bCycle = false;
	bool bEmpty = false;
	bool bProMod = false;
	float Seconds = 0.f;
	float Elapsed = 0.f; // A client hears about an action after it began.
};

// Every contact clip strikes this far after its first sample. The generator uses the same lead.
inline constexpr float ContactLead = .2f;

/** The contacts in the order in which they sound. They follow the weapon clip, whatever time the action takes. */
TArray<FContact> PlanHandling(const FHandling& Action);

/** Raising a weapon. On a switch the last one goes down first. */
TArray<FContact> PlanDraw(bool bSwitch);

/** Whether the empty clip jumps out after the last round. */
bool ThrowsClip(int32 Slot);

/** The bank family of a contact: from the weapon itself, or else from its stand-in, or else the one all weapons share. */
FString ContactFamily(const FCueBank& Bank, int32 Slot, EContact Sound);
}
