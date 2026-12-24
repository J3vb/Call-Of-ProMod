#include "Equipment/FieldHands.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/Skeleton.h"
#include "CallOfProMod.h"
#include "Engine/SkeletalMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Equipment/FieldMelee.h"
#include "Equipment/FieldView.h"
#include "Misc/PackageName.h"
#include "ReferenceSkeleton.h"

// Every weapon brings its own hold and movements. Its clips tell where both hands sit on the weapon, how the
// fingers bend and how the weapon moves. The stance, the aim and the recoil of the body stay with UFieldView.

namespace FieldHands
{
	const FName Reloading(TEXT("Reload"));
	const FName ReloadEmpty(TEXT("ReloadEmpty"));
	const FName ReloadStart(TEXT("ReloadStart"));
	const FName ReloadRound(TEXT("ReloadRound"));
	const FName ReloadEnd(TEXT("ReloadEnd"));

	void FMoment::Blend(const FMoment& A, const FMoment& B, float Alpha)
	{
		FMoment Out;
		Out.Gun.Blend(A.Gun, B.Gun, Alpha);
		for (int32 Side = 0; Side < 2; ++Side)
		{
			Out.Hands[Side].Blend(A.Hands[Side], B.Hands[Side], Alpha);
			Out.Elbows[Side] = FMath::Lerp(A.Elbows[Side], B.Elbows[Side], double(Alpha));
			for (int32 I = 0; I < FingerBones; ++I)
			{
				Out.Fingers[Side][I].Blend(A.Fingers[Side][I], B.Fingers[Side][I], Alpha);
			}
		}
		*this = Out;
	}

	bool FRig::Build(const USkeletalMesh& Mesh)
	{
		*this = FRig();
		const auto& Bones = Mesh.GetRefSkeleton();
		const USkeleton* Skeleton = Mesh.GetSkeleton();
		const int32 Weapon = Bones.FindBoneIndex(TEXT("weapon_r"));
		if (!Skeleton || Weapon == INDEX_NONE) return false;
		for (int32 Bone = 0; Bone < Bones.GetNum(); ++Bone)
		{
			SkeletonBones.Add(Skeleton->GetReferenceSkeleton().FindBoneIndex(Bones.GetBoneName(Bone)));
			Parents.Add(Bones.GetParentIndex(Bone));
			Lengths.Add(Bones.GetRefBonePose()[Bone].GetTranslation());
			if (SkeletonBones.Last() == INDEX_NONE) return false;
		}
		for (int32 Side = 0; Side < 2; ++Side)
		{
			FArm& Arm = Arms[Side];
			const TCHAR* Suffix = Side ? TEXT("_r") : TEXT("_l");
			auto Find = [&](const TCHAR* Name) { return Bones.FindBoneIndex(FName(FString(Name) + Suffix)); };
			Arm.Clavicle = Find(TEXT("clavicle"));
			Arm.Shoulder = Find(TEXT("upperarm"));
			Arm.Elbow = Find(TEXT("lowerarm"));
			Arm.Hand = Find(TEXT("hand"));
			if (Arm.Clavicle == INDEX_NONE || Arm.Shoulder == INDEX_NONE || Arm.Elbow == INDEX_NONE || Arm.Hand == INDEX_NONE ||
				Parents[Arm.Shoulder] != Arm.Clavicle) return false;
			const int32 Joints[] = { Arm.Shoulder, Arm.Elbow, Arm.Hand };
			for (int32 I = 0; I < 3; ++I)
			{
				Arm.Bind[I] = FTransform(Mesh.GetComposedRefPoseMatrix(Joints[I]));
			}
			Arm.Socket = Bones.GetRefBonePose()[Arm.Shoulder];
			Arm.Upper = FVector::Dist(Arm.Bind[0].GetLocation(), Arm.Bind[1].GetLocation());
			Arm.Fore = FVector::Dist(Arm.Bind[1].GetLocation(), Arm.Bind[2].GetLocation());
			int32 Count = 0;
			for (int32 Bone = Arm.Hand + 1; Bone < Bones.GetNum(); ++Bone)
			{
				if (Bone == Weapon || !Bones.BoneIsChildOf(Bone, Arm.Hand)) continue;
				if (Count == FingerBones) return false;
				Arm.Fingers[Count] = Bone;
				Arm.FingerParents[Count++] = Parents[Bone];
			}
			if (Count != FingerBones || FMath::Min(Arm.Upper, Arm.Fore) < 1.) return false;
		}
		Grip = Weapon;
		return true;
	}

