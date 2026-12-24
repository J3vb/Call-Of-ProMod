#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "ProModDemoController.generated.h"

class ACameraActor;
class UDemoNetDriver;
class UProModDemos;

/**
 * The viewer of a demo. Unreal also places one in the live match while it records. It does nothing
 * there and has no player state, so it never takes a seat or a row on the scoreboard.
 */
UCLASS()
class CALLOFPROMOD_API AProModDemoController final : public APlayerController
{
	GENERATED_BODY()

public:
	AProModDemoController();
	virtual void InitPlayerState() override {}
	virtual void ReceivedPlayer() override;
	virtual bool InputKey(const FInputKeyEventArgs& Params) override;
	virtual void FlushPressedKeys() override;
	virtual void PlayerTick(float DeltaSeconds) override;
	virtual void AutoManageActiveCameraTarget(AActor* SuggestedTarget) override;

	float GetPosition() const;
	float GetLength() const;
	float GetSpeed() const;
	bool IsHeld() const { return bHeld; }
	bool IsJumping() const { return bJumping; }
	bool IsFree() const { return bFree; }
	bool IsLeaving() const { return bLeaving; }

private:
	bool IsWatching() const;
	UDemoNetDriver* Driver() const;
	UProModDemos* Demos() const;
	bool IsAtEnd() const;
	void Press(const FKey& Key);
	void ToggleHeld();
	void Jump(float To);
	void OnJumped(bool bDone);
	void UpdateClock();
	void RelinkBodies();
	void UpdateView(float Seconds);
	void PlaceCamera();
	void Watch(int32 Slot);
	void Step(int32 Direction);
	APawn* PawnOf(int32 Slot) const;

	UPROPERTY(Transient)
	TObjectPtr<ACameraActor> FreeCamera;

	TSet<FKey> Down;
	FVector Eye = FVector::ZeroVector;
	FRotator Look = FRotator::ZeroRotator;
	int32 Watched = 0;
	int32 Speed = 2;
	int32 Settle = 0; // Frames that still have to run while the demo is held.
	double JumpedAt = 0.;
	bool bHeld = false;
	bool bJumping = false;
	bool bFree = false;
	bool bLeaving = false;
};
