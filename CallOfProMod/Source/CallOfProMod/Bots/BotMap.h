#pragma once

#include "CoreMinimal.h"
#include "Bots/BotPaths.h"

/** What the bots of one match share: the walkable places, one route search per frame and what teammates saw. */
class FBotMap final : private ProMod::FBotPaths::IWorld
{
public:
	enum class ESearch : uint8 { Busy, None, Found };

	struct FReport
	{
		FVector Place = FVector::ZeroVector;
		double At = -1000.;
	};

	/** Floors are places where players start or plant. The rest of the map is found from there. */
	FBotMap(UWorld& InWorld, TConstArrayView<FVector> Floors);

	/** Look at a little more of the map. */
	void Tick();
	bool IsReady() const { return Paths.IsDone(); }
	int32 Num() const { return Paths.Num(); }

	/** The closest walkable floor, or INDEX_NONE. */
	int32 Nearest(const FVector& Floor, float Radius = 200.f) const;
	FVector At(int32 Node) const;
	bool IsStraight(int32 From, int32 To) const { return Paths.IsStraight(From, To); }
	bool IsOpen(int32 Node) const { return Paths.IsOpen(Node); }
	/** A few random places in a ring on the same floor. */
	void Pick(const FVector& Center, float Inner, float Outer, FRandomStream& Dice, TArray<int32>& Found) const;
	/** Corners of a route. Busy means that another bot searched during this frame. */
	ESearch Find(int32 From, int32 To, uint32 Taste, TArray<FVector>& Route);

	/** The site of the attack in this round. */
	bool AttacksB(uint32 Round);
	/** The site that most defenders expect. */
	bool ExpectsB(uint32 Round);
	/** Whether bots without enough defenders leave a planted case alone in this round. */
	bool GivesUp(uint32 Round);

	/** One row per team. The slot is zero based. */
	FReport Reports[2][10];

private:
	virtual bool Stand(const ProMod::FBotPaths::FPoint& Near, ProMod::FBotPaths::FPoint& Floor) override;
	virtual bool Clear(const ProMod::FBotPaths::FPoint& From, const ProMod::FBotPaths::FPoint& To) override;
	void Roll(uint32 Round);

	TWeakObjectPtr<UWorld> World;
	ProMod::FBotPaths Paths;
	uint64 SearchFrame = 0;
	uint32 RolledRound = 0;
	bool bAttackB = false;
	bool bExpectB = false;
	bool bGiveUp = false;
};
