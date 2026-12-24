using System.IO.Compression;
using System.Security.Cryptography;

namespace ProMod.Launcher;

internal static class GameFiles
{
    internal static void RejectLink(string path)
    {
        if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
            throw new InvalidDataException("A game folder or file is a link. Use a regular local directory.");
    }

    internal static void CheckAncestors(string path)
    {
        for (var dir = new DirectoryInfo(path); dir != null; dir = dir.Parent)
        {
            try { RejectLink(dir.FullName); }
            catch (DirectoryNotFoundException) { }
            catch (FileNotFoundException) { }
        }
    }

    internal static void Copy(string from, string to, CancellationToken token)
    {
        CheckAncestors(from);
        CheckAncestors(to);
        Directory.CreateDirectory(to);
        var buffer = new byte[1 << 20];
        foreach (var path in Directory.EnumerateFileSystemEntries(from))
        {
            RejectLink(path);
            var target = Path.Combine(to, Path.GetFileName(path));
            if (Directory.Exists(path))
            {
                Copy(path, target, token);
                continue;
            }
            using var input = File.OpenRead(path);
            using var output = new FileStream(target, FileMode.CreateNew, FileAccess.Write, FileShare.None);
            for (int read; (read = input.Read(buffer)) > 0;)
            {
                token.ThrowIfCancellationRequested();
                output.Write(buffer, 0, read);
            }
        }
    }

    // Hash only the declared length and require EOF, even if a ZIP entry lies
    // about the number of bytes that will come out of the decompressor.
    static void CheckFile(Stream input, Stream output, GameFile file, byte[] buffer, CancellationToken token)
    {
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        long left = file.Size;
        while (left > 0)
        {
            token.ThrowIfCancellationRequested();
            int read = input.Read(buffer, 0, (int)Math.Min(left, buffer.Length));
            if (read == 0) break;
            hash.AppendData(buffer, 0, read);
            output.Write(buffer, 0, read);
            left -= read;
        }
        if (left != 0 || input.ReadByte() != -1 || Convert.ToHexString(hash.GetHashAndReset()) != file.Sha256)
            throw new InvalidDataException("A game file failed verification. Repair or restore the game.");
    }

    internal static void Extract(Stream zip, string folder, Manifest manifest, CancellationToken token)
    {
        using var archive = new ZipArchive(zip, ZipArchiveMode.Read, leaveOpen: true);
        var expected = manifest.Files.ToDictionary(f => f.Path, StringComparer.Ordinal);
        var buffer = new byte[128 * 1024];
        foreach (var entry in archive.Entries)
        {
            token.ThrowIfCancellationRequested();
            // Manifest paths have passed the strict Windows path policy. Match
            // exactly before constructing a path, including case and separators.
            int unixType = (entry.ExternalAttributes >> 16) & 0xf000;
            if (!expected.Remove(entry.FullName, out var file) || entry.Length != file.Size ||
                unixType is not (0 or 0x8000) ||
                (entry.ExternalAttributes & (int)(FileAttributes.ReparsePoint | FileAttributes.Directory)) != 0)
                throw new InvalidDataException("Unexpected file, link or size in the game archive.");

            var path = Path.GetFullPath(file.Path, folder);
            if (!path.StartsWith(folder + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Invalid package path.");
            var directory = Path.GetDirectoryName(path)!;
            CheckAncestors(directory);
            Directory.CreateDirectory(directory);
            using var input = entry.Open();
            using var output = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
            CheckFile(input, output, file, buffer, token);
        }
        if (expected.Count != 0)
            throw new InvalidDataException("Game files are missing from the archive.");
    }

    internal static void Verify(string folder, Manifest manifest, CancellationToken token)
    {
        var expected = manifest.Files.ToDictionary(f => f.Path, StringComparer.Ordinal);
        var buffer = new byte[128 * 1024];
        var pending = new Stack<string>();
        pending.Push(folder);
        while (pending.TryPop(out var directory))
        {
            RejectLink(directory);
            foreach (var path in Directory.EnumerateFileSystemEntries(directory))
            {
                token.ThrowIfCancellationRequested();
                RejectLink(path);
                if (Directory.Exists(path))
                {
                    pending.Push(path);
                    continue;
                }
                var relative = Path.GetRelativePath(folder, path).Replace('\\', '/');
                if (!expected.Remove(relative, out var file))
                    throw new InvalidDataException("Extra files found. Repair the game before playing.");
                using var input = File.OpenRead(path);
                CheckFile(input, Stream.Null, file, buffer, token);
            }
        }
        if (expected.Count != 0)
            throw new InvalidDataException("Game files are missing. Repair or restore the game.");
    }
}
