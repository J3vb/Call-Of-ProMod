// Standalone portable test executable, deliberately outside Unreal's source tree.
// With an argument it also walks the authored collision boxes of Crash, see tools/test_bot_paths.py.
#include "Bots/BotPaths.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <string>
#include <utility>
#include <vector>

using ProMod::FBotPaths;
using FPoint = FBotPaths::FPoint;

#define REQUIRE(Condition) do { if (!(Condition)) { \
	std::cerr << __FILE__ << ':' << __LINE__ << " failed: " #Condition << '\n'; \
	std::exit(EXIT_FAILURE); \
} } while (false)

struct FBox
{
	double X, Y, Z, W, D, H, Yaw; // Centre, half sizes and degrees.
};

// Upright cylinders against turned boxes. A little stricter than the engine's capsule.
class FBoxWorld final : public FBotPaths::IWorld
{
	static constexpr double Radius = 36., Height = 192., Bin = 400.;
	std::vector<FBox> Boxes;
	std::map<std::pair<int, int>, std::vector<std::size_t>> Bins;

	static int BinOf(double Value) { return static_cast<int>(std::floor(Value / Bin)); }

	template <typename T>
	void Touching(double X, double Y, T&& Visit) const
	{
		const auto Found = Bins.find({BinOf(X), BinOf(Y)});
		if (Found == Bins.end()) return;
		for (const std::size_t Index : Found->second)
		{
			const FBox& Box = Boxes[Index];
			const double Angle = Box.Yaw * 3.14159265358979 / 180.;
			const double A = X - Box.X, B = Y - Box.Y;
			const double U = std::max(0., std::fabs(A * std::cos(Angle) + B * std::sin(Angle)) - Box.W);
			const double V = std::max(0., std::fabs(B * std::cos(Angle) - A * std::sin(Angle)) - Box.D);
			if (U * U + V * V < Radius * Radius) Visit(Box.Z - Box.H, Box.Z + Box.H);
		}
	}

	bool HasRoom(double X, double Y, double Floor) const
	{
		bool bRoom = true;
		Touching(X, Y, [&](double Low, double High) { bRoom &= Low >= Floor + Height || High <= Floor + 1.; });
		return bRoom;
	}

public:
	int Questions = 0;

	void Add(const FBox& Box)
	{
		const double Reach = std::hypot(Box.W, Box.D) + Radius;
		for (int I = BinOf(Box.X - Reach); I <= BinOf(Box.X + Reach); ++I)
		{
			for (int J = BinOf(Box.Y - Reach); J <= BinOf(Box.Y + Reach); ++J) Bins[{I, J}].push_back(Boxes.size());
		}
		Boxes.push_back(Box);
	}

	bool Stand(const FPoint& Near, FPoint& Floor) override
	{
		++Questions;
		double Top = -1.e9;
		Touching(Near.X, Near.Y, [&](double, double High) { if (std::fabs(High - Near.Z) <= 45.) Top = std::max(Top, High); });
		if (Top < -1.e8 || !HasRoom(Near.X, Near.Y, Top)) return false;
		Floor = {Near.X, Near.Y, static_cast<float>(Top)};
		return true;
	}

	bool Clear(const FPoint& From, const FPoint& To) override
	{
		++Questions;
		const double Floor = std::max(From.Z, To.Z) + 3.;
		for (int I = 0; I <= 5; ++I)
		{
			if (!HasRoom(From.X + (To.X - From.X) * I / 5., From.Y + (To.Y - From.Y) * I / 5., Floor)) return false;
		}
		return true;
	}
};

static double Length(FPoint At, const std::vector<FPoint>& Route)
{
	double Total = 0.;
	for (const FPoint& Point : Route)
	{
		Total += std::hypot(Point.X - At.X, Point.Y - At.Y);
		At = Point;
	}
	return Total;
}

