#include "Bots/ProModBot.h"

#include "Bots/BotMap.h"
#include "CallOfProModCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Equipment/FieldArsenal.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/FieldGrenadeComponent.h"
#include "Equipment/FieldHealthComponent.h"
#include "Equipment/FieldMelee.h"
#include "Equipment/FieldSmoke.h"
#include "Match/SearchDestroyCombat.h"
#include "Match/SearchDestroyGameMode.h"
#include "Match/SearchDestroyState.h"
#include "Movement/ClassicMovementComponent.h"

using ProMod::EMatchPhase;
using ProMod::ETeam;

namespace BotSkill
{
	struct FSkill
	{
		float Reaction; // Seconds before the first shot at a new enemy.
		float TurnSpeed; // Degrees per second.
		float Error; // Degrees that the aim wanders at first sight.
		float Settle; // Seconds until most of that is gone.
		float HalfView; // Degrees to each side.
		float Pause; // Seconds between bursts.
		float Hearing; // Centimetres.
	};

	static const FSkill& Of(int32 Level)
	{
		static constexpr FSkill Table[AProModBot::Levels] = {
			{ .65f, 220.f, 4.2f, 1.6f, 50.f, .75f, 2200.f },
			{ .38f, 360.f, 2.6f, .95f, 58.f, .45f, 3200.f },
			{ .22f, 560.f, 1.4f, .55f, 65.f, .28f, 4200.f }
		};
		return Table[FMath::Clamp(Level, 1, AProModBot::Levels) - 1];
	}

	constexpr double SightRange = 9000.;
	constexpr double ReportSeconds = 6.;
	constexpr float PawnHeight = 96.f;

	static FVector Feet(const ACallOfProModCharacter& Body)
	{
		return Body.GetActorLocation() - FVector(0, 0, Body.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	}

	static double Angle(const FVector& A, const FVector& B)
	{
		return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(A, B), -1., 1.)));
	}

	/** Weapons of the faction for the standard rules. A missing model leaves the choice to the others. */
	static int32 StandardWeapon(uint8 Faction, FRandomStream& Dice)
	{
		using namespace FieldWeapon;
		static constexpr int32 Lists[FieldFaction::Count][4] = {
			{ Kestrel, Heron, Swift, Kestrel }, // Marines
			{ Falcon, Shrike, Falcon, Shrike }, // OpFor
			{ Ibis, Petrel, Swift, Kestrel }, // Raven
			{ Falcon, Shrike, Egret, Falcon }, // Taiga
			{ Magpie, Rook, Tern, Pipit }, // Rangers
			{ Sparrow, Raven, Goshawk, Sparrow }, // Germans
			{ Starling, Rook, Starling, Crane }, // British
			{ Bittern, Dunlin, Curlew, Bittern } // Soviets
		};
		TArray<int32, TInlineAllocator<4>> Ready;
		if (Faction < FieldFaction::Count)
		{
			for (const int32 Slot : Lists[Faction])
			{
				if (FieldArsenal::HasModel(Slot)) Ready.Add(Slot);
			}
		}
		return Ready.IsEmpty() ? int32(Kestrel) : Ready[Dice.RandHelper(Ready.Num())];
	}
}

AProModBot::AProModBot()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
}

void AProModBot::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	if (IsValid(this) && GetNetMode() != NM_Client) InitPlayerState();
}

void AProModBot::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	// A removed body leaves its controller inactive.
	ChangeState(NAME_Playing);
}

void AProModBot::Setup(const TSharedPtr<FBotMap>& InMap, int32 InLevel)
{
	Map = InMap;
	Level = FMath::Clamp(InLevel, 1, Levels);
	Dice.GenerateNewSeed();
}

void AProModBot::ChooseArms(ASearchDestroyGameMode& Mode)
{
	auto* Me = GetPlayerState<ASearchDestroyPlayerState>();
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	if (!Me || !State) return;
	if (State->bProMod)
	{
		// The limited classes stay free for players.
		constexpr uint8 Assault = 0;
		const auto Rifles = FieldArsenal::Primaries(Assault);
		const auto Pistols = FieldArsenal::Sidearms();
		if (!Rifles.IsEmpty() && !Pistols.IsEmpty())
		{
			Mode.SelectArms(*Me, Assault, uint8(Rifles[Dice.RandHelper(Rifles.Num())]), uint8(Pistols[Dice.RandHelper(Pistols.Num())]));
		}
		Mode.SelectClass(Me, Assault);
		return;
	}
	Me->NextOutfit = State->HasTeams() ? uint8(!Me->IsBlue()) : uint8(Dice.RandHelper(2));
	Me->NextWeapon = uint8(BotSkill::StandardWeapon(FieldFaction::Side(State->Pairing, Me->NextOutfit == 0), Dice));
}

void AProModBot::BeginLife(ACallOfProModCharacter& Body)
{
	const double Now = GetWorld()->GetTimeSeconds();
	Life = &Body;
	for (FContact& Contact : Contacts) Contact = FContact();
	Plan = FPlan();
	bPlanned = bArrived = bOffRoute = bRotated = false;
	bTrigger = bAims = bPrimaryDry = false;
	Route.Reset();
	Corner = Stuck = 0;
	Post = INDEX_NONE;
	Heading = FVector::ZeroVector;
	bBlocked = false;
	GatherUntil = 0.;
	LastFloor = FVector::ZeroVector;
	Taste = uint32(Dice.RandRange(1, 1'000'000));
	NextThink = NextLook = Now + Dice.FRandRange(0.f, .2f);
	RestUntil = NextUse = NextRotation = AlertUntil = NextSweep = ErrorAt = 0.;
	ReleaseAt = NextPress = NextTap = DodgeUntil = SlipUntil = NextSprint = HoldSprintUntil = 0.;
	Error = NextError = FVector2D::ZeroVector;
	Climb = SweepYaw = 0.f;
	WatchYaw = float(Body.GetActorRotation().Yaw);
	LastPlace = Body.GetActorLocation();
	NextStuck = Now + 1.;
	const auto* Health = Body.FindComponentByClass<UFieldHealthComponent>();
	LastHealth = Health ? Health->GetHealth() : 0.f;
	const auto* Gun = Body.FindComponentByClass<USearchDestroyCombat>();
	LastAmmo = Gun ? Gun->GetAmmo() : 0;
}

