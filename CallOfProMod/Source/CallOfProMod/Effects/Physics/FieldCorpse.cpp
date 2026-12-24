#include "Effects/Physics/FieldCorpse.h"

#include "Animation/AnimSingleNodeInstance.h"
#include "CallOfProMod.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Equipment/FieldView.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "PhysicsEngine/ConstraintInstance.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/PhysicsConstraintTemplate.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "Replays/Killcam.h"

namespace FieldCorpse
{
	const FName Chest(TEXT("spine_01"));

	struct FRest
	{
		const USkeletalMesh& Mesh;
		FTransform Bone(FName Name) const { return FTransform(Mesh.GetComposedRefPoseMatrix(Name)); }
		FVector At(FName Name) const { return Bone(Name).GetLocation(); }
	};

	void AddCapsule(USkeletalBodySetup& Setup, const FTransform& Bone, const FVector& From, const FVector& To, float Radius)
	{
		const FVector A = Bone.InverseTransformPosition(From);
		const FVector B = Bone.InverseTransformPosition(To);
		FKSphylElem Shape(Radius, float(FVector::Dist(A, B)));
		Shape.Center = (A + B) * .5;
		Shape.Rotation = FQuat::FindBetweenVectors(FVector::UpVector, B - A).Rotator();
		Setup.AggGeom.SphylElems.Add(Shape);
	}

	USkeletalBodySetup& AddBody(UPhysicsAsset& Asset, FName Bone, float Mass)
	{
		auto* Setup = NewObject<USkeletalBodySetup>(&Asset, NAME_None, RF_Transient);
		Setup->BoneName = Bone;
		Setup->PhysicsType = PhysType_Default;
		Setup->CollisionTraceFlag = CTF_UseSimpleAsComplex;
		Setup->bNeverNeedsCookedCollisionData = true;
		Setup->DefaultInstance.SetMassOverride(Mass);
		Setup->DefaultInstance.LinearDamping = .05f;
		Setup->DefaultInstance.AngularDamping = 2.5f;
		Asset.SkeletalBodySetups.Add(Setup);
		return *Setup;
	}

	/** Lets a limb turn around Middle, the direction at the centre of its reach. The limb now points along Limb and
	 *  bends mostly around Hinge. All three are directions in the rest pose, so the axes of the bones do not matter. */
	void AddJoint(UPhysicsAsset& Asset, const FRest& Rest, FName Bone, FName Parent, const FVector& Limb, const FVector& Middle,
		const FVector& Hinge, float Bend, float Side, float Twist)
	{
		const FTransform Child = Rest.Bone(Bone);
		const FQuat Now = FRotationMatrix::MakeFromXZ(Limb, Hinge).ToQuat();
		const FQuat Centre = FQuat::FindBetweenVectors(Limb, Middle) * Now;
		auto* Template = NewObject<UPhysicsConstraintTemplate>(&Asset, NAME_None, RF_Transient);
		FConstraintInstance& Joint = Template->DefaultInstance;
		Joint.JointName = Bone;
		Joint.ConstraintBone1 = Bone;
		Joint.ConstraintBone2 = Parent;
		Joint.SetRefFrame(EConstraintFrame::Frame1, FTransform(Now, Child.GetLocation()).GetRelativeTransform(Child));
		Joint.SetRefFrame(EConstraintFrame::Frame2, FTransform(Centre, Child.GetLocation()).GetRelativeTransform(Rest.Bone(Parent)));
		// Swing 1 turns around the Z axis of the joint.
		Joint.SetAngularSwing1Limit(ACM_Limited, Bend);
		Joint.SetAngularSwing2Limit(ACM_Limited, Side);
		Joint.SetAngularTwistLimit(ACM_Limited, Twist);
		Joint.SetDisableCollision(true);
		Asset.ConstraintSetup.Add(Template);
	}

