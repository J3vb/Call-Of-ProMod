#include "UI/HudLayout.h"

#include <cmath>
#include <cstdlib>
#include <iostream>

namespace
{
using namespace ProMod;

void Require(bool Ok, const char* What)
{
	if (!Ok)
	{
		std::cerr << "FAIL " << What << '\n';
		std::exit(EXIT_FAILURE);
	}
}

void CheckSnapshot()
{
	FHudInput Source;
	Source.Orange.Slots[3] = {512, false};
	const auto Lobby = BuildHudModel(Source, 512);
	Require(Lobby.Clock == "--:--" && Lobby.LocalStatus == "READY", "waiting state");
	Require(Lobby.Orange.Players[3].bLocal && !Lobby.Orange.Players[1].bLocal && Lobby.Blue.Players[0].Label == "Open slot", "empty slots");

	Source.Phase = EHudPhase::Live;
	Source.RemainingMs = 10001;
	Source.bBlueAttacking = false;
	Source.Orange.Score = 4;
	Source.Blue.Slots[0] = {300, true};
	const auto Live = BuildHudModel(Source, 512);
	Require(Live.Clock == "00:11" && !Live.bUrgent && Live.Objective == "SITES A / B", "ceil and urgency");
	Require(Live.Orange.Score == "4" && Live.Orange.bAttacking && !Live.Blue.bAttacking, "attack side");
	Require(Live.LocalStatus == "OUT" && Live.LocalTeam == EHudSide::Orange, "local status");
	Require(Live.Blue.Alive == 1 && Live.Orange.Alive == 0, "living players");

	Source.Phase = EHudPhase::Planted;
	Source.ActiveSite = EHudSite::A;
	Source.RemainingMs = 10000;
	const auto Armed = BuildHudModel(Source);
	Require(Armed.Objective == "SITE A ACTIVE" && Armed.bUrgent && Armed.Clock == "00:10", "exact threshold");
	Require(Armed.LocalStatus == "OBSERVER" && !Armed.Blue.Players[1].bLocal, "zero id observer");
	Source.RemainingMs = 1;
	Require(BuildHudModel(Source).Clock == "00:01", "last millisecond");
	Source.RemainingMs = 0;
	Require(BuildHudModel(Source).Clock == "00:00", "clock never wraps");
	Source.RemainingMs = UINT32_MAX;
	Require(BuildHudModel(Source).Clock == "71582:48", "upper bound");
	Source.Phase = EHudPhase::MatchOver;
	Source.Winner = EHudSide::Blue;
	const auto Ended = BuildHudModel(Source);
	Require(Ended.Clock == "--:--" && Ended.Objective == "BLUE WINS MATCH", "winner supersedes site");
}

void CheckMenu()
{
	FHudControls Menu;
	Require(Menu.Visible(true) == EHudOverlay::Board && Menu.Visible(false) == EHudOverlay::Play, "hold and release");
	Menu.Handle(EHudCommand::ToggleMenu);
	Require(Menu.Visible(true) == EHudOverlay::Menu, "menu takes precedence");
	Menu.Handle(EHudCommand::Previous);
	Require(Menu.Selection == 2, "wrap up");
	for (int Step : {1, 2, 0})
	{
		Menu.Handle(EHudCommand::Select);
		Require(Menu.ScaleIndex == Step && Menu.Overlay == EHudOverlay::Menu, "scale cycle");
	}
	Menu.Handle(EHudCommand::Next);
	Menu.Handle(EHudCommand::Next);
	Menu.Handle(EHudCommand::Select);
	Require(Menu.Visible(false) == EHudOverlay::Board, "pin roster from menu");
	Menu.Handle(EHudCommand::Back);
	Require(Menu.Visible(false) == EHudOverlay::Play, "restore play");
	Menu.Handle(EHudCommand::ToggleMenu);
	Menu.Handle(EHudCommand::Select);
	Require(Menu.Visible(false) == EHudOverlay::Play, "resume");
}

struct FProbe
{
	float Width;
	float Height;
	int Labels = 0;

	void Rect(float X, float Y, float W, float H, unsigned) const
	{
		Require(X >= 0 && Y >= 0 && W > 0 && H > 0 && X + W <= Width && Y + H <= Height, "viewport bounds");
	}
	void Label(float X, float Y, float W, float H, unsigned Color, std::string_view, bool bCenter)
	{
		++Labels;
		Rect(bCenter ? X - W / 2 : X, Y - H / 2, W, H, Color);
	}
};

double Luminance(unsigned Rgb)
{
	const auto Channel = [](unsigned Byte)
	{
		const double V = (Byte & 255) / 255.0;
		return V <= 0.04045 ? V / 12.92 : std::pow((V + 0.055) / 1.055, 2.4);
	};
	return 0.2126 * Channel(Rgb >> 16) + 0.7152 * Channel(Rgb >> 8) + 0.0722 * Channel(Rgb);
}

void CheckLayout()
{
	for (auto Size : {FProbe{1280, 720}, FProbe{1024, 768}, FProbe{3440, 1440}, FProbe{3840, 2160}})
	{
		for (int I = 0; I < 3; ++I)
		{
			for (auto Overlay : {EHudOverlay::Play, EHudOverlay::Menu, EHudOverlay::Board})
			{
				FProbe Probe = Size;
				RenderHud(Probe, Size.Width, Size.Height, BuildHudModel({}), {Overlay, 0, I}, false);
				Require(Probe.Labels >= 12, "HUD is visible");
			}
		}
	}
	using namespace HudColor;
	for (unsigned Light : {Muted, Ink, Blue, Orange, Accent, Warning})
	{
		Require((Luminance(Light) + 0.05) / (Luminance(Tile) + 0.05) >= 4.5, "text contrast");
	}
}
}

int main()
{
	CheckSnapshot();
	CheckMenu();
	CheckLayout();
	std::cout << "PASS HUD projection, controls, 36 viewport/overlay/scale combinations, contrast\n";
}
