#include "UI/Crosshair.h"
#include "UI/HudLayout.h"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <utility>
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
	Require(BuildHudModel(Source).PlayClock == "0:00.0", "play clock ends at zero");
	Source.RemainingMs = UINT32_MAX;
	Require(BuildHudModel(Source).Clock == "71582:48", "upper bound");
	const std::pair<std::uint32_t, std::pair<const char*, EHudHurry>> Clocks[] = {
		{105000, {"1:45", EHudHurry::Calm}}, {60001, {"1:01", EHudHurry::Calm}}, {60000, {"1:00", EHudHurry::Soon}},
		{30001, {"0:31", EHudHurry::Soon}}, {30000, {"0:30.0", EHudHurry::Final}}, {23701, {"0:23.8", EHudHurry::Final}},
		{1, {"0:00.1", EHudHurry::Final}}
	};
	for (const auto& [Left, Expected] : Clocks)
	{
		Source.RemainingMs = Left;
		const auto Timed = BuildHudModel(Source);
		Require(Timed.PlayClock == Expected.first && Timed.Hurry == Expected.second, "play clock color and tenths");
	}
	Source.Phase = EHudPhase::MatchOver;
	Source.Winner = EHudSide::Blue;
	const auto Ended = BuildHudModel(Source);
	Require(Ended.Clock == "--:--" && Ended.PlayClock.empty() && Ended.Objective == "BLUE WINS MATCH", "winner supersedes site");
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
	float Label(float X, float Y, float W, float H, unsigned Color, std::string_view Text, bool bCenter, bool = false)
	{
		return Add(bCenter ? X - W / 2 : X, Y, W, H, Color, Text);
	}
	float LabelRight(float X, float Y, float W, float H, unsigned Color, std::string_view Text)
	{
		return Add(X - W, Y, W, H, Color, Text);
	}
	void WeaponMark(float X, float Y, float Scale, int Id, unsigned Color) const
	{
		Require(HasWeaponMark(Id), "mark in the sheet");
		Rect(X, Y, WeaponMarkSpan(Id) * Scale, FWeaponSheet::MarkHeight * Scale, Color);
	}
	void Shade(float X, float Y, float RadiusX, float RadiusY, unsigned Color) const
	{
		Rect((std::min)(X, X + RadiusX), (std::min)(Y, Y + RadiusY), std::abs(RadiusX), std::abs(RadiusY), Color);
	}
	bool Has(std::string_view Title) const
	{
		return std::any_of(Labels.begin(), Labels.end(), [Title](const FLabel& L) { return L.Text == Title; });
	}
	float Add(float Left, float Y, float W, float H, unsigned Color, std::string_view Text)
	{
		Labels.push_back({Left, Y, W, std::string(Text)});
		Rect(Left, Y - H / 2, W, H, Color);
		return (std::min)(W, .5f * H * Text.size());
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

void CheckMarks()
{
	Require(WeaponMarkCount <= FWeaponSheet::Columns * FWeaponSheet::Rows && !HasWeaponMark(-1) && !HasWeaponMark(WeaponMarkCount), "mark IDs");
	Require(FWeaponSheet::MarkHeight < 26, "marks fit between two kill lines");
	for (int Id = 0; Id < WeaponMarkCount; ++Id)
	{
		Require(WeaponMarkSpan(Id) > 20 && WeaponMarkSpan(Id) <= FWeaponSheet::MarkWidth, "mark stays in its cell");
	}
}

// A long kill list, a tied late match and a belt-fed magazine at each size.
void CheckPlay(const FProbe& Size, int ScaleIndex)
{
	auto Input = ExampleScoreboard();
	Input.Blue.Score = Input.Orange.Score = 10;
	auto Model = BuildHudModel(Input, 102);
	Model.Target = 11;
	for (int I = 0; I < 4; ++I)
	{
		Model.Kills.push_back({"WWWWWWWWWWWWWWWWWWWW", "Foxglove", EHudSide::Orange, EHudSide::Blue, false, false, I == 1 ? -1 : I, "GOSHAWK S"});
	}
	Model.Kills.back() = {"", "Calibre", EHudSide::Unassigned, EHudSide::Orange, false, false, -1, "DIED", .4f};
	FProbe Probe = Size;
	RenderHud(Probe, Size.Width, Size.Height, Model, {EHudOverlay::Play, 0, ScaleIndex}, false);
	const float Scale = (std::min)(Size.Width / 1280, Size.Height / 720) * (1 + .15f * ScaleIndex);
	RenderGear(Probe, Size.Width, Size.Height, Scale, {"GOSHAWK S", 100, 100, 200, "R   RELOAD", true,
		{{EHudGrenade::Frag, "4", 1}, {EHudGrenade::Flash, "5", 0}, {EHudGrenade::Smoke, "6", 1}}});
	Require(Probe.Has("0:23.8") && Probe.Has("SITE B ACTIVE") && Probe.Has("ROUND 8"), "clock and objective");
	Require(Probe.Has("GOSHAWK S") && Probe.Has("DIED") && Probe.Has("4") && !Probe.Has("5") && Probe.Has("6"), "kill causes and carried grenades");
	const auto Last = std::max_element(Probe.Labels.begin(), Probe.Labels.end(),
		[&](const auto& A, const auto& B) { return (A.Text == "Calibre" ? A.Y : 0) < (B.Text == "Calibre" ? B.Y : 0); });
	Require(Last->Y > Probe.Find("WWWWWWWWWWWWWWWWWWWW").Y && Last->Y < Probe.Find("10").Y, "newest kill stands lowest, above the score");
	const float Center = Size.Width / 2;
	for (const auto& Label : Probe.Labels)
	{
		Require(Label.Y > Size.Height * .55f || Label.X > Center || Label.X + Label.Width < Center, "centre stays free");
	}
	FProbe Dead = Size;
	RenderHud(Dead, Size.Width, Size.Height, Model, {EHudOverlay::Play, 0, ScaleIndex}, false);
	const size_t Others = Dead.Labels.size();
	RenderWatched(Dead, Size.Width, Size.Height, Scale, "MMMMMMMMMMMMMMMMMMMM", "GOSHAWK S");
	Require(Dead.Has("MMMMMMMMMMMMMMMMMMMM") && Dead.Has("GOSHAWK S"), "a dead player reads who is watched and with which weapon");
	for (size_t I = Others; I < Dead.Labels.size(); ++I)
	{
		const auto& Label = Dead.Labels[I];
		Require(Label.Y > Size.Height * .55f + 21 * Scale && Label.Y < Size.Height, "the watched teammate stays below the centre");
		for (size_t J = 0; J < Others; ++J)
		{
			const auto& Other = Dead.Labels[J];
			Require(std::abs(Label.Y - Other.Y) > 14 * Scale || Label.X + Label.Width <= Other.X || Other.X + Other.Width <= Label.X,
				"the watched teammate leaves the rest of the HUD readable");
		}
	}
	float Alpha = 0;
	for (float Step : {0.f, .5f, 1.f})
	{
		const float Next = (HudColor::WithAlpha(0xFFFFFF, Step) >> 24) / 255.f;
		Require(Next > Alpha, "a faded color never becomes opaque again");
		Alpha = Next;
	}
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
				Require(Probe.Has("ROUND 0") || Overlay == EHudOverlay::Board, "HUD is visible");
			}
			CheckPlay(Size, I);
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
	for (unsigned Light : {Muted, Ink, Blue, Orange, Accent, Warning, Friend, Enemy, Signal, Soon, Final})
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
	Require(Model.PlayClock.empty() && !Model.Blue.Rounds, "practice has no clock or rounds");
	RenderHud(Probe, 1280, 720, Model, {}, true);
	Require(Probe.Find("PRACTICE").Y == Probe.Find("1 PLAYER").Y, "practice player count");
	Require(Probe.Find("Custom player").Y == Probe.Find("YOU").Y, "practice highlights the correct player");
	for (const auto& Label : Probe.Labels)
	{
		Require(Label.Text != "SEARCH & DESTROY" && Label.Text != Model.Objective && Label.Text != Model.Clock &&
			Label.Text != "DEFEND" && Label.Text != "ATTACK", "practice has no competitive metadata");
	}
}

