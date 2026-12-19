#pragma once

namespace ProMod
{
// Side profiles of the Field models in a 420 x 138 logical canvas.
template<class TPainter>
void DrawLoadoutWeapon(TPainter& P, float X, float Y, float S, bool bAlder)
{
	constexpr unsigned Edge = 0xDCE9EE, Steel = 0x9FB7C3, Shade = 0x618091, Cut = 0x243945;
	constexpr unsigned Brass = 0xFFBD70, Wood = 0xD28C55;
	const auto Bar = [&](float A, float B, float W, float H, unsigned Tint)
	{
		P.Rect(X + A * S, Y + B * S, W * S, H * S, Tint);
	};
	const auto Stroke = [&](float A, float B, float C, float D, float Width, unsigned Tint)
	{
		P.Line(X + A * S, Y + B * S, X + C * S, Y + D * S, Width * S, Tint);
	};

	if (bAlder)
	{
		// Raised leaf sight, long walnut stock and exposed bolt handle.
		Bar(302, 51, 100, 8, Steel);
		Bar(302, 51, 100, 2, Edge);
		Bar(396, 51, 3, 8, Shade);
		Bar(380, 46, 11, 14, Shade);
		Bar(384, 36, 4, 12, Edge);
		Bar(105, 49, 72, 12, Steel);
		Bar(105, 49, 72, 3, Edge);
		Bar(145, 44, 31, 5, Shade);
		Bar(144, 69, 22, 8, Steel);
		Stroke(122, 70, 125, 83, 2, Steel);
		Stroke(125, 83, 139, 83, 2, Steel);
		Stroke(139, 83, 143, 71, 2, Steel);
		Stroke(131, 72, 130, 78, 3, Edge);
		Stroke(140, 39, 159, 44, 3, Edge);
		Stroke(140, 39, 140, 35, 3, Steel);
		Stroke(37, 67, 45, 67, 38, Wood);
		Stroke(32, 75, 69, 69, 26, Wood);
		Stroke(59, 57, 78, 70, 18, Wood);
		Stroke(70, 70, 112, 74, 13, Wood);
		Stroke(119, 68, 108, 94, 16, Wood);
		Stroke(105, 65, 211, 65, 13, Wood);
		Stroke(181, 59, 319, 59, 16, Wood);
		Stroke(174, 65, 270, 61, 12, Wood);
		Stroke(24, 50, 67, 50, 3, Brass);
		Stroke(67, 50, 84, 62, 3, Brass);
		Stroke(78, 79, 24, 87, 2, Brass);
		Stroke(112, 78, 104, 98, 3, Brass);
		Stroke(176, 52, 304, 53, 3, Brass);
		Stroke(137, 65, 188, 65, 2, Brass);
		Stroke(117, 52, 120, 66, 4, Shade);
		Stroke(117, 52, 120, 66, 2, Edge);
		Bar(18, 47, 4, 43, Steel);
		Bar(46, 63, 7, 7, Cut);
		Bar(48, 65, 3, 3, Brass);
		Bar(116, 63, 9, 9, Shade);
		Bar(118, 64, 4, 3, Edge);
		Bar(133, 48, 5, 13, Shade);
		Bar(205, 49, 7, 22, Steel);
		Bar(306, 51, 8, 16, Steel);
		Bar(326, 53, 7, 14, Shade);
		Bar(207, 60, 3, 3, Cut);
		Bar(308, 60, 3, 3, Cut);
		return;
	}

	// Kestrel's open stock, raked grip and curved magazine.
	Stroke(43, 71, 59, 69, 8, Steel);
	Stroke(59, 69, 106, 45, 7, Steel);
	Stroke(63, 69, 104, 48, 2, Shade);
	Stroke(147, 63, 181, 63, 3, Steel);
	Stroke(169, 54, 171, 59, 3, Steel);
	Stroke(153, 55, 142, 91, 17, Steel);
	Stroke(153, 63, 144, 94, 10, Shade);
	Stroke(194, 73, 205, 109, 29, Shade);
	for (int I = 0; I < 4; ++I)
	{
		const float U = 183.f + I * 7.f;
		Stroke(U, 73, U + 10, 123, 2, Steel);
	}
	Bar(182, 91, 34, 3, Steel);
	Bar(186, 106, 34, 3, Steel);
	Bar(190, 121, 34, 6, Edge);
	Bar(32, 31, 10, 47, Steel);
	Bar(42, 33, 80, 14, Shade);
	Bar(39, 30, 58, 18, Steel);
	Bar(40, 28, 48, 4, Edge);
	Bar(46, 41, 31, 4, Shade);
	Bar(316, 31, 71, 10, Steel);
	Bar(365, 30, 23, 13, Shade);
	Bar(383, 30, 5, 13, Edge);
	Bar(134, 13, 7, 13, Steel);
	Bar(316, 13, 6, 13, Steel);
	Bar(126, 23, 201, 5, Shade);
	for (int I = 0; I < 17; ++I) Bar(129 + 12 * I, 21, 7, 4, Edge);
	Bar(119, 27, 212, 21, Steel);
	Bar(119, 27, 212, 3, Edge);
	Bar(127, 48, 200, 8, Shade);
	Bar(175, 54, 40, 17, Steel);
	Bar(180, 59, 23, 6, Shade);
	Bar(156, 33, 38, 10, Cut);
	Bar(160, 35, 26, 3, Brass);
	Bar(218, 26, 5, 29, Cut);
	Bar(226, 33, 99, 11, Cut);
	for (int I = 0; I < 7; ++I) Bar(229 + I * 14, 50, 8, 3, Cut);
	for (int I = 0; I < 7; ++I) Stroke(235 + I * 14, 33, 229 + I * 14, 44, 4, Brass);
	Stroke(152, 33, 142, 43, 4, Shade);
	Stroke(146, 52, 140, 58, 3, Cut);
	Stroke(310, 22, 316, 14, 3, Steel);
	Stroke(132, 22, 136, 14, 3, Steel);
}
}
