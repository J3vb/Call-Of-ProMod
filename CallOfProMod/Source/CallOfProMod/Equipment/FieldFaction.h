#pragma once

#include "CoreMinimal.h"

/** The playable factions and the pairs a host can choose. Every index can arrive over the network. */
namespace FieldFaction
{
enum EId : uint8 { Marines, OpFor, Raven, Taiga, Rangers, Germans, British, Soviets, Count };

struct FSpec
{
	const TCHAR* Label;
	const TCHAR* Outfit; // SKM_<outfit>_<module> in Characters/Field.
	const TCHAR* Heads[4] = { TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet") }; // Assault, Spec Ops, Demolitions, Sniper.
};

struct FPairing
{
	EId Blue;
	EId Orange;
};

// Only pairs that are easy to tell apart. Britain and the USSR both wear brown, the Marines and Taiga are both pale.
inline constexpr FPairing Pairings[] = {
	{ Marines, OpFor }, { Raven, Taiga }, { Rangers, Germans }, { British, Germans }, { Soviets, Germans }
};
inline constexpr int32 PairingCount = UE_ARRAY_COUNT(Pairings);

/** Unknown values use the Marines. */
const FSpec& Spec(int32 Id);
/** The faction of one side. Unknown pairings use the first one. */
uint8 Side(int32 Pairing, bool bBlue);
/** For example MARINES V OPFOR. */
FString Label(int32 Pairing);
/** The first pairing is always there. Others need the soldiers of both sides in this build. */
bool IsInstalled(int32 Pairing);
/** The next installed pairing in either direction. */
int32 Next(int32 Pairing, int32 Step);
}
