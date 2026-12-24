using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using ProMod.Launcher;
using ProMod.Pack;

namespace LauncherTests;

static partial class Program
{
    static int checks;
    static readonly string Output = Path.GetFullPath("Launcher/out/checks");

    [STAThread]
    static int Main(string[] args)
    {
        if (args is ["--local-release", var package, var publicKey, var folder]) return LocalRelease(package, publicKey, folder);
        if (args is ["--local-round", var older, var newer, var key, var trial]) return LocalRound(older, newer, key, trial);
        if (!File.Exists("Launcher/Tests/Tests.csproj"))
            throw new InvalidOperationException("Run the launcher tests from the repository root.");
        if (args.Length != 0) return Writer(args);
        Directory.CreateDirectory(Output);
        string root = Path.Combine(Output, Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        var app = new Application { ShutdownMode = ShutdownMode.OnExplicitShutdown };
        app.Startup += async (_, _) =>
        {
            int result = 1;
            try
            {
                await Suite(root);
                await DeliverySuite(root);
                await DiagnosticsSuite(root);
                Console.WriteLine($"PASS  {checks} assertions. No network or game processes used.");
                result = 0;
            }
            catch (Exception ex) { Console.Error.WriteLine(ex); }
            finally
            {
                Directory.Delete(root, recursive: true);
                app.Shutdown(result);
            }
        };
        return app.Run();
    }

    static void Expect(bool condition, string message)
    {
        if (!condition) throw new Exception("FAIL  " + message);
        Console.WriteLine("PASS  " + message);
        checks++;
    }

    static void Reject(Action work, string message)
    {
        try { work(); }
        catch (Exception ex) when (ex is InvalidDataException or DamagedGameException) { Expect(true, message); return; }
        throw new Exception("Accepted invalid input: " + message);
    }

    static async Task RejectAsync(Func<Task> work, string message)
    {
        try { await work(); }
        catch (InvalidDataException) { Expect(true, message); return; }
        throw new Exception("Accepted invalid input: " + message);
    }

    static void Capture(MainWindow window, string name, int width = 1280, int height = 720)
    {
        var grid = (Grid)window.Content;
        grid.Measure(new Size(width, height));
        grid.Arrange(new Rect(0, 0, width, height));
        grid.UpdateLayout();
        var image = new RenderTargetBitmap(width, height, 96, 96, PixelFormats.Pbgra32);
        image.Render(grid);
        var encoder = new PngBitmapEncoder();
        encoder.Frames.Add(BitmapFrame.Create(image));
        using var output = File.Create(Path.Combine(Output, name + ".png"));
        encoder.Save(output);
    }

    static T Find<T>(MainWindow window, string name) where T : FrameworkElement => (T)window.FindName(name);
    static string Label(MainWindow window) => (string)Find<Button>(window, "PrimaryButton").Content;

    static async Task Click(MainWindow window, string name, int seconds = 10)
    {
        if (name is "RollbackButton" or "CheckButton" && Find<Grid>(window, "SettingsPanel").Visibility != Visibility.Visible)
            await Click(window, "SettingsButton");
        var button = Find<ButtonBase>(window, name);
        if (!button.IsEnabled || button.Visibility != Visibility.Visible) throw new Exception(name + " is unavailable.");
        button.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        await WaitFor(() => Find<Button>(window, "PrimaryButton").Visibility == Visibility.Visible, seconds);
    }

    static async Task WaitFor(Func<bool> ready, int seconds = 10)
    {
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(seconds));
        while (!ready()) await Task.Delay(10, timeout.Token);
        await Dispatcher.Yield(DispatcherPriority.Background);
    }