static void Explore(FBotPaths& Paths, FBoxWorld& World)
{
	int Rounds = 0;
	while (!Paths.Grow(World, 50)) REQUIRE(++Rounds < 10'000);
}

static void EmptyAndBlocked()
{
	FBotPaths Paths;
	FBoxWorld World;
	std::vector<FPoint> Route;
	REQUIRE(!Paths.Add(World, {}));
	REQUIRE(!Paths.Grow(World, 10) && Paths.Nearest({}) == -1 && !Paths.Find(-1, 0, 0, Route) && !Paths.IsStraight(-1, -1));
}

static void Room()
{
	// A floor of 20 by 20 metres with a wall that has one doorway, off the middle of any cell.
	FBoxWorld World;
	World.Add({0, 0, -10, 1000, 1000, 10, 0});
	World.Add({0, -480, 150, 10, 520, 150, 0});
	World.Add({0, 570, 150, 10, 430, 150, 0}); // The gap runs from 40 to 140.
	FBotPaths Paths;
	REQUIRE(Paths.Add(World, {-800, -800, 0}));
	Explore(Paths, World);
	const int From = Paths.Nearest({-800, -800, 0}), To = Paths.Nearest({800, -800, 0});
	REQUIRE(From >= 0 && To >= 0 && !Paths.IsStraight(From, To));
	std::vector<FPoint> Route;
	REQUIRE(Paths.Find(From, To, 0, Route));
	REQUIRE(Route.size() >= 2 && Route.size() <= 8);
	const double Walk = Length(Paths.At(From), Route);
	REQUIRE(Walk > 2'300. && Walk < 2'900.);
	REQUIRE(std::any_of(Route.begin(), Route.end(), [](const FPoint& Point) { return Point.Y > 30.f; }));
	REQUIRE(std::hypot(Route.back().X - 800.f, Route.back().Y + 800.f) < 1.f);
	REQUIRE(Paths.Find(From, From, 0, Route) && Route.size() == 1);
	REQUIRE(Paths.Nearest({5'000, 0, 0}) == -1 && Paths.Nearest({-800, -800, 300}) == -1);
	std::vector<int> Ring;
	Paths.Around({-500, -500, 0}, 200, 400, Ring);
	REQUIRE(!Ring.empty());
	for (const int Index : Ring)
	{
		const double Far = std::hypot(Paths.At(Index).X + 500.f, Paths.At(Index).Y + 500.f);
		REQUIRE(Far >= 200. && Far <= 400.);
	}
}

static void StairsAndEdges()
{
	// Stairs of 25 cm deep and 18 cm high lead to a platform. Its other edge is one step of 80 cm.
	FBoxWorld World;
	World.Add({0, 0, -10, 1000, 300, 10, 0});
	for (int I = 0; I < 10; ++I) World.Add({12.5 + 25. * I, 0, 9. * (I + 1), 12.5, 300, 9. * (I + 1), 0});
	World.Add({400, 0, 90, 150, 300, 90, 0});
	FBotPaths Paths;
	REQUIRE(Paths.Add(World, {-500, 0, 0}));
	Explore(Paths, World);
	const int Up = Paths.Nearest({450, 0, 180}), Down = Paths.Nearest({800, 0, 0});
	std::vector<FPoint> Route;
	REQUIRE(Up >= 0 && Paths.At(Up).Z > 179.f);
	REQUIRE(Paths.Find(Paths.Nearest({-500, 0, 0}), Up, 0, Route));
	REQUIRE(Down == -1); // Bots never drop, so nothing beyond the edge is known.
}

static void Tastes()
{
	// Two equal ways around a block. Different tastes use both.
	FBoxWorld World;
	World.Add({0, 0, -10, 1500, 1500, 10, 0});
	World.Add({0, 0, 150, 800, 800, 150, 0});
	FBotPaths Paths;
	REQUIRE(Paths.Add(World, {-1300, 0, 0}));
	Explore(Paths, World);
	const int From = Paths.Nearest({-1300, 0, 0}), To = Paths.Nearest({1300, 0, 0});
	bool bNorth = false, bSouth = false;
	for (std::uint32_t Taste = 1; Taste <= 12; ++Taste)
	{
		std::vector<FPoint> Route;
		REQUIRE(Paths.Find(From, To, Taste, Route) && Length(Paths.At(From), Route) < 7'000.);
		for (const FPoint& Point : Route)
		{
			bNorth |= Point.Y > 600.f;
			bSouth |= Point.Y < -600.f;
		}
	}
	REQUIRE(bNorth && bSouth);
}

// The whole walk has room for a standing player, so nobody scrapes along a post.
static bool IsFree(FBoxWorld& World, FPoint At, const std::vector<FPoint>& Route)
{
	for (const FPoint& Point : Route)
	{
		const int Steps = std::max(1, static_cast<int>(std::hypot(Point.X - At.X, Point.Y - At.Y) / 5.));
		FPoint Floor = At;
		for (int I = 0; I <= Steps; ++I)
		{
			const float Share = static_cast<float>(I) / static_cast<float>(Steps);
			if (World.Stand({At.X + (Point.X - At.X) * Share, At.Y + (Point.Y - At.Y) * Share, Floor.Z}, Floor)) continue;
			std::cerr << "No room at " << Floor.X << ' ' << Floor.Y << '\n';
			return false;
		}
		At = Point;
	}
	return true;
}

static void Posts()
{
	// Lamp posts on a square. A straight look between the cells used to miss them.
	FBoxWorld World;
	World.Add({0, 0, -10, 1500, 1500, 10, 0});
	for (int I = -2; I <= 2; ++I)
	{
		for (int J = -2; J <= 2; ++J) World.Add({I * 430. + 13., J * 390. - 21., 150, 8, 8, 150, 20. * I});
	}
	FBotPaths Paths;
	REQUIRE(Paths.Add(World, {-1300, -1300, 0}));
	Explore(Paths, World);
	const int From = Paths.Nearest({-1300, -1300, 0});
	REQUIRE(Paths.IsOpen(From) && !Paths.IsOpen(-1) && !Paths.IsOpen(Paths.Nearest({-50, 0, 0})));
	for (int I = 0; I < Paths.Num(); I += 7)
	{
		std::vector<FPoint> Route;
		REQUIRE(Paths.Find(From, I, static_cast<std::uint32_t>(I), Route) && IsFree(World, Paths.At(From), Route));
	}
}

// Lines of "box x y z w d h yaw", "start x y z" and "site x y z" in Unreal centimetres.
static void Crash(const char* File)
{
	std::ifstream Input(File);
	REQUIRE(Input);
	FBoxWorld World;
	std::vector<FPoint> Starts, Sites;
	std::string Kind;
	while (Input >> Kind)
	{
		if (Kind == "box")
		{
			FBox Box{};
			REQUIRE(Input >> Box.X >> Box.Y >> Box.Z >> Box.W >> Box.D >> Box.H >> Box.Yaw);
			World.Add(Box);
			continue;
		}
		FPoint Point;
		REQUIRE(Input >> Point.X >> Point.Y >> Point.Z);
		(Kind == "start" ? Starts : Sites).push_back(Point);
	}
	REQUIRE(Starts.size() == 10 && Sites.size() == 2);
	FBotPaths Paths;
	REQUIRE(Paths.Add(World, Starts[0]));
	Explore(Paths, World);
	std::cout << "Crash: " << Paths.Num() << " places after " << World.Questions << " questions\n";
	REQUIRE(Paths.Num() > 5'000 && Paths.Num() < static_cast<int>(FBotPaths::MaxNodes) / 2);
	for (std::size_t S = 0; S < Sites.size(); ++S)
	{
		// Close enough to plant, which needs two metres.
		const int Site = Paths.Nearest(Sites[S], 100.f);
		REQUIRE(Site >= 0);
		std::vector<int> Guards;
		Paths.Around(Sites[S], 300.f, 1'000.f, Guards);
		REQUIRE(Guards.size() > 100);
		for (std::size_t I = 0; I < Starts.size(); ++I)
		{
			const int From = Paths.Nearest(Starts[I]);
			REQUIRE(From >= 0);
			for (const std::uint32_t Taste : {0u, 1u, 2u, 3u, 7u, 4'242u})
			{
				std::vector<FPoint> Route;
				REQUIRE(Paths.Find(From, Site, Taste, Route));
				const double Walk = Length(Paths.At(From), Route);
				REQUIRE(Walk < 16'000. && IsFree(World, Paths.At(From), Route));
				if (I % 5 == 0 && !Taste) std::cout << "  start " << I + 1 << " to " << (S ? 'B' : 'A') << ": "
					<< static_cast<int>(Walk / 100.) << " m, " << Route.size() << " corners\n";
			}
		}
	}
}

int main(int Count, char** Arguments)
{
	EmptyAndBlocked();
	Room();
	StairsAndEdges();
	Tastes();
	Posts();
	if (Count > 1) Crash(Arguments[1]);
	std::cout << "Bot path tests passed\n";
}
