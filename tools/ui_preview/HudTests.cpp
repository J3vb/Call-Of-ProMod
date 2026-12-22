#include "UI/HudLayout.h"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <vector>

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

void CheckStats()
{
	auto Input = ExampleScoreboard();
	const auto Match = BuildHudModel(Input, 102);
	const auto& Local = Match.Blue.Players[1];
	Require(Local.Label == "Kestrel" && Match.LocalLabel == Local.Label && Local.bLocal, "local name and marker");
	Require(Local.Stats == std::array<std::string, 5>{"1080", "8", "4", "5", "18"}, "stat column order");
	Require(Local.Signal == 4 && Match.Orange.Players[2].Signal == 2, "request latency affects signal levels");
	Require(Match.Blue.Occupied == 5 && Match.Orange.Occupied == 5, "occupied rows include eliminated players");
	Input.Blue.Slots[0] = {101, true, "  Kee\nper\xE2\x80\xAE", 0};
	Input.Blue.Slots[1] = {102, true};
	Input.Blue.Slots[2].Ping = -1;
	Input.Blue.Slots[3].Ping = 0;
	Input.Blue.Slots[4].Ping = 120;
	Input.Orange.Slots[0].Id = 0;
	const auto Updated = BuildHudModel(Input, 102);
	const auto& Rows = Updated.Blue.Players;
	Require(Rows[0].Label == "Keeper" && Rows[0].Stats[0] == "0" && Rows[0].Stats[1] == "-", "sanitize and distinguish zero from missing");
	Require(Rows[1].Label == "Player 102" && Rows[1].Signal == 0 && Rows[1].Stats[4] == "-", "no stale example data");
	Require(Rows[2].Signal == 0 && Rows[2].Stats[4] == "-" && Rows[3].Signal == 4 &&
		Rows[3].Stats[4] == "0" && Rows[4].Signal == 1, "invalid, zero and high ping");
	Require(Updated.Orange.Occupied == 4 && Updated.Orange.Players[0].Label == "Open slot", "ignore stale empty slot");
	Require(HudName("1234567890123456789\xC3\xA9!", 5) == "1234567890123456789\xC3\xA9", "retain complete UTF-8 glyph");
	Require(HudName("\xE2\x80", 5) == "Player 5" && HudName("\xC0\x80", 5) == "Player 5", "discard malformed names");
}

struct FProbe
{
	float Width;
	float Height;
	struct FLabel
	{
		float X;
		float Y;
		float Width;
		std::string Text;
	};
	std::vector<FLabel> Labels{};

	void Rect(float X, float Y, float W, float H, unsigned) const
	{
		Require(X >= 0 && Y >= 0 && W > 0 && H > 0 && X + W <= Width && Y + H <= Height, "viewport bounds");
	}
	void Line(float X1, float Y1, float X2, float Y2, float Thickness, unsigned Color) const
	{
		Rect(X1 - Thickness / 2, Y1 - Thickness / 2, Thickness, Thickness, Color);
		Rect(X2 - Thickness / 2, Y2 - Thickness / 2, Thickness, Thickness, Color);
	}
	void Label(float X, float Y, float W, float H, unsigned Color, std::string_view Text, bool bCenter, bool = false)
	{
		const float Left = bCenter ? X - W / 2 : X;
		Labels.push_back({Left, Y, W, std::string(Text)});
		Rect(Left, Y - H / 2, W, H, Color);
	}
	const FLabel& Find(std::string_view Title) const
	{
		auto Found = std::find_if(Labels.begin(), Labels.end(), [Title](const FLabel& L) { return L.Text == Title; });
		Require(Found != Labels.end(), "expected scoreboard label");
		return *Found;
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
				Require(Probe.Labels.size() >= 12, "HUD is visible");
			}
			FProbe Board = Size;
			RenderHud(Board, Size.Width, Size.Height, BuildHudModel(ExampleScoreboard(), 102), {EHudOverlay::Play, 0, I}, true);
			Require(Board.Find("BLUE").Y < Board.Find("Kestrel").Y && Board.Find("Kestrel").Y < Board.Find("ORANGE").Y,
				"teams are stacked with player names beneath");
			Require(Board.Find("Kestrel").Y == Board.Find("YOU").Y && Board.Find("1080").Y == Board.Find("YOU").Y, "local marker stays on player row");
			Require(Board.Find("SCORE").X < Board.Find("KILLS").X && Board.Find("KILLS").X < Board.Find("ASSISTS").X &&
				Board.Find("ASSISTS").X < Board.Find("DEATHS").X && Board.Find("DEATHS").X < Board.Find("PING (ms)").X, "column order");
			for (const auto& Label : Board.Labels)
			{
				for (const auto& Other : Board.Labels)
				{
					if (&Label == &Other || Label.Y != Other.Y) continue;
					Require(Label.X + Label.Width <= Other.X || Other.X + Other.Width <= Label.X, "scoreboard label boxes never overlap");
				}
			}
		}
	}
	using namespace HudColor;
	for (unsigned Light : {Muted, Ink, Blue, Orange, Accent, Warning, Friend, Enemy})
	{
		Require((Luminance(Light) + 0.05) / (Luminance(Tile) + 0.05) >= 4.5, "text contrast");
	}
}

void CheckPractice()
{
	FHudInput Input;
	Input.bPractice = true;
	Input.Blue.Slots[0] = {8, true, "Custom player"};
	FProbe Probe{1280, 720};
	const auto Model = BuildHudModel(Input, 8);
	RenderHud(Probe, 1280, 720, Model, {}, false);
	Require(Probe.Labels.empty(), "practice has no persistent match overlay");
	RenderHud(Probe, 1280, 720, Model, {}, true);
	Require(Probe.Find("PRACTICE").Y == Probe.Find("1 PLAYER").Y, "practice player count");
	Require(Probe.Find("Custom player").Y == Probe.Find("YOU").Y, "practice highlights the correct player");
	for (const auto& Label : Probe.Labels)
	{
		Require(Label.Text != "SEARCH & DESTROY" && Label.Text != Model.Objective && Label.Text != Model.Clock &&
			Label.Text != "DEFEND" && Label.Text != "ATTACK", "practice has no competitive metadata");
	}
}
}

int main()
{
	CheckSnapshot();
	CheckStats();
	CheckMenu();
	CheckLayout();
	CheckPractice();
	std::cout << "PASS HUD projection, controls, 36 viewport/overlay/scale combinations, stacked rosters, practice, contrast\n";
}
