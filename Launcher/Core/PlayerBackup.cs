namespace ProMod.Launcher;

public sealed class BackupException(Exception cause)
    : IOException("Settings backup failed. Close the game and check the save folder and free space.", cause);

// A new game can migrate or reset settings on its first start. Keep a local
// snapshot outside the installation. Recovery is deliberately manual: blindly
// restoring these files after a rollback could discard newer saves.
internal static class PlayerBackup
{
    internal static void BeforeFirstPlay(string saved, string library, Guid slot, CancellationToken token)
    {
        if (!Directory.Exists(saved)) return;
        GameFiles.CheckAncestors(saved);
        string backups = Path.Combine(library, "Backups");
        string target = Path.Combine(backups, slot.ToString("N"));
        GameFiles.CheckAncestors(target);
        if (Directory.Exists(target)) return;

        string pending = Path.Combine(backups, $"{Guid.NewGuid():N}.partial");
        Directory.CreateDirectory(pending);
        try
        {
            Copy(Path.Combine(saved, "Config"), ".ini");
            Copy(Path.Combine(saved, "SaveGames"), ".sav");
            Directory.Move(pending, target);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException or OperationCanceledException)
        {
            try
            {
                GameFiles.CheckAncestors(pending);
                Directory.Delete(pending, recursive: true);
            }
            catch (Exception cleanup) when (cleanup is IOException or UnauthorizedAccessException or InvalidDataException) { }
            if (ex is OperationCanceledException) throw;
            throw new BackupException(ex);
        }

        void Copy(string folder, string extension)
        {
            if (!Directory.Exists(folder)) return;
            GameFiles.RejectLink(folder);
            foreach (var path in Directory.EnumerateFileSystemEntries(folder))
            {
                token.ThrowIfCancellationRequested();
                GameFiles.RejectLink(path);
                if (Directory.Exists(path)) Copy(path, extension);
                else if (Path.GetExtension(path).Equals(extension, StringComparison.OrdinalIgnoreCase))
                {
                    var copy = Path.Combine(pending, Path.GetRelativePath(saved, path));
                    Directory.CreateDirectory(Path.GetDirectoryName(copy)!);
                    File.Copy(path, copy, overwrite: false);
                }
            }
        }
    }
}
