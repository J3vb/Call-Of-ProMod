#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "Diagnostics/GameLog.h"
#include <cstdio>

// One process, one game session. The driver supplies only a temporary root and
// event selectors. The UTC date stays the same across simulated local midnight.
int wmain(int Argc, wchar_t** Argv)
{
	using namespace ProMod::Diagnostics;
	if (Argc != 2) return 2;
	constexpr EEvent Events[] = {
		EEvent::Started, EEvent::Stopped, EEvent::MapLoaded, EEvent::Lost, EEvent::Timeout,
		EEvent::VersionMismatch, EEvent::ConnectionFailed, EEvent::MapMissing,
		EEvent::MapLoadFailed, EEvent::TravelFailed
	};
	constexpr SYSTEMTIME Utc{2026, 3, 0, 1, 22, 59, 59, 0};
	constexpr SYSTEMTIME Local{2026, 3, 0, 1, 23, 59, 59, 0};
	constexpr SYSTEMTIME NextUtc{2026, 3, 0, 1, 23, 0, 0, 0};
	constexpr SYSTEMTIME NextLocal{2026, 3, 1, 2, 0, 0, 0, 0};

	FGameLog Log;
	for (int Selector; (Selector = std::getchar()) != EOF;)
	{
		bool Written;
		if (Selector == 'm') Written = Log.RecordAt(Argv[1], EEvent::MapLoaded, NextUtc, NextLocal);
		else if (Selector == 's') Written = Log.Record(Argv[1], EEvent::Started);
		else if (Selector == 'p')
		{
			// An existing rename-capable handle must prevent pinning this ancestor.
			HANDLE Pin = CreateFileW(Argv[1], DELETE, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
				nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
			if (Pin == INVALID_HANDLE_VALUE) return 3;
			Written = Log.RecordAt(Argv[1], EEvent::Started, Utc, Local);
			CloseHandle(Pin);
		}
		else if (Selector >= '0' && Selector <= '9')
			Written = Log.RecordAt(Argv[1], Events[Selector - '0'], Utc, Local);
		else return 2;
		std::putchar(Written ? '1' : '0');
	}
	return 0;
}
