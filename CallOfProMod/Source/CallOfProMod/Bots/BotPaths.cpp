#include "BotPaths.h"

#include <algorithm>
#include <cmath>
#include <queue>

namespace ProMod
{
namespace
{
constexpr int StepsX[] = {1, 0, -1, 0};
constexpr int StepsY[] = {0, 1, 0, -1};

float Flat(const FBotPaths::FPoint& A, const FBotPaths::FPoint& B)
{
	return std::hypot(A.X - B.X, A.Y - B.Y);
}

float Distance(const FBotPaths::FPoint& A, const FBotPaths::FPoint& B)
{
	return std::hypot(Flat(A, B), A.Z - B.Z);
}

// From 1 to 1.6 for each block of four metres.
float Dislike(const FBotPaths::FPoint& At, std::uint32_t Taste)
{
	if (!Taste) return 1.f;
	std::uint32_t Hash = Taste * 0x9E3779B9u;
	Hash ^= static_cast<std::uint32_t>(static_cast<int>(std::floor(At.X / 400.f))) * 0x85EBCA6Bu;
	Hash = (Hash ^ (Hash >> 15)) * 0xC2B2AE35u;
	Hash ^= static_cast<std::uint32_t>(static_cast<int>(std::floor(At.Y / 400.f))) * 0x27D4EB2Fu;
	Hash = (Hash ^ (Hash >> 13)) * 0x165667B1u;
	return 1.f + .6f * static_cast<float>((Hash >> 16) & 0xFF) / 255.f;
}
}

std::int64_t FBotPaths::Key(int X, int Y)
{
	return static_cast<std::int64_t>(X) * (std::int64_t{1} << 32) + Y;
}

int FBotPaths::CellOf(float Value)
{
	return static_cast<int>(std::lround(Value / Cell));
}

int FBotPaths::Insert(const FPoint& Place, int X, int Y)
{
	const int Index = Num();
	FNode Node;
	Node.Place = Place;
	Node.CellX = X;
	Node.CellY = Y;
	Nodes.push_back(Node);
	Cells[Key(X, Y)].push_back(Index);
	Open.push_back(Index);
	return Index;
}

bool FBotPaths::Add(IWorld& World, const FPoint& Start)
{
	FPoint Floor;
	if (Nodes.size() >= MaxNodes || !World.Stand(Start, Floor)) return false;
	const int X = CellOf(Floor.X), Y = CellOf(Floor.Y);
	if (const auto Found = Cells.find(Key(X, Y)); Found != Cells.end())
	{
		for (const int Index : Found->second)
		{
			if (std::fabs(At(Index).Z - Floor.Z) <= Climb) return true;
		}
	}
	Insert(Floor, X, Y);
	return true;
}

bool FBotPaths::CanLink(IWorld& World, const FPoint& From, const FPoint& To) const
{
	const float Rise = std::fabs(From.Z - To.Z);
	if (Rise > Climb) return false;
	if (Rise > Step)
	{
		// Two treads are fine. A single high edge is not.
		FPoint Middle;
		if (!World.Stand({(From.X + To.X) / 2.f, (From.Y + To.Y) / 2.f, (From.Z + To.Z) / 2.f}, Middle) ||
			std::fabs(Middle.Z - From.Z) > Step || std::fabs(Middle.Z - To.Z) > Step) return false;
	}
	return World.Clear(From, To);
}

void FBotPaths::Explore(IWorld& World, int Index)
{
	// A doorway can lie beside the middle of its cell.
	constexpr float Shift = Cell * .3f;
	constexpr float Offsets[][2] = {{0.f, 0.f}, {Shift, 0.f}, {-Shift, 0.f}, {0.f, Shift}, {0.f, -Shift}};
	for (int Side = 0; Side < 4; ++Side)
	{
		const FNode Node = Nodes[static_cast<std::size_t>(Index)];
		if (Node.Links[Side] >= 0) continue;
		const int X = Node.CellX + StepsX[Side], Y = Node.CellY + StepsY[Side];
		int Other = -1;
		bool bKnown = false;
		if (const auto Found = Cells.find(Key(X, Y)); Found != Cells.end())
		{
			for (const int Candidate : Found->second)
			{
				if (std::fabs(At(Candidate).Z - Node.Place.Z) > Climb) continue;
				bKnown = true;
				if (Nodes[static_cast<std::size_t>(Candidate)].Links[(Side + 2) % 4] < 0 && CanLink(World, Node.Place, At(Candidate)))
				{
					Other = Candidate;
					break;
				}
			}
		}
		if (!bKnown && Nodes.size() < MaxNodes)
		{
			for (const auto& Offset : Offsets)
			{
				FPoint Floor;
				if (!World.Stand({X * Cell + Offset[0], Y * Cell + Offset[1], Node.Place.Z}, Floor) ||
					!CanLink(World, Node.Place, Floor)) continue;
				Other = Insert(Floor, X, Y);
				break;
			}
		}
		if (Other < 0) continue;
		Nodes[static_cast<std::size_t>(Index)].Links[Side] = Other;
		Nodes[static_cast<std::size_t>(Other)].Links[(Side + 2) % 4] = Index;
	}
}

bool FBotPaths::Grow(IWorld& World, int Places)
{
	while (Places-- > 0 && !Open.empty())
	{
		const int Index = Open.front();
		Open.pop_front();
		Explore(World, Index);
	}
	return IsDone();
}

int FBotPaths::Nearest(const FPoint& Point, float Radius) const
{
	int Best = -1;
	float BestDistance = Radius;
	const int Reach = static_cast<int>(std::ceil(Radius / Cell));
	const int X = CellOf(Point.X), Y = CellOf(Point.Y);
	// Rings outward. Beyond the first hit only one more ring can hold a closer place.
	for (int Ring = 0; Ring <= Reach; ++Ring)
	{
		for (int I = -Ring; I <= Ring; ++I)
		{
			for (int J = -Ring; J <= Ring; ++J)
			{
				if ((std::max)(std::abs(I), std::abs(J)) != Ring) continue;
				const auto Found = Cells.find(Key(X + I, Y + J));
				if (Found == Cells.end()) continue;
				for (const int Index : Found->second)
				{
					if (std::fabs(At(Index).Z - Point.Z) > 90.f) continue;
					const float Length = Distance(At(Index), Point);
					if (Length < BestDistance)
					{
						BestDistance = Length;
						Best = Index;
					}
				}
			}
		}
		if (Best >= 0 && BestDistance < Ring * Cell) break;
	}
	return Best;
}

void FBotPaths::Around(const FPoint& Center, float Inner, float Outer, std::vector<int>& Found) const
{
	Found.clear();
	const int Reach = static_cast<int>(std::ceil(Outer / Cell));
	const int X = CellOf(Center.X), Y = CellOf(Center.Y);
	for (int I = -Reach; I <= Reach; ++I)
	{
		for (int J = -Reach; J <= Reach; ++J)
		{
			const auto Column = Cells.find(Key(X + I, Y + J));
			if (Column == Cells.end()) continue;
			for (const int Index : Column->second)
			{
				const float Length = Flat(At(Index), Center);
				if (Length >= Inner && Length <= Outer && std::fabs(At(Index).Z - Center.Z) < 120.f) Found.push_back(Index);
			}
		}
	}
}

int FBotPaths::Next(int From, int StepX, int StepY) const
{
	const auto Link = [this](int Index, int X, int Y)
	{
		if (Index < 0) return -1;
		return Nodes[static_cast<std::size_t>(Index)].Links[X ? (X > 0 ? 0 : 2) : (Y > 0 ? 1 : 3)];
	};
	if (!StepX || !StepY) return Link(From, StepX, StepY);
	// A corner needs both ways around it.
	const int Corner = Link(Link(From, StepX, 0), 0, StepY);
	return Corner >= 0 && Corner == Link(Link(From, 0, StepY), StepX, 0) ? Corner : -1;
}

bool FBotPaths::IsOpen(int Node) const
{
	if (Node < 0 || Node >= Num()) return false;
	for (int I = -1; I <= 1; ++I)
	{
		for (int J = -1; J <= 1; ++J)
		{
			if ((I || J) && Next(Node, I, J) < 0) return false;
		}
	}
	return true;
}

bool FBotPaths::IsStraight(int From, int To) const
{
	if (From < 0 || To < 0) return false;
	const FNode& Start = Nodes[static_cast<std::size_t>(From)];
	const FNode& End = Nodes[static_cast<std::size_t>(To)];
	const int X = End.CellX - Start.CellX, Y = End.CellY - Start.CellY;
	const bool bAlongX = std::abs(X) >= std::abs(Y);
	const int Samples = bAlongX ? std::abs(X) : std::abs(Y);
	const int Forward = (bAlongX ? X : Y) < 0 ? -1 : 1, Side = bAlongX ? Y : X;
	const auto Move = [&](int Node, int Ahead, int Across)
	{
		if (Node < 0 || (!Ahead && !Across)) return Node;
		return bAlongX ? Next(Node, Ahead, Across) : Next(Node, Across, Ahead);
	};
	// How far the walk passes beside a place, which can lie off the middle of its cell.
	const auto Beside = [&](int Node)
	{
		const FPoint& A = Start.Place;
		const FPoint& B = End.Place;
		const FPoint& Place = At(Node);
		return bAlongX ? A.Y + (B.Y - A.Y) * (Place.X - A.X) / (B.X - A.X) - Place.Y :
			A.X + (B.X - A.X) * (Place.Y - A.Y) / (B.Y - A.Y) - Place.X;
	};
	constexpr float Slack = 4.f;
	// Between two rows of cells both need to be free, or the walk scrapes along a lamp post.
	int Low = From, High = From;
	int LowRow = 0, HighRow = 0;
	for (int I = 1; I <= Samples; ++I)
	{
		const int Product = Side * I;
		const int Down = Product >= 0 ? Product / Samples : -((-Product + Samples - 1) / Samples);
		const int Up = Down + (Product - Down * Samples ? 1 : 0);
		Low = Move(Low, Forward, Down - LowRow);
		High = Move(High, Forward, Up - HighRow);
		if (Low < 0 || High < 0 || Move(Low, 0, Up - Down) != High) return false;
		if (I < Samples && (Beside(Low) < -Slack || Beside(High) > Slack)) return false;
		LowRow = Down;
		HighRow = Up;
	}
	return Low == To;
}

bool FBotPaths::Find(int From, int To, std::uint32_t Taste, std::vector<FPoint>& Route) const
{
	Route.clear();
	if (From < 0 || To < 0 || From >= Num() || To >= Num()) return false;
	struct FEntry
	{
		float Total;
		int Index;
		bool operator<(const FEntry& Other) const { return Total > Other.Total; }
	};
	std::vector<float> Costs(Nodes.size(), -1.f);
	std::vector<int> Origins(Nodes.size(), -1);
	std::vector<char> Closed(Nodes.size(), 0);
	std::priority_queue<FEntry> Queue;
	Costs[static_cast<std::size_t>(From)] = 0.f;
	Queue.push({Distance(At(From), At(To)), From});
	while (!Queue.empty())
	{
		const int Index = Queue.top().Index;
		Queue.pop();
		if (Closed[static_cast<std::size_t>(Index)]) continue;
		Closed[static_cast<std::size_t>(Index)] = 1;
		if (Index == To) break;
		for (int I = -1; I <= 1; ++I)
		{
			for (int J = -1; J <= 1; ++J)
			{
				if (!I && !J) continue;
				const int Other = Next(Index, I, J);
				if (Other < 0 || Closed[static_cast<std::size_t>(Other)]) continue;
				const float Cost = Costs[static_cast<std::size_t>(Index)] + Distance(At(Index), At(Other)) * Dislike(At(Other), Taste);
				float& Known = Costs[static_cast<std::size_t>(Other)];
				if (Known >= 0.f && Known <= Cost) continue;
				Known = Cost;
				Origins[static_cast<std::size_t>(Other)] = Index;
				Queue.push({Cost + Distance(At(Other), At(To)), Other});
			}
		}
	}
	if (!Closed[static_cast<std::size_t>(To)]) return false;

	std::vector<int> Places;
	for (int Index = To; Index >= 0; Index = Origins[static_cast<std::size_t>(Index)]) Places.push_back(Index);
	std::reverse(Places.begin(), Places.end());
	// Keep a corner only where the straight walk ends, and never look further than twelve metres.
	constexpr std::size_t Ahead = 24;
	for (std::size_t I = 0; I + 1 < Places.size();)
	{
		std::size_t Far = I + 1;
		for (std::size_t J = (std::min)(Places.size() - 1, I + Ahead); J > Far; --J)
		{
			if (IsStraight(Places[I], Places[J]))
			{
				Far = J;
				break;
			}
		}
		Route.push_back(At(Places[Far]));
		I = Far;
	}
	if (Route.empty()) Route.push_back(At(To));
	return true;
}
}
