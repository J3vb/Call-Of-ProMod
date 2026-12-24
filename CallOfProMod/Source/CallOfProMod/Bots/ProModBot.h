#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Controller.h"
#include "ProModBot.generated.h"

class ACallOfProModCharacter;
class ASearchDestroyGameMode;
class ASearchDestroyGameState;
class ASearchDestroyPlayerState;
class FBotMap;
class USearchDestroyCombat;

/**
 * A computer player on the server. It walks, aims and presses the same buttons as a player on the host,
 * so weapons, damage, scores and the objective need no rules of their own.
 */
UCLASS(NotBlueprintable, Transient)
class AProModBot final : public AController
{
	GENERATED_BODY()

public:
	/** Easy, normal and hard. Zero in a host option means no bots. */
	static constexpr int32 Levels = 3;

	AProModBot();
	void Setup(const TSharedPtr<FBotMap>& InMap, int32 InLevel);
	/** The class and weapons for the coming lives. The bot needs its seat first. */
	void ChooseArms(ASearchDestroyGameMode& Mode);
	/** At the end of a route, until it plans the next one. */
	bool IsResting() const { return bPlanned && bArrived; }
	virtual void PostInitializeComponents() override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void OnPossess(APawn* InPawn) override;

private:
	enum class EJob : uint8 { Roam, Guard, Fetch, Use };

	struct FPlan
	{
		EJob Job = EJob::Roam;
		FVector Place = FVector::ZeroVector;
		float Inner = 0.f;
		float Outer = 0.f;
		bool bUrgent = false; // Finish this even under fire.
		bool bGather = false; // Wait for teammates before the last stretch.
		bool IsSame(const FPlan& Other) const
		{
			return Job == Other.Job && Inner == Other.Inner && Outer == Other.Outer && FVector::DistSquared(Place, Other.Place) < FMath::Square(150.);
		}
	};

	struct FContact
	{
		TWeakObjectPtr<ACallOfProModCharacter> Body;
		FVector Place = FVector::ZeroVector;
		double KnownAt = -1000.; // Seen or heard.
		double SeenAt = -1000.;
		double Since = 0.; // Start of the current view.
		int32 Weapon = INDEX_NONE;
		int32 Ammo = 0;
		bool bVisible = false;
	};

	struct FView
	{
		ACallOfProModCharacter& Body;
		USearchDestroyCombat& Gun;
		ASearchDestroyGameMode& Mode;
		const ASearchDestroyGameState& State;
		const ASearchDestroyPlayerState& Me;
		double Now;
		float Dt;
	};

	void BeginLife(ACallOfProModCharacter& Body);
	void Rest(const FView& V);
	void Look(const FView& V);
	void Hear(const FView& V, FContact& Contact, const ACallOfProModCharacter& Enemy);
	/** The newest sign of any living enemy, also from teammates. */
	bool FindSign(const FView& V, double MaxAge, FVector& Place, double& At) const;
	int32 ChooseTarget(const FView& V) const;
	bool IsEnemy(const FView& V, const ASearchDestroyPlayerState& Other) const;
	FPlan MakePlan(const FView& V);
	FPlan PlanObjective(const FView& V);
	FPlan PlanRoam(const FView& V);
	FPlan PlanKnife(const FView& V);
	bool IsNearest(const FView& V, const FVector& Place, bool bYieldToPlayers) const;
	/** Tries again soon while another bot is searching or the map is still unknown there. */
	void StartPlan(const FView& V, const FPlan& Next);
	bool UseObjective(const FView& V, bool bThreat);
	FVector Walk(const FView& V);
	bool WaitsForTeam(const FView& V);
	/** Two or more players short after a plant, without a player on the team who may still try. */
	bool IsHopeless(const FView& V) const;
	bool IsWorkedOn(const FView& V, double Range) const;
	/** Visits the living teammates with a body, players too. */
	void VisitMates(const FView& V, TFunctionRef<void(const ASearchDestroyPlayerState&, const APawn&)> Visit) const;
	/** Another step than Way when a teammate is in the way or wants to pass. */
	FVector GiveWay(const FView& V, const FVector& Way);
	bool HasRoom(const FVector& Floor, const FVector& Way) const;
	int32 ChoosePost(const FView& V, const FPlan& Next);
	FVector Dodge(const FView& V, const FVector& Enemy);
	/** Knife round only: straight at the enemy, or along the route when something is in between. */
	FVector Charge(const FView& V, const ACallOfProModCharacter& Enemy);
	void Move(const FView& V, FVector Way, bool bSprint);
	void Turn(const FView& V, const FRotator& Wanted);
	void Shoot(const FView& V, bool bTarget, const FVector& Point);
	void Stab(const FView& V, bool bTarget, const FVector& Point);
	void KeepWeapon(const FView& V, bool bTarget, double Distance);
	void Press(const FView& V, bool bDown);
	void AimDown(const FView& V, bool bDown);
	void Tap(const FView& V, const FKey& Key);

	TSharedPtr<FBotMap> Map;
	int32 Level = 1;
	FRandomStream Dice;
	TWeakObjectPtr<ACallOfProModCharacter> Life;
	FContact Contacts[10];

	FPlan Plan;
	bool bPlanned = false;
	bool bArrived = false;
	bool bOffRoute = false; // Left the route for a fight.
	TArray<FVector> Route;
	int32 Corner = 0;
	int32 Post = INDEX_NONE; // Where the route ends.
	FVector Heading = FVector::ZeroVector; // Where it wants to go, also while something is in the way.
	bool bBlocked = false; // By a teammate.
	double GatherUntil = 0.;
	FVector LastFloor = FVector::ZeroVector; // The last place on the map where it planned a route.
	uint32 Taste = 1;
	double NextThink = 0.;
	double RestUntil = 0.;
	double NextUse = 0.;
	bool bRotated = false;
	double NextRotation = 0.;

	double NextLook = 0.;
	float LastHealth = 0.f;
	float AlertYaw = 0.f;
	double AlertUntil = 0.;
	float WatchYaw = 0.f;
	float SweepYaw = 0.f;
	double NextSweep = 0.;

	FVector2D Error = FVector2D::ZeroVector; // Yaw and pitch in degrees.
	FVector2D NextError = FVector2D::ZeroVector;
	double ErrorAt = 0.;
	float Climb = 0.f;
	int32 LastAmmo = 0;
	bool bTrigger = false;
	bool bAims = false;
	bool bPrimaryDry = false;
	double ReleaseAt = 0.;
	double NextPress = 0.;
	double NextTap = 0.;

	FVector DodgeWay = FVector::ZeroVector;
	double DodgeUntil = 0.;
	FVector LastPlace = FVector::ZeroVector;
	double NextStuck = 0.;
	int32 Stuck = 0;
	double SlipUntil = 0.;
	FVector SlipWay = FVector::ZeroVector;
	double NextSprint = 0.;
	double HoldSprintUntil = 0.;
};