	UPhysicsAsset* Build(const USkeletalMesh& Mesh, UObject& Outer)
	{
		const FRest Rest{ Mesh };
		for (const TCHAR* Name : { TEXT("pelvis"), TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("neck_01"), TEXT("head"),
			TEXT("upperarm_l"), TEXT("upperarm_r"), TEXT("lowerarm_l"), TEXT("lowerarm_r"), TEXT("hand_l"), TEXT("hand_r"),
			TEXT("thigh_l"), TEXT("thigh_r"), TEXT("calf_l"), TEXT("calf_r"), TEXT("foot_l"), TEXT("foot_r"), TEXT("ball_l"), TEXT("ball_r") })
		{
			if (Mesh.GetRefSkeleton().FindBoneIndex(Name) != INDEX_NONE) continue;
			UE_LOG(LogCallOfProMod, Error, TEXT("Falling body: %s has no bone %s"), *Mesh.GetName(), Name);
			return nullptr;
		}
		auto* Asset = NewObject<UPhysicsAsset>(&Outer, NAME_None, RF_Transient);
		const FVector Up = FVector::UpVector;
		const FVector Right = (Rest.At(TEXT("thigh_r")) - Rest.At(TEXT("thigh_l"))).GetSafeNormal2D();
		const FVector Front = Right ^ Up;

		const FTransform Pelvis = Rest.Bone(TEXT("pelvis"));
		AddCapsule(AddBody(*Asset, TEXT("pelvis"), 14.f), Pelvis, Rest.At(TEXT("thigh_l")), Rest.At(TEXT("thigh_r")), 11.5f);

		const FTransform Trunk = Rest.Bone(Chest);
		auto& Ribs = AddBody(*Asset, Chest, 34.f);
		const FVector High = Rest.At(TEXT("spine_03"));
		const FVector Low = Rest.At(TEXT("spine_02"));
		AddCapsule(Ribs, Trunk, High - Right * 8., High + Right * 8., 14.5f);
		AddCapsule(Ribs, Trunk, Low - Right * 5., Low + Right * 5., 14.f);
		AddJoint(*Asset, Rest, Chest, TEXT("pelvis"), Up, (Up + Front * .25).GetSafeNormal(), Right, 38.f, 22.f, 25.f);

		const FTransform Neck = Rest.Bone(TEXT("neck_01"));
		const FVector Skull = Rest.At(TEXT("head"));
		AddCapsule(AddBody(*Asset, TEXT("neck_01"), 6.f), Neck, Skull + Up * 6., Skull + Up * 12., 11.f);
		AddJoint(*Asset, Rest, TEXT("neck_01"), Chest, Up, Up, Right, 45.f, 35.f, 45.f);

		for (const bool bLeft : { true, false })
		{
			auto Name = [bLeft](const TCHAR* Bone) { return FName(FString(Bone) + (bLeft ? TEXT("_l") : TEXT("_r"))); };
			const FVector Out = bLeft ? -Right : Right;
			{
				const FName Arm = Name(TEXT("upperarm")), Fore = Name(TEXT("lowerarm"));
				const FVector Shoulder = Rest.At(Arm), Elbow = Rest.At(Fore), Wrist = Rest.At(Name(TEXT("hand")));
				const FVector Along = (Elbow - Shoulder).GetSafeNormal(), Below = (Wrist - Elbow).GetSafeNormal();
				AddCapsule(AddBody(*Asset, Arm, 3.f), Rest.Bone(Arm), Shoulder, Elbow, 5.f);
				AddCapsule(AddBody(*Asset, Fore, 2.2f), Rest.Bone(Fore), Elbow, Wrist + Below * 8., 4.2f);
				AddJoint(*Asset, Rest, Arm, Chest, Along, (Out * .6 + Front * .6 - Up * .5).GetSafeNormal(), Up, 80.f, 80.f, 75.f);
				// The elbow bends the way the rest pose already does, or else forward.
				FVector Hinge = Along ^ Below;
				if (Hinge.Size() < .08) Hinge = Along ^ Front;
				Hinge = Hinge.GetSafeNormal();
				AddJoint(*Asset, Rest, Fore, Arm, Below, FQuat(Hinge, FMath::DegreesToRadians(70.)).RotateVector(Along), Hinge, 72.f, 10.f, 75.f);
			}
			{
				const FName Thigh = Name(TEXT("thigh")), Calf = Name(TEXT("calf"));
				const FVector Hip = Rest.At(Thigh), Knee = Rest.At(Calf), Ankle = Rest.At(Name(TEXT("foot")));
				const FVector Along = (Knee - Hip).GetSafeNormal(), Below = (Ankle - Knee).GetSafeNormal();
				AddCapsule(AddBody(*Asset, Thigh, 9.f), Rest.Bone(Thigh), FMath::Lerp(Hip, Knee, .12), Knee, 7.5f);
				auto& Shin = AddBody(*Asset, Calf, 5.f);
				AddCapsule(Shin, Rest.Bone(Calf), Knee, Ankle, 5.5f);
				AddCapsule(Shin, Rest.Bone(Calf), Ankle, Rest.At(Name(TEXT("ball"))), 4.5f);
				AddJoint(*Asset, Rest, Thigh, TEXT("pelvis"), Along, (Front * .65 + Out * .15 - Up * .75).GetSafeNormal(), Right, 65.f, 35.f, 35.f);
				const FVector Hinge = (Along ^ -Front).GetSafeNormal();
				AddJoint(*Asset, Rest, Calf, Thigh, Below, FQuat(Hinge, FMath::DegreesToRadians(68.)).RotateVector(Along), Hinge, 70.f, 6.f, 12.f);
			}
		}
		Asset->UpdateBodySetupIndexMap();
		Asset->UpdateBoundsBodiesArray();
		return Asset;
	}

