using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;

namespace ProMod.Launcher;

public sealed class DamagedGameException(Exception cause)
    : IOException("Game files failed verification. Check for updates to repair or restore the game.", cause);

// Location is the folder the player chose. Without one, the build lives in the library itself.
public sealed record Slot(Guid Id, string Version, string ArchiveSha256, string? Location = null)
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
    string Folder(Slot slot) => Path.Combine(slot.Location ?? root, slot.Id.ToString("N"));
    public string DefaultLocation => root;
    public string Location => Current()?.Active.Location ?? root;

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
            if (slot.Id == Guid.Empty || !Package.IsHash(slot.ArchiveSha256) ||
                slot.Location != null && !Path.IsPathFullyQualified(slot.Location))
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

    // The game gets its own folder inside the chosen one. It must be new or empty, because
    // clean-up removes older builds there, and another Windows account may use the same drive.
    public string Destination(string chosen)
    {
        if (!Path.IsPathFullyQualified(chosen) || chosen.StartsWith(@"\\", StringComparison.Ordinal))
            throw new InvalidDataException("Choose a folder on a drive of this PC.");
        var target = Path.TrimEndingDirectorySeparator(Path.GetFullPath(chosen));
        if (target.Equals(root, StringComparison.OrdinalIgnoreCase)) return root;
        if (!Path.GetFileName(target).Equals("CallOfProMod", StringComparison.OrdinalIgnoreCase))
            target = Path.Combine(target, "CallOfProMod");
        if (target.Length > 120) throw new InvalidDataException("Choose a folder with a shorter path.");
        GameFiles.CheckAncestors(target);
        var current = Location;
        if (target.Equals(current, StringComparison.OrdinalIgnoreCase)) return current;
        foreach (var used in new[] { root, current })
            if (target.StartsWith(used + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Choose a folder outside the current game folder.");
        if (File.Exists(target) || Directory.Exists(target) && Directory.EnumerateFileSystemEntries(target).Any())
            throw new InvalidDataException("That folder already has a CallOfProMod folder with files. Choose another folder.");
        return target;
    }

    void RequireSpace(string folder, long required)
    {
        required += 64 << 20;
        if ((freeBytes?.Invoke() ?? new DriveInfo(Path.GetPathRoot(folder)!).AvailableFreeSpace) < required)
            throw new InvalidDataException("Free at least {0} GB on the game drive and retry.")
                { Data = { ["value"] = (required / 1e9).ToString("F2"), [typeof(SupportEvent)] = SupportEvent.DiskFull } };
    }

    static void Discard(string folder)
    {
        try
        {
            if (!Directory.Exists(folder)) return;
            GameFiles.CheckAncestors(folder);
            Directory.Delete(folder, recursive: true);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException) { }
    }

    // Copies and verifies everything first. The record switches to the new folder in one step,
    // and only then the old copies go. Returns false if the game itself was missing, for example
    // because its drive is gone. A repair then downloads it to the new folder.
    public bool Move(string chosen, CancellationToken token)
    {
        using var writeLock = Lock();
        var state = Current() ?? throw new InvalidDataException("Install the game first.");
        var old = Location;
        var target = Destination(chosen);
        bool present = Directory.Exists(Folder(state.Active));
        if (target == old) return present;

        Slot? previous = state.Previous;
        if (previous != null)
        {
            try { Verify(Folder(previous), previous, token); }
            catch (Exception ex) when (ex is IOException or InvalidDataException or UnauthorizedAccessException
                                      or CryptographicException or JsonException) { previous = null; }
        }
        var slots = new List<Slot>();
        if (present) slots.Add(state.Active);
        if (previous != null) slots.Add(previous);
        foreach (var slot in slots)
        {
            var exe = Path.GetFullPath(Package.Entry, Path.Combine(Folder(slot), "Game"));
            if (!File.Exists(exe)) continue;
            try { new FileStream(exe, FileMode.Open, FileAccess.ReadWrite, FileShare.None).Dispose(); }
            catch (IOException ex) { throw new InvalidDataException("Close the game first, then move it.", ex); }
        }
        if (slots.Count > 0)
            RequireSpace(target, slots.Sum(slot => new DirectoryInfo(Folder(slot))
                .EnumerateFiles("*", SearchOption.AllDirectories).Sum(file => file.Length)));

        var created = new List<string>();
        try
        {
            foreach (var slot in slots)
            {
                var stage = Folder(slot with { Location = target }) + ".staging";
                created.Add(stage);
                GameFiles.Copy(Folder(slot), stage, token);
                Verify(stage, slot, token);
            }
            token.ThrowIfCancellationRequested();
            foreach (var slot in slots)
            {
                var folder = Folder(slot with { Location = target });
                Directory.Move(folder + ".staging", folder);
                created.Add(folder);
            }
            Commit(state with { Active = state.Active with { Location = target }, Previous = previous == null ? null : previous with { Location = target } });
        }
        catch
        {
            created.ForEach(Discard);
            throw;
        }
        RemoveObsolete(old);
        try { if (old != root) Directory.Delete(old); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) { }
        return present;
    }

    // The folder only matters for the first installation. Updates stay where the game is.
    public async Task Install(GitHub feed, Release release, bool automatic,
        IProgress<Transfer>? progress, CancellationToken token, string? folder = null)
    {
        var manifest = Package.Verify(release.Data, release.Signature, publisherKey);
        using var writeLock = Lock();
        var state = Current();
        state?.CheckRelease(manifest);
        RemoveObsolete();
        var location = state != null ? state.Active.Location : folder == null ? null : Destination(folder);
        RequireSpace(location ?? root, manifest.ArchiveSize + manifest.Files.Sum(f => f.Size));

        var slot = new Slot(Guid.NewGuid(), manifest.Version, manifest.ArchiveSha256, location);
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
            Discard(stage);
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
    void RemoveObsolete(string? left = null)
    {
        try
        {
            var keep = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var locations = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { root };
            if (left != null) locations.Add(left);
            foreach (var record in new[] { ReadPointer(Pointer), ReadPointer(Backup) })
            {
                if (record == null) continue;
                foreach (var slot in new[] { record.Active, record.Previous })
                {
                    if (slot == null) continue;
                    keep.Add(Folder(slot));
                    locations.Add(slot.Location ?? root);
                }
            }
            foreach (var path in locations.Where(Directory.Exists).SelectMany(Directory.GetDirectories).ToArray())
            {
                var name = Path.GetFileName(path);
                bool leftover = name.EndsWith(".staging", StringComparison.Ordinal) || name.EndsWith(".removed", StringComparison.Ordinal);
                if (!Guid.TryParseExact(leftover ? Path.GetFileNameWithoutExtension(name) : name, "N", out _) ||
                    keep.Contains(path) || !leftover && !File.Exists(Path.Combine(path, Package.ManifestName))) continue;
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
