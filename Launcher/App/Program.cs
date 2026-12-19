using System.Diagnostics;
using System.IO;
using System.Windows;

namespace ProMod.Launcher;

static class Program
{
    [STAThread]
    static void Main()
    {
        using var resource = typeof(Program).Assembly.GetManifestResourceStream("Publisher.der");
        using var data = new MemoryStream();
        resource?.CopyTo(data);
        var key = data.ToArray();
        using var feed = new GitHub(key);
        string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        if (!Path.IsPathFullyQualified(local))
        {
            MessageBox.Show("Windows could not locate your local application data.", "Call Of ProMod");
            return;
        }

        var application = new Application();
        var library = new GameLibrary(Path.Combine(local, "CallOfProModLauncher"), key,
            Path.Combine(local, "CallOfProMod", "Saved"));
        var window = new MainWindow(library, feed, info => Process.Start(info)?.Dispose());
        window.Loaded += async (_, _) => await window.Check(startup: true);
        application.Run(window);
    }
}
