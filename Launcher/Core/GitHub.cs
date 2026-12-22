using System.Diagnostics;
using System.Net;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text.Json;

namespace ProMod.Launcher;

public record Transfer(long Completed, long Total);
public record Release(Manifest Manifest, byte[] Data, byte[] Signature, long[] Parts);

public sealed class GitHub : IDisposable
{
    const string Releases = "https://api.github.com/repos/J3vb/Call-Of-ProMod/releases/";
    readonly HttpClient client;
    readonly byte[] publisherKey;
    readonly TimeSpan retryDelay;

    // The test transport replaces only HTTP. The production client uses the
    // system's certificate validation and checks every redirect itself.
    public GitHub(byte[] publisherKey, HttpMessageHandler? transport = null, TimeSpan? retryDelay = null)
    {
        this.publisherKey = publisherKey;
        this.retryDelay = retryDelay ?? TimeSpan.FromSeconds(2);
        client = new HttpClient(transport ?? new HttpClientHandler
        {
            AllowAutoRedirect = false,
            UseCookies = false
        }) { Timeout = TimeSpan.FromSeconds(20) };
        client.DefaultRequestHeaders.UserAgent.ParseAdd("CallOfProMod-Launcher/1.0");
    }

    public void Dispose() => client.Dispose();

    async Task<HttpResponseMessage> Get(long? asset, CancellationToken token, long offset = 0)
    {
        var uri = new Uri(Releases + (asset == null ? "latest" : $"assets/{asset}"));
        using var request = new HttpRequestMessage(HttpMethod.Get, uri);
        request.Headers.Accept.ParseAdd(asset == null ? "application/vnd.github+json" : "application/octet-stream");
        if (offset > 0) request.Headers.Range = new RangeHeaderValue(offset, null);
        var result = await client.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, token);
        if (asset != null && result.StatusCode == HttpStatusCode.Found)
        {
            var url = result.Headers.Location;
            result.Dispose();
            if (url is not { IsAbsoluteUri: true, Scheme: "https", IsDefaultPort: true, UserInfo: "" } ||
                url.Host is not ("release-assets.githubusercontent.com" or "objects.githubusercontent.com"))
                throw new InvalidDataException("Unsafe release download redirect.");
            using var download = new HttpRequestMessage(HttpMethod.Get, url);
            if (offset > 0) download.Headers.Range = new RangeHeaderValue(offset, null);
            result = await client.SendAsync(download, HttpCompletionOption.ResponseHeadersRead, token);
        }
        if (offset > 0 && result.StatusCode == HttpStatusCode.PartialContent &&
            result.Content.Headers.ContentRange?.From == offset) return result;
        if (offset > 0 && result.IsSuccessStatusCode)
        {
            result.Dispose();
            throw new InvalidDataException("Download interrupted. Check your connection and retry.");
        }
        if (result.StatusCode == HttpStatusCode.OK ||
            (asset == null && result.StatusCode == HttpStatusCode.NotFound)) return result;

