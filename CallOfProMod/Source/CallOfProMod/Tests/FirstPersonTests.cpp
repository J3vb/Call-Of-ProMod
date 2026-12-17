#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "CallOfProModCharacter.h"
#include "CallOfProModGameMode.h"
#include "CallOfProModPlayerController.h"
#include "Camera/CameraComponent.h"
#include "Editor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FileHelpers.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/WorldSettings.h"
#include "GameMapsSettings.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "UObject/Package.h"

namespace
{
	const ACallOfProModGameMode* GetFirstPersonDefaults()
	{
		UClass* Mode = LoadClass<ACallOfProModGameMode>(nullptr, *UGameMapsSettings::GetGlobalDefaultGameMode());
		return Mode ? Mode->GetDefaultObject<ACallOfProModGameMode>() : nullptr;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCallOfProModStartupMapTest, "CallOfProMod.FirstPerson.StartupMap",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FCallOfProModStartupMapTest::RunTest(const FString& Parameters)
{
	const FString Map = UGameMapsSettings::GetGameDefaultMap();
	if (!TestEqual(TEXT("Default game map"), Map, FString(TEXT("/Game/FirstPerson/Lvl_FirstPerson"))))
	{
		return false;
	}
	TestEqual(TEXT("Editor opens the game map"), GetDefault<UGameMapsSettings>()->EditorStartupMap.GetLongPackageName(), Map);

	UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!World || World->GetPackage()->GetName() != Map)
	{
		TArray<UPackage*> DirtyMaps;
		FEditorFileUtils::GetDirtyWorldPackages(DirtyMaps);
		if (!TestTrue(TEXT("Save any edited levels before switching maps"), DirtyMaps.IsEmpty()))
		{
			return false;
		}
		World = UEditorLoadingAndSavingUtils::LoadMap(Map);
	}
	if (!TestNotNull(TEXT("Startup map loads"), World))
	{
		return false;
	}
	TestEqual(TEXT("Loaded level"), World->GetPackage()->GetName(), Map);
	TestTrue(TEXT("Level contains a player start"), static_cast<bool>(TActorIterator<APlayerStart>(World)));

	const ACallOfProModGameMode* Mode = GetFirstPersonDefaults();
	if (!TestNotNull(TEXT("Configured game mode derives from CallOfProModGameMode"), Mode))
	{
		return false;
	}
	TestFalse(TEXT("Game mode can be spawned"), Mode->GetClass()->HasAnyClassFlags(CLASS_Abstract));
	const UClass* Override = World->GetWorldSettings()->DefaultGameMode.Get();
	TestTrue(TEXT("Level uses the configured game mode"), !Override || Override == Mode->GetClass());
	const auto* Pawn = Cast<ACallOfProModCharacter>(Mode->DefaultPawnClass.GetDefaultObject());
	if (!TestNotNull(TEXT("Game mode spawns a CallOfProMod character"), Pawn))
	{
		return false;
	}
	TestFalse(TEXT("Pawn can be spawned"), Pawn->GetClass()->HasAnyClassFlags(CLASS_Abstract));
	TestNotNull(TEXT("First-person camera"), Pawn->GetFirstPersonCameraComponent());
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCallOfProModDesktopInputTest, "CallOfProMod.FirstPerson.DesktopInput",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FCallOfProModDesktopInputTest::RunTest(const FString& Parameters)
{
	const ACallOfProModGameMode* Mode = GetFirstPersonDefaults();
	if (!TestNotNull(TEXT("Configured game mode"), Mode))
	{
		return false;
	}
	const auto* Controller = Cast<ACallOfProModPlayerController>(Mode->PlayerControllerClass.GetDefaultObject());
	const auto* Pawn = Cast<ACallOfProModCharacter>(Mode->DefaultPawnClass.GetDefaultObject());
	if (!TestNotNull(TEXT("First-person controller"), Controller) || !TestNotNull(TEXT("First-person character"), Pawn))
	{
		return false;
	}

	// Match the contexts applied by SetupInputComponent on desktop against the pawn's actual actions.
	TArray<UInputMappingContext*> Contexts = Controller->DefaultMappingContexts;
	TestFalse(TEXT("Controller can be spawned"), Controller->GetClass()->HasAnyClassFlags(CLASS_Abstract));
	if (!Controller->ShouldUseTouchControls())
	{
		Contexts.Append(Controller->MobileExcludedMappingContexts);
	}
	auto CheckBinding = [this, &Contexts](const UInputAction* Action, const FKey& Key, EInputActionValueType Type)
	{
		const FString Label = FString::Printf(TEXT("%s maps to %s"), *Key.ToString(), *GetNameSafe(Action));
		if (!TestNotNull(Label, Action))
		{
			return;
		}
		TestTrue(Label + TEXT(" with the expected value type"), Action->ValueType == Type);
		TestTrue(Label, Contexts.ContainsByPredicate([Action, &Key](const UInputMappingContext* Context)
		{
			return Context && Context->GetMappings().ContainsByPredicate([Action, &Key](const FEnhancedActionKeyMapping& Mapping)
			{
				return Mapping.Action == Action && Mapping.Key == Key;
			});
		}));
	};
	for (const FKey& Key : { EKeys::W, EKeys::A, EKeys::S, EKeys::D })
	{
		CheckBinding(Pawn->MoveAction, Key, EInputActionValueType::Axis2D);
	}
	CheckBinding(Pawn->MouseLookAction, EKeys::Mouse2D, EInputActionValueType::Axis2D);
	CheckBinding(Pawn->JumpAction, EKeys::SpaceBar, EInputActionValueType::Boolean);
	return !HasAnyErrors();
}

#endif
