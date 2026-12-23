// Render sample presentation data without the engine or external fonts. Weapon marks come from the shipped sheet.
#include "UI/HudLayout.h"

#include <cmath>
#include <iomanip>
#include <iostream>

namespace
{
void Color(unsigned Rgb)
{
	std::cout << '#' << std::hex << std::setw(6) << std::setfill('0') << (Rgb & 0xFFFFFF) << std::dec;
	if (const unsigned Opacity = Rgb >> 24)
	{
		std::cout << "' opacity='" << Opacity / 255.0;
	}
}

struct FSvgPainter
{
	void Rect(float X, float Y, float W, float H, unsigned Rgb) const
	{
		std::cout << "<rect x='" << X << "' y='" << Y << "' width='" << W << "' height='" << H << "' fill='";
		Color(Rgb);
		std::cout << "'/>\n";
	}

	void WeaponMark(float X, float Y, float Scale, int Id, unsigned Rgb) const
	{
		using Sheet = ProMod::FWeaponSheet;
		static int Masks = 0;
		++Masks;
		const float W = Sheet::MarkWidth * Scale, H = Sheet::MarkHeight * Scale;
		std::cout << "<mask id='mark" << Masks << "'><svg x='" << X << "' y='" << Y << "' width='" << W << "' height='" << H
			<< "' viewBox='" << Id % Sheet::Columns * Sheet::MarkWidth << ' ' << Id / Sheet::Columns * Sheet::MarkHeight << ' '
			<< Sheet::MarkWidth << ' ' << Sheet::MarkHeight << "'><image href='../../Resources/FrontEnd/WeaponMarks.png' width='"
			<< Sheet::MarkWidth * Sheet::Columns << "' height='" << Sheet::MarkHeight * Sheet::Rows
			<< "'/></svg></mask>\n<rect x='" << X << "' y='" << Y << "' width='" << W << "' height='" << H
			<< "' mask='url(#mark" << Masks << ")' fill='";
		Color(Rgb);
		std::cout << "'/>\n";
	}

	void Line(float X1, float Y1, float X2, float Y2, float Thickness, unsigned Rgb) const
	{
		std::cout << "<line x1='" << X1 << "' y1='" << Y1 << "' x2='" << X2 << "' y2='" << Y2
			<< "' stroke-width='" << Thickness << "' stroke='";
		Color(Rgb);
		std::cout << "'/>\n";
	}

	float Label(float X, float Y, float MaxWidth, float Size, unsigned Rgb,
		std::string_view Text, bool bCenter, bool bBold = false) const
	{
		return Write(X, Y, MaxWidth, Size, Rgb, Text, bCenter ? "middle" : "start", bBold);
	}

	float LabelRight(float X, float Y, float MaxWidth, float Size, unsigned Rgb, std::string_view Text) const
	{
		return Write(X, Y, MaxWidth, Size, Rgb, Text, "end", true);
	}

	// Darkens one corner of the screen. Negative radii point left and up.
	void Shade(float X, float Y, float RadiusX, float RadiusY, unsigned Rgb) const
	{
		static int Count = 0;
		std::cout << "<radialGradient id='shade" << ++Count << "'><stop stop-color='";
		std::cout << '#' << std::hex << std::setw(6) << std::setfill('0') << (Rgb & 0xFFFFFF) << std::dec
			<< "' stop-opacity='" << (Rgb >> 24) / 255.0 << "'/><stop offset='1' stop-opacity='0'/></radialGradient>\n"
			<< "<ellipse cx='" << X << "' cy='" << Y << "' rx='" << std::abs(RadiusX) << "' ry='" << std::abs(RadiusY)
			<< "' fill='url(#shade" << Count << ")'/>\n";
	}

private:
	float Write(float X, float Y, float MaxWidth, float Size, unsigned Rgb, std::string_view Text,
		const char* Anchor, bool bBold) const
	{
		if (Text.empty()) return 0.f;
		const float FontSize = (std::min)(0.85f * Size, MaxWidth / (0.72f * Text.size()));
		// The preview has no font metrics. Pin the width it reports.
		const float Span = 0.56f * FontSize * Text.size();
		std::cout << "<text x='" << X << "' y='" << Y + FontSize * 0.35f << "' font-size='" << FontSize
			<< "' textLength='" << Span << "' lengthAdjust='spacingAndGlyphs"
			<< "' font-weight='" << (bBold ? "bold" : "normal") << "' text-anchor='" << Anchor << "' fill='";
		Color(Rgb);
		std::cout << "'>";
		for (char Ch : Text)
		{
			if (Ch == '&') std::cout << "&amp;";
			else if (Ch == '<') std::cout << "&lt;";
			else std::cout << Ch;
		}
		std::cout << "</text>\n";
		return Span;
	}
};

}

