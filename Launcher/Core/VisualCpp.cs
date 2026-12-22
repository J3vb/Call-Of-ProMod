using System.Diagnostics;

namespace ProMod.Launcher;

// The launcher starts the Shipping executable directly, so Unreal's own start
// program never gets the chance to install the Microsoft runtime.
public static class VisualCpp
{
    // The game is built with MSVC 14.44. An older runtime can crash it.
    static readonly Version Minimum = new(14, 44);

    public static void Require(string gameBinaries, string? system = null)
    {
        system ??= Environment.GetFolderPath(Environment.SpecialFolder.System);
        foreach (var name in new[] { "msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll" })
        {
            if (File.Exists(Path.Combine(gameBinaries, name))) continue;
            var path = Path.Combine(system, name);
            if (File.Exists(path) && FileVersionInfo.GetVersionInfo(path) is var info &&
                new Version(info.FileMajorPart, info.FileMinorPart) >= Minimum) continue;
            throw new InvalidDataException("Install the Microsoft Visual C++ runtime (x64) and try again. Download it from {0}")
                { Data = { ["value"] = "https://aka.ms/vs/17/release/vc_redist.x64.exe", [typeof(SupportEvent)] = SupportEvent.StartupFailed } };
        }
    }
}