void AProModBot::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	auto* Body = Cast<ACallOfProModCharacter>(GetPawn());
	auto* Mode = GetWorld()->GetAuthGameMode<ASearchDestroyGameMode>();
	const auto* State = GetWorld()->GetGameState<ASearchDestroyGameState>();
	const auto* Me = GetPlayerState<ASearchDestroyPlayerState>();
	auto* Gun = Body ? Body->FindComponentByClass<USearchDestroyCombat>() : nullptr;
	if (!Gun || !Mode || !State || !Me || !Me->Slot || Me->Slot > uint32(UE_ARRAY_COUNT(Contacts)) || !Map)
	{
		Life.Reset();
		return;
	}
	if (Life != Body) BeginLife(*Body);
	const FView V{ *Body, *Gun, *Mode, *State, *Me, GetWorld()->GetTimeSeconds(), DeltaSeconds };
	const auto Phase = State->Snapshot().Phase;
	if (!ProMod::IsFighting(Phase))
	{
		Rest(V);
		return;
	}

	if (V.Now >= NextLook)
	{
		Look(V);
		NextLook = V.Now + .1;
	}
	const bool bKnife = State->IsKnifeRound();
	const int32 Target = ChooseTarget(V);
	const auto* Enemy = Target == INDEX_NONE ? nullptr : Contacts[Target].Body.Get();
	if (!Enemy && bOffRoute) bPlanned = bOffRoute = false;
	if (V.Now >= NextThink)
	{
		NextThink = V.Now + Dice.FRandRange(.25f, .4f);
		if (bPlanned && !bArrived && Corner > 0 && Route.IsValidIndex(Corner))
		{
			// Somebody pushed it off the route, so the way ahead may be blocked.
			const FVector Floor = BotSkill::Feet(*Body);
			const FVector Leg = (Route[Corner] - Route[Corner - 1]).GetSafeNormal2D();
			const double Beside = FMath::Abs(FVector::CrossProduct(Leg, Floor - Route[Corner - 1]).Z);
			if (Beside > 40. && !Map->IsStraight(Map->Nearest(Floor), Map->Nearest(Route[Corner], 60.f))) bPlanned = false;
		}
		const FPlan Next = MakePlan(V);
		if (bPlanned && Plan.IsSame(Next))
		{
			Plan.bUrgent = Next.bUrgent;
			Plan.bGather = Next.bGather;
		}
		else if (!Enemy || bKnife || Next.bUrgent) StartPlan(V, Next);
	}

	const bool bUsing = UseObjective(V, Enemy != nullptr);
	FVector Way = FVector::ZeroVector;
	if (!bUsing)
	{
		const bool bFights = Enemy && !Plan.bUrgent;
		Way = !bFights ? Walk(V) : bKnife ? Charge(V, *Enemy) : Dodge(V, Enemy->GetActorLocation());
	}

	FRotator Wanted = GetControlRotation();
	Wanted.Pitch = 0.;
	Wanted.Roll = 0.;
	FVector Point = FVector::ZeroVector;
	double Distance = 0.;
	FVector Sign;
	double SignAt = 0.;
	const bool bSign = FindSign(V, 3.5, Sign, SignAt);
	const FVector Eye = Body->GetPawnViewLocation();
	if (Enemy)
	{
		const double Half = Enemy->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		Point = Enemy->GetActorLocation() + FVector(0, 0, .3 * Half);
		Distance = FVector::Dist(Eye, Point);
		Wanted = (Point - Eye).Rotation();
		Wanted.Yaw += Error.X;
		Wanted.Pitch += Error.Y + Climb;
	}
	else if (V.Now < AlertUntil) Wanted.Yaw = AlertYaw;
	else if (bSign && FVector::DistSquared2D(Sign, Eye) > FMath::Square(100.))
	{
		Wanted = (Sign + FVector(0, 0, 40) - Eye).Rotation();
	}
	else if (!Way.IsNearlyZero())
	{
		// Look around the next corner instead of at it.
		FVector Ahead = Body->GetActorLocation() + Way * 300.;
		if (Route.IsValidIndex(Corner))
		{
			const bool bClose = FVector::DistSquared2D(Route[Corner], Eye) < FMath::Square(220.);
			Ahead = Route[bClose && Route.IsValidIndex(Corner + 1) ? Corner + 1 : Corner];
		}
		if (FVector::DistSquared2D(Ahead, Eye) > FMath::Square(60.)) Wanted.Yaw = (Ahead - Eye).Rotation().Yaw;
	}
	else
	{
		if (V.Now >= NextSweep)
		{
			NextSweep = V.Now + Dice.FRandRange(1.5f, 4.f);
			SweepYaw = Dice.FRandRange(-32.f, 32.f);
		}
		Wanted.Yaw = WatchYaw + SweepYaw;
	}
	Turn(V, Wanted);

	if (bKnife)
	{
		Move(V, Way, !Enemy || Distance > 450.);
		Stab(V, Enemy != nullptr, Point);
		return;
	}
	const bool bQuiet = !Enemy && !bSign && V.Now >= AlertUntil;
	Move(V, Way, bQuiet && !Way.IsNearlyZero() && Route.Num() - Corner > 0 &&
		FVector::DistSquared2D(Route.Last(), Body->GetActorLocation()) > FMath::Square(600.));
	Shoot(V, Enemy && !Me->bHolding, Point);
	KeepWeapon(V, Enemy != nullptr, Distance);
}

void AProModBot::Rest(const FView& V)
{
	// Before a round goes live and after it ends.
	Press(V, false);
	AimDown(V, false);
	V.Body.GetClassicMovement()->SetSprintHeld(false);
	NextLook = V.Now;
	Heading = FVector::ZeroVector;
	LastPlace = V.Body.GetActorLocation();
	NextStuck = V.Now + 1.;
}

bool AProModBot::IsEnemy(const FView& V, const ASearchDestroyPlayerState& Other) const
{
	return &Other != &V.Me && (V.State.Mode == EFieldMode::FreeForAll || Other.IsBlue() != V.Me.IsBlue());
}

void AProModBot::Hear(const FView& V, FContact& Contact, const ACallOfProModCharacter& Enemy)
{
	const auto* Gun = Enemy.FindComponentByClass<USearchDestroyCombat>();
	if (!Gun) return;
	const bool bShot = Contact.Weapon == Gun->GetWeaponIndex() && Gun->GetAmmo() < Contact.Ammo;
	Contact.Weapon = Gun->GetWeaponIndex();
	Contact.Ammo = Gun->GetAmmo();
	const double Distance = FVector::Dist(Enemy.GetActorLocation(), V.Body.GetActorLocation());
	if (!bShot || Contact.bVisible || Distance > BotSkill::Of(Level).Hearing) return;
	// A direction and a rough distance, no more.
	const double Miss = Distance * .15;
	Contact.Place = Enemy.GetActorLocation() + FVector(Dice.FRandRange(-1.f, 1.f), Dice.FRandRange(-1.f, 1.f), 0.) * Miss;
	Contact.KnownAt = V.Now;
}

