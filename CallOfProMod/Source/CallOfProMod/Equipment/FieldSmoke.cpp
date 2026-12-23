#include "Equipment/FieldSmoke.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldSynth.h"

const FieldSmoke::FPuff& FieldSmoke::Puff(int32 Index)
{
	// One tall middle and three wide sides. Together about 4 m from the canister to the edge.
	// The four small ones break up the round outline.
	static const FPuff Puffs[PuffCount] = {
		{ FVector(0, 0, 130), 260.f },
		{ FVector(190, 0, 105), 230.f },
		{ FVector(-95, 165, 105), 230.f },
		{ FVector(-95, -165, 105), 230.f },
		{ FVector(40, -70, 325), 150.f },
		{ FVector(150, -215, 165), 150.f },
		{ FVector(-190, 40, 260), 160.f },
		{ FVector(70, 235, 180), 145.f }
	};
	return Puffs[FMath::Clamp(Index, 0, PuffCount - 1)];
}

float FieldSmoke::Growth(double Age)
{
	return Age <= 0. ? 0.f : FMath::Sqrt(float(FMath::Min(1., Age / GrowSeconds)));
}

float FieldSmoke::Density(double Age)
{
	return Age <= 0. ? 0.f : 1.f - FMath::SmoothStep(Seconds - FadeSeconds, Seconds, float(FMath::Min(Age, double(Seconds))));
}

float FieldSmoke::Depth(const FVector& Origin, double Age, const FVector& From, const FVector& To, float Wide)
{
	const double Size = Growth(Age);
	const double Thickness = Density(Age) * Extinction;
	const FVector Ray = To - From;
	const double Length = Ray.Size();
	if (Size <= 0. || Thickness <= 0. || Length <= 0. || !FMath::IsFinite(Length)) return 0.f;
	const FVector Direction = Ray / Length;
	double Total = 0.;
	for (int32 I = 0; I < PuffCount; ++I)
	{
		const double Radius = Puff(I).Radius * Size * Wide;
		const FVector Local = (From - Origin - Puff(I).Offset * Size) / Radius;
		const double Along = FVector::DotProduct(Local, Direction);
		const double Inside = 1. - (Local.SizeSquared() - Along * Along);
		if (Inside <= 0.) continue;
		// Integrate one minus the squared distance to the middle over the part inside the sphere.
		const double Half = FMath::Sqrt(Inside);
		const double Start = FMath::Max(-Half, Along);
		const double End = FMath::Min(Half, Along + Length / Radius);
		if (End > Start) Total += Inside * (End - Start) - (End * End * End - Start * Start * Start) / 3.;
	}
	return float(Total * Thickness);
}

bool FieldSmoke::Hides(const UWorld& World, const FVector& From, const FVector& To)
{
	float Total = 0.f;
	for (TActorIterator<AFieldGrenade> It(&World); It; ++It)
	{
		FVector Origin;
		double Age;
		if (It->GetCloud(Origin, Age)) Total += Depth(Origin, Age, From, To, Swell);
	}
	return Total >= HiddenDepth;
}

void FieldSmoke::PlayRelease(const AFieldGrenade& Source)
{
	static const TArray<int16> Hiss = []
	{
		TArray<int16> Pcm;
		Pcm.SetNumUninitialized(FieldSynth::Rate * 2);
		FRandomStream Random(613);
		float Low = 0.f;
		for (int32 I = 0; I < Pcm.Num(); ++I)
		{
			const float Time = float(I) / FieldSynth::Rate;
			const float Noise = Random.FRand() * 2.f - 1.f;
			Low += .3f * (Noise - Low);
			const float Envelope = FMath::Min(1.f, Time * 60.f) * (.35f + .65f * FMath::Exp(-Time * 5.f)) *
				(1.f - FMath::SmoothStep(1.1f, 2.f, Time));
			Pcm[I] = int16(FieldSynth::Peak * .6f * (Noise - Low) * Envelope);
		}
		return Pcm;
	}();
	FieldSynth::Play(Source, Source.GetActorLocation(), Hiss, .25f, 2200.f, TEXT("Field.Smoke"));
}
