using System.IO.Compression;
using System.Security.Cryptography;
using ProMod.Launcher;

namespace ProMod.Pack;

public static class Builder
{
    public static void Build(string version, string input, string output)
    {
        var source = new DirectoryInfo(input);
        var destination = new DirectoryInfo(output);
        if (destination.Parent is not { } parent || Path.Exists(destination.FullName))
            throw new IOException("Choose a new output directory under an existing folder.");

        for (DirectoryInfo? dir = source; dir != null; dir = dir.Parent)
            RejectLinks(dir);
        if (Package.ReadVersion(Path.Combine(source.FullName, Package.VersionFile)) != version)
            throw new InvalidDataException("Packaged GameVersion.txt differs from the release checkout.");
        for (DirectoryInfo? dir = parent; dir != null; dir = dir.Parent)
        {
            RejectLinks(dir);
            if (Path.TrimEndingDirectorySeparator(dir.FullName).Equals(
                Path.TrimEndingDirectorySeparator(source.FullName), StringComparison.OrdinalIgnoreCase))
                throw new IOException("The output must be outside the input folder.");
        }

        // Never expose a partial package at the requested destination.
        var stage = parent.CreateSubdirectory($".pack-{Guid.NewGuid():N}");
        var created = new List<string>();
        FileStream Create(string name)
        {
            string path = Path.Combine(stage.FullName, name);
            var file = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
            created.Add(path);
            return file;
        }

        try
        {
            using (var archive = new FileStream(Path.Combine(stage.FullName, "archive.tmp"), FileMode.CreateNew,
                FileAccess.ReadWrite, FileShare.None, 65536, FileOptions.DeleteOnClose))
            {
                var files = new List<GameFile>();
                using (var zip = new ZipArchive(archive, ZipArchiveMode.Create, leaveOpen: true))
                {
                    var buffer = new byte[128 * 1024];
                    foreach (var file in EnumerateFiles(source))
                    {
                        string name = Path.GetRelativePath(source.FullName, file.FullName).Replace(Path.DirectorySeparatorChar, '/');
                        Package.ValidatePath(name);
                        var entry = zip.CreateEntry(name, CompressionLevel.Fastest);
                        entry.LastWriteTime = new DateTimeOffset(2000, 1, 1, 0, 0, 0, TimeSpan.Zero);
                        using var data = file.OpenRead();
                        using var target = entry.Open();
                        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
                        Copy(data, target, data.Length, hash, buffer);
                        files.Add(new GameFile(name, data.Position, Convert.ToHexString(hash.GetHashAndReset())));
                    }
                }

                string digest = WriteParts(archive, i => Create(Package.PartName(archive.Length, i)));
                var manifest = new Manifest(version, archive.Length, digest, files.ToArray());
                using var json = Create(Package.ManifestName);
                json.Write(Package.Serialize(manifest));
            }
            Directory.Move(stage.FullName, destination.FullName);
        }
        catch
        {
            foreach (string path in created)
                File.Delete(path);
            Directory.Delete(stage.FullName);
            throw;
        }
    }

    private static void RejectLinks(FileSystemInfo item)
    {
        if ((File.GetAttributes(item.FullName) & FileAttributes.ReparsePoint) != 0)
            throw new IOException("Package folders and files must not use links or junctions.");
    }

    private static IEnumerable<FileInfo> EnumerateFiles(DirectoryInfo folder)
    {
        foreach (var item in folder.EnumerateFileSystemInfos().OrderBy(item => item.Name, StringComparer.Ordinal))
        {
            RejectLinks(item);
            if (item is DirectoryInfo directory)
            {
                foreach (var file in EnumerateFiles(directory))
                    yield return file;
            }
            else
                yield return (FileInfo)item;
        }
    }

    public static string WriteParts(Stream archive, Func<int, Stream> createPart, long partSize = Package.PartSize)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(partSize);
        archive.Position = 0;
        var buffer = new byte[128 * 1024];
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        for (int i = 0; archive.Position < archive.Length; ++i)
        {
            using var part = createPart(i);
            Copy(archive, part, Math.Min(partSize, archive.Length - archive.Position), hash, buffer);
        }
        return Convert.ToHexString(hash.GetHashAndReset());
    }

    private static void Copy(Stream input, Stream output, long count, IncrementalHash hash, byte[] buffer)
    {
        while (count > 0)
        {
            int n = input.Read(buffer, 0, (int)Math.Min(count, buffer.Length));
            if (n == 0)
                throw new EndOfStreamException("An input file changed while packaging.");
            hash.AppendData(buffer, 0, n);
            output.Write(buffer, 0, n);
            count -= n;
        }
    }
}
