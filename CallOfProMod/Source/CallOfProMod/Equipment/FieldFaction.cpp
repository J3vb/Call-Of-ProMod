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
			{ TEXT("Helmet"), TEXT("HelmetSpecOps"), TEXT("HelmetDemolitions"), TEXT("HelmetSniper") },
			{ { -2, 0, 170, 11 }, { 0, 2, 168, 12 }, { 0, 1, 168, 10.5 }, { -2, 3, 170, 9.5 } } },
		{ TEXT("OPFOR"), TEXT("FieldHeritage"), { 128, 16, 6 },
			{ TEXT("HelmetAssault"), TEXT("Helmet"), TEXT("HelmetBeret"), TEXT("HelmetBeret") },
			{ { -2, 0, 170, 11 }, { -2, 1, 168, 11 }, { -3, 3, 171, 9 }, { -3, 3, 171, 9 } } },
		{ TEXT("RAVEN"), TEXT("FieldRaven"), { 120, 24, 0 },
			{ TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet") },
			{ { -2, 0, 168, 12 }, { -2, 0, 168, 12 }, { -2, 0, 168, 12 }, { -2, 0, 168, 12 } } },
		{ TEXT("TAIGA"), TEXT("FieldTaiga"), { 126, 28.5, 8 },
			{ TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet") },
			{ { -2, 0, 168, 13 }, { -2, 0, 168, 13 }, { -2, 0, 168, 13 }, { -2, 0, 168, 13 } } },
		{ TEXT("US RANGERS"), TEXT("FieldRanger"), { 126, 28.5, 12 },
			{ TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet") },
			{ { -2, 1, 171, 12 }, { -2, 1, 171, 12 }, { -2, 1, 171, 12 }, { -2, 1, 171, 12 } } },
		{ TEXT("GERMANY"), TEXT("FieldGrenadier"), { 118, 20, 24 },
			{ TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet") },
			{ { -2, 1, 170, 12 }, { -2, 1, 170, 12 }, { -2, 1, 170, 12 }, { -2, 1, 170, 12 } } },
		{ TEXT("BRITAIN"), TEXT("FieldTommy"), { 128, 25.5, 0 },
			{ TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet") },
			{ { -2, 1, 171, 10.5 }, { -2, 1, 171, 10.5 }, { -2, 1, 171, 10.5 }, { -2, 1, 171, 10.5 } } },
		{ TEXT("USSR"), TEXT("FieldGuards"), { 126, 19.3, -2 },
			{ TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet"), TEXT("Helmet") },
			{ { -2, 1, 170, 11.5 }, { -2, 1, 170, 11.5 }, { -2, 1, 170, 11.5 }, { -2, 1, 170, 11.5 } } }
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