	FVector Shove(const FVector& Blast, const FVector& At, double Reach, double Speed)
	{
		const FVector Way = At - Blast;
		const double Distance = Way.Size();
		if (Distance >= Reach) return FVector::ZeroVector;
		const FVector Flat = Way.GetSafeNormal2D();
		return (Flat + FVector(0, 0, .7)).GetSafeNormal() * Speed * (1. - Distance / Reach);
	}

	void Loosen(UPrimitiveComponent& Part)
	{
		Part.SetCollisionObjectType(ECC_PhysicsBody);
		Part.SetCollisionResponseToAllChannels(ECR_Ignore);
		Part.SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
		Part.SetGenerateOverlapEvents(false);
		Part.SetCanEverAffectNavigation(false);
		Part.SetCollisionEnabled(ECollisionEnabled::PhysicsOnly);
	}

	void Dress(UPrimitiveComponent& Part)
	{
		Part.SetGenerateOverlapEvents(false);
		Part.SetCanEverAffectNavigation(false);
		Part.SetReceivesDecals(false);
	}
}

void UFieldCorpseSkin::FinalizeBoneTransform()
{
	if (bNeedToFlipSpaceBaseBuffers && IsInGameThread() && !Start.IsEmpty())
	{
		auto& Pose = GetEditableComponentSpaceTransforms();
		if (Pose.Num() == Start.Num()) Pose = Start;
	}
	Super::FinalizeBoneTransform();
}

AFieldCorpse::AFieldCorpse()
{
	PrimaryActorTick.bCanEverTick = true;
	SetCanBeDamaged(false);
	Skin = CreateDefaultSubobject<UFieldCorpseSkin>(TEXT("Skin"));
	Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetRootComponent(Skin);
}

bool AFieldCorpse::Begin(const UFieldView& From, UPhysicsAsset& Shapes, const FVector& Speed, const FVector& Push, bool bOwn)
{
	auto* Model = From.GetDriver();
	auto* Mesh = Model ? Model->GetSkeletalMeshAsset() : nullptr;
	if (!Mesh) return false;
	Life = Model->GetOwner();
	bOwnBody = bOwn;
	FieldCorpse::Dress(*Skin);
	Skin->SetWorldTransform(Model->GetComponentTransform());
	Skin->SetSkeletalMesh(Mesh);
	// The bones between the capsules, such as the fingers, keep the pose of the clip.
	if (auto* Clip = Model->GetSingleNodeInstance())
	{
		if (auto* Asset = Clip->GetCurrentAsset()) Skin->OverrideAnimationData(Asset, false, false, Clip->GetCurrentTime(), 0.f);
	}
	Skin->SetPhysicsAsset(&Shapes);
	FieldCorpse::Loosen(*Skin);
	Skin->RecreatePhysicsState();
	if (Skin->Bodies.Num() != Shapes.SkeletalBodySetups.Num())
	{
		UE_LOG(LogCallOfProMod, Error, TEXT("Falling body: %s has %d bodies"), *Mesh->GetName(), Skin->Bodies.Num());
		return false;
	}
	Skin->Start = Model->GetComponentSpaceTransforms();
	Skin->TickAnimation(0.f, false);
	Skin->RefreshBoneTransforms();
	Skin->UpdateKinematicBonesToAnim(Skin->GetComponentSpaceTransforms(), ETeleportType::TeleportPhysics, true);
	Skin->Start.Reset();

	for (const USkeletalMeshComponent* Worn : From.GetFollowers())
	{
		if (!IsValid(Worn)) continue;
		auto* Part = NewObject<USkeletalMeshComponent>(this, NAME_None, RF_Transient);
		Part->SetupAttachment(Skin);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		FieldCorpse::Dress(*Part);
		Part->SetSkeletalMesh(Worn->GetSkeletalMeshAsset());
		Part->bUseAttachParentBound = true;
		Part->RegisterComponent();
		Part->SetLeaderPoseComponent(Skin);
	}

	Skin->SetAllBodiesSimulatePhysics(true);
	Skin->SetSimulatePhysics(true);
	Skin->bBlendPhysics = true;
	Skin->WakeAllRigidBodies();
	Skin->SetAllPhysicsLinearVelocity(Speed);
	// The hit lands high, so the body also turns with it.
	Skin->AddImpulse(Push, FieldCorpse::Chest, true);
	AddWeapon(From, Speed);
	Lowest = GetActorLocation().Z - 3000.;
	bMoving = true;
	return true;
}

