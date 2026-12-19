#include "GameLog.h"

#if defined(_WIN32)

#ifdef PROMOD_LOG_TEST
#define NOMINMAX
#include <windows.h>
#else
#include "Windows/WindowsHWrapper.h"
#endif
#include <objbase.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <string_view>
#include <vector>

namespace ProMod::Diagnostics
{
namespace
{
constexpr DWORD MaxBytes = 1024 * 1024;
constexpr uint64_t HourTicks = 3600ULL * 10000000;
constexpr uint64_t DayTicks = 24 * HourTicks;
constexpr std::string_view Events[] = {
	"G001\tGame started",
	"G002\tGame stopped",
	"G003\tMap loaded",
	"G101\tConnection lost",
	"G102\tConnection timed out",
	"G103\tGame version mismatch",
	"G104\tConnection failed",
	"G201\tMap missing",
	"G202\tMap load failed",
	"G203\tTravel failed"
};
static_assert(sizeof(Events) / sizeof(*Events) == unsigned(EEvent::TravelFailed) + 1);

struct FHandle
{
	HANDLE Value = INVALID_HANDLE_VALUE;
	FHandle() = default;
	FHandle(const FHandle&) = delete;
	FHandle& operator=(const FHandle&) = delete;
	~FHandle() { if (Value != INVALID_HANDLE_VALUE) CloseHandle(Value); }
};

// Queue concurrent game writers instead of racing to reopen the day file.
// The exclusive file handle below is still required across Windows sessions.
struct FWriterLock
{
	HANDLE Mutex = CreateMutexW(nullptr, 0, L"Local\\CallOfProMod.GameDiagnostics");
	DWORD State = Mutex ? WaitForSingleObject(Mutex, 250) : WAIT_FAILED;
	bool Acquired() const { return State == WAIT_OBJECT_0 || State == WAIT_ABANDONED; }
	~FWriterLock()
	{
		if (Acquired()) ReleaseMutex(Mutex);
		if (Mutex) CloseHandle(Mutex);
	}
};

// Hold all ancestors without write/delete sharing while using the path. Do not
// resolve junctions, symbolic links, network paths or device names.
struct FLogDirectory
{
	std::wstring Path;
	std::vector<HANDLE> Pins;
	~FLogDirectory()
	{
		for (HANDLE Pin : Pins) CloseHandle(Pin);
	}

