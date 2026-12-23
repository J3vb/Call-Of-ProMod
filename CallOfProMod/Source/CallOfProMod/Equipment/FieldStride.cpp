#include "Equipment/FieldStride.h"

#include "CallOfProModCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Movement/ClassicMovementComponent.h"

FFieldGait FFieldGait::Of(const ACallOfProModCharacter& Character)
{
	const auto& Move = *Character.GetClassicMovement();
	FFieldGait Gait;
	Gait.Velocity = Character.GetVelocity();
	Gait.Height = Character.GetActorLocation().Z - Character.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	Gait.Lean = Move.GetLeanDirection();
	Gait.bSprint = Move.IsSprinting();
	if (Move.IsMantling())
	{
		Gait.Mode = EMode::Mantle;
		Gait.Edge = Move.GetMantleEdge();
		Gait.bOver = Move.IsMantlingOver();
	}
	else if (Move.IsClimbing()) Gait.Mode = EMode::Climb;
	else if (Move.IsFalling()) Gait.Mode = EMode::Air;
	else if (Move.IsProne()) Gait.Mode = EMode::Prone;
	else if (Character.bIsCrouched) Gait.Mode = EMode::Crouch;
	return Gait;
}

namespace FieldStride
{
	namespace
	{
		struct FWay
		{
			const TCHAR* Walk;
			const TCHAR* Crouch;
			double Length;
		};

		// Clockwise from forward in steps of 45 degrees.
		constexpr FWay Ways[] = {
			{ TEXT("Walk"), TEXT("CrouchF"), 490. * 20. / 30. },
			{ TEXT("WalkFR"), TEXT("CrouchFR"), 310. },
			{ TEXT("WalkR"), TEXT("CrouchR"), 262. },
			{ TEXT("WalkBR"), TEXT("CrouchBR"), 240. },
			{ TEXT("WalkB"), TEXT("CrouchB"), 232. },
			{ TEXT("WalkBL"), TEXT("CrouchBL"), 240. },
			{ TEXT("WalkL"), TEXT("CrouchL"), 262. },
			{ TEXT("WalkFL"), TEXT("CrouchFL"), 310. }
		};
		constexpr const TCHAR* Crawls[] = { TEXT("CrawlF"), TEXT("CrawlR"), TEXT("CrawlB"), TEXT("CrawlL") };
		constexpr const TCHAR* Falls[] = {
			TEXT("FallBack"), TEXT("FallFront"), TEXT("FallLeft"), TEXT("FallRight"), TEXT("FallProne")
		};
		constexpr double CrouchLength = 188.;
		constexpr double CrawlLength = 84.;
		constexpr double DashLength = 695. * 16. / 30.;
		// The body stands this far above the ground at the foot of the ladder.
		constexpr double ClimbBase = 2.15;
		constexpr double MantleRise = .6;
		constexpr double MantleHeight = 145.;
		constexpr double MantleAcross = 75.;
		constexpr double VaultAcross = 95.;
	}

	FLoop Pick(FFieldGait::EMode Mode, bool bSprint, double Forward, double Right)
	{
		using EMode = FFieldGait::EMode;
		FLoop Loop;
		if (FMath::Square(Forward) + FMath::Square(Right) < FMath::Square(StandStill)) return Loop;
		const double Angle = FMath::RadiansToDegrees(FMath::Atan2(Right, Forward));
		if (Mode == EMode::Stand && bSprint)
		{
			Loop.Clip = TEXT("Dash");
			Loop.Length = DashLength;
			Loop.Turn = FMath::Clamp(Angle, -50., 50.);
		}
		else if (Mode == EMode::Stand || Mode == EMode::Crouch)
		{
			const int32 Way = FMath::RoundToInt32(Angle / 45.);
			const FWay& Row = Ways[(Way + 8) % 8];
			Loop.Clip = Mode == EMode::Stand ? Row.Walk : Row.Crouch;
			Loop.Length = Mode == EMode::Stand ? Row.Length : CrouchLength;
			Loop.Turn = Angle - 45. * Way;
		}
		else if (Mode == EMode::Prone)
		{
			// A lying body cannot turn its legs under the chest. Take the nearest of four ways.
			Loop.Clip = Crawls[(FMath::RoundToInt32(Angle / 90.) + 4) % 4];
			Loop.Length = CrawlLength;
		}
		return Loop;
	}