void AProModBot::Look(const FView& V)
{
	const auto& Skill = BotSkill::Of(Level);
	const FVector Eye = V.Body.GetPawnViewLocation();
	const FVector Facing = GetControlRotation().Vector();
	const auto* Kit = V.Body.FindComponentByClass<UFieldGrenadeComponent>();
	const bool bBlind = Kit && Kit->GetFlashAlpha() > .35f;
	const auto View = V.State.Snapshot();
	for (const APlayerState* Entry : V.State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Entry);
		if (!IsValid(Other) || !Other->Slot || Other->Slot > uint32(UE_ARRAY_COUNT(Contacts))) continue;
		FContact& Contact = Contacts[Other->Slot - 1];
		auto* Enemy = Cast<ACallOfProModCharacter>(Other->GetPawn());
		if (!IsValid(Enemy) || !IsEnemy(V, *Other) || !View.Players[Other->Slot - 1].bAlive)
		{
			Contact = FContact();
			continue;
		}
		if (Contact.Body != Enemy)
		{
			Contact = FContact();
			Contact.Body = Enemy;
		}
		const FVector Center = Enemy->GetActorLocation();
		const FVector Way = Center - Eye;
		const double Distance = Way.Size();
		bool bSeen = !bBlind && Distance < BotSkill::SightRange &&
			(Distance < 200. || BotSkill::Angle(Facing, Way.GetSafeNormal()) < Skill.HalfView * (Contact.bVisible ? 1.3 : 1.));
		if (bSeen)
		{
			FCollisionQueryParams Query(SCENE_QUERY_STAT(BotSight), false, &V.Body);
			Query.AddIgnoredActor(Enemy);
			const FVector Head = Enemy->GetPawnViewLocation();
			const bool bChest = !GetWorld()->LineTraceTestByChannel(Eye, Center + FVector(0, 0, 20), ECC_Visibility, Query);
			bSeen = (bChest || !GetWorld()->LineTraceTestByChannel(Eye, Head, ECC_Visibility, Query)) &&
				!FieldSmoke::Hides(*GetWorld(), Eye, Center);
		}
		if (bSeen)
		{
			// A short glimpse of cover does not make an enemy new again.
			if (!Contact.bVisible && V.Now - Contact.SeenAt > 1.) Contact.Since = V.Now;
			Contact.SeenAt = Contact.KnownAt = V.Now;
			Contact.Place = Center;
			if (V.State.HasTeams())
			{
				auto& Report = Map->Reports[V.Me.IsBlue() ? 0 : 1][Other->Slot - 1];
				Report.Place = Center;
				Report.At = V.Now;
			}
		}
		Contact.bVisible = bSeen;
		Hear(V, Contact, *Enemy);
	}

	const auto* Health = V.Body.FindComponentByClass<UFieldHealthComponent>();
	const float Left = Health ? Health->GetHealth() : 0.f;
	if (Health && Left < LastHealth && Health->GetDamageAge() < .5f)
	{
		AlertYaw = Health->GetDamageYaw();
		AlertUntil = V.Now + 1.5;
	}
	LastHealth = Left;
}

bool AProModBot::FindSign(const FView& V, double MaxAge, FVector& Place, double& At) const
{
	const auto View = V.State.Snapshot();
	double Newest = V.Now - MaxAge;
	bool bFound = false;
	for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Contacts)); ++I)
	{
		if (!View.Players[I].bAlive) continue;
		if (Contacts[I].KnownAt > Newest)
		{
			Newest = Contacts[I].KnownAt;
			Place = Contacts[I].Place;
			bFound = true;
		}
		if (!V.State.HasTeams() || (I < int32(ProMod::PlayersPerTeam)) == V.Me.IsBlue()) continue;
		const auto& Report = Map->Reports[V.Me.IsBlue() ? 0 : 1][I];
		// News of a teammate matters nearby only.
		if (Report.At > Newest && FVector::DistSquared(Report.Place, V.Body.GetActorLocation()) < FMath::Square(3000.))
		{
			Newest = Report.At;
			Place = Report.Place;
			bFound = true;
		}
	}
	At = Newest;
	return bFound;
}

int32 AProModBot::ChooseTarget(const FView& V) const
{
	const auto& Skill = BotSkill::Of(Level);
	int32 Best = INDEX_NONE;
	double BestDistance = BotSkill::SightRange;
	for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Contacts)); ++I)
	{
		const FContact& Contact = Contacts[I];
		if (!Contact.bVisible || !Contact.Body.IsValid() || !Contact.Body->GetActorEnableCollision()) continue;
		const double Distance = FVector::Dist(Contact.Body->GetActorLocation(), V.Body.GetActorLocation());
		// Far away takes longer to notice.
		if (V.Now - Contact.Since < Skill.Reaction * (1. + Distance / 5000.) || Distance >= BestDistance) continue;
		Best = I;
		BestDistance = Distance;
	}
	return Best;
}

bool AProModBot::IsNearest(const FView& V, const FVector& Place, bool bYieldToPlayers) const
{
	const auto View = V.State.Snapshot();
	const double Own = FVector::DistSquared2D(V.Body.GetActorLocation(), Place);
	for (const APlayerState* Entry : V.State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Entry);
		if (!IsValid(Other) || Other == &V.Me || !Other->Slot || Other->Slot > View.Players.size() ||
			Other->IsBlue() != V.Me.IsBlue() || !View.Players[Other->Slot - 1].bAlive || !Other->GetPawn()) continue;
		if (!Other->IsABot() && !bYieldToPlayers) continue;
		const double Theirs = FVector::DistSquared2D(Other->GetPawn()->GetActorLocation(), Place);
		if (Theirs < Own || (Theirs == Own && Other->Slot < V.Me.Slot)) return false;
	}
	return true;
}

