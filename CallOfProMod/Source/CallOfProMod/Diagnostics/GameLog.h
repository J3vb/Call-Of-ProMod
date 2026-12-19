#pragma once

#include <cstdint>

#if defined(_WIN32)
struct _SYSTEMTIME;
#endif

namespace ProMod::Diagnostics
{
enum class EEvent : uint8_t
{
	Started, Stopped, MapLoaded, Lost, Timeout, VersionMismatch, ConnectionFailed,
	MapMissing, MapLoadFailed, TravelFailed
};

// No string, object or engine-log inputs for the event payload.
class FGameLog
{
public:
	FGameLog();
	bool Record(const wchar_t* LocalAppData, EEvent Event);

#ifndef PROMOD_LOG_TEST
private:
#endif
#if defined(_WIN32)
	bool RecordAt(const wchar_t* LocalAppData, EEvent Event, const _SYSTEMTIME& Utc, const _SYSTEMTIME& Local);
#endif

private:
	uint64_t Session = 0;
	uint64_t LastCleanup = 0;
};
}
