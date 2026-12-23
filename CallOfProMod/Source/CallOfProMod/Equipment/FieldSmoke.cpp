#include "Equipment/FieldSmoke.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "Equipment/FieldGrenade.h"
#include "Equipment/FieldGrenadeTuning.h"

namespace FieldSmoke
{
	struct FCutSpec
	{
		double Radius, Open, Hold, Closed;
	};

	static const FCutSpec& Spec(ECut Cut)
	{
		static const FCutSpec Specs[] = {
			{ 26., .06, .35, 1.2 },
			{ 45., .06, .35, 1.4 },
			{ 320., .25, .9, 4.5 }
		};
		return Specs[FMath::Min(int32(Cut), int32(ECut::Blast))];
	}

	struct FSpan
	{
		double Start, End;
	};
	using FSpans = TArray<FSpan, TInlineAllocator<MaxGaps>>;

	/** The part of a ray inside a gap, in cm from the start of the ray. */
	static bool Cross(const FGap& Gap, const FVector& From, const FVector& Direction, FSpan& Out)
	{
		FVector Side = From - Gap.From, Slope = Direction;
		const FVector Way = Gap.To - Gap.From;
		const double Length = Way.Size();
		Out = { 0., UE_BIG_NUMBER };
		if (Length > .01)
		{
			const FVector Axis = Way / Length;
			const double Speed = FVector::DotProduct(Direction, Axis), At = FVector::DotProduct(Side, Axis);
			if (FMath::Abs(Speed) > 1.e-5)
			{
				const double One = -At / Speed, Two = (Length - At) / Speed;
				Out = { FMath::Max(0., FMath::Min(One, Two)), FMath::Max(One, Two) };
			}
			else if (At < 0. || At > Length) return false;
			Side -= Axis * At;
			Slope -= Axis * Speed;
		}
		const double A = Slope.SizeSquared(), B = FVector::DotProduct(Side, Slope), C = Side.SizeSquared() - Gap.Radius * Gap.Radius;
		if (A > 1.e-6)
		{
			const double Root = B * B - A * C;
			if (Root <= 0.) return false;
			Out.Start = FMath::Max(Out.Start, (-B - FMath::Sqrt(Root)) / A);
			Out.End = FMath::Min(Out.End, (-B + FMath::Sqrt(Root)) / A);
		}
		else if (C >= 0.) return false;
		return Out.End > Out.Start;
	}

	/** Sorted and without overlap, so that two gaps in one place never count twice. */
	static void Merge(TConstArrayView<FGap> Gaps, const FVector& From, const FVector& Direction, FSpans& Out)
	{
		FSpans All;
		FSpan Span;
		for (const FGap& Gap : Gaps) if (Gap.Radius > 0. && Cross(Gap, From, Direction, Span)) All.Add(Span);
		All.Sort([](const FSpan& A, const FSpan& B) { return A.Start < B.Start; });
		for (const FSpan& Next : All)
		{
			if (Out.IsEmpty() || Next.Start > Out.Last().End) Out.Add(Next);
			else Out.Last().End = FMath::Max(Out.Last().End, Next.End);
		}
	}
}

double FieldSmoke::OpenSeconds(ECut Cut) { return Spec(Cut).Open; }
double FieldSmoke::GapSeconds(ECut Cut) { return Spec(Cut).Closed; }

double FieldSmoke::GapRadius(ECut Cut, double Age)
{
	const FCutSpec& Gap = Spec(Cut);
	if (Age <= 0. || Age >= Gap.Closed) return 0.;
	const double Shut = 1. - FMath::Min(1., Age / Gap.Open);
	return Gap.Radius * (1. - Shut * Shut * Shut) * (1. - FMath::SmoothStep(Gap.Hold, Gap.Closed, Age));
}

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

float FieldSmoke::Depth(const FVector& Origin, double Age, const FVector& From, const FVector& To, float Wide,
	TConstArrayView<FGap> Gaps)
{
	const double Size = Growth(Age);
	const double Thickness = Density(Age) * Extinction;
	const FVector Ray = To - From;
	const double Length = Ray.Size();
	if (Size <= 0. || Thickness <= 0. || Length <= 0. || !FMath::IsFinite(Length)) return 0.f;
	const FVector Direction = Ray / Length;
	FSpans Open;
	Merge(Gaps, From, Direction, Open);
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
		const auto Between = [Inside](double A, double B) { return Inside * (B - A) - (B * B * B - A * A * A) / 3.; };
		if (End <= Start) continue;
		Total += Between(Start, End);
		for (const FSpan& Span : Open)
		{
			const double A = FMath::Max(Start, Along + Span.Start / Radius), B = FMath::Min(End, Along + Span.End / Radius);
			if (B > A) Total -= Between(A, B);
		}
	}
	return float(FMath::Max(0., Total) * Thickness);
}

bool FieldSmoke::Hides(const UWorld& World, const FVector& From, const FVector& To)
{
	float Total = 0.f;
	for (TActorIterator<AFieldGrenade> It(&World); It; ++It)
	{
		FVector Origin;
		double Age;
		if (!It->GetCloud(Origin, Age)) continue;
		FGaps Gaps;
		It->GetGaps(Gaps);
		Total += Depth(Origin, Age, From, To, Swell, Gaps);
	}
	return Total >= HiddenDepth;
}

void FieldSmoke::Pierce(UWorld& World, const FVector& From, const FVector& To, ECut Cut)
{
	const FVector Way = To - From;
	const double Length = Way.Size();
	if (World.GetNetMode() == NM_Client || Length <= 1. || !FMath::IsFinite(Length)) return;
	const FVector Direction = Way / Length;
	for (TActorIterator<AFieldGrenade> It(&World); It; ++It)
	{
		FVector Origin;
		double Age;
		if (!It->Reacts() || !It->GetCloud(Origin, Age)) continue;
		// Keep only the part near the cloud. The same line then gives the same tunnel from any distance.
		FSpan Near;
		const FVector Center = Origin + Middle;
		if (!Cross({ Center, Center, Reach }, From, Direction, Near)) continue;
		const FVector Start = From + Direction * Near.Start, End = From + Direction * FMath::Min(Length, Near.End);
		if (Near.Start < Length && Depth(Origin, Age, Start, End, Swell) > .1f) It->Cut(Start, End, Cut);
	}
}

void FieldSmoke::Blow(UWorld& World, const FVector& Center)
{
	if (World.GetNetMode() == NM_Client || Center.ContainsNaN()) return;
	const double Radius = Spec(ECut::Blast).Radius;
	for (TActorIterator<AFieldGrenade> It(&World); It; ++It)
	{
		FVector Origin;
		double Age;
		if (!It->Reacts() || !It->GetCloud(Origin, Age)) continue;
		const double Size = Growth(Age);
		for (int32 I = 0; I < PuffCount; ++I)
		{
			const FVector At = Origin + Puff(I).Offset * Size;
			if (FVector::Dist(At, Center) > Radius + Puff(I).Radius * Size ||
				!FieldGrenadeTuning::HasBlastPath(World, Center, At)) continue;
			It->Cut(Center, Center, ECut::Blast);
			break;
		}
	}
}