	double ClimbPhase(double Height)
	{
		return FMath::Frac((Height - ClimbBase) / (2. * Rung));
	}

	double MantlePhase(double Left, double Across, bool bOver)
	{
		if (Left > 0.) return MantleRise * (1. - FMath::Min(1., Left / MantleHeight));
		return MantleRise + (1. - MantleRise) * FMath::Min(1., Across / (bOver ? VaultAcross : MantleAcross));
	}

	FName Fall(FFieldGait::EMode Mode, double WoundYaw, double Forward)
	{
		if (Mode == FFieldGait::EMode::Prone) return Falls[4];
		const double Side = FRotator::NormalizeAxis(WoundYaw);
		if (FMath::Abs(Side) > 120.) return Falls[1];
		// A shot from the right pushes the body to the left.
		if (FMath::Abs(Side) > 60.) return Side > 0. ? Falls[2] : Falls[3];
		return Forward > 350. ? Falls[1] : Falls[0];
	}

	TArray<FName> Clips()
	{
		TArray<FName> Names;
		for (const FWay& Way : Ways)
		{
			Names.AddUnique(Way.Walk);
			Names.AddUnique(Way.Crouch);
		}
		for (const TCHAR* Name : Crawls) Names.Add(Name);
		for (const TCHAR* Name : Falls) Names.Add(Name);
		Names.Add(TEXT("Dash"));
		Names.Add(TEXT("Climb"));
		Names.Add(TEXT("Mantle"));
		Names.Add(TEXT("Vault"));
		Names.Add(TEXT("Kneel"));
		return Names;
	}
}

void FFieldBodyState::Plant(double Yaw, double InTurn, bool bStill, double DeltaSeconds)
{
	constexpr double Reach = 35.; // Degrees the hips turn away from the boots before a step.
	constexpr double StepSeconds = .36;
	Turn = FMath::FInterpTo(Turn, InTurn, DeltaSeconds, 14.);
	if (!bStill)
	{
		for (int32 I = 0; I < 2; ++I)
		{
			Boots[I] = Yaw + Turn;
			Lift[I] = 0.;
		}
		Step = 1.;
		Rest = 0.;
		return;
	}
	auto Behind = [&](int32 I) { return FRotator::NormalizeAxis(Boots[I] - Yaw); };
	Rest += DeltaSeconds;
	if (Step >= 1.)
	{
		const double Lag = FMath::Max(FMath::Abs(Behind(0)), FMath::Abs(Behind(1)));
		// Close a small angle only after the view has settled.
		if (Lag > Reach || (Lag > 9. && Rest > .8))
		{
			Step = 0.;
			for (int32 I = 0; I < 2; ++I) StepFrom[I] = Boots[I];
		}
	}
	if (Step < 1.)
	{
		Step = FMath::Min(1., Step + DeltaSeconds / StepSeconds);
		Rest = 0.;
		// The boot on the side of the turn goes first.
		const int32 First = FRotator::NormalizeAxis(Yaw - StepFrom[0]) > 0. ? 1 : 0;
		for (int32 I = 0; I < 2; ++I)
		{
			const double Alpha = I == First ? FMath::SmoothStep(0., .55, Step) : FMath::SmoothStep(.45, 1., Step);
			Boots[I] = StepFrom[I] + FRotator::NormalizeAxis(Yaw - StepFrom[I]) * Alpha;
			Lift[I] = 5. * FMath::Sin(UE_DOUBLE_PI * Alpha);
		}
	}
	// A quick spin drags the boots along instead of crossing the legs.
	for (int32 I = 0; I < 2; ++I) Boots[I] = Yaw + FMath::Clamp(Behind(I), -Reach - 15., Reach + 15.);
}
