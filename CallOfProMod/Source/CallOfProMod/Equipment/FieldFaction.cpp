#include "Equipment/FieldFaction.h"

#include "Misc/PackageName.h"

namespace FieldFaction
{
const FSpec& Spec(int32 Id)
{
	static const FSpec Specs[] = {
		{ TEXT("MARINES"), TEXT("FieldModern"),
			{ TEXT("Helmet"), TEXT("HelmetSpecOps"), TEXT("HelmetDemolitions"), TEXT("HelmetSniper") } },
		{ TEXT("OPFOR"), TEXT("FieldHeritage"),
			{ TEXT("HelmetAssault"), TEXT("Helmet"), TEXT("HelmetBeret"), TEXT("HelmetBeret") } },
		{ TEXT("RAVEN"), TEXT("FieldRaven") },
		{ TEXT("TAIGA"), TEXT("FieldTaiga") },
		{ TEXT("US RANGERS"), TEXT("FieldRanger") },
		{ TEXT("GERMANY"), TEXT("FieldGrenadier") },
		{ TEXT("BRITAIN"), TEXT("FieldTommy") },
		{ TEXT("USSR"), TEXT("FieldGuards") }
	};
	static_assert(UE_ARRAY_COUNT(Specs) == Count);
	return Specs[Id >= 0 && Id < Count ? Id : Marines];
}

uint8 Side(int32 Pairing, bool bBlue)
{
	const FPairing& Pair = Pairings[Pairing >= 0 && Pairing < PairingCount ? Pairing : 0];
	return bBlue ? Pair.Blue : Pair.Orange;
}

FString Label(int32 Pairing)
{
	return FString::Printf(TEXT("%s V %s"), Spec(Side(Pairing, true)).Label, Spec(Side(Pairing, false)).Label);
}

bool IsInstalled(int32 Pairing)
{
	if (Pairing < 0 || Pairing >= PairingCount) return false;
	if (!Pairing) return true;
	for (const bool bBlue : { true, false })
	{
		for (const TCHAR* Module : { TEXT("Body"), TEXT("Arms"), TEXT("Helmet"), TEXT("Vest"), TEXT("Gear") })
		{
			if (!FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/ProMod/Characters/Field/SKM_%s_%s"),
				Spec(Side(Pairing, bBlue)).Outfit, Module))) return false;
		}
	}
	return true;
}

int32 Next(int32 Pairing, int32 Step)
{
	const int32 Direction = Step < 0 ? PairingCount - 1 : 1;
	int32 Result = Pairing >= 0 && Pairing < PairingCount ? Pairing : 0;
	do Result = (Result + Direction) % PairingCount;
	while (!IsInstalled(Result));
	return Result;
}
}