	FTransform FRig::Local(const UAnimSequence& Clip, int32 Bone, float Time) const
	{
		FTransform Out = FTransform::Identity;
		Clip.GetBoneTransform(Out, FSkeletonPoseBoneIndex(SkeletonBones[Bone]), FAnimExtractContext(double(Time)), false);
		return Out;
	}

	FTransform FRig::Component(const UAnimSequence& Clip, int32 Bone, float Time, TMap<int32, FTransform>& Known) const
	{
		if (Bone == INDEX_NONE) return FTransform::Identity;
		if (const FTransform* Found = Known.Find(Bone)) return *Found;
		const FTransform Place = Local(Clip, Bone, Time) * Component(Clip, Parents[Bone], Time, Known);
		Known.Add(Bone, Place);
		return Place;
	}

	bool FRig::Fits(const UAnimSequence& Clip) const
	{
		for (const FArm& Arm : Arms)
		{
			for (const int32 Bone : Arm.Fingers)
			{
				if (!Local(Clip, Bone, 0.f).GetTranslation().Equals(Lengths[Bone], .2)) return false;
			}
		}
		return true;
	}

	FTransform FRig::GripOf(const UAnimSequence& Clip, float Time) const
	{
		TMap<int32, FTransform> Known;
		return Component(Clip, Grip, Time, Known);
	}