    static async Task Suite(string root)
    {
        using var signer = ECDsa.Create(ECCurve.NamedCurves.nistP256);
        byte[] key = signer.ExportSubjectPublicKeyInfo();
        Fixture first = Fixture.Create(root, "0.1.0.1", signer);
        Fixture next = Fixture.Create(root, "0.1.0.2", signer);
        var transport = new FakeGitHub();
        using var feed = new GitHub(key, transport);
        string home = Path.Combine(root, "library");
        var savedFolder = Path.Combine(root, "Saved");
        var library = new GameLibrary(home, key, savedFolder, TestLog(savedFolder));
        string saved = Path.Combine(savedFolder, "Config", "Windows", "GameUserSettings.ini");
        string slotFile = Path.Combine(savedFolder, "SaveGames", "slot.sav");
        string capture = Path.Combine(savedFolder, "Screenshots", "game.png");
        foreach (var file in new[] { saved, slotFile, capture })
            Directory.CreateDirectory(Path.GetDirectoryName(file)!);
        File.WriteAllText(saved, "untouched");
        File.WriteAllText(slotFile, "progress");
        File.WriteAllText(capture, "screenshot");
        var starts = new List<ProcessStartInfo>();
        var window = new MainWindow(library, feed, starts.Add);
        await window.Check(true);
        Expect(Label(window) == "CHECK AGAIN" && !Directory.Exists(home), "Default English with no release creates no library");
        Capture(window, "unreleased");
        Expect(Translations.Get("Play", "de") == "Play" && Translations.Get("New heading", "nl") == "New heading",
            "Unrecognized language and untranslated entries fall back to English");
        await Click(window, "SettingsButton");
        await Click(window, "Dutch");
        Expect(Find<TextBlock>(window, "SettingsTitle").Text == "Instellingen" && library.ReadLanguage() == "nl",
            "Gear switches language immediately and saves Dutch");
        Capture(window, "settings-nl");
        await Click(window, "SettingsCloseButton");
        var reopened = new MainWindow(new GameLibrary(home, key, savedFolder, TestLog(savedFolder)), feed, starts.Add);
        await reopened.Check(true);
        Expect(Label(reopened) == "OPNIEUW CONTROLEREN" &&
            Find<TextBlock>(reopened, "StatusText").Text == "Nog geen spelversie", "Saved language survives a new launcher instance");
        await Click(window, "SettingsButton");
        await Click(window, "English");
        await Click(window, "SettingsCloseButton");
        Expect(library.ReadLanguage() == "en" && Label(window) == "CHECK AGAIN", "English selection persists");

        transport.Current = first;
        await Click(window, "PrimaryButton");
        Expect(Label(window) == "INSTALL" && transport.Downloads == 0, "First install needs an explicit click");
        Capture(window, "install");
        transport.Redirect = new Uri("https://release-assets.githubusercontent.com/fixture");
        await Click(window, "PrimaryButton");
        transport.Redirect = null;
        var installed = library.Current()!;
        Expect(installed.Active.Matches(first.Manifest) && Label(window) == "PLAY", "Verified first install from HTTPS asset redirect");
        await Click(window, "VerifyButton");
        Expect(Find<TextBlock>(window, "StatusText").Text == "Files verified" && starts.Count == 0 &&
            Directory.Exists(library.GameFolder(installed.Active)), "Footer verifies without launching and resolves the installed game folder");
        using (var locked = new FileStream(saved, FileMode.Open, FileAccess.Read, FileShare.None))
        {
            await Click(window, "PrimaryButton");
            Expect(starts.Count == 0 && Find<TextBlock>(window, "DetailText").Text.Contains("backup failed") &&
                !Directory.EnumerateDirectories(Path.Combine(home, "Backups"), "*.partial").Any(),
                "Locked settings stop launch without leaving a partial backup");
        }
        await Click(window, "CheckButton");
        Expect(Label(window) == "PLAY" && transport.Downloads == 1, "Unlocking settings permits retry without a repair download");
        await Click(window, "PrimaryButton");
        Expect(starts.Count == 1 && !starts[0].UseShellExecute &&
            starts[0].FileName == Path.GetFullPath(Package.Entry, Path.Combine(home, installed.Active.Id.ToString("N"), "Game"))
            && starts[0].ArgumentList.Contains("-ProModExpectedBuild=0.1.0.1")
            && starts[0].ArgumentList.Contains("-SaveToUserDir")
            && !starts[0].ArgumentList.Contains("-ProModOffline"), "Only the fixed, verified Shipping path can launch");
        string backup = Path.Combine(home, "Backups", installed.Active.Id.ToString("N"));
        string backedUp = Path.Combine(backup, Path.GetRelativePath(savedFolder, saved));
        Expect(File.ReadAllText(backedUp) == "untouched" &&
            File.ReadAllText(Path.Combine(backup, "SaveGames", "slot.sav")) == "progress" &&
            !Directory.Exists(Path.Combine(backup, "Screenshots")), "First launch backs up settings and saves independently");
        File.WriteAllText(saved, "new profile");

        var auto = Find<CheckBox>(window, "AutoUpdate");
        auto.IsChecked = false;
        auto.RaiseEvent(new RoutedEventArgs(CheckBox.ClickEvent));
        transport.Current = next;
        await window.Check(true);
        Expect(library.Current()!.AutomaticUpdates == false && Label(window) == "UPDATE" &&
            transport.Downloads == 1, "Disabling auto-update persists and prevents automatic transfer");
        Capture(window, "update");
        auto.IsChecked = true;
        auto.RaiseEvent(new RoutedEventArgs(CheckBox.ClickEvent));

        transport.Stall = true;
        var waiting = window.Check(true);
        var progress = Find<ProgressBar>(window, "TransferProgress");
        await WaitFor(() => progress.Value > 0);
        Expect(progress.Visibility == Visibility.Visible && progress.Value < 100, "Download progress reflects bytes before cancellation");
        Capture(window, "transfer");
        await Click(window, "CancelButton");
        await waiting;
        transport.Stall = false;
        Expect(library.Current() == installed && Label(window) == "PLAY OFFLINE", "Cancelled automatic update keeps installed build");

        transport.Current = next with { Zip = next.Zip[..^12] };
        await window.Check(true);
        var version = Find<TextBlock>(window, "VersionText").Text;
        Expect(version.Contains("0.1.0.1") && version.Contains("0.1.0.2") && library.Current() == installed &&
            Label(window) == "PLAY OFFLINE", "Interrupted download shows local and target build, offline only");
        Capture(window, "interrupted");
        await Click(window, "SettingsButton");
        await Click(window, "Dutch");
        await Click(window, "SettingsCloseButton");
        Expect(Find<TextBlock>(window, "StatusText").Text == "Update mislukt" && Label(window) == "OFFLINE SPELEN" &&
            Find<TextBlock>(window, "DetailText").Text.StartsWith("Download onderbroken"), "Download failure localized without losing offline play");
        Capture(window, "interrupted-nl");
        await Click(window, "PrimaryButton");
        Expect(starts.Count == 2 && starts[^1].ArgumentList.Contains("-ProModOffline"), "Offline click passes explicit offline flag");

        transport.Current = next with { Zip = (byte[])next.Zip.Clone() };
        transport.Current.Zip[1] ^= 1;
        await window.Check(true);
        Expect(library.Current() == installed && Label(window) == "OFFLINE SPELEN", "Wrong archive SHA-256 cannot activate");
        transport.Current = next;
        var update = (await feed.Latest(default))!;
        Reject(() => library.Play(installed.Active, update, starts.Add, default), "Online start rejects differing fourth field");
        async Task FailInstall(string reason)
        {
            var release = (await feed.Latest(default))!;
            await RejectAsync(() => library.Install(feed, release, true, null, default), reason);
            Expect(library.Current() == installed && !Directory.EnumerateDirectories(home, "*.staging").Any(),
                "Atomic failure leaves no active change or staging residue");
        }
        foreach (var url in new[] { "http://release-assets.githubusercontent.com/fixture", "https://example.invalid/game" })
        {
            transport.Redirect = new Uri(url);
            await FailInstall("Untrusted redirect rejected");
        }
        transport.Redirect = null;
        foreach (string path in new[] { "../escape.txt", "Engine/Binaries/bad.exe", Package.Entry })
        {
            transport.Current = next.AlterZip(signer, zip => zip.CreateEntry(path));
            await FailInstall("Unexpected or duplicate ZIP entry rejected");
        }
        transport.Current = next.AlterZip(signer, zip => zip.GetEntry(Package.Entry)!.ExternalAttributes = unchecked((int)0xa0000000));
        await FailInstall("Symbolic link in archive rejected");
        transport.Current = next.AlterZip(signer, zip => zip.GetEntry(Package.Entry)!.Delete());
        await FailInstall("Missing file in archive rejected");

        transport.Current = next;
        await window.Check(true);
        var updated = library.Current()!;
        Expect(updated.Active.Matches(next.Manifest) && updated.Previous == installed.Active, "Startup automatically switches to verified newer build");
        File.WriteAllText(Path.Combine(home, "current.json"), "{");
        Expect(library.Current() == updated, "Truncated state recovers from the redundant record after two installs");
        Expect(Label(window) == "SPELEN", "Dutch play action");
        Capture(window, "ready-nl");
        await Click(window, "SettingsButton");
        await Click(window, "English");
        await Click(window, "SettingsCloseButton");
        Capture(window, "ready");
        await Click(window, "RollbackButton");
        var rolled = library.Current()!;
        Expect(rolled.Active == installed.Active && !rolled.AutomaticUpdates && Label(window) == "PLAY OFFLINE",
            "Rollback restores previous version and disables automatic reinstallation");
        Capture(window, "rollback", 744, 418);
        Reject(() => rolled.CheckRelease(first.Manifest), "Server downgrade rejected after rollback");
        Reject(() => rolled.CheckRelease(next.Manifest with { ArchiveSha256 = new string('A', 64) }), "Reused build number rejected");

        transport.Offline = true;
        await window.Check(true);
        await Click(window, "PrimaryButton");
        Expect(starts.Count == 3 && starts[^1].ArgumentList.Contains("-ProModOffline"), "Offline startup verifies and launches cached build");
        transport.Offline = false;
        string exe = starts[^1].FileName;
        var text = File.ReadAllText(exe);
        File.WriteAllText(exe, "tampered");
        await Click(window, "PrimaryButton");
        Expect(starts.Count == 3 && Label(window) == "CHECK AGAIN", "Modified local executable blocks offline play");
        File.WriteAllText(exe, text);
        string extra = Path.Combine(Path.GetDirectoryName(exe)!, "extra.dll");
        File.WriteAllText(extra, "not part of the signed inventory");
        Reject(() => library.Play(rolled.Active, null, starts.Add, default), "Unlisted library blocks launch");
        File.Delete(extra);
        string restorePath = Path.GetFullPath(Package.Entry, Path.Combine(home, updated.Active.Id.ToString("N"), "Game"));
        File.WriteAllText(restorePath, "tampered");
        Reject(() => library.Restore(default), "Corrupt rollback target rejected");
        Expect(library.Current() == rolled && File.ReadAllText(saved) == "new profile" &&
            File.ReadAllText(slotFile) == "progress" && File.ReadAllText(capture) == "screenshot" &&
            File.ReadAllText(backedUp) == "untouched", "Rollback preserves user files and the original backup");

        await library.Install(feed, update, false, null, default);
        var second = library.Current()!.Active;
        string broken = Path.GetFullPath(Package.Entry, Path.Combine(home, second.Id.ToString("N"), "Game"));
        File.WriteAllText(broken, "broken");
        transport.Current = Fixture.Create(root, "0.1.0.3", signer);
        await library.Install(feed, (await feed.Latest(default))!, true, null, default);
        Expect(library.Current()!.Previous == installed.Active, "An invalid middle build does not displace a working fallback");
        library.Restore(default);
        Expect(library.Current()!.Active == installed.Active, "Restored build one after updating past a corrupt build two");

        library.Restore(default);
        var third = library.Current()!.Active;
        var repair = new MainWindow(library, feed, starts.Add);
        await repair.Check(true);
        File.Delete(Path.GetFullPath(Package.Entry, Path.Combine(home, third.Id.ToString("N"), "Game")));
        await Click(repair, "PrimaryButton");
        Expect(starts.Count == 3 && Label(repair) == "CHECK AGAIN", "Missing Shipping executable prevents online launch");
        await Click(repair, "PrimaryButton");
        Expect(Label(repair) == "REPAIR GAME", "Matching signed release enables repair after verification failure");
        await Click(repair, "PrimaryButton");
        Expect(Label(repair) == "PLAY" && library.Current()!.Active.Id != third.Id &&
            library.Current()!.Previous == installed.Active, "Repair creates a new copy and retains the verified rollback");

        var noSpace = new MainWindow(new GameLibrary(Path.Combine(root, "full"), key, savedFolder,
            TestLog(savedFolder), () => 0), feed, starts.Add);
        await noSpace.Check(true);
        int downloads = transport.Downloads;
        await Click(noSpace, "PrimaryButton");
        Expect(transport.Downloads == downloads && Label(noSpace) == "CHECK AGAIN" &&
            File.ReadLines(Daily(savedFolder, Today)).Last().Contains("\tL115\t"),
            "Insufficient space logs L115 without starting a download");
        CheckEvents(savedFolder);

        transport.Current = next;
        transport.Tag = first.Manifest.Version;
        await RejectAsync(() => feed.Latest(default), "GitHub tag mismatch rejected");
        transport.Tag = null;
        transport.Prerelease = true;
        await RejectAsync(() => feed.Latest(default), "Prerelease rejected");
        transport.Prerelease = false;
        transport.MissingZip = true;
        await RejectAsync(() => feed.Latest(default), "Source-only release rejected");
        transport.MissingZip = false;
        transport.Current = next with { Signature = first.Signature };
        await RejectAsync(() => feed.Latest(default), "Invalid manifest signature rejected");
        await window.Check(false);
        Expect(File.ReadLines(Daily(savedFolder, Today)).Last().Contains("\tL104\t"),
            "Failed signature check logs L104 from WPF without release metadata");
        Reject(() => Package.Verify(next.Data, next.Signature, []), "No publisher key fails closed");
        Reject(() => Package.Validate(first.Manifest with { Version = "0.1.0.2" }), "Signed version must match packaged GameVersion.txt");
        Reject(() => Builder.Build("0.1.0.2", Path.Combine(root, "fixture-0.1.0.1"), Path.Combine(root, "bad")),
            "Packager refuses mismatched source version");
        foreach (var value in new[] { "v1.0.0.2", "1.2.3", "1.2.3.0", "00.1.1.2", "1.0.0.1000000000", "10000.0.1.2", "1.0.0.1 " })
            Reject(() => Package.ParseVersion(value), "Non-canonical build rejected");
        foreach (var value in new[] { "../game.txt", "C:/game.txt", @"..\game.txt", "/game.txt", "a.txt:foo",
            "Engine/AUX.txt", "Engine/a./b.txt", "CallOfProMod/Saved/profile.ini", "run.ps1", "extra.exe", "game.uproject" })
            Reject(() => Package.ValidatePath(value), "Unsafe path rejected: " + value);
        Reject(() => Package.ValidatePath("CallOfProMod/Binaries/extra.ttf"), "Engine file types are refused outside Engine/Content");
        foreach (var value in new[] { "CallOfProMod/Binaries/ProModAudio/Weapons/shot_1.wav", "Engine/Content/SlateDebug/Fonts/LastResort.ttf",
            "Engine/Content/SlateDebug/Fonts/LastResort.tps", "Engine/Content/Slate/Cursor/invisible.cur" })
        {
            Package.ValidatePath(value);
            Expect(true, "Staged Shipping file accepted: " + value);
        }

        var parts = new List<MemoryStream>();
        var digest = Builder.WriteParts(new MemoryStream(next.Zip), _ =>
        {
            parts.Add(new MemoryStream());
            return parts[^1];
        }, 256);
        Expect(parts.Count > 1 && parts.SelectMany(p => p.ToArray()).SequenceEqual(next.Zip) &&
            digest == next.Manifest.ArchiveSha256 && Package.PartName(Package.PartSize + 1, 1).EndsWith(".zip.002"),
            "Split archives reassemble with the signed digest");
    }
}
