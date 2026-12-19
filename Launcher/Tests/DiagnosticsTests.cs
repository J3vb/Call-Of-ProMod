using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using ProMod.Launcher;

namespace LauncherTests;

static partial class Program
{
    static readonly Version Product = new(1, 0, 0, 0);
    static readonly DateTimeOffset Midnight = new(2026, 12, 19, 0, 0, 0, TimeSpan.FromHours(2));
    static readonly LogDay Today = new(new DateOnly(2026, 12, 19), false);
    static readonly LogDay Game = Today with { Game = true };
    const string GameLine = "2026-12-18T22:00:00Z\t0.1.0.1\t1234567890abcdef\tGame\tG001\tGame started\n";
    static string Daily(string saved, LogDay day) => Path.Combine(saved, "Diagnostics", day.Name);
    static SupportLog TestLog(string saved) => new(saved, Product, () => Midnight);

    static void CheckEvents(string saved)
    {
        var lines = File.ReadAllLines(Daily(saved, Today));
        var codes = lines.Select(line => line.Split('\t')[4]).ToHashSet();
        Expect(new[] { "L001", "L010", "L011", "L012", "L020", "L021", "L030", "L031", "L032", "L033",
            "L040", "L041", "L042", "L043", "L050", "L051", "L052", "L100", "L102", "L106", "L107", "L108" }
            .All(codes.Contains), "Actual launcher actions and failures produce the expected support codes");
        Expect(lines.All(line => line.Split('\t').Length == 6 && !line.Contains('/') && !line.Contains('\\')
            && !line.Contains("Simulated") && !line.Contains("Offline=") && !line.Contains("0.1.0.")),
            "No fixture paths, URLs, process arguments, release metadata or network exception messages in launcher records");
    }

