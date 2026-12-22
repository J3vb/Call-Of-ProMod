#include "Movement/MatchMotion.h"

namespace MatchMotion
{
	static double HeavyFactor(float Heavy)
	{
		constexpr double Peak = 2.5;
		constexpr double Fade = 1.7;
		return Heavy <= 0.f ? 1. : FMath::Min(Peak, 1. + (Peak - 1.) * Heavy / Fade);
	}

	static FVector Accelerate(const FVector& Velocity, const FVector& Wish, double Rate, double DeltaTime)
	{
		const double Target = Wish.Size2D();
		if (Target < UE_SMALL_NUMBER) return Velocity;
		const FVector Direction = Wish.GetSafeNormal2D();
		const double Room = Target - FVector::DotProduct(Velocity, Direction);
		if (Room <= 0.) return Velocity;
		return Velocity + Direction * FMath::Min(Room, Rate * FMath::Max(Target, StopSpeed) * DeltaTime);
	}

	double Speed(const FVector& Input, const FVector& Forward, EStance Stance, bool bSprint)
	{
		constexpr double Scales[] = { 1., .65, .15 };
		const FVector Ahead = Forward.GetSafeNormal2D();
		const double Front = FVector::DotProduct(Input, Ahead);
		const double Side = FMath::Abs(FVector::DotProduct(Input, FVector(-Ahead.Y, Ahead.X, 0.)));
		const double Longest = FMath::Max(FMath::Abs(Front), Side);
		// Both keys of a diagonal count in full. The faster of the two sets the speed.
		const double Direction = Longest < UE_SMALL_NUMBER ? 1. : FMath::Max(FMath::Abs(Front) * (Front < 0. ? BackScale : 1.),
			Side * (bSprint ? SprintStrafeScale : StrafeScale)) / Longest;
		return WalkSpeed * Scales[int32(Stance)] * Direction * (bSprint && Stance == EStance::Stand ? SprintScale : 1.);
	}

	FVector GroundStep(const FVector& Velocity, const FVector& Wish, EStance Stance, float Heavy, double DeltaTime)
	{
		constexpr double Rates[] = { 9., 12., 19. };
		if (DeltaTime <= 0.) return Velocity;
		const double Pace = Velocity.Size2D();
		FVector Next = Velocity;
		if (Pace > 0.)
		{
			const double Drop = FMath::Max(Pace, StopSpeed) * Friction * HeavyFactor(Heavy) * DeltaTime;
			const double Keep = FMath::Max(0., Pace - Drop) / Pace;
			Next = FVector(Velocity.X * Keep, Velocity.Y * Keep, Velocity.Z);
		}
		return Accelerate(Next, Wish, Rates[int32(Stance)], DeltaTime);
	}

	FVector AirStep(const FVector& Velocity, const FVector& Wish, double DeltaTime)
	{
		return DeltaTime <= 0. ? Velocity : Accelerate(Velocity, Wish, AirAcceleration, DeltaTime);
	}

	double JumpSpeed(float Heavy)
	{
		return FMath::Sqrt(2. * Gravity * JumpHeight / HeavyFactor(Heavy));
	}

	FVector Land(FStamina& Stamina, const FVector& Velocity)
	{
		if (!Stamina.bJumped) return Velocity;
		Stamina.bJumped = false;
		Stamina.Heavy = HeavySeconds;
		return FVector(Velocity.X * LandingScale, Velocity.Y * LandingScale, Velocity.Z);
	}

	void Advance(FStamina& Stamina, bool bWanted, bool bAllowed, bool bGrounded, float DeltaTime)
	{
		Stamina.Heavy = FMath::Max(0.f, Stamina.Heavy - DeltaTime);
		if (!bWanted) Stamina.bSpent = false;
		if (!bWanted || !bAllowed) Stamina.bSprinting = false;
		else if (Stamina.bSprinting)
		{
			Stamina.Breath -= DeltaTime;
			if (Stamina.Breath <= 0.f)
			{
				Stamina.Breath = 0.f;
				Stamina.bSprinting = false;
				Stamina.bSpent = true;
			}
			return;
		}
		else if (bGrounded && !Stamina.bSpent)
		{
			Stamina.bSprinting = Stamina.Breath >= SprintMinimum;
			Stamina.bSpent = !Stamina.bSprinting;
			if (Stamina.bSprinting) return;
		}
		Stamina.Breath = FMath::Min(SprintSeconds, Stamina.Breath + DeltaTime);
	}
}
