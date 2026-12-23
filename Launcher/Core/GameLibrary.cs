using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;

namespace ProMod.Launcher;

public sealed class DamagedGameException(Exception cause)
    : IOException("Game files failed verification. Check for updates to repair or restore the game.", cause);

public sealed record Slot(Guid Id, string Version, string ArchiveSha256)
{
    public bool Matches(Manifest manifest) =>
        Version == manifest.Version && ArchiveSha256 == manifest.ArchiveSha256;
}

public sealed record Installed(Slot Active, Slot? Previous, Slot Highest, bool AutomaticUpdates)
{
    public void CheckRelease(Manifest manifest)
    {
        var candidate = Package.ParseVersion(manifest.Version);
        var highest = Package.ParseVersion(Highest.Version);
        if (candidate < highest || candidate.Revision < highest.Revision)
            throw new InvalidDataException("This release is older than a previously installed game build.");
        if (candidate.Revision == highest.Revision && !Highest.Matches(manifest))
            throw new InvalidDataException("This build number has already been used for a different package.");
    }
}

public sealed class GameLibrary(string location, byte[] publisherKey, string? saved = null,
    SupportLog? support = null, Func<long>? freeBytes = null)
{
    readonly string root = Path.GetFullPath(location);
    public SupportLog Support { get; } = support ?? new SupportLog(saved ?? location, typeof(GameLibrary).Assembly.GetName().Version!);
    string Pointer => Path.Combine(root, "current.json");
    string Backup => Path.Combine(root, "recovery.json");
    string LanguageFile => Path.Combine(root, "language.json");
    string Folder(Slot slot) => Path.Combine(root, slot.Id.ToString("N"));

    static byte[] Read(string path, int limit)
    {
        GameFiles.RejectLink(path);
        using var stream = File.OpenRead(path);
        if (stream.Length > limit) throw new InvalidDataException("Unexpected file size in the game library.");
        var bytes = new byte[stream.Length];
        stream.ReadExactly(bytes);
        return bytes;
    }

    public Installed? Current()
    {
        GameFiles.CheckAncestors(root);
        try { return ReadPointer(Pointer) ?? ReadPointer(Backup); }
        catch (Exception ex) when (ex is JsonException or InvalidDataException)
        {
            return ReadPointer(Backup) ?? throw new InvalidDataException("Game library damaged. Recover current.json from a backup.", ex);
        }
    }

    static Installed? ReadPointer(string path)
    {
        byte[] bytes;
        try { bytes = Read(path, 4096); }
        catch (FileNotFoundException) { return null; }
        catch (DirectoryNotFoundException) { return null; }

        var state = JsonSerializer.Deserialize<Installed>(bytes);
        if (state?.Active == null || state.Highest == null)
            throw new InvalidDataException("Unreadable game library. Check the launcher files.");
        foreach (var slot in new[] { state.Active, state.Previous, state.Highest })
        {
            if (slot == null) continue;
            Package.ParseVersion(slot.Version);
            if (slot.Id == Guid.Empty || !Package.IsHash(slot.ArchiveSha256))
                throw new InvalidDataException("Invalid game library record.");
        }
        return state;
    }

    FileStream Lock()
    {
        GameFiles.CheckAncestors(root);
        Directory.CreateDirectory(root);
        var path = Path.Combine(root, "launcher.lock");
        if (Path.Exists(path)) GameFiles.RejectLink(path);
        return new FileStream(path, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
    }

    public string ReadLanguage()
    {
        try
        {
            GameFiles.CheckAncestors(root);
            return JsonSerializer.Deserialize<string>(Read(LanguageFile, 32)) == "nl" ? "nl" : "en";
        }
        catch (Exception ex) when (ex is IOException or InvalidDataException or UnauthorizedAccessException or JsonException)
        {
            return "en";
        }
    }

    public void SaveLanguage(string language)
    {
        if (language is not ("nl" or "en")) throw new ArgumentOutOfRangeException(nameof(language));
        using var writeLock = Lock();
        WriteJson(LanguageFile, language);
    }

    void WriteJson<T>(string path, T state)
    {
        string temp = Path.Combine(root, $"{Guid.NewGuid():N}.tmp");
        using (var stream = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
        {
            JsonSerializer.Serialize(stream, state);
            stream.Flush(flushToDisk: true);
        }
        File.Move(temp, path, overwrite: true);
    }

    void Commit(Installed state)
    {
        // The first same-volume rename is the activation point. Failure to
        // refresh the redundant copy cannot turn success into a failed update.
        WriteJson(Pointer, state);
        try { WriteJson(Backup, state); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) { }
    }

    public void SetAutomatic(bool enabled)
    {
        using var writeLock = Lock();
        if (Current() is { } state) Commit(state with { AutomaticUpdates = enabled });
    }

    public async Task Install(GitHub feed, Release release, bool automatic,
        IProgress<Transfer>? progress, CancellationToken token)
    {
        var manifest = Package.Verify(release.Data, release.Signature, publisherKey);
        using var writeLock = Lock();
        var state = Current();
        state?.CheckRelease(manifest);
        RemoveObsolete();
        long required = manifest.ArchiveSize + manifest.Files.Sum(f => f.Size) + (64 << 20);
        if ((freeBytes?.Invoke() ?? new DriveInfo(Path.GetPathRoot(root)!).AvailableFreeSpace) < required)
            throw new InvalidDataException("Free at least {0} GB on the game drive and retry.")
                { Data = { ["value"] = (required / 1e9).ToString("F2"), [typeof(SupportEvent)] = SupportEvent.DiskFull } };

        var slot = new Slot(Guid.NewGuid(), manifest.Version, manifest.ArchiveSha256);
        var stage = Folder(slot) + ".staging";
        if (Path.Exists(stage)) throw new IOException("Unexpected staging folder.");
        Directory.CreateDirectory(stage);
        try
        {
            using (var zip = new FileStream(Path.Combine(stage, "download.tmp"), FileMode.CreateNew,
                FileAccess.ReadWrite, FileShare.None, 128 * 1024, FileOptions.DeleteOnClose | FileOptions.Asynchronous))
            {
                Support.Record(SupportEvent.Downloading);
                await feed.Download(release with { Manifest = manifest }, zip, progress, token);
                Support.Record(SupportEvent.DownloadVerified);
                zip.Position = 0;
                GameFiles.Extract(zip, Path.Combine(stage, "Game"), manifest, token);
            }
            WriteNew(Package.ManifestName, release.Data);
            WriteNew(Package.SignatureName, release.Signature);
            Verify(stage, slot, token);
            Slot? previous = RollbackTarget(state, manifest, token);
            token.ThrowIfCancellationRequested();
            Directory.Move(stage, Folder(slot));
            Commit(new(slot, previous, slot, automatic));
            Support.Record(SupportEvent.Installed);
            RemoveObsolete();
        }
        catch
        {
            // Only the fresh, private transaction directory is disposable.
            // Never recurse through old installations or user save locations.
            try
            {
                if (Directory.Exists(stage))
                {
                    GameFiles.CheckAncestors(stage);
                    Directory.Delete(stage, recursive: true);
                }
            }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException) { }
            throw;
        }

        void WriteNew(string name, byte[] data)
        {
            using var output = new FileStream(Path.Combine(stage, name), FileMode.CreateNew, FileAccess.Write);
            output.Write(data);
        }
    }

    // Every build takes gigabytes. Keep the active build and the one behind
    // "Restore previous". Unless both records are readable, remove nothing.
    // The rename fails while a game still runs from that folder.
    void RemoveObsolete()
    {
        try
        {
            var keep = new HashSet<Guid>();
            foreach (var record in new[] { ReadPointer(Pointer), ReadPointer(Backup) })
            {
                if (record == null) continue;
                keep.Add(record.Active.Id);
                if (record.Previous != null) keep.Add(record.Previous.Id);
            }
            foreach (var path in Directory.GetDirectories(root))
            {
                var name = Path.GetFileName(path);
                bool leftover = name.EndsWith(".staging", StringComparison.Ordinal) || name.EndsWith(".removed", StringComparison.Ordinal);
                if (!Guid.TryParseExact(leftover ? Path.GetFileNameWithoutExtension(name) : name, "N", out var id) ||
                    keep.Contains(id) || !leftover && !File.Exists(Path.Combine(path, Package.ManifestName))) continue;
                try
                {
                    GameFiles.RejectLink(path);
                    var target = path;
                    if (!leftover) Directory.Move(path, target = path + ".removed");
                    Directory.Delete(target, recursive: true);
                }
                catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException) { }
            }
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException or JsonException) { }
    }

    Slot? RollbackTarget(Installed? state, Manifest replacing, CancellationToken token)
    {
        if (state == null) return null;
        foreach (var candidate in new[] { state.Active, state.Previous })
        {
            if (candidate == null || candidate.Matches(replacing)) continue;
            try
            {
                Verify(Folder(candidate), candidate, token);
                return candidate;
            }
            catch (Exception ex) when (ex is IOException or InvalidDataException or UnauthorizedAccessException
                                      or CryptographicException or JsonException)
            {
                // A damaged active copy must not displace a usable fallback.
            }
        }
        return null;
    }

    void Verify(string directory, Slot slot, CancellationToken token)
    {
        GameFiles.CheckAncestors(directory);
        var data = Read(Path.Combine(directory, Package.ManifestName), Package.ManifestLimit);
        var sig = Read(Path.Combine(directory, Package.SignatureName), Package.SignatureLimit);
        var manifest = Package.Verify(data, sig, publisherKey);
        if (!slot.Matches(manifest))
            throw new InvalidDataException("The selected game build does not match its signed manifest.");
        GameFiles.Verify(Path.Combine(directory, "Game"), manifest, token);
    }

    public void Restore(CancellationToken token)
    {
        using var writeLock = Lock();
        var state = Current();
        if (state?.Previous is not { } previous)
            throw new InvalidDataException("There is no previous build to restore.");
        Verify(Folder(previous), previous, token);
        token.ThrowIfCancellationRequested();
        Commit(state with { Active = previous, Previous = state.Active, AutomaticUpdates = false });
    }

    public string GameFolder(Slot selected)
    {
        var path = Path.Combine(Folder(selected), "Game");
        GameFiles.CheckAncestors(path);
        if (Current()?.Active != selected || !Directory.Exists(path))
            throw new InvalidDataException("Could not open the game folder.");
        return path;
    }

    public void CheckFiles(Slot selected, CancellationToken token)
    {
        using var writeLock = Lock();
        if (Current()?.Active != selected)
            throw new InvalidDataException("Another launcher changed the selected build. Check again.");
        CheckSelected(selected, token);
    }

    void CheckSelected(Slot selected, CancellationToken token)
    {
        try { Verify(Folder(selected), selected, token); }
        catch (Exception ex) when (ex is FileNotFoundException or DirectoryNotFoundException
            or InvalidDataException or CryptographicException or JsonException or EndOfStreamException)
        {
            throw new DamagedGameException(ex);
        }
    }

    // An online request must match the specific signed release the UI showed.
    // The offline action is separate and never falls back to a normal start.
    public void Play(Slot selected, Release? online, Action<ProcessStartInfo> start, CancellationToken token)
    {
        using var writeLock = Lock();
        var state = Current();
        if (state?.Active != selected)
            throw new InvalidDataException("Another launcher changed the selected build. Check again.");
        if (online != null)
        {
            var manifest = Package.Verify(online.Data, online.Signature, publisherKey);
            state.CheckRelease(manifest);
            if (!selected.Matches(manifest))
                throw new InvalidDataException("Install the matching build before playing online.");
        }

        CheckSelected(selected, token);
        if (saved != null) PlayerBackup.BeforeFirstPlay(saved, root, selected.Id, token);
        token.ThrowIfCancellationRequested();
        var exe = Path.GetFullPath(Package.Entry, GameFolder(selected));
        var info = new ProcessStartInfo(exe)
        {
            UseShellExecute = false,
            WorkingDirectory = Path.GetDirectoryName(exe)!,
            ArgumentList = { "-installed", "-SaveToUserDir", "-ProModExpectedBuild=" + selected.Version }
        };
        if (online == null) info.ArgumentList.Add("-ProModOffline");
        start(info);
    }
}