AProModBot::FPlan AProModBot::PlanObjective(const FView& V)
{
	const auto View = V.State.Snapshot();
	const bool bAttack = V.Me.IsBlue() == (View.Attackers == ETeam::Blue);
	const auto Guard = [](const FVector& Place, float Inner, float Outer)
	{
		FPlan Result;
		Result.Job = EJob::Guard;
		Result.Place = Place;
		Result.Inner = Inner;
		Result.Outer = Outer;
		return Result;
	};
	const auto Work = [](EJob Job, const FVector& Place, bool bUrgent)
	{
		FPlan Result;
		Result.Job = Job;
		Result.Place = Place;
		Result.bUrgent = bUrgent;
		return Result;
	};
	if (View.Phase == EMatchPhase::Planted)
	{
		const FVector Case = V.State.CaseLocation;
		if (bAttack)
		{
			if (IsWorkedOn(V, 2000.)) return Guard(Case, 0.f, 350.f);
			return View.RemainingMs < 6'000 ? Guard(Case, 1800.f, 3200.f) : Guard(Case, 250.f, 1100.f);
		}
		// Too few left, or too late to defuse. A run takes about three milliseconds for each centimetre, corners included.
		const double Run = 3. * FVector::Dist2D(V.Body.GetActorLocation(), Case);
		if (!V.Me.bHolding && !IsWorkedOn(V, BotSkill::SightRange) &&
			(View.RemainingMs < ProMod::FMatchRules::DefuseMs + Run || (Map->GivesUp(View.Round) && IsHopeless(V))))
		{
			return Guard(Case, 1800.f, 3200.f);
		}
		FPlan Retake = V.Me.bHolding || IsNearest(V, Case, false) ? Work(EJob::Use, Case, View.RemainingMs < 13'000) : Guard(Case, 200.f, 700.f);
		Retake.bGather = View.RemainingMs > 25'000;
		return Retake;
	}

	const FVector Sites[] = { V.State.SiteA, V.State.SiteB };
	if (bAttack)
	{
		const FVector Goal = Sites[Map->AttacksB(View.Round) ? 1 : 0];
		// One by one nobody gets through to a site beside the start of the defenders.
		const bool bGather = View.RemainingMs > 40'000 && FVector::DistSquared2D(Goal, V.Mode.GetBase(false)) < FMath::Square(3000.);
		if (V.Me.bCarrier)
		{
			FPlan Plant = Work(EJob::Use, Goal, View.RemainingMs < 15'000);
			Plant.bGather = bGather;
			return Plant;
		}
		if (V.State.bDropped)
		{
			// A player close to the case gets the first chance.
			const bool bYield = View.RemainingMs > ProMod::FMatchRules::RoundMs - 12'000;
			if (IsNearest(V, V.State.CaseLocation, bYield)) return Work(EJob::Fetch, V.State.CaseLocation, false);
		}
		// Go along with a player who takes the case to the other site.
		for (const APlayerState* Entry : V.State.PlayerArray)
		{
			const auto* Other = Cast<ASearchDestroyPlayerState>(Entry);
			if (!IsValid(Other) || Other->IsABot() || !Other->bCarrier || !Other->GetPawn()) continue;
			const FVector At = Other->GetPawn()->GetActorLocation();
			const int32 Closest = FVector::DistSquared2D(At, Sites[0]) < FVector::DistSquared2D(At, Sites[1]) ? 0 : 1;
			if (FVector::DistSquared2D(At, Sites[Closest]) < FMath::Square(3500.)) return Guard(Sites[Closest], 200.f, 900.f);
		}
		FPlan Along = Guard(Goal, 200.f, 900.f);
		Along.bGather = bGather;
		return Along;
	}

	const int32 Rank = int32(V.Me.Slot - 1) % int32(ProMod::PlayersPerTeam);
	const int32 Main = Map->ExpectsB(View.Round) ? 1 : 0;
	int32 Own = Rank % 2 == 0 ? Main : 1 - Main;
	if (V.Now >= NextRotation)
	{
		// Half of the players move over when the enemy shows up at the other site.
		const int32 Current = bRotated ? 1 - Own : Own;
		bool bSwitch = false;
		for (const auto& Report : Map->Reports[V.Me.IsBlue() ? 0 : 1])
		{
			if (V.Now - Report.At > BotSkill::ReportSeconds) continue;
			if (FVector::DistSquared2D(Report.Place, Sites[Current]) < FMath::Square(2200.))
			{
				bSwitch = false;
				break;
			}
			bSwitch |= FVector::DistSquared2D(Report.Place, Sites[1 - Current]) < FMath::Square(2200.);
		}
		if (bSwitch && Rank < 3)
		{
			bRotated = !bRotated;
			NextRotation = V.Now + 15.;
		}
	}
	if (bRotated) Own = 1 - Own;
	return Guard(Sites[Own], 250.f, 1200.f);
}

AProModBot::FPlan AProModBot::PlanRoam(const FView& V)
{
	FVector Sign;
	double At = 0.;
	FPlan Result;
	if (FindSign(V, BotSkill::ReportSeconds, Sign, At) && (!bPlanned || FVector::DistSquared2D(Sign, Plan.Place) > FMath::Square(900.)))
	{
		Result.Place = Sign - FVector(0, 0, BotSkill::PawnHeight);
		Result.Outer = 300.f;
		return Result;
	}
	if (bPlanned && Plan.Job == EJob::Roam && (!bArrived || V.Now < RestUntil)) return Plan;
	// The rest is over. The same plan again, around an enemy who stands still, still needs a new route.
	bPlanned = false;
	// Wander towards the neighbourhood of somebody, so that a small match does not turn into a long search.
	TArray<const APawn*, TInlineAllocator<10>> Others;
	for (const APlayerState* Entry : V.State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Entry);
		if (IsValid(Other) && Other->Slot && IsEnemy(V, *Other) && Other->GetPawn()) Others.Add(Other->GetPawn());
	}
	Result.Outer = 1500.f;
	Result.Place = Others.IsEmpty() ? Map->At(Dice.RandHelper(FMath::Max(1, Map->Num()))) :
		BotSkill::Feet(*CastChecked<ACallOfProModCharacter>(Others[Dice.RandHelper(Others.Num())]));
	return Result;
}

AProModBot::FPlan AProModBot::PlanKnife(const FView& V)
{
	// Go to the enemy itself instead of somewhere near it.
	FPlan Result;
	const int32 Target = ChooseTarget(V);
	if (Target != INDEX_NONE)
	{
		Result.Place = BotSkill::Feet(*Contacts[Target].Body);
		return Result;
	}
	FVector Sign;
	double At = 0.;
	if (FindSign(V, BotSkill::ReportSeconds, Sign, At))
	{
		Result.Place = Sign - FVector(0, 0, BotSkill::PawnHeight);
		if (!bPlanned || !bArrived || FVector::DistSquared2D(Result.Place, Plan.Place) > FMath::Square(300.)) return Result;
	}
	return PlanRoam(V);
}

AProModBot::FPlan AProModBot::MakePlan(const FView& V)
{
	if (V.State.IsKnifeRound()) return PlanKnife(V);
	// The warm-up has no case and no attackers.
	const bool bObjective = V.State.Mode == EFieldMode::SearchDestroy && V.State.Snapshot().Phase != EMatchPhase::WarmUp;
	return bObjective ? PlanObjective(V) : PlanRoam(V);
}

void AProModBot::StartPlan(const FView& V, const FPlan& Next)
{
	const bool bKeep = bPlanned && !bOffRoute;
	bPlanned = false;
	NextThink = V.Now + .5;
	const int32 From = Map->Nearest(BotSkill::Feet(V.Body));
	if (From == INDEX_NONE)
	{
		// A jump can end on a roof or a ladder that no route knows. Go back the same way.
		if (!Map->IsReady()) return;
		const FVector Back = LastFloor - BotSkill::Feet(V.Body);
		const bool bKnown = !LastFloor.IsZero() && Back.SizeSquared2D() > FMath::Square(50.);
		SlipWay = bKnown ? Back.GetSafeNormal2D() : FRotator(0, Dice.FRandRange(0.f, 360.f), 0).Vector();
		SlipUntil = V.Now + .6;
		return;
	}
	LastFloor = Map->At(From);
	int32 To = INDEX_NONE;
	if (Next.Outer > 0.f)
	{
		// Back to the same post after a fight.
		To = Next.Job == EJob::Guard && Post != INDEX_NONE && Plan.IsSame(Next) ? Post : ChoosePost(V, Next);
	}
	else To = Map->Nearest(Next.Place, 250.f);
	if (To == INDEX_NONE) return;
	TArray<FVector> Found;
	const auto Result = Map->Find(From, To, Taste, Found);
	if (Result == FBotMap::ESearch::Busy)
	{
		// Keep walking the old route until it is this bot's turn to search.
		bPlanned = bKeep;
		NextThink = V.Now + .02;
	}
	if (Result != FBotMap::ESearch::Found) return;
	NextThink = V.Now + Dice.FRandRange(.25f, .4f);
	bPlanned = true;
	bOffRoute = false;
	// The route is free from the middle of its first place.
	Route = MoveTemp(Found);
	Route.Insert(Map->At(From), 0);
	Corner = 0;
	bArrived = false;
	if (!Plan.IsSame(Next)) GatherUntil = 0.;
	Plan = Next;
	Post = To;
	Stuck = 0;
	NextStuck = V.Now + .8;
	LastPlace = V.Body.GetActorLocation();
}

FVector AProModBot::Walk(const FView& V)
{
	if (V.Now < SlipUntil) return SlipWay;
	if (!bPlanned || bArrived) return FVector::ZeroVector;
	const FVector At = V.Body.GetActorLocation();
	const auto IsPassed = [this, &At]
	{
		if (FVector::DistSquared2D(At, Route[Corner]) < FMath::Square(30.)) return true;
		if (!Route.IsValidIndex(Corner + 1)) return false;
		// Already on the next leg.
		const FVector Leg = Route[Corner + 1] - Route[Corner];
		const FVector Own = At - Route[Corner];
		const FVector Ahead = Leg.GetSafeNormal2D();
		const double Along = FVector::DotProduct(Own, Ahead);
		return Along > 0. && Along < Leg.Size2D() && FMath::Abs(FVector::CrossProduct(Ahead, Own).Z) < 20.;
	};
	while (Route.IsValidIndex(Corner) && IsPassed()) ++Corner;
	if (!Route.IsValidIndex(Corner))
	{
		bArrived = true;
		RestUntil = V.Now + Dice.FRandRange(.5f, 2.5f);
		if (Plan.Job == EJob::Guard)
		{
			const bool bAttack = V.Me.IsBlue() == (V.State.Snapshot().Attackers == ETeam::Blue);
			const bool bWatchesCase = bAttack && V.State.Snapshot().Phase == EMatchPhase::Planted &&
				FVector::DistSquared2D(V.State.CaseLocation, At) > FMath::Square(350.);
			WatchYaw = float(((bWatchesCase ? V.State.CaseLocation : V.Mode.GetBase(!bAttack)) - At).Rotation().Yaw);
			if (bWatchesCase) return FVector::ZeroVector;
			// Face an open direction rather than a wall.
			double Best = 0.;
			const FVector Eye = V.Body.GetPawnViewLocation();
			const float Middle = WatchYaw;
			for (int32 I = -3; I <= 3; ++I)
			{
				const float Yaw = Middle + 30.f * I;
				FHitResult Hit;
				const double Free = GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye + FRotator(0, Yaw, 0).Vector() * 3000., ECC_Visibility,
					FCollisionQueryParams(SCENE_QUERY_STAT(BotWatch), false, &V.Body)) ? Hit.Distance : 3000.;
				const double Score = Free * (1. - .12 * FMath::Abs(I));
				if (Score <= Best) continue;
				Best = Score;
				WatchYaw = Yaw;
			}
		}
		else WatchYaw = float(GetControlRotation().Yaw);
		return FVector::ZeroVector;
	}
	return WaitsForTeam(V) ? FVector::ZeroVector : (Route[Corner] - At).GetSafeNormal2D();
}

