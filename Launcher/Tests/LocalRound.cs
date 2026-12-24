using System.Diagnostics;
using System.IO;
using System.Windows;
using System.Windows.Controls;
using ProMod.Launcher;

namespace LauncherTests;

static partial class Program
{
    // One full round with two signed packages of the real game, without a visible window:
    // choose a folder, play, update, play again, move, restore and play offline.
    static int LocalRound(string older, string newer, string publicKey, string folder)
    {
        folder = Path.GetFullPath(folder);
        if (Directory.Exists(folder)) throw new InvalidOperationException("Use a new folder for the round.");
        Directory.CreateDirectory(folder);
        var app = new Application { ShutdownMode = ShutdownMode.OnExplicitShutdown };
        app.Startup += async (_, _) =>
        {
            int result = 1;
            try
            {
                await Round(older, newer, File.ReadAllBytes(publicKey), folder);
                Console.WriteLine($"PASS  {checks} steps with the real game.");
                result = 0;
            }
            catch (Exception ex) { Console.Error.WriteLine(ex); }
            finally { app.Shutdown(result); }
        };
        return app.Run();
    }

    static async Task Round(string older, string newer, byte[] key, string folder)
    {
        const int Long = 900;
        const string Name = "ROUND-TEST", Bind = "LauncherRoundKey=F9";
        string home = Path.Combine(folder, "Library"), saved = Path.Combine(folder, "Saved");
        string ini = Path.Combine(saved, "Config", "Windows", "GameUserSettings.ini");
        string own = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "CallOfProMod", "Saved", "Config", "Windows", "GameUserSettings.ini");
        var before = File.Exists(own) ? File.GetLastWriteTimeUtc(own) : default;
        var library = new GameLibrary(home, key, saved, new SupportLog(saved, Product));
        ProcessStartInfo? started = null;
        Process? game = null;
        string answer = Path.Combine(folder, "Chosen");
        MainWindow Open(GitHub feed) => new(library, feed, info =>
        {
            VisualCpp.Require(info.WorkingDirectory);
            KeepApart(info, folder);
            foreach (var option in new[] { "-RenderOffscreen", "-windowed", "-ResX=1280", "-ResY=720", "-NoSound" })
                info.ArgumentList.Add(option);
            started = info;
            game = Process.Start(info) ?? throw new System.ComponentModel.Win32Exception();
        }, chooseFolder: () => answer);
        string Status(MainWindow window) => $"{Find<TextBlock>(window, "StatusText").Text}. {Find<TextBlock>(window, "DetailText").Text}";
        async Task Play(MainWindow window, string version, string location, bool offline)
        {
            started = null;
            await Click(window, "PrimaryButton", Long);
            if (started == null || game == null) throw new Exception("The game did not start. " + Status(window));
            using var process = game;
            try
            {
                await Task.Delay(TimeSpan.FromSeconds(40));
                if (process.HasExited) throw new Exception($"The game stopped with code {process.ExitCode}.");
                Expect(started.FileName.StartsWith(location, StringComparison.OrdinalIgnoreCase) &&
                    started.ArgumentList.Contains("-ProModExpectedBuild=" + version) &&
                    started.ArgumentList.Contains("-ProModOffline") == offline,
                    $"{version} runs for 40 seconds from the expected folder" + (offline ? ", offline" : ""));
            }
            finally
            {
                if (!process.HasExited) process.Kill(entireProcessTree: true);
                await process.WaitForExitAsync();
            }
        }
        bool Kept(string file) => File.Exists(file) && File.ReadAllText(file) is var text && text.Contains(Name) && text.Contains(Bind);

        using var firstFeed = new GitHub(key, new LocalFeed(Path.GetFullPath(older)));
        var window = Open(firstFeed);
        await window.Check(true);
        await Click(window, "ChangeFolderButton");
        string chosen = Path.Combine(answer, "CallOfProMod");
        await Click(window, "PrimaryButton", Long);
        var first = library.Current()?.Active ?? throw new Exception("Not installed. " + Status(window));
        Expect(first.Location == chosen && library.GameFolder(first).StartsWith(chosen), $"{first.Version} is installed in the chosen folder");
        await Play(window, first.Version, chosen, offline: false);

        // What the game writes when a player saves a name and graphics, plus one line of our own.
        // Unreal deletes the file at the next start if its version is missing.
        Directory.CreateDirectory(Path.GetDirectoryName(ini)!);
        File.AppendAllText(ini, $"\r\n[/Script/Engine.GameUserSettings]\r\nVersion=5\r\n\r\n[CallOfProMod.LocalPlayer]\r\nCallsign={Name}\r\n{Bind}\r\n");

        using var nextFeed = new GitHub(key, new LocalFeed(Path.GetFullPath(newer)));
        window = Open(nextFeed);
        await window.Check(true);
        var state = library.Current()!;
        Expect(state.Active.Version != first.Version && state.Active.Location == chosen && state.Previous == first,
            $"The update to {state.Active.Version} runs by itself and stays in the chosen folder");
        await Play(window, state.Active.Version, chosen, offline: false);
        Expect(Kept(ini), "The saved name and settings survive the update and a start of the new version");
        Expect(Kept(Path.Combine(home, "Backups", state.Active.Id.ToString("N"), "Config", "Windows", "GameUserSettings.ini")),
            "The settings were backed up before the first start of the new version");

        answer = Path.Combine(folder, "Moved");
        string moved = Path.Combine(answer, "CallOfProMod");
        await Click(window, "MoveButton", Long);
        Expect(library.Location == moved && !Directory.Exists(chosen), "Both versions move to another folder. " + Status(window));
        await Click(window, "RollbackButton", Long);
        Expect(library.Current()!.Active.Id == first.Id, $"Restore previous brings back {first.Version}");
        await Play(window, first.Version, moved, offline: true);
        Expect(Kept(ini), "The saved name and settings survive the restore");
        Expect((File.Exists(own) ? File.GetLastWriteTimeUtc(own) : default) == before, "The player's own settings are untouched");
    }
}
