#include "Equipment/FieldHandling.h"

#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"

namespace FieldTuning
{
	FVector Scatter(const FVector& Direction, double ConeDegrees, double Turn, double Reach)
	{
		if (ConeDegrees <= 0.) return Direction;
		FVector Right, Up;
		Direction.FindBestAxisVectors(Right, Up);
		const double Angle = Turn * 2. * UE_DOUBLE_PI;
		const double Radius = FMath::Tan(FMath::DegreesToRadians(ConeDegrees)) * Reach;
		return (Direction + (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * Radius).GetSafeNormal();
	}
}

void FFieldSpread::Tick(const FieldTuning::FSpread& Spread, double Motion, double DeltaSeconds)
{
	Heat = FMath::Clamp(Heat + (Spread.Move * FMath::Clamp(Motion, 0., 1.) - Spread.Cool) * DeltaSeconds, 0., 1.);
}

void FFieldSpread::Shot(const FieldTuning::FSpread& Spread)
{
	Heat = FMath::Min(1., Heat + Spread.Shot);
}

float FFieldSpread::Cone(const FieldTuning::FSpread& Spread, int32 Stance, float Aim) const
{
	const int32 Index = FMath::Clamp(Stance, 0, 2);
	const float Hip = FMath::Lerp(Spread.Rest[Index], Spread.Full[Index], float(Heat));
	return FMath::Lerp(Hip, Spread.Aimed, FMath::Clamp(Aim, 0.f, 1.f));
}

void FFieldRecoil::Swing(double& Angle, double& Rate, double Drag, double DeltaSeconds)
{
	constexpr double Step = .005;
	constexpr double Limit = 10.;
	constexpr double ReturnScale = .06;
	for (double Left = DeltaSeconds; Left > 1.e-9 && (Angle != 0. || Rate != 0.); Left -= Step)
	{
		const double Time = FMath::Min(Left, Step);
		if (Angle != 0.) Rate -= FMath::Sign(Angle) * Drag * Time;
		const bool bReturning = Angle * Rate < 0.;
		const double Next = Angle + Rate * Time * (bReturning ? ReturnScale : 1.);
		if (bReturning && Next * Angle <= 0.)
		{
			Angle = Rate = 0.;
			return;
		}
		Angle = FMath::Clamp(Next, -Limit, Limit);
		if (Angle != Next) Rate = 0.;
	}
}

void FFieldRecoil::Turn(APlayerController& PC, FVector2D Change)
{
	if (Change.IsZero() || !PC.PlayerCameraManager) return;
	FRotator View = PC.GetControlRotation().GetNormalized();
	const double Before = View.Pitch;
	View.Pitch = FMath::Clamp(Before + Change.X, double(PC.PlayerCameraManager->ViewPitchMin),
		double(PC.PlayerCameraManager->ViewPitchMax));
	View.Yaw += Change.Y;
	// Remember only the pitch that was really applied. Mouse input stays independent.
	Offset += FVector2D(View.Pitch - Before, Change.Y);
	PC.SetControlRotation(View);
}

void FFieldRecoil::Fire(APlayerController& PC, int32 Slot, float Aim, bool bProMod)
{
	const auto& Kick = FieldTuning::Kick(Slot, Aim > .5f);
	if (bProMod && Kick.Brake > 0.f)
	{
		Speed = FVector2D(FMath::FRandRange(Kick.UpMin, Kick.UpMax), FMath::FRandRange(Kick.RightMin, Kick.RightMax));
		Brake = Kick.Brake;
		return;
	}
	const auto& Spec = FieldTuning::Spec(Slot);
	Speed = FVector2D::ZeroVector;
	Brake = 0.;
	Recovery = Spec.bAutomatic ? 6. : 9.;
	Turn(PC, FVector2D(Spec.Rise * (1.f - Aim * .45f), 0.));
}

void FFieldRecoil::Tick(APlayerController& PC, double DeltaSeconds)
{
	FVector2D Next = Offset;
	if (Brake > 0.)
	{
		Swing(Next.X, Speed.X, Brake, DeltaSeconds);
		Swing(Next.Y, Speed.Y, Brake, DeltaSeconds);
	}
	else Next.X = FMath::Max(0., Next.X - Recovery * DeltaSeconds);
	Turn(PC, Next - Offset);
}
