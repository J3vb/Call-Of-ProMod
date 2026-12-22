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
