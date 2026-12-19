#include "Objective/ObjectiveCase.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Objective/CasePanel.h"
#include "UObject/ConstructorHelpers.h"

namespace CaseMotion
{
	const FName Signal(TEXT("Signal"));
	const FName Display(TEXT("Display"));

	FVector KeyPosition(int32 Key)
	{
		// Cap height 1.01 cm, closed display at 6.81 cm.
		return FVector(4.65 * (1-Key/3), 4.25 + 5.0 * (Key%3), 5.7);
	}

	int32 Percentage(float Value)
	{
		// Avoid showing 52 for a 0.53f sample. Reserve 100 for the endpoint.
		return Value == 1.f ? 100 : FMath::Min(99, FMath::RoundToInt(Value*100.f));
	}

	// Trace the folded wings across the nine pads. Reverse for the second hold.
	constexpr int32 Pattern[] = {6, 1, 5, 3, 7, 2, 4};
}

AObjectiveCase::AObjectiveCase()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	auto Part = [this](FName Name, const TCHAR* Model, USceneComponent* Parent)
	{
		auto* Mesh = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		if (Parent) Mesh->SetupAttachment(Parent);
		Mesh->SetCollisionProfileName(TEXT("NoCollision"));
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->SetCanEverAffectNavigation(false);
		Mesh->SetMobility(EComponentMobility::Movable);
		const FString Path = FString::Printf(TEXT("/Game/ProMod/Objectives/Case/SM_Case%s.SM_Case%s"), Model, Model);
		ConstructorHelpers::FObjectFinder<UStaticMesh> Asset(*Path);
		Mesh->SetStaticMesh(Asset.Object);
		return Mesh;
	};

	auto* Base = Part(TEXT("Base"), TEXT("Base"), nullptr);
	SetRootComponent(Base);
	Lid = Part(TEXT("Lid"), TEXT("Lid"), Base);
	Lid->SetRelativeLocation(FVector(12,0,6.4));
	for (int32 I=0; I<9; ++I)
	{
		auto* Key = Part(*FString::Printf(TEXT("Pad%d"), I), TEXT("Key"), Base);
		Key->SetRelativeLocation(CaseMotion::KeyPosition(I));
		Key->SetRelativeRotation(FRotator(0, I%2 ? 180 : 0, 0));
		Keys.Add(Key);
	}

	Glove = Part(TEXT("Glove"), TEXT("Glove"), Base);
	IndexFinger = Part(TEXT("IndexFinger"), TEXT("Index"), Glove);
	IndexFinger->SetRelativeLocation(FVector(-7.5,0,3.8));
	Fingertip = Part(TEXT("Fingertip"), TEXT("Tip"), IndexFinger);
	Fingertip->SetRelativeLocation(FVector(4,0,-1.4));
	for (auto* Segment : {Glove.Get(), IndexFinger.Get(), Fingertip.Get()})
	{
		Segment->SetVisibility(false);
	}
}

void AObjectiveCase::BeginPlay()
{
	Super::BeginPlay();
	auto* Base = CastChecked<UStaticMeshComponent>(RootComponent);
	Lights = Base->CreateDynamicMaterialInstance(Base->GetMaterialIndex(CaseMotion::Signal));
	if (Lights) Lid->SetMaterialByName(CaseMotion::Signal, Lights);
	if (FApp::CanEverRender())
	{
		if (auto* Screen = Lid->CreateDynamicMaterialInstance(Lid->GetMaterialIndex(CaseMotion::Display)))
		{
			Panel = UTexture2D::CreateTransient(CasePanel::Width, CasePanel::Height);
			Panel->AddressX = TA_Clamp;
			Panel->AddressY = TA_Clamp;
			Panel->UpdateResource();
			Screen->SetTextureParameterValue(TEXT("Panel"), Panel);
		}
	}
	RefreshPanel();
	if (Fraction > 0.f || bActive) SetActorTickEnabled(true);
}

void AObjectiveCase::SetPresentation(float Progress, bool bDefusing, bool bArmed)
{
	const float Value = FMath::IsFinite(Progress) ? FMath::Clamp(Progress, 0.f, 1.f) : 0.f;
	const bool bChanged = CaseMotion::Percentage(Value) != CaseMotion::Percentage(Fraction)
		|| bReversing != bDefusing || bActive != bArmed || (Value > 0.f) != (Fraction > 0.f);
	const bool bMoved = Fraction != Value;
	Fraction = Value;
	bReversing = bDefusing;
	bActive = bArmed;
	if (!bActive && !bReversing) Remaining = INDEX_NONE;
	if (bChanged) RefreshPanel();
	if (bChanged || bMoved) SetActorTickEnabled(true);
}

void AObjectiveCase::SetRemainingSeconds(float Seconds)
{
	const int32 Value = Seconds >= 0.f && FMath::IsFinite(Seconds)
		? FMath::CeilToInt(FMath::Min(Seconds,5999.f)) : INDEX_NONE;
	if (Value == Remaining) return;
	Remaining = Value;
	if (bActive) RefreshPanel();
}