    static async Task DiagnosticsSuite(string root)
    {
        string saved = Path.Combine(root, "rollover");
        var now = Midnight.AddSeconds(-1);
        var log = new SupportLog(saved, Product, () => now);
        log.Record(SupportEvent.Started);
        now = Midnight;
        log.Record(SupportEvent.Checking);
        var yesterday = Today with { Date = Today.Date.AddDays(-1) };
        string previous = File.ReadAllText(Daily(saved, yesterday));
        string first = File.ReadAllText(Daily(saved, Today));
        Expect(previous.StartsWith("2026-12-18T21:59:59Z\t1.0.0.0\t") &&
            first.StartsWith("2026-12-18T22:00:00Z\t1.0.0.0\t") && previous.Split('\t')[2] == first.Split('\t')[2] &&
            File.ReadAllBytes(Daily(saved, Today))[0] == '2', "Local midnight rotates files with UTC timestamps, one anonymous session and no BOM");
        now = now.AddHours(-1);
        log.Record(SupportEvent.Closed);
        Expect(File.ReadAllLines(Daily(saved, yesterday)).Length == 2, "Backward clock change appends to the matching calendar day");

        var restarted = TestLog(saved);
        restarted.Record(SupportEvent.Started);
        restarted.Record((SupportEvent)999);
        var rows = File.ReadAllLines(Daily(saved, Today));
        Expect(rows.Length == 2 && rows[0] + "\n" == first && rows[1].Split('\t')[2] != first.Split('\t')[2],
            "Restart appends with a new session and undefined event codes are ignored");

        string retained = Path.Combine(root, "retention");
        for (int days = 16; days > 0; days--)
        {
            now = Midnight.AddDays(-days);
            new SupportLog(retained, Product, () => now).Record(SupportEvent.Started);
        }
        var dir = Path.Combine(retained, "Diagnostics");
        var other = new[] { "Game-2026-12-05.log", "Launcher-2026-11-01.log", "Launcher-2026-12-01.LOG",
            "Launcher-2026-02-31.log", "Support-backup.zip", "personal.log" };
        foreach (var name in other) File.WriteAllText(Path.Combine(dir, name), "preserve");
        var recent = TestLog(retained);
        recent.Record(SupportEvent.Started);
        Expect(recent.Available().Count == 14 && !File.Exists(Path.Combine(dir, "Launcher-2026-12-05.log")) &&
            File.Exists(Path.Combine(dir, "Launcher-2026-12-06.log")), "Only the last 14 local launcher days are retained");
        Expect(other.All(name => File.ReadAllText(Path.Combine(dir, name)) == "preserve"),
            "Retention preserves game files, exports, unrelated files and invalid launcher lookalikes");

        var collision = Path.Combine(root, "collision");
        var note = Daily(collision, Today);
        Directory.CreateDirectory(Path.GetDirectoryName(note)!);
        File.WriteAllText(note, "personal notes\n");
        TestLog(collision).Record(SupportEvent.Started);
        Expect(File.ReadAllText(note) == "personal notes\n", "A same-name user file is never appended to");
        File.Delete(note);
        var upper = Path.ChangeExtension(note, ".LOG");
        File.WriteAllText(upper, first);
        TestLog(collision).Record(SupportEvent.Started);
        Expect(File.ReadAllText(upper) == first, "A differently cased log is left untouched");

        bool pinned = false;
        restarted.OpenFolder(_ =>
        {
            try { Directory.Move(saved, saved + "-moved"); }
            catch (IOException) { pinned = true; }
            catch (UnauthorizedAccessException) { pinned = true; }
        });
        Expect(pinned, "An open diagnostics directory keeps ancestors from being renamed");

        string full = Daily(retained, Today);
        long length = SupportLog.Limit / first.Length * first.Length;
        File.WriteAllText(full, string.Concat(Enumerable.Repeat(first, SupportLog.Limit / first.Length)));
        recent.Record(SupportEvent.Checking);
        Expect(new FileInfo(full).Length == length, "The daily cap prevents overflow and partial events in a valid log");

        string locked = Daily(saved, Today);
        File.SetAttributes(locked, FileAttributes.ReadOnly);
        try
        {
            string before = File.ReadAllText(locked);
            using var feed = new GitHub([], new FakeGitHub());
            var app = new MainWindow(new GameLibrary(Path.Combine(root, "no-write"), [], saved, restarted),
                feed, _ => throw new Exception("Unexpected launch"));
            await app.Check(true);
            Expect(Label(app) == "CHECK AGAIN" && before == File.ReadAllText(locked),
                "A read-only log cannot break normal app startup or version checks");
        }
        finally { File.SetAttributes(locked, FileAttributes.Normal); }

        var blocker = Path.Combine(root, "blocked");
        Directory.CreateDirectory(blocker);
        File.WriteAllText(Path.Combine(blocker, "Diagnostics"), "other data");
        TestLog(blocker).Record(SupportEvent.Started);
        Expect(TestLog(blocker).Available().Count == 0 &&
            File.ReadAllText(Path.Combine(blocker, "Diagnostics")) == "other data", "Unavailable log directory preserves existing data");

        await CheckExport(root);
        await ConcurrentWriters(root);
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    static extern bool CreateHardLinkW(string link, string target, IntPtr reserved);

    static async Task CheckExport(string root)
    {
        var saved = Path.Combine(root, "export");
        var log = TestLog(saved);
        log.Record(SupportEvent.Started);
        string launcher = Daily(saved, Today);
        string folder = Path.GetDirectoryName(launcher)!;
        string original = File.ReadAllText(launcher);
        File.AppendAllText(launcher, "raw exception path\n" + original.Replace("Launcher started", "not approved") +
            original.Replace("L001", "L999") + GameLine + "unfinished");
        var game = Daily(saved, Game);
        File.WriteAllText(game, GameLine + GameLine.Replace("Game started", "Game started\tuser") +
            GameLine.Replace("G001", "G999") + GameLine.Replace("1234567890abcdef", "raw session") +
            GameLine.Replace("2026-12-18", "2020-12-18") + "http://example.invalid/path\n");
        var old = Today with { Date = Today.Date.AddDays(-3) };
        string linkedTarget = Path.Combine(root, "original.txt");
        File.WriteAllText(linkedTarget, original);
        Expect(CreateHardLinkW(Daily(saved, old), linkedTarget, IntPtr.Zero), "Hard link fixture created");
        Expect(log.Available().Count == 2, "Hard links are not offered for export");
        var empty = log.Export([]);
        Expect(empty.Name == null && !Directory.EnumerateFiles(folder, "*.zip").Any(), "No selection creates no archive");
        var foreign = Game with { Date = Game.Date.AddDays(-1) };
        File.WriteAllText(Daily(saved, foreign), "private\tunsupported\n");
        Expect(log.Export([foreign]) is { Name: null, Skipped: true } && !Directory.EnumerateFiles(folder, "*.zip").Any(),
            "An entirely unapproved day creates no archive");
        File.Delete(Daily(saved, foreign));
        var selection = log.Export([Game, Game]);
        using (var zip = ZipFile.OpenRead(Path.Combine(folder, selection.Name!)))
        {
            using var reader = new StreamReader(zip.Entries.Single().Open());
            Expect(selection.Skipped && zip.Entries.Single().FullName == Game.Name && reader.ReadToEnd() == GameLine,
                "Game-only export removes forged codes, text, dates, session fields, trailing data and duplicate selections");
        }
        var both = log.Export([Today, Game]);
        using (var zip = ZipFile.OpenRead(Path.Combine(folder, both.Name!)))
        {
            using var reader = new StreamReader(zip.GetEntry(Today.Name)!.Open());
            Expect(both.Skipped && zip.Entries.Count == 2 && reader.ReadToEnd() == original &&
                zip.GetEntry(Game.Name) != null, "Combined archive contains only approved events in canonical entries");
        }
        var oldClock = new SupportLog(saved, Product, () => Midnight.AddDays(-3));
        oldClock.Record(SupportEvent.Started);
        Expect(File.ReadAllText(linkedTarget) == original, "Writing through a hard link is refused");
        File.Delete(Daily(saved, old));

        string? opened = null;
        using var feed = new GitHub([], new FakeGitHub());
        var window = new MainWindow(new GameLibrary(Path.Combine(root, "ui"), [], saved, log), feed,
            _ => throw new Exception("Unexpected launch"), path => opened = path);
        await window.Check(true);
        await Click(window, "SettingsButton");
        Capture(window, "support-en");
        var list = Find<ItemsControl>(window, "LogsList");
        var export = Find<Button>(window, "ExportButton");
        Expect(list.Items.Count == 2 && !export.IsEnabled && opened == null, "Settings offers the two daily logs with no selection or folder launch");
        await Click(window, "OpenLogsButton");
        Expect(opened == folder, "Only the explicit open action requests the Diagnostics folder");
        await Click(window, "Dutch");
        Capture(window, "support-nl");
        var option = Child<CheckBox>(list)!;
        option.SetCurrentValue(CheckBox.IsCheckedProperty, true);
        option.RaiseEvent(new RoutedEventArgs(CheckBox.ClickEvent));
        Expect(export.IsEnabled && (string)export.Content == "Selectie exporteren", "Localized export requires explicit selection");
        await Click(window, "ExportButton");
        await WaitFor(() => Find<Grid>(window, "SettingsPanel").IsEnabled);
        string message = Find<TextBlock>(window, "ExportStatus").Text;
        Expect(message.Contains("niets verzonden") && message.Contains("overgeslagen") &&
            Directory.GetFiles(folder, "*.zip").Length == 3, "User-created ZIP stays local and reports skipped lines in Dutch");
        Capture(window, "support-export-nl");
        await Click(window, "SettingsCloseButton");
        await Click(window, "SettingsButton");
        Expect(!export.IsEnabled, "Reopening settings clears selections");
    }

    static T? Child<T>(DependencyObject parent) where T : DependencyObject
    {
        for (int i = 0; i < VisualTreeHelper.GetChildrenCount(parent); ++i)
        {
            var child = VisualTreeHelper.GetChild(parent, i);
            if (child is T result) return result;
            if (Child<T>(child) is { } nested) return nested;
        }
        return null;
    }

    static int Writer(string[] args)
    {
        if (args is not ["--log-writer", var id, "a" or "b"] || !Guid.TryParseExact(id, "N", out _)) return 2;
        var root = Path.Combine(Output, id, "writers");
        if (!Directory.Exists(root)) return 3;
        var log = TestLog(root);
        File.WriteAllText(Path.Combine(root, args[2]), "");
        if (!SpinWait.SpinUntil(() => File.Exists(Path.Combine(root, "go")), 15000)) return 4;
        for (int i = 0; i < 50; i++) log.Record(SupportEvent.Checking);
        return 0;
    }

    static async Task ConcurrentWriters(string root)
    {
        var saved = Path.Combine(root, "writers");
        Directory.CreateDirectory(saved);
        Process Start(string name)
        {
            var info = new ProcessStartInfo(Environment.ProcessPath!)
            {
                UseShellExecute = false, CreateNoWindow = true, WindowStyle = ProcessWindowStyle.Hidden
            };
            if (Path.GetFileNameWithoutExtension(info.FileName).Equals("dotnet", StringComparison.OrdinalIgnoreCase))
                info.ArgumentList.Add(typeof(Program).Assembly.Location);
            info.ArgumentList.Add("--log-writer");
            info.ArgumentList.Add(Path.GetFileName(root));
            info.ArgumentList.Add(name);
            return Process.Start(info)!;
        }
        using var a = Start("a");
        using var b = Start("b");
        await WaitFor(() => File.Exists(Path.Combine(saved, "a")) && File.Exists(Path.Combine(saved, "b")));
        File.WriteAllText(Path.Combine(saved, "go"), "");
        await Task.WhenAll(a.WaitForExitAsync(), b.WaitForExitAsync()).WaitAsync(TimeSpan.FromSeconds(20));
        var rows = File.ReadAllLines(Daily(saved, Today));
        Expect(a.ExitCode == 0 && b.ExitCode == 0 && rows.Length == 100 &&
            rows.GroupBy(row => row.Split('\t')[2]).Select(group => group.Count()).SequenceEqual([50, 50]),
            "Two hidden test processes append 100 complete records to one daily log");
    }
}