void AProModBot::VisitMates(const FView& V, TFunctionRef<void(const ASearchDestroyPlayerState&, const APawn&)> Visit) const
{
	if (!V.State.HasTeams()) return;
	const auto View = V.State.Snapshot();
	for (const APlayerState* Entry : V.State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Entry);
		if (!IsValid(Other) || Other == &V.Me || !Other->Slot || Other->Slot > View.Players.size() || IsEnemy(V, *Other) ||
			!View.Players[Other->Slot - 1].bAlive) continue;
		const APawn* Body = Other->GetPawn();
		if (Body && Body->GetActorEnableCollision()) Visit(*Other, *Body);
	}
}

bool AProModBot::IsHopeless(const FView& V) const
{
	int32 Mates = 1, Enemies = 0;
	const auto View = V.State.Snapshot();
	for (const APlayerState* Entry : V.State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Entry);
		if (!IsValid(Other) || Other == &V.Me || !Other->Slot || Other->Slot > View.Players.size() ||
			!View.Players[Other->Slot - 1].bAlive) continue;
		if (IsEnemy(V, *Other)) ++Enemies;
		else if (Other->IsABot()) ++Mates;
		else return false;
	}
	return Enemies >= Mates + 2;
}

bool AProModBot::IsWorkedOn(const FView& V, double Range) const
{
	for (const APlayerState* Entry : V.State.PlayerArray)
	{
		const auto* Other = Cast<ASearchDestroyPlayerState>(Entry);
		if (IsValid(Other) && Other->bHolding && Other->GetPawn() &&
			FVector::DistSquared2D(Other->GetPawn()->GetActorLocation(), V.Body.GetActorLocation()) < FMath::Square(Range)) return true;
	}
	return false;
}