void CheckHitMarker()
{
	struct FLines
	{
		struct FLine { float X1, Y1, X2, Y2, Wide; unsigned Color; };
		std::vector<FLine> Lines{};
		void Line(float X1, float Y1, float X2, float Y2, float Wide, unsigned Color) { Lines.push_back({X1, Y1, X2, Y2, Wide, Color}); }
	};
	const auto Draw = [](float Feedback, bool bKill)
	{
		FLines Probe;
		RenderHitMarker(Probe, 640, 360, 1, Feedback, bKill);
		return Probe.Lines;
	};
	Require(Draw(0, false).empty() && Draw(-1, true).empty(), "no marker without a hit");
	const auto Hit = Draw(1, false), Kill = Draw(1, true), Late = Draw(.2f, false);
	Require(Hit.size() == 8 && Kill.size() == 8 && Late.size() == 8, "four strokes with an edge");
	float X = 0, Y = 0;
	for (const auto& Line : Hit)
	{
		Require(std::abs(Line.X1 - 640) > 5 && std::abs(Line.Y1 - 360) > 5, "the marker leaves the aiming point free");
		X += Line.X1 + Line.X2 - 1280;
		Y += Line.Y1 + Line.Y2 - 720;
	}
	Require(std::abs(X) < .01f && std::abs(Y) < .01f, "the marker is centred");
	Require(std::abs(Kill[7].X2 - 640) > std::abs(Hit[7].X2 - 640) && Kill[7].Wide > Hit[7].Wide && Kill[7].Color != Hit[7].Color,
		"a kill differs in size and color");
	Require(Hit[0].Wide > Hit[7].Wide && (Late[7].Color >> 24) < (Hit[7].Color >> 24), "dark edge and fade");
}

