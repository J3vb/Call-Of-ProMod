#pragma once

#include <cstddef>
#include <cstdint>
#include <deque>
#include <unordered_map>
#include <vector>

namespace ProMod
{
// The places where a standing player can walk, found by walking outward from the starts.
// Free of the engine, so the hosted checks run it on the real collision of Crash. Centimetres, Z is the floor.
class FBotPaths
{
public:
	struct FPoint
	{
		float X = 0.f;
		float Y = 0.f;
		float Z = 0.f;
	};

	// Questions for the world. One Grow step asks a handful of them.
	class IWorld
	{
	public:
		virtual ~IWorld() = default;
		// The floor under a standing player near this height, or false without floor or room.
		virtual bool Stand(const FPoint& Near, FPoint& Floor) = 0;
		// Nothing between two floors at most one step apart.
		virtual bool Clear(const FPoint& From, const FPoint& To) = 0;
	};

	static constexpr float Cell = 50.f;
	static constexpr float Climb = 40.f; // Between two cells, as on stairs.
	static constexpr float Step = 24.f; // One tread.
	static constexpr std::size_t MaxNodes = 60'000;

	// Several starts can lie in one area. False without room to stand.
	bool Add(IWorld& World, const FPoint& Start);
	// Explore this many places. True once everything has been seen.
	bool Grow(IWorld& World, int Places);
	bool IsDone() const { return !Nodes.empty() && Open.empty(); }
	int Num() const { return static_cast<int>(Nodes.size()); }
	const FPoint& At(int Node) const { return Nodes[static_cast<std::size_t>(Node)].Place; }

	// The closest place on the same floor, or -1.
	int Nearest(const FPoint& Point, float Radius = 200.f) const;
	// All places in a ring on roughly the same floor.
	void Around(const FPoint& Center, float Inner, float Outer, std::vector<int>& Found) const;
	// Corners of a short route, without the start. Each taste prefers other streets of about the same length.
	bool Find(int From, int To, std::uint32_t Taste, std::vector<FPoint>& Route) const;
	// A straight walk stays on known places.
	bool IsStraight(int From, int To) const;
	// Room on all sides, so not in a doorway or against a wall.
	bool IsOpen(int Node) const;

private:
	struct FNode
	{
		FPoint Place;
		int CellX = 0;
		int CellY = 0;
		int Links[4] = {-1, -1, -1, -1}; // +X, +Y, -X, -Y
	};

	static std::int64_t Key(int X, int Y);
	static int CellOf(float Value);
	int Insert(const FPoint& Place, int X, int Y);
	bool CanLink(IWorld& World, const FPoint& From, const FPoint& To) const;
	void Explore(IWorld& World, int Index);
	int Next(int From, int StepX, int StepY) const;

	std::vector<FNode> Nodes;
	std::deque<int> Open;
	std::unordered_map<std::int64_t, std::vector<int>> Cells;
};
}
