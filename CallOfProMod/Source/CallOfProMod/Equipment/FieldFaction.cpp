#include "Equipment/FieldFaction.h"

#include "Misc/PackageName.h"

namespace FieldFaction
{
FTransform FBack::Place() const
{
	const FRotator Turn(90. - Tilt, 0., 0.);
	return FTransform(Turn, FVector(0., 0., Height) + Turn.RotateVector(FVector(0., 0., Depth)));
}

const FSpec& Spec(int32 Id)
{
	static const FSpec Specs[] = {
		{ TEXT("MARINES"), TEXT("FieldModern"), { 120, 21, 12 },
			{ TEXT("Helmet"), TEXT("HelmetSpecOps"), TEXT("HelmetDemolitions"), TEXT("HelmetSniper") } },
		{ TEXT("OPFOR"), TEXT("FieldHeritage"), { 128, 16, 6 },
			{ TEXT("HelmetAssault"), TEXT("Helmet"), TEXT("HelmetBeret"), TEXT("HelmetBeret") } },
		{ TEXT("RAVEN"), TEXT("FieldRaven"), { 120, 24, 0 } },
		{ TEXT("TAIGA"), TEXT("FieldTaiga"), { 126, 28.5, 8 } },
		{ TEXT("US RANGERS"), TEXT("FieldRanger"), { 126, 28.5, 12 } },
		{ TEXT("GERMANY"), TEXT("FieldGrenadier"), { 118, 20, 24 } },
		{ TEXT("BRITAIN"), TEXT("FieldTommy"), { 128, 25.5, 0 } },
		{ TEXT("USSR"), TEXT("FieldGuards"), { 126, 19.3, -2 } }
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