FCaseReadout AObjectiveCase::GetReadout() const
{
	const bool bSafe = bReversing && !bActive && Fraction == 1.f;
	const bool bLive = bActive && (!bReversing || Fraction == 0.f);
	const bool bClosed = !bActive && Fraction == 0.f;
	const FColor Accent = bClosed ? FColor(48,85,91) : bSafe ? FColor(71,255,140)
		: bLive ? FColor(255,73,30) : bReversing ? FColor(63,210,255) : FColor(255,172,46);
	const TCHAR* Label = bSafe ? TEXT("SAFE") : bLive ? TEXT("ARMED") : bClosed ? TEXT("IDLE")
		: bReversing ? TEXT("DEFUSE") : TEXT("PLANT");
	return {Label, Accent, bLive ? 100 : CaseMotion::Percentage(Fraction), bActive ? Remaining : INDEX_NONE};
}

void AObjectiveCase::RefreshPanel()
{
	const FCaseReadout View = GetReadout();
	if (Lights) Lights->SetVectorParameterValue(TEXT("Tint"), FLinearColor::FromSRGBColor(View.Accent)*2.1f);
	if (Panel) CasePanel::Draw(*Panel, View.Label, View.Accent, View.Percent, View.Seconds);
}

void AObjectiveCase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// Only the lid and the wrist ease over local time. No hold or match clock here.
	const float OpenTarget = (bActive || Fraction > 0.f) ? 1.f : 0.f;
	const bool bTyping = Fraction > 0.f && Fraction < 1.f && (bReversing || !bActive);
	if (bTyping)
	{
		Gesture = Fraction;
		bLastGestureReversed = bReversing;
	}
	if (OpenTarget > 0.f || Reach == 0.f)
		Opening = FMath::FInterpConstantTo(Opening, OpenTarget, DeltaSeconds, 3.f);
	const float HandTarget = bTyping && Opening > .7f ? 1.f : 0.f;
	Reach = FMath::FInterpConstantTo(Reach, HandTarget, DeltaSeconds, 5.f);
	Lid->SetRelativeRotation(FRotator(-114.f * FMath::SmoothStep(0.f,1.f,Opening),0,0));
	PoseHand();
	if (Opening == OpenTarget && Reach == HandTarget) SetActorTickEnabled(false);
}

void AObjectiveCase::PoseHand()
{
	using namespace CaseMotion;
	constexpr int32 Count = UE_ARRAY_COUNT(Pattern);
	const float Sample = FMath::Clamp((Gesture-.12f)/.82f, 0.f, 1.f) * (Count-1);
	const int32 Beat = FMath::FloorToInt(Sample);
	const float Phase = Sample-Beat;
	auto Pad = [this](int32 I) { return Pattern[bLastGestureReversed ? Count-1-I : I]; };
	const int32 From = Pad(Beat), To = Pad(FMath::Min(Beat+1,Count-1));
	const float Travel = FMath::SmoothStep(.18f,.82f,Phase);
	const float Lift = FMath::SmoothStep(.04f,.28f,Phase) - FMath::SmoothStep(.72f,.96f,Phase);
	const float Away = 1.f - FMath::SmoothStep(0.f,1.f,Reach);
	const float Flex = FMath::Max(Away, Lift);
	const float Press = FMath::SmoothStep(.72f,1.f,1.f-Flex);
	const int32 NextPad = Reach == 0.f ? INDEX_NONE : Phase < .5f ? From : To;
	if (Highlight != NextPad)
	{
		if (Highlight != INDEX_NONE)
		{
			Keys[Highlight]->SetRelativeLocation(KeyPosition(Highlight));
			Keys[Highlight]->SetMaterialByName(Signal, nullptr);
		}
		Highlight = NextPad;
		Glove->SetVisibility(Reach > 0.f, true);
		if (Highlight != INDEX_NONE) Keys[Highlight]->SetMaterialByName(Signal, Lights);
	}
	if (Reach == 0.f) return;
	const FVector Drop(0,0,-.26*Press);
	Keys[Highlight]->SetRelativeLocation(KeyPosition(Highlight)+Drop);

	// The glove origin is the fingertip contact point in the authored pose.
	const FVector Contact = FMath::Lerp(KeyPosition(From), KeyPosition(To), double(Travel));
	const FVector Position = Contact + FVector(0,0,1.01+.64*Lift) + Drop + Away*FVector(-39,24,7);
	Glove->SetRelativeLocationAndRotation(Position, FRotator(0, (Contact.Y-9.25)*1.3, 0));
	IndexFinger->SetRelativeRotation(FRotator(10*Flex,0,0));
	Fingertip->SetRelativeRotation(FRotator(14*Flex,0,0));
}
