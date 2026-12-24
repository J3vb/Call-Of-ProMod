#pragma once

#include "CoreMinimal.h"
#include "Diagnostics/SupportConsole.h"
#include "GameFramework/HUD.h"
#include "UI/HudModel.h"
#include "UI/LoadoutsMenu.h"
#include "UI/PlayerPreferences.h"
#include "UI/TeamMenu.h"
#include "UI/VideoOptions.h"
#include "ProModHUD.generated.h"

namespace ProMod
{
enum class EFrontPage : uint8 { Play, Home, Levels, SearchDestroy, Servers, Loadout, Profile, Settings, Controls, Mouse, Video, ConfirmVideo, ResetBindings, Demos, Leave, Quit, Classes, Team, Crosshair };
}

/** Local front end and match display. Never advances game state. */
UCLASS()
class CALLOFPROMOD_API AProModHUD : public AHUD
{
	GENERATED_BODY()

public:
	void PresentMatch(const ProMod::FHudInput& Snapshot, uint32 LocalPlayerId);
	virtual void DrawHUD() override;
	virtual void Tick(float DeltaSeconds) override;
	bool HandleInput(const FInputKeyEventArgs& Input);
	void ReleaseBoard() { bTab = bView = false; }
	void CancelSettingInput();
	const ProMod::FDesktopControls& GetDesktopControls() const { return Preferences.Desktop; }
	const ProMod::FVideoOptions& GetVideoOptions() const { return Video; }

	ProMod::EFrontPage GetPage() const { return Page; }
	/** The menu before anything is played in this world. The pause menu of a match or level is not. */
	bool IsMainMenu() const { return Page != ProMod::EFrontPage::Play && !bEnteredPlay; }
	int32 GetSelection() const { return Selection; }
	int32 GetScaleIndex() const { return Controls.ScaleIndex; }
	const ProMod::FCrosshair& GetCrosshair() const { return Preferences.Crosshair; }
	const FString& GetCallsign() const { return Preferences.Callsign; }
	bool IsBoardVisible() const;
	const ProMod::FSupportConsole& GetSupportConsole() const { return Support; }
	bool IsFieldRange() const { return bFieldRange; }
	ProMod::FLoadoutChoice GetActiveLoadout() const { return Preferences.Loadouts.Current().Choice; }
	/** Show the team page. Also lets a seated player move to the other team. */
	void OpenTeams();
	bool IsProModHostSelected() const { return Preferences.bProModHost; }
	bool IsKnifeHostSelected() const { return Preferences.bKnifeHost; }
	int32 GetHostTeams() const { return Preferences.HostTeams; }
	int32 GetHostBots() const { return Preferences.HostBots; }
	int32 GetHostWeather() const { return Preferences.HostWeather; }