bool AProModBot::WaitsForTeam(const FView& V)
{
	constexpr double Near = 1500., Far = 2600., Seconds = 7.;
	if (!Plan.bGather || V.Now < AlertUntil || (GatherUntil > 0. && V.Now >= GatherUntil)) return false;
	const double Own = FVector::Dist2D(V.Body.GetActorLocation(), Plan.Place);
	if (Own < Near || Own > Far) return false;
	bool bExpects = false;
	VisitMates(V, [&](const ASearchDestroyPlayerState&, const APawn& Mate)
	{
		bExpects |= FVector::Dist2D(Mate.GetActorLocation(), Plan.Place) > Own + 500.;
	});
	if (!bExpects) return false;
	if (GatherUntil <= 0.)
	{
		GatherUntil = V.Now + Seconds;
		WatchYaw = float((Route[Corner] - V.Body.GetActorLocation()).Rotation().Yaw);
	}
	return true;
}

int32 AProModBot::ChoosePost(const FView& V, const FPlan& Next)
{
	TArray<int32> Places;
	Map->Pick(Next.Place, Next.Inner, Next.Outer, Dice, Places);
	int32 Best = INDEX_NONE, BestScore = -1;
	for (const int32 Place : Places)
	{
		const FVector Floor = Map->At(Place);
		bool bFree = true;
		VisitMates(V, [&](const ASearchDestroyPlayerState&, const APawn& Mate)
		{
			const auto* Bot = Cast<AProModBot>(Mate.GetController());
			const FVector Theirs = Bot && Bot->bPlanned && Bot->Post != INDEX_NONE ? Map->At(Bot->Post) : Mate.GetActorLocation();
			bFree &= FVector::DistSquared2D(Theirs, Floor) > FMath::Square(150.);
		});
		// A guard needs to see what it guards. Nobody should stop in a doorway.
		const bool bSees = Next.Job != EJob::Guard || !GetWorld()->LineTraceTestByChannel(Floor + FVector(0, 0, 150),
			Next.Place + FVector(0, 0, 60), ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(BotPost), false, &V.Body));
		const int32 Score = (bSees ? 4 : 0) + (Map->IsOpen(Place) ? 2 : 0) + (bFree ? 1 : 0);
		if (Score <= BestScore) continue;
		Best = Place;
		BestScore = Score;
		if (Score == 7) break;
	}
	return Best;
}

bool AProModBot::HasRoom(const FVector& Floor, const FVector& Way) const
{
	const int32 From = Map->Nearest(Floor, 60.f), To = Map->Nearest(Floor + Way * 75., 40.f);
	return From != INDEX_NONE && To != INDEX_NONE && From != To && Map->IsStraight(From, To);
}

FVector AProModBot::GiveWay(const FView& V, const FVector& Way)
{
	const FVector At = V.Body.GetActorLocation();
	const FVector Floor = BotSkill::Feet(V.Body);
	const bool bStands = Way.IsNearlyZero();
	const auto Right = [](const FVector& Ahead) { return FVector::CrossProduct(FVector::UpVector, Ahead); };
	bBlocked = false;
	if (V.Me.bHolding) return Way;

	const ASearchDestroyPlayerState* Other = nullptr;
	FVector Gap = FVector::ZeroVector, Theirs = FVector::ZeroVector;
	double Closest = bStands ? 140. : 200.;
	VisitMates(V, [&](const ASearchDestroyPlayerState& State, const APawn& Mate)
	{
		const FVector To = Mate.GetActorLocation() - At;
		const double Distance = To.Size2D();
		if (Distance >= Closest || Distance < 1. || FMath::Abs(To.Z) > 150.) return;
		const auto* Bot = Cast<AProModBot>(Mate.GetController());
		const FVector Walks = Bot ? Bot->Heading : Mate.GetVelocity().Size2D() > 50. ? Mate.GetVelocity().GetSafeNormal2D() : FVector::ZeroVector;
		const FVector Line = bStands ? Walks : Way;
		// Only bodies on a collision course count.
		if (Line.IsNearlyZero() || FVector::DotProduct(To, Line) * (bStands ? -1. : 1.) <= 0. ||
			FMath::Abs(FVector::DotProduct(To, Right(Line))) > 72.) return;
		// Behind somebody who goes the same way there is nothing to pass.
		if (!bStands && FVector::DotProduct(Walks, Way) > .3) return;
		Closest = Distance;
		Other = &State;
		Gap = To;
		Theirs = Walks;
	});
	if (!Other) return Way;

	if (bStands)
	{
		const FVector Side = Right(Theirs) * (FVector::DotProduct(Gap, Right(Theirs)) > 0. ? -1. : 1.);
		for (const FVector& Step : { Side, -Side, Theirs })
		{
			if (!HasRoom(Floor, Step)) continue;
			// The route starts from another place now.
			if (!bArrived) bOffRoute = true;
			return Step;
		}
		return Way;
	}

	bBlocked = Closest < 110.;
	const double Lean = Closest < 120. ? 1.4 : .7;
	const FVector Side = Right(Way);
	if (Theirs.IsNearlyZero())
	{
		const FVector Free = Side * (FVector::DotProduct(Gap, Side) > 0. ? -1. : 1.);
		if (HasRoom(Floor, Free)) return (Way + Free * Lean).GetSafeNormal2D();
		return HasRoom(Floor, -Free) ? (Way - Free * Lean).GetSafeNormal2D() : Way;
	}
	// Both keep to the right. In a narrow passage one of them has to go back.
	if (HasRoom(Floor, Side)) return (Way + Side * Lean).GetSafeNormal2D();
	if (HasRoom(Floor + Gap, Right(Theirs))) return Way;
	const bool bYields = !Other->IsABot() || (Other->bCarrier != V.Me.bCarrier ? Other->bCarrier : Other->Slot < V.Me.Slot);
	return bYields && HasRoom(Floor, -Way) ? -Way : Way;
}