void AFieldCorpse::AddWeapon(const UFieldView& From, const FVector& Speed)
{
	const auto* Held = From.GetWeapon();
	if (!IsValid(Held) || !Held->IsVisible() || !Held->GetSkeletalMeshAsset()) return;
	const FBoxSphereBounds Size = Held->GetSkeletalMeshAsset()->GetBounds();
	Gun = NewObject<UBoxComponent>(this, NAME_None, RF_Transient);
	// A little smaller than the outline, which includes the sights and the magazine.
	Gun->InitBoxExtent((Size.BoxExtent * .85).ComponentMax(FVector(1.5)));
	Gun->SetWorldTransform(FTransform(Size.Origin) * Held->GetComponentTransform());
	Gun->SetHiddenInGame(true);
	FieldCorpse::Loosen(*Gun);
	Gun->SetUseCCD(true);
	Gun->SetMassOverrideInKg(NAME_None, 3.6f);
	Gun->SetAngularDamping(1.f);
	Gun->RegisterComponent();
	auto* Model = NewObject<USkeletalMeshComponent>(this, NAME_None, RF_Transient);
	Model->SetupAttachment(Gun);
	Model->SetRelativeLocation(-Size.Origin);
	Model->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FieldCorpse::Dress(*Model);
	Model->SetSkeletalMesh(Held->GetSkeletalMeshAsset());
	Model->RegisterComponent();
	if (const auto* Glass = From.GetScope(); IsValid(Glass) && Glass->IsVisible() && Glass->GetStaticMesh())
	{
		auto* Scope = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		Scope->SetupAttachment(Model);
		Scope->SetRelativeTransform(Glass->GetComponentTransform().GetRelativeTransform(Held->GetComponentTransform()));
		Scope->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		FieldCorpse::Dress(*Scope);
		Scope->SetStaticMesh(Glass->GetStaticMesh());
		Scope->RegisterComponent();
	}
	Gun->SetSimulatePhysics(true);
	Gun->SetPhysicsLinearVelocity(Speed);
}

void AFieldCorpse::Shove(const FVector& Blast)
{
	if (!bMoving) return;
	const FVector Speed = FieldCorpse::Shove(Blast, Skin->GetBoneLocation(FieldCorpse::Chest), 700., 650.);
	if (Speed.IsZero()) return;
	Skin->AddImpulseToAllBodiesBelow(Speed, NAME_None, true);
	if (Gun) Gun->AddImpulse(Speed, NAME_None, true);
}

void AFieldCorpse::Settle()
{
	bMoving = false;
	Skin->PutAllRigidBodiesToSleep();
	Skin->SetComponentTickEnabled(false);
	if (Gun) Gun->PutRigidBodyToSleep();
}

void AFieldCorpse::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	// The own view and that of a watcher stay inside the head until the next player is shown.
	const auto* Viewer = GetWorld()->GetFirstPlayerController();
	const AActor* Seen = Viewer ? Viewer->GetViewTarget() : nullptr;
	const bool bInside = Seen && ((Life.IsValid() && Seen == Life.Get()) || (bOwnBody && !Seen->IsA<APawn>()));
	// A killcam shows the moments before this fall.
	const bool bHide = bInside || UKillcam::Showing(this);
	if (IsHidden() != bHide) SetActorHiddenInGame(bHide);

	if (Age > FieldCorpse::MostSeconds || Skin->GetComponentLocation().Z < Lowest ||
		(Age > FieldCorpse::RestSeconds && !Skin->WasRecentlyRendered(.5f)))
	{
		Destroy();
		return;
	}
	if (bMoving && (Age > FieldCorpse::SettleSeconds ||
		(Age > .5f && !Skin->IsAnyRigidBodyAwake() && (!Gun || !Gun->IsAnyRigidBodyAwake())))) Settle();
}
