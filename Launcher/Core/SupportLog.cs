using System.Globalization;
using System.IO.Compression;
using System.Security.Cryptography;

namespace ProMod.Launcher;

public sealed record LogDay(DateOnly Date, bool Game)
{
    public string Component => Game ? "Game" : "Launcher";
    public string Name => $"{Component}-{Date.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)}.log";
}

public sealed record SupportExport(string? Name, bool Skipped);

public sealed class SupportLog
{
    const int Days = 14;
    public const int Limit = 1024 * 1024;
    readonly string folder;
    readonly Func<DateTimeOffset> clock;
    readonly string version;
    readonly object gate = new();
    string? session;
    DateOnly? cleaned;

    public SupportLog(string saved, Version productVersion, Func<DateTimeOffset>? now = null)
    {
        folder = Path.Combine(saved, "Diagnostics");
        version = productVersion.ToString();
        clock = now ?? (() => DateTimeOffset.Now);
    }

    // Diagnostics are optional. Even an invalid clock, a corrupt folder or a
    // full volume must not alter update, recovery or gameplay decisions.
    public void Record(SupportEvent action)
    {
        try
        {
            lock (gate)
            {
                if (!SupportEvents.Launcher.TryGetValue(action, out var item)) return;
                var now = clock();
                var today = DateOnly.FromDateTime(now.DateTime);
                session ??= Convert.ToHexString(RandomNumberGenerator.GetBytes(8)).ToLowerInvariant();
                var line = SupportFormat.Line(now.UtcDateTime, version, session, "Launcher", item.Code, item.Status);
                using var files = new DiagnosticFiles(folder, create: true);
                if (cleaned != today)
                {
                    Prune(files, today);
                    cleaned = today;
                }

                using var output = files.Open(new LogDay(today, false).Name, append: true);
                if (output.Length + line.Length > Limit) return;
                if (output.Length > 0)
                {
                    SupportFormat.Validate(output, new LogDay(today, false), out bool skipped);
                    if (skipped) return;
                }
                output.Position = output.Length;
                output.Write(line);
            }
        }
        catch (Exception) { /* Best effort only. Never log the exception. */ }
    }

    static IEnumerable<LogDay> Existing(DiagnosticFiles files)
    {
        foreach (var name in files.Names())
        {
            bool game = name.StartsWith("Game-", StringComparison.Ordinal);
            if (!game && !name.StartsWith("Launcher-", StringComparison.Ordinal)) continue;
            if (name.Length != (game ? 19 : 23)) continue;
            if (!DateOnly.TryParseExact(name.AsSpan(name.Length - 14, 10), "yyyy-MM-dd",
                CultureInfo.InvariantCulture, DateTimeStyles.None, out var date)) continue;
            var day = new LogDay(date, game);
            if (day.Name == name) yield return day;
        }
    }

    static bool Recent(LogDay file, DateOnly today) =>
        today.DayNumber - file.Date.DayNumber is >= 0 and < Days;

    static void Prune(DiagnosticFiles files, DateOnly today)
    {
        foreach (var day in Existing(files))
        {
            if (day.Game || today.DayNumber - day.Date.DayNumber < Days) continue;
            try
            {
                using var file = files.Open(day.Name, remove: true);
                // Even an exact name can belong to a user. Delete only a complete
                // launcher log, with every line matching this product and date.
                var safe = SupportFormat.Validate(file, day, out bool skipped);
                if (!skipped && safe.Length != 0) DiagnosticFiles.Remove(file);
            }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }
    }

    public IReadOnlyList<LogDay> Available()
    {
        var list = new List<LogDay>();
        try
        {
            var today = DateOnly.FromDateTime(clock().DateTime);
            using var files = new DiagnosticFiles(folder, create: false);
            foreach (var day in Existing(files).Where(f => Recent(f, today)))
            {
                try
                {
                    using var file = files.Open(day.Name);
                    if (file.Length is > 0 and <= Limit) list.Add(day);
                }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
        }
        catch (Exception) { /* Settings must be accessible without logs. */ }
        return list.OrderByDescending(f => f.Date).ThenBy(f => f.Game).ToArray();
    }

    public void OpenFolder(Action<string> open)
    {
        using var files = new DiagnosticFiles(folder, create: true);
        open(folder);
    }

    public SupportExport Export(IEnumerable<LogDay> selected)
    {
        var today = DateOnly.FromDateTime(clock().DateTime);
        using var files = new DiagnosticFiles(folder, create: false);
        var allowed = Existing(files).Where(f => Recent(f, today)).ToHashSet();
        using var buffer = new MemoryStream();
        bool skipped = false;
        int count = 0;
        using (var zip = new ZipArchive(buffer, ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var day in selected.Distinct())
            {
                if (!allowed.Contains(day))
                {
                    skipped = true;
                    continue;
                }

                using var source = files.Open(day.Name);
                byte[] safe = SupportFormat.Validate(source, day, out bool rejected);
                skipped |= rejected;
                if (safe.Length == 0) continue;
                var entry = zip.CreateEntry(day.Name, CompressionLevel.Fastest);
                using var stream = entry.Open();
                stream.Write(safe);
                count++;
            }
        }
        if (count == 0) return new(null, skipped);

        var name = $"Support-{Guid.NewGuid():N}.zip";
        using var output = files.Open(name, create: true);
        try
        {
            output.Write(buffer.GetBuffer(), 0, (int)buffer.Length);
            output.Flush(true);
        }
        catch
        {
            DiagnosticFiles.Remove(output);
            throw;
        }
        return new(name, skipped);
    }
}