	void FRig::Sample(const UAnimSequence& Clip, float Time, const FTransform& Rest, FMoment& Out) const
	{
		TMap<int32, FTransform> Known;
		const FTransform Held = Component(Clip, Grip, Time, Known);
		Out.Gun = Held.GetRelativeTransform(Rest);
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const FArm& Arm = Arms[Side];
			const FTransform Hand = Component(Clip, Arm.Hand, Time, Known);
			const FVector Base = Component(Clip, Arm.Shoulder, Time, Known).GetLocation();
			const FVector Axis = (Hand.GetLocation() - Base).GetSafeNormal();
			Out.Hands[Side] = Hand.GetRelativeTransform(Held);
			Out.Elbows[Side] = FVector::VectorPlaneProject(
				Component(Clip, Arm.Elbow, Time, Known).GetLocation() - Base, Axis).GetSafeNormal();
			for (int32 I = 0; I < FingerBones; ++I) Out.Fingers[Side][I] = Local(Clip, Arm.Fingers[I], Time);
		}
	}

	FVector Shoulder(const FVector& Goal, const FVector& Start, bool bLeft, double Length)
	{
		// The same numbers as in tools/art/grips.py, where the clips are made.
		FVector Place = Start + (bLeft ? FVector(0, 4, -4) : FVector(0, 1, -8));
		const double Across = FMath::Square(Goal.Y - Place.Y) + FMath::Square(Goal.Z - Place.Z);
		const double Bent = Goal.X - FMath::Sqrt(FMath::Max(0., FMath::Square(.87 * Length) - Across));
		Place.X = FMath::Clamp(Bent, Start.X - 20., Start.X + 12.);
		const FVector Way = Goal - Place;
		return Place + Way.GetSafeNormal() * FMath::Max(0., Way.Length() - .97 * Length);
	}

	double ForearmTurn(double Turn, bool bLeft)
	{
		// The bind pose holds the left palm up, at the end of its range. It only turns one way from there.
		const double Middle = bLeft ? 90. : 0.;
		return .55 * (Middle + FRotator::NormalizeAxis(Turn - Middle));
	}

	FStep Turns(const FieldTuning::FRounds& Rounds, float Seconds, float Total)
	{
		const float Closing = Total - Rounds.Close;
		if (Seconds < Rounds.Open) return { ReloadStart, FMath::Max(0.f, Seconds / Rounds.Open) };
		if (Seconds >= Closing) return { ReloadEnd, FMath::Clamp((Seconds - Closing) / Rounds.Close, 0.f, 1.f) };
		return { ReloadRound, FMath::Frac((Seconds - Rounds.Open) / Rounds.Each) };
	}

	FStep Reload(const FFieldClips& Clips, const FFieldAction& Action, float Phase)
	{
		const bool bTurns = Clips.Has(ReloadStart) && Clips.Has(ReloadRound) && Clips.Has(ReloadEnd);
		const float Seconds = Phase * Action.Seconds;
		if (bTurns && Action.Rounds.Each > 0.f) return Turns(Action.Rounds, Seconds, Action.Seconds);
		if (Action.bFromEmpty && Clips.Has(ReloadEmpty)) return { ReloadEmpty, Phase };
		if (Clips.Has(Reloading)) return { Reloading, Phase };
		if (!bTurns || Action.Seconds <= 0.f) return {};
		// The rules only know one time for the whole reload. Show as many rounds as fit in it.
		const auto Length = [&](FName Name) { return Clips.Arms[Name]->GetPlayLength(); };
		FieldTuning::FRounds Rounds;
		Rounds.Open = Length(ReloadStart);
		Rounds.Each = Length(ReloadRound);
		Rounds.Close = Length(ReloadEnd);
		const float Free = Action.Seconds - Rounds.Open - Rounds.Close;
		const int32 Count = FMath::Max(0, FMath::RoundToInt32(Free / Rounds.Each));
		const float Scale = Action.Seconds / (Rounds.Open + Count * Rounds.Each + Rounds.Close);
		Rounds.Open *= Scale;
		Rounds.Each *= Scale;
		Rounds.Close *= Scale;
		return Turns(Rounds, Seconds, Action.Seconds);
	}

	void Load(FFieldClips& Clips, const FieldTuning::FWeapon& Weapon, const FRig& Rig, const USkeletalMesh& Operator, const USkeletalMesh& Gun)
	{
		if (Clips.bLoaded) return;
		Clips.bLoaded = true;
		if (!Rig.IsValid()) return;
		// Most weapons bring only some of the clips. LoadObject reports a missing asset as an error.
		auto Find = [](const FString& Name) -> UAnimSequence*
		{
			const FString Package = TEXT("/Game/ProMod/Animations/Field/") + Name;
			return FPackageName::DoesPackageExist(Package) ? LoadObject<UAnimSequence>(nullptr, *(Package + TEXT(".") + Name)) : nullptr;
		};
		bool bOwnTurns = false;
		for (const FName Name : { Hold, Fire, FireLast, Cycle, ReloadStart, ReloadRound, ReloadEnd, Reloading, ReloadEmpty, Draw })
		{
			// A scope can get in the way of the hands. Such a weapon may bring its own version of a clip.
			FString Action = FString(Weapon.Model) + TEXT("Scoped_") + Name.ToString();
			auto* Hands = Weapon.ScopePart ? Find(TEXT("AS_FieldFP_") + Action) : nullptr;
			if (Hands) bOwnTurns |= Name == ReloadRound;
			else
			{
				// Loading round by round replaces a clip or charger that the scope blocks.
				if (bOwnTurns && (Name == Reloading || Name == ReloadEmpty)) continue;
				Action = FString(Weapon.Model) + TEXT("_") + Name.ToString();
				Hands = Find(TEXT("AS_FieldFP_") + Action);
			}
			const bool bFits = Hands && Hands->GetSkeleton() == Operator.GetSkeleton() && Hands->GetPlayLength() > 0.f && Rig.Fits(*Hands);
			if (Hands && !bFits)
			{
				UE_LOG(LogCallOfProMod, Warning, TEXT("Field hands: %s does not fit the operator. Import both from the same version."), *Hands->GetPathName());
			}
			if (!bFits)
			{
				if (Name == Hold) return;
				continue;
			}
			Clips.Arms.Add(Name, Hands);
			auto* Parts = Find(TEXT("AS_") + Action);
			if (Parts && Parts->GetSkeleton() == Gun.GetSkeleton()) Clips.Gun.Add(Name, Parts);
		}
	}
}