void CheckOutline()
{
	FProbe Probe{1280, 720};
	THudInk<FProbe>{Probe, 1.f}.Outline(640, 360, 106, 18, HudColor::Signal, "A   61 m");
	const auto& Front = Probe.Labels.back();
	bool bLeft = false, bRight = false, bAbove = false, bBelow = false;
	for (const auto& Label : Probe.Labels)
	{
		Require(Label.Text == Front.Text, "every layer repeats the label");
		bLeft |= Label.X < Front.X;
		bRight |= Label.X > Front.X;
		bAbove |= Label.Y < Front.Y;
		bBelow |= Label.Y > Front.Y;
	}
	Require(Front.X == 640 - 53 && Front.Y == 360 && bLeft && bRight && bAbove && bBelow, "dark edge on every side");
}

struct FArea { float X, Y, W, H; unsigned Color; };
struct FAreas
{
	std::vector<FArea> List;
	void Rect(float X, float Y, float W, float H, unsigned Color) { List.push_back({X, Y, W, H, Color}); }
	unsigned At(float X, float Y) const
	{
		unsigned Found = 0;
		for (const auto& Area : List)
		{
			if (X <= Area.X || X >= Area.X + Area.W || Y <= Area.Y || Y >= Area.Y + Area.H) continue;
			Require(!Found, "no part of the crosshair is painted twice");
			Found = Area.Color;
		}
		return Found;
	}
};

