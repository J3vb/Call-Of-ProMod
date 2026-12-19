using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;

namespace ProMod.Launcher;

internal static class SupportFormat
{
    const string TimeFormat = "yyyy-MM-dd'T'HH:mm:ss'Z'";
    static readonly CultureInfo Culture = CultureInfo.InvariantCulture;
    static readonly Regex Version = new(@"\A(?:(?:0|[1-9][0-9]{0,3})\.){3}(?:0|[1-9][0-9]{0,8})\z");
    static readonly Dictionary<string, string> Launcher = SupportEvents.Launcher.Values.ToDictionary(x => x.Code, x => x.Status);
    static readonly Dictionary<string, string> Game = new()
    {
        ["G001"] = "Game started",
        ["G002"] = "Game stopped",
        ["G003"] = "Map loaded",
        ["G101"] = "Connection lost",
        ["G102"] = "Connection timed out",
        ["G103"] = "Game version mismatch",
        ["G104"] = "Connection failed",
        ["G201"] = "Map missing",
        ["G202"] = "Map load failed",
        ["G203"] = "Travel failed"
    };

    internal static byte[] Line(DateTime utc, string version, string session, string component, string code, string status) =>
        Encoding.UTF8.GetBytes($"{utc.ToString(TimeFormat, Culture)}\t{version}\t{session}\t{component}\t{code}\t{status}\n");

    internal static byte[] Validate(FileStream source, LogDay day, out bool skipped)
    {
        skipped = false;
        if (source.Length is 0 or > SupportLog.Limit)
        {
            skipped = true;
            return [];
        }

        byte[] bytes = new byte[source.Length];
        source.ReadExactly(bytes);
        using var safe = new MemoryStream();
        var remaining = bytes.AsSpan();
        while (remaining.Length > 0)
        {
            int end = remaining.IndexOf((byte)'\n');
            if (end < 0)
            {
                skipped = true;
                break;
            }
            if (end is > 0 and <= 256 && Parse(Encoding.UTF8.GetString(remaining[..end]), day) is { } line)
                safe.Write(line);
            else skipped = true;
            remaining = remaining[(end + 1)..];
        }
        return safe.ToArray();
    }

    // Rebuild every accepted record from validated metadata and the status
    // table. Never copy a log verbatim, including an apparently valid prefix.
    static byte[]? Parse(string text, LogDay day)
    {
        var fields = text.Split('\t');
        if (fields.Length != 6 || fields[3] != day.Component ||
            !(day.Game ? Game : Launcher).TryGetValue(fields[4], out var status) || fields[5] != status ||
            !Version.IsMatch(fields[1]) || day.Game && fields[1].EndsWith(".0", StringComparison.Ordinal) ||
            fields[2].Length != 16 || !fields[2].All(char.IsAsciiHexDigitLower) ||
            !DateTime.TryParseExact(fields[0], TimeFormat, Culture,
                DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out var utc) ||
            utc.ToString(TimeFormat, Culture) != fields[0]) return null;

        // Local midnight may fall on a different UTC date. Allow real offsets
        // without relying on the machine still being in its original zone.
        double hours = (utc - day.Date.ToDateTime(TimeOnly.MinValue)).TotalHours;
        if (hours is < -14 or >= 38) return null;
        return Line(utc, fields[1], fields[2], day.Component, fields[4], status);
    }
}