        result.Dispose();
        throw new HttpRequestException("GitHub release request failed.", null, result.StatusCode);
    }

    static async Task Copy(HttpContent content, Stream output, long limit, CancellationToken token,
        IncrementalHash? hash = null, Action<long>? progress = null)
    {
        if (content.Headers.ContentLength > limit)
            throw new InvalidDataException("A download exceeds its expected size.");

        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(token);
        timeout.CancelAfter(TimeSpan.FromSeconds(30));
        using var input = await content.ReadAsStreamAsync(timeout.Token);
        byte[] buffer = new byte[128 * 1024];
        long received = 0;
        while (true)
        {
            timeout.CancelAfter(TimeSpan.FromSeconds(30));
            int n;
            // A dropped connection surfaces as an I/O error. Keep it apart from disk errors.
            try { n = await input.ReadAsync(buffer, timeout.Token); }
            catch (IOException ex) { throw new HttpRequestException("Connection lost.", ex); }
            if (n == 0) break;
            if ((received += n) > limit)
                throw new InvalidDataException("A download exceeds its expected size.");
            hash?.AppendData(buffer, 0, n);
            await output.WriteAsync(buffer.AsMemory(0, n), token);
            progress?.Invoke(received);
        }
        if (hash != null && received != limit ||
            content.Headers.ContentLength is long expected && received != expected)
            throw new InvalidDataException("Download interrupted. Check your connection and retry.");
    }

    public async Task<Release?> Latest(CancellationToken token)
    {
        using var response = await Get(null, token);
        if (response.StatusCode == HttpStatusCode.NotFound) return null;
        using var json = new MemoryStream();
        await Copy(response.Content, json, 2 << 20, token);
        using var doc = JsonDocument.Parse(json.ToArray());
        var root = doc.RootElement;
        if (root.GetProperty("draft").GetBoolean() || root.GetProperty("prerelease").GetBoolean())
            throw new InvalidDataException("Only published stable releases are supported.");

        var assets = new Dictionary<string, long>(StringComparer.OrdinalIgnoreCase);
        foreach (var asset in root.GetProperty("assets").EnumerateArray())
        {
            if (asset.GetProperty("state").GetString() != "uploaded") continue;
            var id = asset.GetProperty("id").GetInt64();
            if (id <= 0 || !assets.TryAdd(asset.GetProperty("name").GetString()!, id))
                throw new InvalidDataException("Invalid or duplicate release asset.");
        }
        long Find(string name) => assets.TryGetValue(name, out var id) ? id :
            throw new InvalidDataException("Release incomplete. Missing {0}.") { Data = { ["value"] = name } };

        async Task<byte[]> Read(string name, int limit)
        {
            using var result = await Get(Find(name), token);
            using var bytes = new MemoryStream();
            await Copy(result.Content, bytes, limit, token);
            return bytes.ToArray();
        }
        var data = await Read(Package.ManifestName, Package.ManifestLimit);
        var signature = await Read(Package.SignatureName, Package.SignatureLimit);
        var manifest = Package.Verify(data, signature, publisherKey);
        if (root.GetProperty("tag_name").GetString() != manifest.Version)
            throw new InvalidDataException("The GitHub tag and signed version do not match.");

        var count = (int)((manifest.ArchiveSize - 1) / Package.PartSize + 1);
        var parts = Enumerable.Range(0, count).Select(i => Find(Package.PartName(manifest.ArchiveSize, i)));
        return new(manifest, data, signature, parts.ToArray());
    }

    const int Retries = 5;
    const long Progress = 16 << 20;

    static bool Temporary(Exception error, CancellationToken token) => !token.IsCancellationRequested && error switch
    {
        OperationCanceledException => true,
        HttpRequestException { StatusCode: null or >= HttpStatusCode.InternalServerError } => true,
        _ => false
    };

    internal async Task Download(Release release, Stream output, IProgress<Transfer>? progress, CancellationToken token)
    {
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        long total = release.Manifest.ArchiveSize;
        long offset = 0;
        var clock = Stopwatch.StartNew();
        foreach (var part in release.Parts)
        {
            long count = Math.Min(Package.PartSize, total - offset);
            long done = 0;
            for (int attempt = 0; done < count;)
            {
                long start = done;
                try
                {
                    using var response = await Get(part, token, start);
                    await Copy(response.Content, output, count - start, token, hash, received =>
                    {
                        done = start + received;
                        if (clock.ElapsedMilliseconds < 100) return;
                        progress?.Report(new(offset + done, total));
                        clock.Restart();
                    });
                }
                catch (Exception ex) when (Temporary(ex, token) && (done - start >= Progress || attempt < Retries))
                {
                    // Continue behind the last byte on disk. A connection that made
                    // real progress gets all its attempts back.
                    attempt = done - start >= Progress ? 1 : attempt + 1;
                    await Task.Delay(retryDelay * (1 << (attempt - 1)), token);
                }
            }
            offset += count;
        }
        if (output.Length != total || Convert.ToHexString(hash.GetHashAndReset()) != release.Manifest.ArchiveSha256)
            throw new InvalidDataException("Download verification failed. Check your connection and retry.");
        progress?.Report(new(total, total));
    }
}