void CheckCrosshair()
{
	using Cross = FCrosshair;
	Cross Look;
	Require(Look.HasCross() && !Look.HasDot() && Look.FollowsSpread(), "default crosshair");
	Look.Set(Cross::Length, 1000);
	Require(Look.Values[Cross::Length] == Cross::Rows[Cross::Length].Default, "a damaged setting returns to the default");
	for (int Row = 0; Row < Cross::Count; ++Row)
	{
		const auto& R = Cross::Rows[Row];
		Require(R.Min <= R.Default && R.Default <= R.Max && (R.Max - R.Min) % R.Step == 0 && (R.Default - R.Min) % R.Step == 0, "row limits");
		if (!Cross::IsSize(Row)) continue;
		Look.Slide(Row, 2.f);
		Look.Change(Row, 1);
		Require(Look.Values[Row] == R.Max && Look.Fraction(Row) == 1.f, "slider end");
		Look.Slide(Row, -1.f);
		Look.Change(Row, -1);
		Require(Look.Values[Row] == R.Min && Look.Fraction(Row) == 0.f, "slider start");
	}
	Look.Reset();
	Look.Change(Cross::Color, -1);
	Require(Look.Values[Cross::Color] == Cross::Rows[Cross::Color].Max, "colors wrap");

	// Every style, extreme and default sizes, see-through, at common screen heights.
	for (int Style = 0; Style <= Cross::CrossDot; ++Style)
	for (int Size = 0; Size < 3; ++Size)
	for (int Gap : {0, 12})
	for (float Scale : {1.f, 1.5f, 2.f, 3.f})
	for (float Cone : {0.f, 41.3f})
	{
		Look.Reset();
		for (int Row = Cross::Length; Row < Cross::Opacity; ++Row)
		{
			Look.Values[Row] = Size == 0 ? Cross::Rows[Row].Min : Size == 1 ? Cross::Rows[Row].Default : Cross::Rows[Row].Max;
		}
		Look.Values[Cross::Style] = Style;
		Look.Values[Cross::Gap] = Gap;
		Look.Values[Cross::Opacity] = 50;
		FAreas Areas;
		RenderCrosshair(Areas, Look, 640, 360, Scale, Cone);
		Require(Areas.List.empty() == (Style == Cross::Off), "only Off draws nothing");
		if (Areas.List.empty()) continue;
		float Left = 9999, Right = 0, Top = 9999, Bottom = 0;
		for (const auto& Area : Areas.List)
		{
			Require(Area.X == std::floor(Area.X) && Area.Y == std::floor(Area.Y) && Area.W >= 1 && Area.H >= 1 &&
				Area.W == std::floor(Area.W) && Area.H == std::floor(Area.H), "whole pixels");
			Left = (std::min)(Left, Area.X);
			Top = (std::min)(Top, Area.Y);
			Right = (std::max)(Right, Area.X + Area.W);
			Bottom = (std::max)(Bottom, Area.Y + Area.H);
		}
		Require(Right - Left == Bottom - Top && std::abs(Left + Right - 1280) <= 1 && std::abs(Top + Bottom - 720) <= 1, "centred and square");
		for (float Y = Top + .5f; Y < Bottom; ++Y) for (float X = Left + .5f; X < Right; ++X)
		{
			const unsigned Here = Areas.At(X, Y);
			Require(Here == Areas.At(Left + Right - X, Y) && Here == Areas.At(X, Top + Bottom - Y), "symmetrical");
		}
	}

	const auto Width = [](const Cross& Shape, float Cone)
	{
		FAreas Areas;
		RenderCrosshair(Areas, Shape, 640, 360, 1.f, Cone);
		float Right = 0;
		for (const auto& Area : Areas.List) Right = (std::max)(Right, Area.X + Area.W);
		return Right;
	};
	Look.Reset();
	Require(Width(Look, 40) == Width(Look, 0) + 37 && Width(Look, 2) == Width(Look, 0), "opens with the spread from its own gap");
	Look.Change(Cross::Spread, 1);
	Require(Width(Look, 40) == Width(Look, 0), "a fixed crosshair stays still");
}
}

int main()
{
	CheckCrosshair();
	CheckOutline();
	CheckHitMarker();
	CheckSnapshot();
	CheckStats();
	CheckMarks();
	CheckMenu();
	CheckLayout();
	CheckPractice();
	std::cout << "PASS HUD projection, controls, crosshair, 36 viewport/overlay/scale combinations, stacked rosters, practice, contrast\n";
}