void UFieldPoseDriver::SetHands(const FieldHands::FMoment& Moment, const FQuat& Facing, float Weight, bool bView)
{
	HandPose = Moment;
	HandsFacing = Facing;
	GraspWeight = Weight;
	bViewHands = bView;
}

void UFieldPoseDriver::ApplyHands()
{
	auto& Pose = GetEditableComponentSpaceTransforms();
	const int32 Grip = HandRig.Grip;
	if (!HandRig.IsValid() || !Pose.IsValidIndex(Grip)) return;
	float Weight = GraspWeight;
	const auto Placed = [&](int32 Bone, const FTransform& Goal)
	{
		if (Weight >= 1.f)
		{
			Pose[Bone] = Goal;
			return;
		}
		const FTransform Current = Pose[Bone];
		Pose[Bone].Blend(Current, Goal, Weight);
	};
	const FTransform Held = HandPose.Gun * Pose[Grip];
	// The artist's axes in the space of the imported rig.
	const FVector Ahead = HandsFacing.UnrotateVector(FVector::ForwardVector);
	const FVector Right = HandsFacing.UnrotateVector(FVector::RightVector);
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const auto& Arm = HandRig.Arms[Side];
		const bool bLeft = Side == 0;
		Weight = bLeft ? GraspWeight * (1.f - FreeHand) : GraspWeight;
		if (Weight <= 0.f) continue;
		const FTransform Hand = HandPose.Hands[Side] * Held;
		const FVector Goal = Hand.GetLocation();
		FVector Base = Pose[Arm.Shoulder].GetLocation();
		FVector Upper = Pose[Arm.Elbow].GetLocation() - Base;
		FVector Fore = Pose[Arm.Hand].GetLocation() - Pose[Arm.Elbow].GetLocation();
		FQuat UpperTurn = Pose[Arm.Shoulder].GetRotation();
		FQuat ForeTurn = Pose[Arm.Elbow].GetRotation();
		FVector Pole = Upper;
		if (bViewHands)
		{
			// Start from the bind pose, exactly as the clips were made.
			const FVector Start = (Arm.Socket * Pose[Arm.Clavicle]).GetLocation();
			Base = HandsFacing.UnrotateVector(FieldHands::Shoulder(HandsFacing.RotateVector(Goal),
				HandsFacing.RotateVector(Start), bLeft, Arm.Upper + Arm.Fore));
			Upper = Arm.Bind[1].GetLocation() - Arm.Bind[0].GetLocation();
			Fore = Arm.Bind[2].GetLocation() - Arm.Bind[1].GetLocation();
			UpperTurn = Arm.Bind[0].GetRotation();
			ForeTurn = Arm.Bind[1].GetRotation();
			Pole = HandPose.Elbows[Side];
		}
		const FVector Axis = (Goal - Base).GetSafeNormal();
		Pole = FVector::VectorPlaneProject(Pole, Axis).GetSafeNormal();
		if (Pole.IsZero())
		{
			// A straight arm has no side of its own. Let the elbow hang low and a little out.
			Pole = FVector::VectorPlaneProject(Right * (bLeft ? -.8 : .8) - Ahead * .3 - FVector::UpVector, Axis).GetSafeNormal();
		}
		const double A = Upper.Length(), B = Fore.Length();
		if (Axis.IsZero() || Pole.IsZero() || FMath::Min(A, B) < 1.) continue;
		const double Reach = FMath::Clamp((Goal - Base).Length(), FMath::Abs(A - B) + .01, A + B - .01);
		const double Along = (A * A - B * B + Reach * Reach) / (2. * Reach);
		const FVector Bend = Axis * Along + Pole * FMath::Sqrt(FMath::Max(0., A * A - Along * Along));
		const FVector Lower = Axis * Reach - Bend;
		UpperTurn = FQuat::FindBetweenVectors(Upper, Bend) * UpperTurn;
		ForeTurn = FQuat::FindBetweenVectors(Fore, Lower) * ForeTurn;

		// A forearm turns over its whole length. Half of the twist keeps the sleeve and the wrist round.
		const FQuat ForeDelta = ForeTurn * Arm.Bind[1].GetRotation().Inverse();
		const FQuat HandDelta = Hand.GetRotation() * Arm.Bind[2].GetRotation().Inverse();
		const FQuat Turn = ForeDelta.Inverse() * HandDelta;
		const FVector Length = (Arm.Bind[2].GetLocation() - Arm.Bind[1].GetLocation()).GetSafeNormal();
		const double Twist = FMath::RadiansToDegrees(2. * FMath::Atan2(FVector(Turn.X, Turn.Y, Turn.Z) | Length, Turn.W));
		// The import mirrors the artist's left and right, which reverses every turn.
		const double Share = -FieldHands::ForearmTurn(-Twist, bLeft);
		ForeTurn = FQuat(Lower.GetSafeNormal(), FMath::DegreesToRadians(Share)) * ForeTurn;

		Placed(Arm.Shoulder, FTransform(UpperTurn, Base));
		Placed(Arm.Elbow, FTransform(ForeTurn, Base + Bend));
		FTransform Wrist = Hand;
		Wrist.SetLocation(Base + Axis * Reach);
		FTransform Fingers[FieldHands::FingerBones];
		for (int32 I = 0; I < FieldHands::FingerBones; ++I)
		{
			// Parents come first in the skeleton.
			const FTransform* Parent = &Wrist;
			for (int32 J = 0; J < I; ++J)
			{
				if (Arm.Fingers[J] == Arm.FingerParents[I]) Parent = &Fingers[J];
			}
			Fingers[I] = HandPose.Fingers[Side][I] * *Parent;
		}
		Placed(Arm.Hand, Wrist);
		for (int32 I = 0; I < FieldHands::FingerBones; ++I) Placed(Arm.Fingers[I], Fingers[I]);
	}
	Weight = GraspWeight;
	Placed(Grip, Held);
}

