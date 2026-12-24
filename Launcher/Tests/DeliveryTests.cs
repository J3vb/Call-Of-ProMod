using System.IO;
using System.Net.Http;
using System.Security.Cryptography;
using ProMod.Launcher;
using ProMod.Pack;

namespace LauncherTests;

static partial class Program
{
    // Downloads that drop, disk use after several updates, and the steps of a real release.
    static async Task DeliverySuite(string root)
    {
        using var signer = ECDsa.Create(ECCurve.NamedCurves.nistP256);
        byte[] key = signer.ExportSubjectPublicKeyInfo();
        string home = Path.Combine(root, "delivery");
        Directory.CreateDirectory(home);
        var transport = new FakeGitHub { Current = Fixture.Create(home, "0.2.0.1", signer) };
        using var feed = new GitHub(key, transport, TimeSpan.Zero);
        var library = new GameLibrary(Path.Combine(home, "library"), key);
        async Task Install() => await library.Install(feed, (await feed.Latest(default))!, true, null, default);

        long half = transport.Current.Zip.Length / 2;
        transport.Drops = 2;
        transport.Redirect = new Uri("https://release-assets.githubusercontent.com/fixture");
        await Install();
        transport.Redirect = null;
        Expect(library.Current()!.Active.Matches(transport.Current.Manifest) && transport.Offsets.Count == 3 &&
            transport.Offsets[0] == null && transport.Offsets[1] == half && transport.Offsets[2] > half,
            "A dropped download continues behind the last received byte");

        var first = library.Current()!;
        transport.Current = Fixture.Create(home, "0.2.0.2", signer);
        transport.Offsets.Clear();
        transport.Drops = int.MaxValue;
        try { await Install(); throw new Exception("Accepted a dead connection"); }
        catch (HttpRequestException) { Expect(transport.Offsets.Count == 6 && library.Current() == first, "A dead connection stops after five retries as a network failure"); }
        transport.Drops = 1;
        transport.IgnoreRange = true;
        await RejectAsync(Install, "A server that ignores the requested range cannot corrupt the archive");
        transport.IgnoreRange = false;
        transport.Drops = 0;

        string folders = Path.Combine(home, "library");
        string Build(Slot slot) => Path.Combine(folders, slot.Id.ToString("N"));
        string abandoned = Path.Combine(folders, Guid.NewGuid().ToString("N") + ".staging");
        string unrelated = Path.Combine(folders, Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(abandoned);
        Directory.CreateDirectory(unrelated);
        File.WriteAllText(Path.Combine(abandoned, "download.tmp"), "power loss");
        File.WriteAllText(Path.Combine(unrelated, "notes.txt"), "keep");
        await Install();
        var second = library.Current()!;
        Expect(!Directory.Exists(abandoned) && File.Exists(Path.Combine(unrelated, "notes.txt")) &&
            Directory.Exists(Build(first.Active)), "An update removes an abandoned download, keeps other folders and the previous build");
        transport.Current = Fixture.Create(home, "0.2.0.3", signer);
        await Install();
        var third = library.Current()!;
        Expect(!Directory.Exists(Build(first.Active)) && Directory.Exists(Build(second.Active)) && Directory.Exists(Build(third.Active)) &&
            !Directory.EnumerateDirectories(folders, "*.removed").Any(), "Only the active and the previous build stay on disk");
        library.Restore(default);
        Expect(library.Current()!.Active == second.Active, "The kept previous build can be restored");

        await LocationSuite(home, key, signer, transport, feed);

        string system = Path.Combine(home, "system");
        string binaries = Path.Combine(home, "binaries");
        Directory.CreateDirectory(system);
        Directory.CreateDirectory(binaries);
        Reject(() => VisualCpp.Require(binaries, system), "A PC without the Visual C++ runtime gets a clear message");
        foreach (var name in new[] { "msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll" })
            File.WriteAllText(Path.Combine(system, name), "no version");
        Reject(() => VisualCpp.Require(binaries, system), "An outdated Visual C++ runtime is refused");
        foreach (var name in new[] { "msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll" })
            File.WriteAllText(Path.Combine(binaries, name), "supplied by the game");
        VisualCpp.Require(binaries, system);
        Expect(true, "A runtime supplied with the game is accepted");

        SigningSuite(home);
    }

    static async Task LocationSuite(string home, byte[] key, ECDsa signer, FakeGitHub transport, GitHub feed)
    {
        string library = Path.Combine(home, "located"), games = Path.Combine(home, "Games");
        string other = Path.Combine(home, "Other"), occupied = Path.Combine(home, "Occupied");
        string saved = Path.Combine(home, "LocatedSaved");
        Directory.CreateDirectory(Path.Combine(occupied, "CallOfProMod"));
        File.WriteAllText(Path.Combine(occupied, "CallOfProMod", "notes.txt"), "keep");
        var games1 = new GameLibrary(library, key, saved, TestLog(saved));
        foreach (var bad in new[] { "Games", @"\\server\share", Path.Combine(home, new string('x', 120)), Path.Combine(library, "sub"), occupied })
            Reject(() => games1.Destination(bad), "Unsuitable game folder refused");

        string? answer = null;
        var starts = new List<System.Diagnostics.ProcessStartInfo>();
        transport.Current = Fixture.Create(home, "0.3.0.4", signer);
        var window = new MainWindow(games1, feed, starts.Add, chooseFolder: () => answer);
        await window.Check(true);
        var text = Find<System.Windows.Controls.TextBlock>(window, "FolderText");
        Expect(Find<System.Windows.FrameworkElement>(window, "FolderChoice").Visibility == System.Windows.Visibility.Visible &&
            text.Text.Contains(library), "The first installation shows where the game goes");
        await Click(window, "ChangeFolderButton");
        Expect(text.Text.Contains(library), "Cancelling the folder dialog keeps the default");
        answer = occupied;
        await Click(window, "ChangeFolderButton");
        Expect(text.Text.Contains(library) && Label(window) == "INSTALL" &&
            Find<System.Windows.Controls.TextBlock>(window, "DetailText").Text.Contains("already has"), "A refused folder is explained");
        Capture(window, "folder-refused");
        answer = games;
        await Click(window, "ChangeFolderButton");
        await window.Check(false);
        string chosen = Path.Combine(games, "CallOfProMod");
        Expect(text.Text.Contains(chosen), "The chosen folder is shown");
        Capture(window, "folder");
        await Click(window, "PrimaryButton");
        var first = games1.Current()!.Active;
        Expect(first.Location == chosen && games1.GameFolder(first).StartsWith(chosen) &&
            !Directory.EnumerateDirectories(library).Any() && Label(window) == "PLAY", "The game installs in the chosen folder");

        transport.Current = Fixture.Create(home, "0.3.0.5", signer);
        await window.Check(true);
        var state = games1.Current()!;
        Expect(state.Active.Location == chosen && state.Previous == first, "An update stays in the chosen folder");

        await Click(window, "SettingsButton");
        Capture(window, "settings-move");
        answer = occupied;
        await Click(window, "MoveButton");
        Expect(games1.Current() == state && File.Exists(Path.Combine(occupied, "CallOfProMod", "notes.txt")), "A refused move changes nothing");
        var exe = Path.GetFullPath(Package.Entry, games1.GameFolder(state.Active));
        using (File.OpenRead(exe))
            Reject(() => games1.Move(other, default), "A running game is not moved");
        using (var cancelled = new CancellationTokenSource())
        {
            cancelled.Cancel();
            try { games1.Move(other, cancelled.Token); throw new Exception("Accepted a cancelled move"); }
            catch (OperationCanceledException) { }
        }
        string moved = Path.Combine(other, "CallOfProMod");
        Expect(games1.Current() == state && File.Exists(exe) && (!Directory.Exists(moved) || !Directory.EnumerateFileSystemEntries(moved).Any()),
            "A cancelled move leaves the game where it was");
        await window.Check(false);
        await Click(window, "SettingsButton");
        answer = other;
        await Click(window, "MoveButton");
        state = games1.Current()!;
        Expect(state.Active.Location == moved && state.Previous!.Location == moved && !Directory.Exists(chosen) &&
            Directory.Exists(games) && Label(window) == "PLAY", "Moving takes both builds along and removes the old folder");
        Capture(window, "moved");
        int count = starts.Count;
        await Click(window, "PrimaryButton");
        Expect(starts.Count == count + 1 && starts[^1].FileName.StartsWith(moved), "The moved game starts");
        games1.Restore(default);
        Expect(games1.Current()!.Active.Id == first.Id, "The previous build still works after moving");

        // A removed drive: the record survives, the files do not.
        Directory.Delete(other, recursive: true);
        Expect(!games1.Move(games, default) && games1.Location == chosen && games1.Current()!.Previous == null, "A lost game can go to another folder");
        await games1.Install(feed, (await feed.Latest(default))!, true, null, default);
        Expect(games1.GameFolder(games1.Current()!.Active).StartsWith(chosen), "The repair downloads to the new folder");
    }

    static void SigningSuite(string home)
    {
        const string password = "test password only";
        var keys = Directory.CreateTempSubdirectory("promod-signing-").FullName;
        try
        {
            string secret = Path.Combine(keys, "private.pem"), open = Path.Combine(keys, "public.der");
            Reject(() => Signing.CreateKey(Path.Combine(home, "private.pem"), Path.Combine(home, "public.der"), password),
                "A private key inside a Git checkout is refused");
            Reject(() => Signing.CreateKey(secret, open, "short"), "A short key password is refused");
            string fingerprint = Signing.CreateKey(secret, open, password);
            byte[] publicKey = File.ReadAllBytes(open);
            Expect(File.ReadAllText(secret).StartsWith("-----BEGIN ENCRYPTED PRIVATE KEY-----") &&
                fingerprint == Signing.Fingerprint(publicKey), "The private key is stored encrypted");

            string package = Path.Combine(home, "package-0.2.0.3");
            string signature = Path.Combine(package, Package.SignatureName);
            using (var other = ECDsa.Create(ECCurve.NamedCurves.nistP256))
                Reject(() => Signing.Sign(package, secret, other.ExportSubjectPublicKeyInfo(), password), "A key that differs from the launcher's is refused");
            Expect(!File.Exists(signature), "A refused signature is not written");
            Signing.Sign(package, secret, publicKey, password);
            Expect(Package.Verify(File.ReadAllBytes(Path.Combine(package, Package.ManifestName)),
                File.ReadAllBytes(signature), publicKey).Version == "0.2.0.3", "The launcher accepts a signature from the release tool");

            File.Delete(signature);
            string archive = Path.Combine(package, Package.PartName(1, 0));
            byte[] bytes = File.ReadAllBytes(archive);
            bytes[^1] ^= 1;
            File.WriteAllBytes(archive, bytes);
            Reject(() => Signing.Sign(package, secret, publicKey, password), "A damaged archive is not signed");
        }
        finally { Directory.Delete(keys, recursive: true); }
    }
}
