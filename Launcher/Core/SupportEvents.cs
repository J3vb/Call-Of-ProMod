namespace ProMod.Launcher;

// The writer accepts only these events. No formatting parameters, exception
// text, release metadata or other user-controlled strings enter the log.
public enum SupportEvent
{
    Started, Closed,
    Checking, NoRelease, ReleaseVerified, UpdateOffered, Current,
    Downloading, DownloadVerified, Installing, Updating, Repairing, Installed,
    CheckingFiles, FilesVerified, Restoring, Restored, Moving, Moved,
    StartingOnline, StartingOffline, GameStarted,
    Cancelled, Timeout, Network, RateLimit, Signature, InvalidRelease, InvalidDownload,
    InvalidFiles, BackupFailed, AccessDenied, Storage, StartupFailed, SettingsFailed,
    OpenFailed, ExportFailed, DiskFull, Unexpected
}

internal static class SupportEvents
{
    public static readonly IReadOnlyDictionary<SupportEvent, (string Code, string Status)> Launcher =
        new Dictionary<SupportEvent, (string, string)>
        {
            [SupportEvent.Started] = ("L001", "Launcher started"),
            [SupportEvent.Closed] = ("L002", "Launcher closed"),
            [SupportEvent.Checking] = ("L010", "Checking for updates"),
            [SupportEvent.NoRelease] = ("L011", "No stable release available"),
            [SupportEvent.ReleaseVerified] = ("L012", "Release verified"),
            [SupportEvent.UpdateOffered] = ("L013", "New build available"),
            [SupportEvent.Current] = ("L014", "Installed build is current"),
            [SupportEvent.Downloading] = ("L020", "Download started"),
            [SupportEvent.DownloadVerified] = ("L021", "Download verified"),
            [SupportEvent.Installing] = ("L030", "Installation requested"),
            [SupportEvent.Updating] = ("L031", "Update requested"),
            [SupportEvent.Repairing] = ("L032", "Repair requested"),
            [SupportEvent.Installed] = ("L033", "Verified installation activated"),
            [SupportEvent.CheckingFiles] = ("L040", "Checking installed files"),
            [SupportEvent.FilesVerified] = ("L041", "Installed files verified"),
            [SupportEvent.Restoring] = ("L042", "Restoring previous build"),
            [SupportEvent.Restored] = ("L043", "Previous build restored"),
            [SupportEvent.Moving] = ("L044", "Moving the game folder"),
            [SupportEvent.Moved] = ("L045", "Game folder moved"),
            [SupportEvent.StartingOnline] = ("L050", "Online game start requested"),
            [SupportEvent.StartingOffline] = ("L051", "Offline game start requested"),
            [SupportEvent.GameStarted] = ("L052", "Game process started"),
            [SupportEvent.Cancelled] = ("L100", "Action cancelled"),
            [SupportEvent.Timeout] = ("L101", "Request timed out"),
            [SupportEvent.Network] = ("L102", "Release service unreachable"),
            [SupportEvent.RateLimit] = ("L103", "Release service rate limit"),
            [SupportEvent.Signature] = ("L104", "Publisher signature could not be verified"),
            [SupportEvent.InvalidRelease] = ("L105", "Release or build identity rejected"),
            [SupportEvent.InvalidDownload] = ("L106", "Incomplete or invalid game download"),
            [SupportEvent.InvalidFiles] = ("L107", "Game files could not be verified"),
            [SupportEvent.BackupFailed] = ("L108", "Player data backup failed"),
            [SupportEvent.AccessDenied] = ("L109", "Local file access denied"),
            [SupportEvent.Storage] = ("L110", "Storage unavailable or in use"),
            [SupportEvent.StartupFailed] = ("L111", "Game process could not start"),
            [SupportEvent.SettingsFailed] = ("L112", "Could not save settings"),
            [SupportEvent.OpenFailed] = ("L113", "Could not open a folder or patch notes"),
            [SupportEvent.ExportFailed] = ("L114", "Support export failed"),
            [SupportEvent.DiskFull] = ("L115", "Not enough space to install"),
            [SupportEvent.Unexpected] = ("L199", "Launcher action failed")
        };
}