FVector AProModBot::Charge(const FView& V, const ACallOfProModCharacter& Enemy)
{
	if (V.Now < SlipUntil) return SlipWay;
	const FVector Gap = Enemy.GetActorLocation() - V.Body.GetActorLocation();
	const double Distance = Gap.Size2D();
	const bool bLevel = FMath::Abs(Gap.Z) < 80.;
	if (bLevel && Distance < 85.) return FVector::ZeroVector;
	if ((bLevel && Distance < 200.) || Map->IsStraight(Map->Nearest(BotSkill::Feet(V.Body)), Map->Nearest(BotSkill::Feet(Enemy))))
	{
		bOffRoute = true;
		return Gap.GetSafeNormal2D();
	}
	// The old route starts somewhere else after a straight run.
	if (bOffRoute)
	{
		bPlanned = bOffRoute = false;
		NextThink = V.Now;
	}
	return Walk(V);
}

FVector AProModBot::Dodge(const FView& V, const FVector& Enemy)
{
	if (V.Now >= DodgeUntil)
	{
		DodgeUntil = V.Now + Dice.FRandRange(.4f, 1.1f);
		DodgeWay = FVector::ZeroVector;
		const FVector Ahead = (Enemy - V.Body.GetActorLocation()).GetSafeNormal2D();
		const double Distance = FVector::Dist2D(Enemy, V.Body.GetActorLocation());
		const FVector Side = FVector::CrossProduct(FVector::UpVector, Ahead) * (Dice.FRand() < .5f ? -1. : 1.);
		// Stand still for the longer shots. Only the better bots keep moving up close.
		const bool bMove = Dice.FRand() < (Distance < 1500. ? .3f + .2f * Level : .25f);
		if (bMove)
		{
			const FVector Floor = BotSkill::Feet(V.Body);
			const int32 From = Map->Nearest(Floor);
			for (const double Sign : { 1., -1. })
			{
				const int32 To = Map->Nearest(Floor + Side * Sign * 170., 60.f);
				if (!Map->IsStraight(From, To)) continue;
				DodgeWay = Side * Sign;
				break;
			}
		}
		// The way back starts from a new place.
		bOffRoute |= !DodgeWay.IsNearlyZero();
	}
	return DodgeWay;
}

void AProModBot::Move(const FView& V, FVector Way, bool bSprint)
{
	auto& Legs = *V.Body.GetClassicMovement();
	const FVector At = V.Body.GetActorLocation();
	Heading = Way;
	Way = GiveWay(V, Way);
	if (Way.IsNearlyZero())
	{
		Legs.SetSprintHeld(false);
		NextStuck = V.Now + .8;
		LastPlace = At;
		return;
	}
	if (V.Now >= NextStuck)
	{
		NextStuck = V.Now + .8;
		const bool bStuck = FVector::DistSquared2D(At, LastPlace) < FMath::Square(40.) && V.Now >= DodgeUntil;
		LastPlace = At;
		Stuck = bStuck ? Stuck + 1 : 0;
		if (Stuck == 1)
		{
			if (!bBlocked) V.Body.Jump();
		}
		else if (Stuck > 1)
		{
			// Step aside and search another way.
			for (int32 I = 0; I < 6; ++I)
			{
				SlipWay = FRotator(0, Dice.FRandRange(0.f, 360.f), 0).Vector();
				if (HasRoom(BotSkill::Feet(V.Body), SlipWay)) break;
			}
			Post = INDEX_NONE;
			SlipUntil = V.Now + .5;
			Taste = uint32(Dice.RandRange(1, 1'000'000));
			bPlanned = false;
			NextThink = SlipUntil;
		}
	}
	else if (V.Body.bPressedJump && NextStuck - V.Now < .6) V.Body.StopJumping();

	const bool bFaces = FVector::DotProduct(V.Body.GetActorForwardVector(), Way) > .9;
	bSprint &= bFaces && V.Now >= HoldSprintUntil && !V.Gun.IsReloading() && !V.Me.bHolding;
	if (!Legs.UsesMatchMotion()) Legs.SetSprintHeld(bSprint);
	else if (bSprint && !Legs.IsSprinting() && V.Now >= NextSprint)
	{
		// One tap starts a ProMod sprint.
		NextSprint = V.Now + .6;
		Legs.SetSprintHeld(true);
		Legs.SetSprintHeld(false);
	}
	else if (!bSprint && Legs.IsSprinting()) Legs.EndSprint();
	V.Body.AddMovementInput(Way, 1.f);
}

void AProModBot::Turn(const FView& V, const FRotator& Wanted)
{
	const auto& Skill = BotSkill::Of(Level);
	const int32 Ammo = V.Gun.GetAmmo();
	if (Ammo < LastAmmo) Climb = FMath::Min(Climb + .4f, 3.f);
	LastAmmo = Ammo;
	Climb = FMath::FInterpConstantTo(Climb, 0.f, V.Dt, 4.f);
	if (V.Now >= ErrorAt)
	{
		ErrorAt = V.Now + Dice.FRandRange(.2f, .45f);
		const int32 Target = ChooseTarget(V);
		const double Watched = Target == INDEX_NONE ? 0. : V.Now - Contacts[Target].Since;
		const double Pace = Target == INDEX_NONE ? 0. : FMath::Min(1., Contacts[Target].Body->GetVelocity().Size2D() / 500.);
		const double Size = Skill.Error * (.22 + .3 * Pace + .8 * FMath::Exp(-Watched / Skill.Settle));
		NextError = FVector2D(Dice.FRandRange(-1.f, 1.f), Dice.FRandRange(-.6f, .6f)) * Size;
	}
	Error = FMath::Vector2DInterpTo(Error, NextError, V.Dt, 6.f);

	const FRotator Current = GetControlRotation();
	const FRotator Gap = (Wanted - Current).GetNormalized();
	const double Share = 1. - FMath::Exp(-14. * V.Dt);
	const double Most = Skill.TurnSpeed * V.Dt;
	FRotator Next = Current;
	Next.Yaw += FMath::Clamp(Gap.Yaw * Share, -Most, Most);
	Next.Pitch = FMath::Clamp(FRotator::NormalizeAxis(Current.Pitch) + FMath::Clamp(Gap.Pitch * Share, -Most, Most), -80., 80.);
	Next.Roll = 0.;
	SetControlRotation(Next);
	V.Body.FaceRotation(Next, V.Dt);
}

