using System.IO;
using System.IO.Compression;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text.Json;
using ProMod.Launcher;
using ProMod.Pack;

namespace LauncherTests;

sealed record Fixture(Manifest Manifest, byte[] Zip, byte[] Data, byte[] Signature)
{
    public static Fixture Create(string root, string version, ECDsa signer)
    {
        string input = Path.Combine(root, "fixture-" + version);
        string output = Path.Combine(root, "package-" + version);
        void Add(string name, string text)
        {
            var path = Path.Combine(input, name);
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllText(path, text);
        }
        Add(Package.Entry, "Inert text. Never execute. " + version);
        Add("CallOfProMod/Content/Paks/fixture.pak", "Cooked fixture " + version);
        Add("Engine/Binaries/ThirdParty/fixture.dll", "Inert fixture");
        Add(Package.VersionFile, version + "\r\n");
        Builder.Build(version, input, output);
        var data = File.ReadAllBytes(Path.Combine(output, Package.ManifestName));
        var manifest = JsonSerializer.Deserialize<Manifest>(data)!;
        var archive = File.ReadAllBytes(Path.Combine(output, Package.PartName(manifest.ArchiveSize, 0)));
        return new(manifest, archive, data, Sign(signer, data));
    }

    static byte[] Sign(ECDsa signer, byte[] data) =>
        signer.SignData(data, HashAlgorithmName.SHA256, DSASignatureFormat.Rfc3279DerSequence);

    public Fixture AlterZip(ECDsa signer, Action<ZipArchive> edit)
    {
        using var buffer = new MemoryStream();
        buffer.Write(Zip);
        buffer.Position = 0;
        using (var zip = new ZipArchive(buffer, ZipArchiveMode.Update, leaveOpen: true)) edit(zip);
        var bytes = buffer.ToArray();
        var manifest = Manifest with
        {
            ArchiveSha256 = Convert.ToHexString(SHA256.HashData(bytes)),
            ArchiveSize = bytes.Length
        };
        var data = Package.Serialize(manifest);
        return new(manifest, bytes, data, Sign(signer, data));
    }
}

// The transport has no path to a socket. It also checks that the launcher
// ignores source URLs and chooses the intended API endpoints and assets.
sealed class FakeGitHub : HttpMessageHandler
{
    const string Api = "https://api.github.com/repos/J3vb/Call-Of-ProMod/releases/";
    public Fixture? Current;
    public string? Tag;
    public Uri? Redirect;
    public bool Offline;
    public bool MissingZip;
    public bool Prerelease;
    public bool Stall;
    public int Downloads;
    public int Drops;
    public bool IgnoreRange;
    public readonly List<long?> Offsets = [];

    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token)
    {
        if (Offline) throw new HttpRequestException("Simulated network outage");
        if (Current == null) return new(HttpStatusCode.NotFound);
        var url = request.RequestUri!.AbsoluteUri;
        if (url == Api + "latest")
        {
            var names = new List<string> { Package.ManifestName, Package.SignatureName };
            if (!MissingZip) names.Add(Package.PartName(Current.Zip.Length, 0));
            return Ok(JsonSerializer.SerializeToUtf8Bytes(new
            {
                tag_name = Tag ?? Current.Manifest.Version,
                prerelease = Prerelease,
                draft = false,
                zipball_url = "https://example.invalid/main",
                assets = names.Select((name, i) => new { id = i + 1, name, state = "uploaded" })
            }));
        }
        if (url == Api + "assets/1") return Ok(Current.Data);
        if (url == Api + "assets/2") return Ok(Current.Signature);
        if (url == Api + "assets/3")
        {
            Downloads++;
            if (Stall)
            {
                await Task.Delay(150, token);
                return new(HttpStatusCode.OK) { Content = new StreamContent(new InterruptedStream(Current.Zip)) };
            }
            if (Redirect != null)
                return new(HttpStatusCode.Found) { Headers = { Location = Redirect } };
            return Asset(request);
        }
        if (url == "https://release-assets.githubusercontent.com/fixture") return Asset(request);
        throw new Exception("Unexpected outgoing request in fixture");
    }

    // Serve ranges like the GitHub asset host. A drop delivers half of what is
    // left and then fails the way a real socket does.
    HttpResponseMessage Asset(HttpRequestMessage request)
    {
        long? from = request.Headers.Range?.Ranges.Single().From;
        Offsets.Add(from);
        int start = IgnoreRange ? 0 : (int)(from ?? 0);
        var rest = Current!.Zip[start..];
        HttpContent content = Drops-- > 0 ? new StreamContent(new DroppedStream(rest)) : new ByteArrayContent(rest);
        var result = new HttpResponseMessage(start > 0 ? HttpStatusCode.PartialContent : HttpStatusCode.OK) { Content = content };
        if (start > 0) content.Headers.ContentRange = new(start, Current.Zip.Length - 1, Current.Zip.Length);
        return result;
    }

    sealed class DroppedStream(byte[] data) : MemoryStream(data)
    {
        public override ValueTask<int> ReadAsync(Memory<byte> buffer, CancellationToken token = default)
        {
            if (Position != 0) throw new IOException("Simulated connection reset");
            return base.ReadAsync(buffer[..Math.Min(buffer.Length, Math.Max(1, (int)Length / 2))], token);
        }
    }

    static HttpResponseMessage Ok(byte[] data) =>
        new(HttpStatusCode.OK) { Content = new ByteArrayContent(data) };

    sealed class InterruptedStream(byte[] data) : MemoryStream(data)
    {
        public override async ValueTask<int> ReadAsync(Memory<byte> buffer, CancellationToken token = default)
        {
            if (Position != 0) await Task.Delay(Timeout.Infinite, token);
            return await base.ReadAsync(buffer[..Math.Min(buffer.Length, (int)Length / 2)], token);
        }
    }
}
