#include "Match/SearchDestroyState.h"

#include "CallOfProModCharacter.h"
#include "Camera/CameraTypes.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Equipment/FieldFaction.h"
#include "Equipment/FieldView.h"
#include "GameFramework/PlayerController.h"
#include "Match/SearchDestroyCombat.h"
#include "Movement/ClassicMovementComponent.h"
#include "Objective/ObjectiveCase.h"

using namespace ProMod;

void ASearchDestroyGameState::UpdateCasePresentation(APlayerController& Viewer)
{
	// One transient prop in this rendering world, including the listen host.
	// An operator sees the carried case on other players, never on their own camera.
	bCaseView = false;
	if (Mode != EFieldMode::SearchDestroy) return;
	const auto Phase = EMatchPhase(Status.Phase);
	const bool bArmed = Phase == EMatchPhase::Planted;
	const bool bSafe = ERoundResult(Status.Result) == ERoundResult::Defused;
	const auto* Local = Viewer.GetPlayerState<ASearchDestroyPlayerState>();
	const ACallOfProModCharacter* Carrier = nullptr;
	if (Phase == EMatchPhase::Live && !bDropped && Local && Local->VisibleCarrier)
	{
		for (const APlayerState* Other : PlayerArray)
		{
			const auto* Player = Cast<ASearchDestroyPlayerState>(Other);
			if (!Player || Player->Slot != Local->VisibleCarrier) continue;
			const auto* Candidate = Cast<ACallOfProModCharacter>(Player->GetPawn());
			// A corner can block a moving player between two server samples.
			if (CanSeeCarrier(Viewer.GetPawn(), Candidate, Local->PlacementSite)) Carrier = Candidate;
			break;
		}
	}
	const bool bDeploying = Carrier && Local->PlacementSite;
	const bool bStationary = bDropped || bDeploying || bArmed || bSafe;
	const bool bCarried = Carrier && !bStationary && Carrier != Viewer.GetPawn();
	FTransform Pose;
	UFieldPoseDriver* Body = nullptr;
	uint8 Faction = 0;
	if (bStationary)
	{
		// Before arming, only a private sight sample can disclose the site.
		const FVector Floor = bDeploying ? (Local->PlacementSite == uint8(ESite::A) ? SiteA : SiteB) : CaseLocation;
		const bool bAtB = !bDropped && Floor.Equals(SiteB, 1.);
		Pose = FTransform(FRotator(0, bAtB ? 90 : 0, 0), Floor);
	}
	else if (bCarried)
	{
		const bool bProne = Carrier->GetClassicMovement()->IsProne();
		const double Height = Carrier->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const FTransform Backpack(FRotator(bProne ? 0 : 90, 0, 0),
			bProne ? FVector(0,0,15) : FVector(-23,0,Height * .27));
		Pose = Backpack * Carrier->GetActorTransform();
		const auto* Combat = Carrier->FindComponentByClass<USearchDestroyCombat>();
		Body = Combat ? Combat->GetBody() : nullptr;
		Faction = Combat ? Combat->GetFaction() : 0;
	}
	if (!bStationary && !bCarried)
	{
		if (IsValid(CaseVisual)) CaseVisual->Destroy();
		CaseVisual = nullptr;
		return;
	}

	if (!IsValid(CaseVisual))
	{
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		CaseVisual = GetWorld()->SpawnActor<AObjectiveCase>(AObjectiveCase::StaticClass(), Pose, Params);
	}
	if (!IsValid(CaseVisual)) return;
	auto& Case = *CaseVisual->GetRootComponent();
	if (Body)
	{
		// Flat against the back of someone who stands straight. The chest takes it along from there.
		Body->Wear(Case, FieldFaction::Spec(Faction).Back.Place());
	}
	else
	{
		if (Case.GetAttachParent()) Case.DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
		if (!Case.GetComponentTransform().Equals(Pose)) CaseVisual->SetActorTransform(Pose);
	}

	bCaseView = Local && Local->bHolding && Viewer.GetPawn() &&
		((bDeploying && Local->bCarrier) || (bArmed && !Local->bCarrier));
	// Only the interacting owner receives a hold sample. Confirmation of a
	// successful plant or defuse always comes from a new server phase.
	const float Progress = bCaseView ? Local->HoldProgress() : bSafe ? 1.f : 0.f;
	CaseVisual->SetPresentation(Progress, bSafe || (bCaseView && bArmed), bArmed);
	CaseVisual->SetRemainingSeconds(bArmed ? Snapshot().RemainingMs * .001f : -1.f);
}

void ASearchDestroyGameState::ApplyCaseCamera(FMinimalViewInfo& View) const
{
	if (!bCaseView || !IsValid(CaseVisual)) return;
	const FTransform& Frame = CaseVisual->GetActorTransform();
	View.Location = Frame.TransformPosition(FVector(-54, -11, 53));
	View.Rotation = (Frame.TransformPosition(FVector(1,0,12)) - View.Location).Rotation();
	View.FOV = 74.f;
}

void ASearchDestroyGameState::EndPlay(const EEndPlayReason::Type Reason)
{
	if (IsValid(CaseVisual)) CaseVisual->Destroy();
	CaseVisual = nullptr;
	Super::EndPlay(Reason);
}