	bool PinDirectory(bool Create)
	{
		auto Open = [this]
		{
			// A metadata-only open does not participate in Windows share checks.
			return CreateFileW(Path.c_str(), FILE_READ_ATTRIBUTES | FILE_LIST_DIRECTORY, FILE_SHARE_READ, nullptr,
				OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
		};
		HANDLE Pin = Open();
		if (Create && Pin == INVALID_HANDLE_VALUE && GetLastError() == ERROR_FILE_NOT_FOUND)
		{
			// A concurrent session can create and pin the same directory first.
			CreateDirectoryW(Path.c_str(), nullptr);
			Pin = Open();
		}
		if (Pin == INVALID_HANDLE_VALUE) return false;
		Pins.push_back(Pin);
		BY_HANDLE_FILE_INFORMATION Info{};
		return GetFileInformationByHandle(Pin, &Info)
			&& (Info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) == FILE_ATTRIBUTE_DIRECTORY;
	}

	bool Open(const wchar_t* Base)
	{
		if (!Base) return false;
		std::wstring Root(Base);
		for (wchar_t& C : Root) if (C == L'/') C = L'\\';
		if (Root.size() < 4 || Root[1] != L':' || Root[2] != L'\\' ||
			Root.find_first_of(L":*?", 2) != std::wstring::npos ||
			GetDriveTypeW(Root.substr(0, 3).c_str()) != DRIVE_FIXED) return false;
		Path = L"\\\\?\\" + Root.substr(0, 3);
		for (size_t Pos = 3; Pos < Root.size(); )
		{
			const size_t End = Root.find(L'\\', Pos);
			const std::wstring Part = Root.substr(Pos, End - Pos);
			if (Part.empty() || Part.back() == L'.' || Part.back() == L' ') return false;
			Path += Part;
			if (!PinDirectory(false)) return false;
			Path += L'\\';
			if (End == std::wstring::npos) break;
			Pos = End + 1;
		}
		for (const wchar_t* Part : { L"CallOfProMod", L"Saved", L"Diagnostics" })
		{
			Path += Part;
			if (!PinDirectory(true)) return false;
			Path += L'\\';
		}
		return true;
	}
};

uint64_t Day(const SYSTEMTIME& Date)
{
	SYSTEMTIME Midnight{};
	Midnight.wYear = Date.wYear;
	Midnight.wMonth = Date.wMonth;
	Midnight.wDay = Date.wDay;
	FILETIME Time{};
	if (!SystemTimeToFileTime(&Midnight, &Time)) return 0;
	return (uint64_t(Time.dwHighDateTime) << 32 | Time.dwLowDateTime) / DayTicks;
}

uint64_t FileDay(std::wstring_view Name)
{
	if (Name.size() != 19 || Name.substr(0, 5) != L"Game-" || Name[9] != L'-' ||
		Name[12] != L'-' || Name.substr(15) != L".log") return 0;
	const auto Number = [Name](size_t Start, size_t Count) -> WORD
	{
		WORD Value = 0;
		for (const wchar_t C : Name.substr(Start, Count))
		{
			if (C < L'0' || C > L'9') return 0;
			Value = WORD(10 * Value + C - L'0');
		}
		return Value;
	};
	SYSTEMTIME Date{};
	Date.wYear = Number(5, 4);
	Date.wMonth = Number(10, 2);
	Date.wDay = Number(13, 2);
	return Day(Date);
}

// Match the launcher's UTC window for a local calendar day, even after a
// time zone change. Midnight minus 14 hours is inclusive, plus 38 is not.
bool FitsDay(const SYSTEMTIME& Utc, uint64_t LocalDay)
{
	FILETIME Time{};
	if (!SystemTimeToFileTime(&Utc, &Time)) return false;
	const uint64_t Ticks = uint64_t(Time.dwHighDateTime) << 32 | Time.dwLowDateTime;
	const uint64_t Midnight = LocalDay * DayTicks;
	return Ticks + 14 * HourTicks >= Midnight && Ticks < Midnight + 38 * HourTicks;
}

bool IsGameLine(std::string_view Line, uint64_t LocalDay)
{
	if (Line.size() < 21 || Line.size() > 128) return false;
	constexpr std::string_view Format = "0000-00-00T00:00:00Z\t";
	for (size_t I = 0; I < Format.size(); ++I)
	{
		if (Format[I] == '0' ? Line[I] < '0' || Line[I] > '9' : Line[I] != Format[I]) return false;
	}
	const auto PairAt = [Line](size_t I) { return WORD((Line[I] - '0') * 10 + Line[I + 1] - '0'); };
	const SYSTEMTIME Stamp{ WORD(PairAt(0) * 100 + PairAt(2)), PairAt(5), 0, PairAt(8),
		PairAt(11), PairAt(14), PairAt(17), 0 };
	if (!FitsDay(Stamp, LocalDay)) return false;
	Line.remove_prefix(Format.size());
	for (int Part = 0; Part < 4; ++Part)
	{
		const auto N = Line.find(Part == 3 ? '\t' : '.');
		if (N == 0 || N > (Part == 3 ? 9u : 4u) || (Line[0] == '0' && (N > 1 || Part == 3)) ||
			Line.substr(0, N).find_first_not_of("0123456789") != std::string_view::npos) return false;
		Line.remove_prefix(N + 1);
	}
	if (Line.size() < 22 || Line.substr(0, 16).find_first_not_of("0123456789abcdef") != std::string_view::npos ||
		Line.substr(16, 6) != "\tGame\t") return false;
	for (const auto& Pair : Events) if (Line.substr(22) == Pair) return true;
	return false;
}

// Size, content checks, append and disposition all use the same open handle.
// No truncation or deletion of foreign data even under a well-formed filename.
bool Inspect(HANDLE File, const std::wstring& Path, uint64_t LocalDay, DWORD& Size)
{
	// Windows opens case-insensitively. Check the stored spelling while the
	// exclusive handle prevents renames, including for an empty file.
	WIN32_FIND_DATAW Item{};
	HANDLE Search = FindFirstFileW(Path.c_str(), &Item);
	if (Search == INVALID_HANDLE_VALUE) return false;
	FindClose(Search);
	if (FileDay(Item.cFileName) != LocalDay) return false;
	BY_HANDLE_FILE_INFORMATION Info{};
	if (!GetFileInformationByHandle(File, &Info) || Info.nNumberOfLinks != 1 ||
		(Info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_READONLY)) ||
		Info.nFileSizeHigh || Info.nFileSizeLow > MaxBytes) return false;
	Size = Info.nFileSizeLow;
	if (!Size) return true;
	std::string Bytes(Size, '\0');
	DWORD Read = 0;
	if (!ReadFile(File, Bytes.data(), Size, &Read, nullptr) || Read != Size) return false;
	std::string_view Remaining(Bytes);
	while (!Remaining.empty())
	{
		const auto End = Remaining.find('\n');
		if (End == std::string_view::npos || !IsGameLine(Remaining.substr(0, End), LocalDay)) return false;
		Remaining.remove_prefix(End + 1);
	}
	return true;
}

void Expire(const std::wstring& Directory, uint64_t Today)
{
	WIN32_FIND_DATAW Item{};
	HANDLE Search = FindFirstFileW((Directory + L"Game-????-??-??.log").c_str(), &Item);
	if (Search == INVALID_HANDLE_VALUE) return;
	do
	{
		const uint64_t Date = FileDay(Item.cFileName);
		if (!Date || Date + 14 > Today) continue;
		FHandle Old;
		const std::wstring Path = Directory + Item.cFileName;
		Old.Value = CreateFileW(Path.c_str(), GENERIC_READ | DELETE, 0,
			nullptr, OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
		DWORD Size = 0;
		if (Old.Value == INVALID_HANDLE_VALUE || !Inspect(Old.Value, Path, Date, Size) || !Size) continue;
		FILE_DISPOSITION_INFO Delete{ 1 };
		SetFileInformationByHandle(Old.Value, FileDispositionInfo, &Delete, sizeof(Delete));
	} while (FindNextFileW(Search, &Item));
	FindClose(Search);
}
}

FGameLog::FGameLog()
{
	GUID Random{};
	if (CoCreateGuid(&Random) == S_OK) std::memcpy(&Session, &Random, sizeof(Session));
}

bool FGameLog::Record(const wchar_t* LocalAppData, EEvent Event)
{
	SYSTEMTIME Utc{}, Local{};
	GetSystemTime(&Utc);
	return SystemTimeToTzSpecificLocalTime(nullptr, &Utc, &Local) && RecordAt(LocalAppData, Event, Utc, Local);
}

bool FGameLog::RecordAt(const wchar_t* LocalAppData, EEvent Event, const SYSTEMTIME& Utc, const SYSTEMTIME& Local)
{
	const uint64_t Today = Day(Local);
	if (!Session || !Today || Utc.wYear > 9999 || !FitsDay(Utc, Today) ||
		unsigned(Event) >= std::size(Events)) return false;
	const auto& Pair = Events[unsigned(Event)];
	char Line[128];
	const int Length = std::snprintf(Line, sizeof(Line),
		"%04d-%02d-%02dT%02d:%02d:%02dZ\t" PROMOD_GAME_VERSION "\t%016llx\tGame\t%s\n",
		Utc.wYear, Utc.wMonth, Utc.wDay, Utc.wHour, Utc.wMinute, Utc.wSecond, Session, Pair.data());
	if (Length <= 0 || Length >= int(sizeof(Line))) return false;

	FLogDirectory Directory;
	if (!Directory.Open(LocalAppData)) return false;
	FWriterLock Lock;
	if (!Lock.Acquired()) return false;
	if (Today != LastCleanup)
	{
		Expire(Directory.Path, Today);
		LastCleanup = Today;
	}
	wchar_t Name[24];
	if (swprintf_s(Name, L"Game-%04d-%02d-%02d.log", Local.wYear, Local.wMonth, Local.wDay) != 19) return false;
	const std::wstring Path = Directory.Path + Name;
	FHandle File;
	// Exclusive access serializes size checks and whole records across processes.
	// An unrelated open handle must not stall a session indefinitely.
	const ULONGLONG Deadline = GetTickCount64() + 100;
	for (;;)
	{
		File.Value = CreateFileW(Path.c_str(), GENERIC_READ | GENERIC_WRITE, 0, nullptr,
			OPEN_ALWAYS, FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
		if (File.Value != INVALID_HANDLE_VALUE) break;
		if (GetLastError() != ERROR_SHARING_VIOLATION || GetTickCount64() >= Deadline) return false;
		Sleep(1);
	}
	DWORD Size = 0;
	if (!Inspect(File.Value, Path, Today, Size) || Size + DWORD(Length) > MaxBytes) return false;
	DWORD Written = 0;
	if (WriteFile(File.Value, Line, DWORD(Length), &Written, nullptr) && Written == DWORD(Length)) return true;
	// Revert only a partial append while holding the exclusive handle.
	LARGE_INTEGER Original{};
	Original.QuadPart = Size;
	if (SetFilePointerEx(File.Value, Original, nullptr, FILE_BEGIN)) SetEndOfFile(File.Value);
	return false;
}
}

#else

namespace ProMod::Diagnostics
{
FGameLog::FGameLog() = default;
bool FGameLog::Record(const wchar_t*, EEvent) { return false; }
}

#endif
