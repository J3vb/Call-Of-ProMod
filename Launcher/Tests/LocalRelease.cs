using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Text.Json;
using System.Windows;
using ProMod.Launcher;

namespace LauncherTests;

static partial class Program
{
    // The real launcher window, installer and game start, with a signed package
    // from disk in place of GitHub. The launcher that players get has no such option.
    static int LocalRelease(string package, string publicKey, string folder)
    {
        byte[] key = File.ReadAllBytes(publicKey);
        folder = Path.GetFullPath(folder);
        using var feed = new GitHub(key, new LocalFeed(Path.GetFullPath(package)));
        string saved = Path.Combine(folder, "Saved");
        var library = new GameLibrary(Path.Combine(folder, "Library"), key, saved, new SupportLog(saved, Product));
        var window = new MainWindow(library, feed, info =>
        {
            VisualCpp.Require(info.WorkingDirectory);
            KeepApart(info, folder);
            using var process = Process.Start(info) ?? throw new System.ComponentModel.Win32Exception();
        });
        window.Loaded += async (_, _) => await window.Check(startup: true);
        return new Application().Run(window);
    }

    // Keep the player's own settings and logs out of the trial. The game finds its settings
    // through the first and its diagnostics through the second.
    static void KeepApart(ProcessStartInfo info, string folder)
    {
        info.ArgumentList.Add($"-userdir={folder.Replace('\\', '/').TrimEnd('/')}/");
        info.Environment["LOCALAPPDATA"] = folder;
    }
}

sealed class LocalFeed : HttpMessageHandler
{
    const string Api = "https://api.github.com/repos/J3vb/Call-Of-ProMod/releases/";
    readonly string[] files;
    readonly string version;
    bool dropped;

    public LocalFeed(string package)
    {
        files = Directory.GetFiles(package).Order(StringComparer.Ordinal).ToArray();
        using var manifest = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(package, Package.ManifestName)));
        version = manifest.RootElement.GetProperty("Version").GetString()!;
    }

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token) =>
        Task.FromResult(Answer(request));

    HttpResponseMessage Answer(HttpRequestMessage request)
    {
        string url = request.RequestUri!.AbsoluteUri;
        if (url == Api + "latest")
            return new(HttpStatusCode.OK)
            {
                Content = new ByteArrayContent(JsonSerializer.SerializeToUtf8Bytes(new
                {
                    tag_name = version, draft = false, prerelease = false,
                    assets = files.Select((file, i) => new { id = i + 1, name = Path.GetFileName(file), state = "uploaded" })
                }))
            };

        int id = int.Parse(url[(Api + "assets/").Length..]);
        var file = new FileStream(files[id - 1], FileMode.Open, FileAccess.Read, FileShare.Read);
        long start = request.Headers.Range?.Ranges.Single().From ?? 0;
        file.Position = start;
        // Break the first large download halfway once, to exercise the continuation.
        long? limit = !dropped && file.Length > 1 << 20 ? file.Length / 2 : null;
        dropped |= limit != null;
        var content = new StreamContent(new Feed(file, limit), 128 * 1024);
        content.Headers.ContentLength = file.Length - start;
        if (start > 0)
        {
            Console.WriteLine($"Continued at byte {start}");
            content.Headers.ContentRange = new(start, file.Length - 1, file.Length);
        }
        return new(start > 0 ? HttpStatusCode.PartialContent : HttpStatusCode.OK) { Content = content };
    }

    sealed class Feed(FileStream file, long? limit) : Stream
    {
        public override async ValueTask<int> ReadAsync(Memory<byte> buffer, CancellationToken token = default)
        {
            if (file.Position >= limit)
            {
                Console.WriteLine($"Dropped the connection at byte {file.Position}");
                throw new IOException("Simulated connection reset");
            }
            return await file.ReadAsync(buffer, token);
        }

        public override Task<int> ReadAsync(byte[] buffer, int offset, int count, CancellationToken token) =>
            ReadAsync(buffer.AsMemory(offset, count), token).AsTask();
        public override int Read(byte[] buffer, int offset, int count) => ReadAsync(buffer, offset, count, default).GetAwaiter().GetResult();
        public override bool CanRead => true;
        public override bool CanSeek => false;
        public override bool CanWrite => false;
        public override long Length => throw new NotSupportedException();
        public override long Position { get => throw new NotSupportedException(); set => throw new NotSupportedException(); }
        public override void Flush() { }
        public override long Seek(long offset, SeekOrigin origin) => throw new NotSupportedException();
        public override void SetLength(long value) => throw new NotSupportedException();
        public override void Write(byte[] buffer, int offset, int count) => throw new NotSupportedException();
        protected override void Dispose(bool disposing) { if (disposing) file.Dispose(); base.Dispose(disposing); }
    }
}