	/** Drawing of a weapon as tools/art/weapon_drawings.py names it. A separate scope makes its own drawing. */
	static FString WeaponArtFile(int32 Weapon);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void SetMenuOpen(bool bOpen);
	void Back();
	void OpenClasses();
	void Activate(int32 Direction = 1);
	int32 ItemCount() const;
	int32 BackItem() const;
	/** The row behind a number key on the open page, or INDEX_NONE. */
	int32 DigitItem(const FKey& Key) const;
	bool OffersKnife() const;
	bool OffersWeather() const;
	int32 PointerItem(int32* Direction = nullptr) const;
	void RefreshPractice();
	void RefreshMatch(const class ASearchDestroyGameState& State);
	bool IsFieldMatch() const;
	int32 BindingIndex(int32 Row) const;
	void Equip(int32 WeaponIndex);
	void EquipStartingLoadout();
	bool UsesMatchLoadouts() const;
	void ActivateLoadout(int32 Direction = 1);
	void RefreshLoadoutRules();
	void UpdateClassMenu(const ProMod::FClassMenu& State);
	void ChooseClass();
	void ToggleSpecial();
	void RequestSpecial();
	void RequestLoadout();
	void ChangeArms(int32 Step);
	void RequestArms(int32 Id);
	bool RefreshTeam(const class ASearchDestroyGameState& Rules, const class ASearchDestroyPlayerState* Player);
	void UpdateTeamMenu(const ProMod::FTeamMenu& State);
	void ChooseTeam();
	void DrawTeams();
	void DrawFront();
	void DrawSupport();
	void DrawLoadouts();
	void DrawClasses();
	UFUNCTION()
	void OnLoadoutPawnChanged(APawn* Previous, APawn* Current);
	void SavePreferences();
	void ApplyVolume();
	void DrawSettings();
	void ActivateSetting(int32 Direction);
	void FinishVideo(bool bKeep);
	void CheckVideoTimer();
	bool HandleSettingInput(const FInputKeyEventArgs& Input);
	bool SetSlider(const FVector2D& Pointer, bool bDrag);
	void SetNotice(const FString& Text);
	bool CanChooseLevel() const;
	void QuitToMenu();
	void OpenLevelMenu(ProMod::EFrontPage Menu);
	void ActivateLevel();
	void HostMatch(int32 Route);
	void ActivateServer();
	// Rows below Leave and Back on the server page during a match.
	int32 LobbyItems() const;
	FString LobbyLabel(int32 Item) const;
	void ActivateLobby(int32 Item);
	std::string WaitingText(const class ASearchDestroyGameState& State) const;
	std::string SideText(const ASearchDestroyGameState& State) const;
	std::string PauseText(const ASearchDestroyGameState& State) const;
	void EditInput(FKey Key);
	void PasteDraft(int32 Limit);
	class UProModLanServers* Servers() const;
	class UProModDemos* Demos() const;
	void ActivateDemo();

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Background;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Wordmark;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> RadarPlate;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> LevelPreviews;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> WeaponMarks;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> WeaponSmall;

	// Only the drawing on screen stays in memory.
	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> WeaponArt;

	int32 WeaponArtId = INDEX_NONE;
	void DrawWeapon(int32 Weapon, const FBox2D& Area);
	void DrawSmallWeapon(int32 Weapon, FVector2D Middle, float Scale);

	int32 CurrentLevel = INDEX_NONE;
	ProMod::FHudModel Model;
	ProMod::FSupportConsole Support;
	ProMod::FHudControls Controls;
	ProMod::FPlayerPreferences Preferences;
	ProMod::FVideoOptions Video;
	bool bBinding = false;
	bool bDragging = false;
	double VideoDeadline = 0;
	double NoticeUntil = 0;
	FString Notice;
	ProMod::EFrontPage Page = ProMod::EFrontPage::Play;
	// Page under the previous click. A quick second click only counts on the same page.
	ProMod::EFrontPage ClickPage = ProMod::EFrontPage::Play;
	int32 Selection = 0;
	int32 HomeSelection = 0;
	bool bEnteredPlay = false;
	bool bGamepad = false;
	bool bReverse = false; // Shift or the left trigger is held: a cycling key goes back.
	bool bMatch = false;
	bool bTab = false;
	bool bView = false;
	bool bEditing = false;
	bool bHostFromBrowser = false;
	bool bFieldRange = false;
	bool bClassRules = false;
	ProMod::FClassMenu ClassMenu;
	int32 PendingClass = INDEX_NONE;
	double ClassDeadline = 0;
	ProMod::FTeamMenu TeamMenu;
	int32 PendingTeam = INDEX_NONE;
	double TeamDeadline = 0;
	FTimerHandle LoadoutTimer;
	TWeakObjectPtr<APlayerState> LoadoutOwner;
	TWeakObjectPtr<APlayerState> SpecialOwner;
	TWeakObjectPtr<APlayerState> ArmsOwner;
	TWeakObjectPtr<APlayerState> Removal; // The player waiting for a second press.
	friend struct FLoadoutTestAccess;
	FString Draft;
	FString EditError;
	double NextRosterUpdate = 0;
	FVector2D PreviousPointer = FVector2D(-1, -1);
};
