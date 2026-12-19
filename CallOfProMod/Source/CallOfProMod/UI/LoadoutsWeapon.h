#pragma once

namespace ProMod
{
// Side profiles of the Field models in a 420 x 138 logical canvas.
template<class TPainter>
void DrawLoadoutWeapon(TPainter& P, float X, float Y, float S, int Slot)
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

	if (Slot == 2)
	{
		// Harrier. Raked grip, raised rear sight and long two-tone slide.
		Stroke(156, 56, 134, 121, 37, Steel);
		Stroke(154, 60, 135, 120, 30, Shade);
		for (int I = 0; I < 6; ++I) Stroke(141-I*3, 73+I*8, 159-I*3, 73+I*8, 3, Cut);
		Bar(110, 119, 45, 6, Edge);
		Stroke(150, 79, 200, 79, 4, Steel);
		Stroke(200, 81, 206, 54, 4, Steel);
		Stroke(177, 52, 181, 71, 5, Brass);
		Stroke(115, 42, 141, 52, 10, Shade);
		Bar(130, 39, 151, 15, Shade);
		Bar(205, 51, 61, 8, Steel);
		for (int I = 0; I < 5; ++I) Bar(211 + I*12, 55, 5, 5, Cut);
		Bar(132, 21, 166, 25, Steel);
		Bar(132, 21, 166, 4, Edge);
		Bar(226, 28, 72, 12, Shade);
		Bar(221, 22, 3, 22, Cut);
		Bar(295, 23, 4, 20, Edge);
		Bar(134, 13, 14, 8, Steel);
		Bar(284, 15, 5, 7, Edge);
		for (int I = 0; I < 5; ++I) Stroke(139+I*5, 42, 143+I*5, 27, 2, Cut);
		Bar(177, 29, 34, 8, Cut);
		Bar(180, 31, 24, 3, Brass);
		return;
	}

	if (Slot == 3)
	{
		// Shrike. Compact solid stock and a swept magazine.
		Bar(68, 34, 14, 49, Shade);
		Stroke(75, 49, 137, 39, 29, Steel);
		Bar(81, 26, 62, 18, Steel);
		Bar(84, 26, 53, 3, Edge);
		Stroke(139, 38, 178, 45, 18, Shade);
		Stroke(196, 50, 180, 104, 20, Steel);
		Stroke(195, 59, 182, 103, 13, Shade);
		Bar(168, 102, 24, 4, Edge);
		Bar(196, 75, 33, 3, Steel);
		Bar(225, 50, 3, 28, Steel);
		Stroke(210, 57, 214, 69, 3, Edge);
		Stroke(244, 51, 252, 92, 33, Shade);
		Stroke(250, 85, 270, 122, 33, Shade);
		for (int I = 0; I < 4; ++I)
		{
			Stroke(235+I*6, 62, 242+I*6, 89, 2, Steel);
			Stroke(242+I*6, 89, 259+I*6, 121-I*3, 2, Steel);
		}
		Stroke(253, 129, 286, 111, 5, Edge);
		Bar(295, 28, 57, 16, Shade);
		Bar(333, 26, 19, 20, Steel);
		Bar(348, 27, 4, 18, Edge);
		Bar(161, 24, 163, 27, Steel);
		Bar(169, 22, 151, 4, Edge);
		Bar(176, 12, 8, 10, Steel);
		Bar(308, 11, 6, 12, Steel);
		Bar(178, 50, 89, 10, Shade);
		Bar(190, 31, 39, 11, Cut);
		Bar(194, 34, 28, 4, Brass);
		Bar(264, 31, 46, 26, Shade);
		for (int I = 0; I < 6; ++I) Bar(268 + I*7, 35, 3, 18, Cut);
		return;
	}

	if (Slot == 4)
	{
		// Osprey. Skeleton stock, ribbed pump and parallel tubes.
		Bar(16, 36, 11, 52, Steel);
		Bar(27, 37, 76, 19, Wood);
		Bar(30, 36, 56, 4, Brass);
		Bar(34, 46, 34, 6, Cut);
		Stroke(27, 83, 60, 84, 10, Wood);
		Stroke(57, 84, 103, 51, 10, Wood);
		Stroke(63, 85, 96, 61, 3, Brass);
		Stroke(126, 62, 110, 114, 18, Steel);
		Stroke(125, 68, 111, 114, 11, Shade);
		Bar(100, 112, 22, 5, Edge);
		Bar(125, 80, 31, 3, Steel);
		Stroke(155, 81, 162, 62, 3, Steel);
		Stroke(139, 60, 145, 75, 3, Brass);
		Bar(189, 40, 211, 13, Steel);
		Bar(189, 40, 211, 3, Edge);
		Bar(189, 56, 196, 12, Shade);
		Bar(380, 56, 5, 12, Brass);
		Bar(389, 38, 14, 16, Shade);
		Bar(399, 38, 4, 16, Edge);
		Bar(356, 37, 13, 34, Steel);
		Stroke(358, 38, 365, 23, 5, Edge);
		Bar(365, 23, 4, 16, Shade);
		Bar(94, 37, 109, 27, Steel);
		Bar(96, 36, 106, 3, Edge);
		Bar(124, 26, 18, 11, Shade);
		Bar(125, 25, 16, 3, Edge);
		Bar(119, 44, 71, 14, Cut);
		Bar(125, 47, 43, 7, Brass);
		Bar(130, 64, 58, 5, Wood);
		Bar(208, 50, 78, 24, Wood);
		Bar(213, 51, 64, 3, Brass);
		for (int I = 0; I < 8; ++I) Bar(218 + I*8, 55, 5, 18, Cut);
		for (int I = 0; I < 3; ++I) Bar(210 + I*41, 34, 38, 6, Shade);
		return;
	}

	if (Slot == 1 || Slot == 5)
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
		if (Slot == 5)
		{
			Stroke(132, 26, 127, 49, 6, Shade);
			Stroke(171, 26, 184, 49, 6, Shade);
			Bar(87, 17, 114, 10, Steel);
			Bar(87, 17, 114, 2, Edge);
			Bar(84, 13, 27, 18, Shade);
			Bar(87, 13, 4, 18, Brass);
			Bar(188, 12, 32, 20, Steel);
			Bar(188, 12, 32, 3, Edge);
			Bar(211, 12, 3, 20, Brass);
			Bar(217, 12, 4, 20, Shade);
			for (int I = 0; I < 2; ++I) Bar(129 + 39*I, 14, 7, 16, Shade);
			Bar(145, 8, 13, 23, Shade);
			Bar(142, 7, 19, 5, Edge);
			Bar(149, 19, 5, 5, Brass);
		}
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
