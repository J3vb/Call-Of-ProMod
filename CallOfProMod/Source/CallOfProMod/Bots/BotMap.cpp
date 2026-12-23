#include "Bots/BotMap.h"

#include "Engine/World.h"

using FBotPoint = ProMod::FBotPaths::FPoint;

namespace BotProbe
{
	constexpr float Radius = 36.f;
	constexpr float Foot = 30.f;
	constexpr float Lift = 8.f; // Room for treads below the round foot of the capsule.
	constexpr float HalfHeight = 92.f;
	constexpr float Reach = 45.f;
	constexpr double FrameSeconds = .002;

	static FBotPoint Point(const FVector& At)
	{
		return { float(At.X), float(At.Y), float(At.Z) };
	}

	static FVector Vector(const FBotPoint& At, float Up = 0.f)
	{
		return FVector(At.X, At.Y, At.Z + Up);
	}

	// Everything that stops a player, without the players themselves.
	static FCollisionResponseParams Solid()
	{
		FCollisionResponseParams Result(ECR_Block);
		Result.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
		return Result;
	}

	static FCollisionShape Body()
	{
		return FCollisionShape::MakeCapsule(Radius, HalfHeight);
	}
}

FBotMap::FBotMap(UWorld& InWorld, TConstArrayView<FVector> Floors)
	: World(&InWorld)
{
	for (const FVector& Floor : Floors) Paths.Add(*this, BotProbe::Point(Floor));
}

void FBotMap::Tick()
{
	if (!Paths.Num() || !World.IsValid()) return;
	const double End = FPlatformTime::Seconds() + BotProbe::FrameSeconds;
	while (!Paths.Grow(*this, 4) && FPlatformTime::Seconds() < End) {}
}

bool FBotMap::Stand(const FBotPoint& Near, FBotPoint& Floor)
{
	using namespace BotProbe;
	const UWorld* Space = World.Get();
	if (!Space) return false;
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(BotFloor), false);
	FHitResult Hit;
	if (!Space->SweepSingleByChannel(Hit, Vector(Near, Reach + Foot), Vector(Near, Foot - Reach), FQuat::Identity, ECC_Pawn,
			FCollisionShape::MakeSphere(Foot), Query, Solid()) ||
		Hit.bStartPenetrating || Hit.ImpactNormal.Z < .7) return false;
	const FBotPoint Found{ Near.X, Near.Y, float(Hit.Location.Z) - Foot };
	if (Space->OverlapBlockingTestByChannel(Vector(Found, Lift + HalfHeight), FQuat::Identity, ECC_Pawn, Body(), Query, Solid())) return false;
	Floor = Found;
	return true;
}

bool FBotMap::Clear(const FBotPoint& From, const FBotPoint& To)
{
	using namespace BotProbe;
	const UWorld* Space = World.Get();
	if (!Space) return false;
	const double Middle = FMath::Max(From.Z, To.Z) + Lift + HalfHeight;
	return !Space->SweepTestByChannel(FVector(From.X, From.Y, Middle), FVector(To.X, To.Y, Middle), FQuat::Identity, ECC_Pawn,
		Body(), FCollisionQueryParams(SCENE_QUERY_STAT(BotWalk), false), Solid());
}

int32 FBotMap::Nearest(const FVector& Floor, float Radius) const
{
	return Paths.Nearest(BotProbe::Point(Floor), Radius);
}

FVector FBotMap::At(int32 Node) const
{
	return Node >= 0 && Node < Paths.Num() ? BotProbe::Vector(Paths.At(Node)) : FVector::ZeroVector;
}

void FBotMap::Pick(const FVector& Center, float Inner, float Outer, FRandomStream& Dice, TArray<int32>& Found) const
{
	constexpr int32 Most = 8;
	Found.Reset();
	std::vector<int> Ring;
	Paths.Around(BotProbe::Point(Center), Inner, Outer, Ring);
	if (Ring.empty()) return;
	for (int32 I = 0; I < Most; ++I) Found.AddUnique(Ring[size_t(Dice.RandHelper(int32(Ring.size())))]);
}

FBotMap::ESearch FBotMap::Find(int32 From, int32 To, uint32 Taste, TArray<FVector>& Route)
{
	if (SearchFrame == GFrameCounter) return ESearch::Busy;
	SearchFrame = GFrameCounter;
	Route.Reset();
	std::vector<FBotPoint> Corners;
	if (!Paths.Find(From, To, Taste, Corners)) return ESearch::None;
	for (const FBotPoint& Corner : Corners) Route.Add(BotProbe::Vector(Corner));
	return ESearch::Found;
}

void FBotMap::Roll(uint32 Round)
{
	if (RolledRound == Round) return;
	RolledRound = Round;
	bAttackB = FMath::RandBool();
	bExpectB = FMath::RandBool();
	bGiveUp = FMath::RandBool();
	for (auto& Team : Reports)
	{
		for (FReport& Report : Team) Report = FReport();
	}
}

bool FBotMap::AttacksB(uint32 Round)
{
	Roll(Round);
	return bAttackB;
}

bool FBotMap::ExpectsB(uint32 Round)
{
	Roll(Round);
	return bExpectB;
}

bool FBotMap::GivesUp(uint32 Round)
{
	Roll(Round);
	return bGiveUp;
}