void AProModBot::Shoot(const FView& V, bool bTarget, const FVector& Point)
{
	const auto& Skill = BotSkill::Of(Level);
	const auto& Spec = FieldTuning::Spec(V.Gun.GetWeaponIndex(), V.State.bProMod);
	const FVector Eye = V.Body.GetPawnViewLocation();
	const FVector Way = Point - Eye;
	const double Distance = Way.Size();
	const FVector Facing = GetControlRotation().Vector();
	AimDown(V, bTarget && Distance > 800. && !V.Gun.IsReloading());
	bool bFire = bTarget && !V.Gun.IsReloading() && V.Gun.GetAmmo() > 0 &&
		BotSkill::Angle(Facing, Way.GetSafeNormal()) < FMath::RadiansToDegrees(FMath::Atan2(35., Distance)) + Skill.Error * .6;
	if (bFire && V.State.HasTeams())
	{
		// Never through a teammate. ProMod has friendly fire.
		for (const APlayerState* Entry : V.State.PlayerArray)
		{
			const auto* Other = Cast<ASearchDestroyPlayerState>(Entry);
			const APawn* Mate = IsValid(Other) && !IsEnemy(V, *Other) ? Other->GetPawn() : nullptr;
			if (!Mate || Mate == &V.Body || !Mate->GetActorEnableCollision()) continue;
			const FVector Gap = Mate->GetActorLocation() - Eye;
			const double Along = FVector::DotProduct(Gap, Facing);
			if (Along > 0. && Along < Distance && (Gap - Facing * Along).SizeSquared2D() < FMath::Square(55. + Along * .03)) bFire = false;
		}
	}
	if (bTrigger && (!bFire || V.Now >= ReleaseAt))
	{
		Press(V, false);
		NextPress = V.Now + Skill.Pause * Dice.FRandRange(.6f, 1.4f) * (Distance < 700. ? .35f : 1.f) *
			(Spec.bAutomatic ? 1.f : .5f);
	}
	if (!bFire || bTrigger || V.Now < NextPress) return;
	const int32 Rounds = Distance < 700. ? Dice.RandRange(6, 12) : Distance < 2000. ? Dice.RandRange(3, 6) : Dice.RandRange(2, 3);
	Press(V, true);
	ReleaseAt = V.Now + (Spec.bAutomatic ? Rounds * Spec.Interval : .06);
}

void AProModBot::Stab(const FView& V, bool bTarget, const FVector& Point)
{
	if (bTrigger)
	{
		Press(V, false);
		NextPress = V.Now + BotSkill::Of(Level).Pause * Dice.FRandRange(.3f, 1.f);
		return;
	}
	if (!bTarget || V.Now < NextPress) return;
	const FVector Way = Point - V.Body.GetPawnViewLocation();
	const double Distance = Way.Size();
	if (Distance < FieldMelee::Reach && BotSkill::Angle(GetControlRotation().Vector(), Way.GetSafeNormal()) <
		FMath::RadiansToDegrees(FMath::Atan2(25., Distance))) Press(V, true);
}

void AProModBot::KeepWeapon(const FView& V, bool bTarget, double Distance)
{
	if (V.Now < NextTap || V.Me.bHolding || V.Gun.IsReloading()) return;
	const auto& Spec = FieldTuning::Spec(V.Gun.GetWeaponIndex(), V.State.bProMod);
	const bool bSidearm = V.Gun.GetWeaponIndex() != V.Me.NextWeapon && V.Gun.GetWeaponIndex() == V.Me.NextSidearm;
	const int32 Ammo = V.Gun.GetAmmo(), Reserve = V.Gun.GetReserve();
	if (!bSidearm && !Ammo && !Reserve) bPrimaryDry = true;
	FKey Key;
	if (!bSidearm && !Ammo && (!Reserve || (bTarget && Distance < 1200. && Level > 1))) Key = EKeys::Six;
	else if (bSidearm && !bTarget && !bPrimaryDry) Key = EKeys::One;
	else if (Reserve && (!Ammo || (!bTarget && Ammo * 2 < Spec.Capacity && V.Now >= AlertUntil))) Key = EKeys::R;
	else return;
	// The weapon has to come up first.
	HoldSprintUntil = V.Now + 1.;
	if (!V.Body.GetClassicMovement()->IsSprinting()) Tap(V, Key);
}

bool AProModBot::UseObjective(const FView& V, bool bThreat)
{
	const auto View = V.State.Snapshot();
	const bool bWork = bPlanned && (Plan.Job == EJob::Use || Plan.Job == EJob::Fetch);
	if (V.Me.bHolding)
	{
		// Let go for a fight, unless the work is nearly done or the time is.
		if (bWork && (!bThreat || Plan.bUrgent || V.Me.HoldProgress() > .75f)) return true;
		V.Mode.Objective(this, View.Round, false, false);
		NextUse = V.Now + .5;
		return false;
	}
	if (!bWork || V.Now < NextUse || (bThreat && !Plan.bUrgent)) return false;
	if (!V.State.CanReach(&V.Body, Plan.Place, Plan.Job == EJob::Use && View.Phase == EMatchPhase::Live ? 190.f : 150.f)) return false;
	NextUse = V.Now + .4;
	Press(V, false);
	AimDown(V, false);
	V.Mode.Objective(this, View.Round, true, false);
	return V.Me.bHolding;
}

void AProModBot::Press(const FView& V, bool bDown)
{
	if (bTrigger == bDown) return;
	bTrigger = bDown;
	if (bDown) V.Body.GetClassicMovement()->SetSprintHeld(false);
	V.Gun.HandleInput(EKeys::LeftMouseButton, bDown ? IE_Pressed : IE_Released);
}

void AProModBot::AimDown(const FView& V, bool bDown)
{
	if (bAims == bDown) return;
	bAims = bDown;
	V.Gun.HandleInput(EKeys::RightMouseButton, bDown ? IE_Pressed : IE_Released);
}

void AProModBot::Tap(const FView& V, const FKey& Key)
{
	NextTap = V.Now + .8;
	Press(V, false);
	V.Gun.HandleInput(Key, IE_Pressed);
	V.Gun.HandleInput(Key, IE_Released);
}