bool UFieldView::HasHands(float Reload, bool bCycling)
{
	if (!HandClips.IsValidIndex(Mounted)) return false;
	const auto& Own = LoadHands(Mounted);
	if (!Own.Has(FieldHands::Hold)) return false;
	// Without a clip for this movement the older animation shows it.
	if (Reload <= 0.f) return true;
	return bCycling ? Own.Has(FieldHands::Cycle) : !FieldHands::Reload(Own, HandAction, Reload).Clip.IsNone();
}

const FFieldClips& UFieldView::LoadHands(int32 Slot)
{
	// A borrowed model brings the clips of its owner.
	const int32 Owner = Rigs[Slot].Weapon;
	FFieldClips& Own = HandClips[Owner];
	FieldHands::Load(Own, FieldTuning::Weapon(Owner), Driver->GetHandRig(), *Driver->GetSkeletalMeshAsset(), *Weapons[Slot]);
	return Own;
}

void UFieldView::SetKnife(double Age, float Room)
{
	KnifeAge = Age < FieldMelee::Seconds ? float(Age) : -1.f;
	// An attack that is over still eases out of its own movement.
	if (KnifeAge >= 0.f && IsValid(Driver)) Driver->SetSlash(ShowsKnife(), Room * FieldMelee::Turn(KnifeAge));
}

bool UFieldView::ShowsKnife()
{
	return KnifeClip && HasHands(0.f, false);
}

void UFieldView::SetKnifeOnly(bool bNow)
{
	bNow = bNow && IsValid(Driver) && IsValid(Weapon) && ShowsKnife();
	if (bKnifeOnly == bNow) return;
	bKnifeOnly = bNow;
	ShowWeapon();
}