int main(int argc, char** argv)
{
	using namespace ProMod;
	const std::string Mode = argc == 2 ? argv[1] : "board";
	if (argc > 2 || (Mode != "board" && Mode != "play" && Mode != "menu"))
	{
		std::cerr << "Usage: preview [board|play|menu]\n";
		return 2;
	}

	FHudControls Controls;
	if (Mode == "menu")
	{
		Controls.Handle(EHudCommand::ToggleMenu);
		Controls.Handle(EHudCommand::Previous);
	}
	// Abstract scenery is only a contrast fixture. No map data is required.
	std::cout << R"svg(<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
<title>Call Of ProMod / HUD preview</title>
<defs>
 <linearGradient id="sky" x2="0" y2="1">
  <stop stop-color="#41667a"/><stop offset="1" stop-color="#ffce96"/>
 </linearGradient>
 <linearGradient id="ground" x2="0" y2="1">
  <stop stop-color="#59666a"/><stop offset="1" stop-color="#192a3b"/>
 </linearGradient>
 <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">
  <path d="M24 0H0V24" fill="none" stroke="#f6eee2" opacity=".11"/>
 </pattern>
</defs>
<path d="M0 0H1280V454H0Z" fill="url(#sky)"/>
<circle cx="1052" cy="158" r="52" fill="#ffe4af"/>
<path d="M0 254L208 188 384 289 609 173 797 257 909 209 1280 302V501H0Z" fill="#6a7b80"/>
<path d="M0 336L373 258 658 354 840 277 1280 346V501H0Z" fill="#485d6b"/>
<path d="M0 454H1280V720H0Z" fill="url(#ground)"/>
<path d="M0 60L382 210V459L0 588ZM1280 122L930 234V467L1280 601Z" fill="#293d4d"/>
<path d="M0 83L359 218V451L0 566ZM1280 145L954 248V450L1280 575Z" fill="#405565"/>
<path d="M0 0H1280V720H0Z" fill="url(#grid)"/>
<path d="M0 279L382 342M1280 310L930 350M0 671L404 472M1280 699L882 465" stroke="#eca065" stroke-width="8" opacity=".7"/>
<g font-family="DejaVu Sans, sans-serif">
)svg";
	FSvgPainter Painter;
	auto Model = BuildHudModel(ExampleScoreboard(), 102);
	Model.Target = 11;
	Model.Kills = {
		{"Gridlock", "deWinter", EHudSide::Orange, EHudSide::Blue, false, false, 5, ""},
		{"rune.BE", "Calibre", EHudSide::Blue, EHudSide::Orange, false, false, 7, ""},
		{"Kestrel", "Foxglove", EHudSide::Blue, EHudSide::Orange, true, false, 0, ""}
	};
	RenderHud(Painter, 1280, 720, Model, Controls, Mode == "board");
	if (Mode == "play")
	{
		RenderGear(Painter, 1280, 720, 1, {"KESTREL", 24, 30, 180, "", false,
			{{EHudGrenade::Frag, "4", 1}, {EHudGrenade::Flash, "5", 1}}});
	}
	std::cout << "</g></svg>\n";
}