void UFieldView::ShowWeapon()
{
	Weapon->SetHiddenInGame(bHidden || bKnifeOnly);
	if (IsValid(Scope)) Scope->SetHiddenInGame(bHidden || bKnifeOnly || bThroughScope);
	if (bViewArms) return;
	// A hidden weapon of a player still casts a shadow.
	Weapon->SetCastShadow(!bKnifeOnly);
	if (IsValid(Scope)) Scope->SetCastShadow(!bKnifeOnly);
}

void UFieldView::CarryKnife(FieldHands::FMoment& Moment)
{
	// The guard is a moment of the attack, held lower. The right hand waits below the view of the owner.
	constexpr float Guard = .16f;
	const FVector Lower(-3, 1, -9), Waiting(-6, 4, -14);
	const auto& Rig = Driver->GetHandRig();
	const FTransform Rest = Rig.GripOf(*KnifeClip, 0.f);
	const auto Sample = [&](float Phase)
	{
		FieldHands::FMoment Out;
		Rig.Sample(*KnifeClip, Phase * KnifeClip->GetPlayLength(), Rest, Out);
		// Nothing hangs in the right hand, so the left one is placed from the resting grip.
		Out.Hands[0] = Out.Hands[0] * Out.Gun;
		Out.Gun = FTransform::Identity;
		Out.Hands[1] = Moment.Hands[1];
		Out.Hands[1].AddToTranslation(GripBasis.RotateVector(Waiting));
		Out.Elbows[1] = Moment.Elbows[1];
		for (int32 I = 0; I < FieldHands::FingerBones; ++I) Out.Fingers[1][I] = Moment.Fingers[1][I];
		return Out;
	};
	FieldHands::FMoment Ready = Sample(Guard);
	Ready.Hands[0].AddToTranslation(GripBasis.RotateVector(Lower));
	if (KnifeAge >= 0.f)
	{
		// The hand returns to the guard instead of the weapon.
		const float Phase = KnifeAge / float(FieldMelee::Seconds);
		const float Share = FMath::SmoothStep(0.f, .12f, Phase) - FMath::SmoothStep(.5f, .78f, Phase);
		Moment.Blend(Ready, Sample(Phase), Share);
	}
	else Moment = Ready;
	KnifeWeight = 1.f;
	// A hand on the edge of a climb or on a ladder is empty.
	Knife->SetVisibility(Driver->GetVisibleFlag() && FreeHand < .5f);
}

void UFieldView::Slash(FieldHands::FMoment& Moment)
{
	if (bKnifeOnly)
	{
		CarryKnife(Moment);
		return;
	}
	if (!KnifeClip || KnifeAge < 0.f) return;
	const float Phase = KnifeAge / float(FieldMelee::Seconds);
	// The hand takes the knife as it darts up and puts it away below the view of the owner.
	Knife->SetVisibility(Phase > .06f && Phase < .6f);
	KnifeWeight = FMath::SmoothStep(0.f, .07f, Phase) - FMath::SmoothStep(.78f, 1.f, Phase);
	const auto& Rig = Driver->GetHandRig();
	FieldHands::FMoment Now;
	Rig.Sample(*KnifeClip, Phase * KnifeClip->GetPlayLength(), Rig.GripOf(*KnifeClip, 0.f), Now);
	// The firing hand keeps its own hold and only follows the weapon.
	Now.Hands[1] = Moment.Hands[1];
	for (int32 I = 0; I < FieldHands::FingerBones; ++I) Now.Fingers[1][I] = Moment.Fingers[1][I];
	Now.Gun = Moment.Gun * Now.Gun;
	const FieldHands::FMoment Before = Moment;
	Moment.Blend(Before, Now, KnifeWeight);
}

void UFieldView::ShowGunClip(UAnimSequence* Clip, float Time)
{
	auto* Instance = Weapon->GetSingleNodeInstance();
	if (!Instance || Instance->GetCurrentAsset() != Clip) Weapon->SetAnimation(Clip);
	if (Clip) Weapon->SetPosition(Time, false);
}

void UFieldView::UpdateHands(float Dt, float Aim, float Phase, float Kick, bool bCycling, bool bActive)
{
	using namespace FieldHands;
	auto& S = HandState;
	const bool bShot = Kick > S.Kick + .05f;
	S.Kick = Kick;
	// The weapon hangs on the back during work on the case, and on a ladder until it is used.
	using EMode = FFieldGait::EMode;
	const bool bSkip = !bViewArms && State.bActive && ((State.Gait.Mode == EMode::Kneel && Clips.Contains(TEXT("Kneel"))) ||
		(State.Gait.Mode == EMode::Climb && State.Armed <= 0.f && Phase <= 0.f));
	KnifeWeight = 0.f;
	if (Knife && (!bActive || bSkip || (KnifeAge < 0.f && !bKnifeOnly))) Knife->SetVisibility(false);
	S.Weight = FMath::FInterpConstantTo(S.Weight, bActive && !bSkip ? 1.f : 0.f, Dt, 1.f / .12f);
	if (!bActive)
	{
		S.Clip = NAME_None;
		Driver->SetHands(S.Shown, Alignment, FMath::SmoothStep(0.f, 1.f, S.Weight), bViewArms);
		return;
	}

	const FFieldClips& Own = LoadHands(Mounted);
	const auto Length = [&](FName Name) { return Own.Arms[Name]->GetPlayLength(); };
	FName Next = Hold;
	float Time = 0.f;
	bool bRestart = false;
	if (Phase > 0.f)
	{
		const FStep Step = bCycling ? FStep{ Cycle, Phase } : FieldHands::Reload(Own, HandAction, Phase);
		Next = Step.Clip;
		Time = Step.Share * Length(Next);
	}
	else if (bShot && !Own.Has(Cycle) && Own.Has(Fire))
	{
		Next = HandAction.bEmpty && Own.Has(FireLast) ? FireLast : Fire;
		bRestart = true;
	}
	else if (Own.Has(S.Clip) && (S.Clip == Fire || S.Clip == FireLast || S.Clip == Draw) && S.Time + Dt < Length(S.Clip))
	{
		Next = S.Clip;
		Time = S.Time + Dt;
	}
	const bool bNew = Next != S.Clip || bRestart;
	if (bNew)
	{
		S.From = S.Shown;
		S.FadeSeconds = Next == Fire || Next == FireLast || Next == Cycle ? .03f : .1f;
		S.Fade = S.Clip.IsNone() ? 1.f : 0.f;
		S.Clip = Next;
	}
	S.Time = Time;
	S.Fade = FMath::Min(1.f, S.Fade + Dt / S.FadeSeconds);

	const auto& Rig = Driver->GetHandRig();
	FMoment Now;
	Rig.Sample(*Own.Arms[Next], Time, Rig.GripOf(*Own.Arms[Hold], 0.f), Now);
	// Raised sights calm the weapon down during a shot.
	if (Aim > 0.f && (Next == Fire || Next == FireLast))
	{
		const FTransform Full = Now.Gun;
		Now.Gun.Blend(Full, FTransform::Identity, .45f * Aim);
	}
	if (S.Fade < 1.f) S.Shown.Blend(S.From, Now, FMath::SmoothStep(0.f, 1.f, S.Fade));
	else S.Shown = Now;
	FMoment Drawn = S.Shown;
	if (!bSkip) Slash(Drawn);
	Driver->SetHands(Drawn, Alignment, FMath::SmoothStep(0.f, 1.f, S.Weight), bViewArms);

	// The slide of an empty weapon stays open until the reload.
	const TObjectPtr<UAnimSequence>* Parts = Own.Gun.Find(Next);
	if (HandAction.bEmpty && Phase <= 0.f && Next != FireLast && Own.Gun.Contains(FireLast))
	{
		Parts = Own.Gun.Find(FireLast);
		Time = (*Parts)->GetPlayLength();
	}
	if (!Parts)
	{
		Parts = Own.Gun.Find(Hold);
		Time = 0.f;
	}
	ShowGunClip(Parts ? Parts->Get() : nullptr, Time);
}
