using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;

namespace ProMod.Launcher;

public partial class MainWindow : Window
{
    enum Choice { Check, Install, Online, Offline }
    readonly GameLibrary library;
    readonly GitHub feed;
    readonly Action<ProcessStartInfo> launch;
    CancellationTokenSource? operation;
    Installed? local;
    Release? latest;
    Choice choice;
    bool closing;
    bool needsRepair;
    string failure = "Action failed";
    string language;
    string heading = "Checking for updates";
    string detail = "";
    object? value;
    string? label;

    public MainWindow(GameLibrary library, GitHub feed, Action<ProcessStartInfo> launch)
    {
        InitializeComponent();
        this.library = library;
        this.feed = feed;
        this.launch = launch;
        var area = SystemParameters.WorkArea;
        var scale = Math.Min(1, Math.Min(area.Width / 1280, area.Height / 720));
        Width = 1280 * scale;
        Height = 720 * scale;
        language = library.ReadLanguage();
        RefreshText();
        PreviewKeyDown += (_, args) =>
        {
            if (args.Key != Key.Escape) return;
            if (SettingsPanel.Visibility == Visibility.Visible) ShowSettings(false);
            else operation?.Cancel();
        };
        Closing += (_, args) =>
        {
            if (operation == null) return;
            args.Cancel = true;
            closing = true;
            operation.Cancel();
        };
    }

    static Visibility ShowIf(bool visible) => visible ? Visibility.Visible : Visibility.Collapsed;

    string T(string source) => Translations.Get(source, language);

    void RefreshText()
    {
        Title = T("Call Of ProMod Launcher");
        Dutch.IsChecked = language == "nl";
        English.IsChecked = language == "en";
        SettingsTitle.Text = T("Settings");
        LanguageText.Text = T("Language");
        NotesButton.Content = T("Patch notes");
        AutoUpdate.Content = T("Automatic updates");
        AutoUpdate.ToolTip = T("Update automatically on startup");
        CheckButton.Content = T("Check for updates");
        RollbackButton.Content = T("Restore previous");
        VerifyButton.Content = T("Verify files");
        FolderButton.Content = T("Game folder");
        OfflineButton.Content = T("Play offline");
        CancelButton.Content = T("Cancel").ToUpperInvariant();
        LocationText.Text = string.Join("\u2009", T("LOCKYARD     /     BELGIUM").ToCharArray());
        AutomationProperties.SetName(TransferProgress, T("Progress"));
        foreach (var (control, caption) in new[] { (SettingsButton, "Settings"), (MinimizeButton, "Minimize"),
                   (CloseButton, "Close"), (SettingsCloseButton, "Close") })
        {
            control.ToolTip = T(caption);
            AutomationProperties.SetName(control, T(caption));
        }

        var available = latest?.Manifest.Version;
        VersionText.Text = local == null ? T("Not installed") : $"v{local.Active.Version}";
        if (available != null && available != local?.Active.Version)
        {
            if (local != null) VersionText.Text = $"{T("Installed")}  {local.Active.Version}";
            VersionText.Text += $"\n{T("Release")}  {available}";
        }
        StatusText.Text = T(heading);
        DetailText.Text = value == null ? T(detail) : T(detail).Replace("{0}", value.ToString());
        DetailText.Visibility = ShowIf(detail.Length > 0);
        PrimaryButton.Content = label == null ? null : T(label).ToUpperInvariant();
        ActionIcon.Data = Geometry.Parse(choice switch
        {
            Choice.Online or Choice.Offline => "M 3,1 L 20,11 L 3,21 Z",
            Choice.Install => "M 9,0 H 13 V 10 H 19 L 11,18 L 3,10 H 9 Z M 1,19 H 21 V 22 H 1 Z",
            _ => "M 21,0 V 9 H 12 L 15,6 A 7,7 0 1 0 18,13 L 21,13 A 10,10 0 1 1 17,3 Z"
        });
    }

    void Display(string heading, string detail, Choice action = Choice.Check, string? label = null, object? value = null)
    {
        this.heading = heading;
        this.detail = detail;
        this.value = value;
        this.label = label;
        choice = action;
        bool busy = label == null;
        bool installed = local != null;
        RefreshText();
        StatusDot.Fill = new SolidColorBrush(heading is "Ready to play" or "Files verified"
            ? Color.FromRgb(162, 232, 188) : Color.FromRgb(255, 177, 90));
        TransferProgress.Visibility = TransferText.Visibility = Visibility.Collapsed;
        PrimaryButton.Visibility = ShowIf(!busy);
        SettingsButton.IsEnabled = AutoUpdate.IsEnabled = !busy;
        VerifyButton.IsEnabled = FolderButton.IsEnabled = installed && !busy;
        OfflineButton.Visibility = ShowIf(!busy && installed && action == Choice.Install && !needsRepair);
        RollbackButton.Visibility = ShowIf(!busy && local?.Previous != null);
        CancelButton.Visibility = ShowIf(busy);
        if (IsActive) (busy ? CancelButton : PrimaryButton).Focus();
    }

    void Offline(string heading, string detail, object? value = null)
    {
        if (local == null || needsRepair)
            Display(heading, detail, Choice.Check, "Check again", value);
        else
            Display(heading, detail, Choice.Offline, "Play offline", value);
    }

    void Ready() => Display("Ready to play", "", Choice.Online, "Play");

    static string Size(long bytes) => bytes switch
    {
        < 1_000 => $"{bytes} B",
        < 1_000_000 => $"{Math.Ceiling(bytes / 1e3):N0} KB",
        < 1_000_000_000 => $"{bytes / 1e6:N1} MB",
        _ => $"{bytes / 1e9:N2} GB"
    };

    void RefreshLocal()
    {
        local = library.Current();
        if (local != null) AutoUpdate.IsChecked = local.AutomaticUpdates;
    }

    public Task Check(bool startup) => Run(async token =>
    {
        failure = "Update check failed";
        latest = null;
        RefreshLocal();
        Display("Checking for updates", "Looking for the latest Windows release on GitHub.");
        latest = await feed.Latest(token);
        if (latest == null)
        {
            Offline("No release available", "A Windows build hasn’t been published yet. Check again later.");
            return;
        }
        local?.CheckRelease(latest.Manifest);
        if (local?.Active.Matches(latest.Manifest) == true)
        {
            if (needsRepair)
                Display("Repair required", "Download a clean copy of this build to play again.", Choice.Install, "Repair game");
            else Ready();
        }
        else if (startup && local?.AutomaticUpdates == true)
            await Download(token);
        else
            Display(local == null ? "Ready to install" : "Update available",
                "{0} download. Install this build for multiplayer.",
                Choice.Install, local == null ? "Install" : "Update", Size(latest.Manifest.ArchiveSize));
    });

    async Task Download(CancellationToken token)
    {
        var release = latest!;
        failure = local == null ? "Installation failed" : "Update failed";
        var automatic = AutoUpdate.IsChecked == true;
        Display(local == null ? "Installing game" : "Updating game", "Downloading and verifying the signed release.");
        TransferProgress.Value = 0;
        TransferProgress.Visibility = TransferText.Visibility = Visibility.Visible;
        TransferText.Text = T("Starting download…");
        var progress = new Progress<Transfer>(value =>
        {
            if (operation?.Token != token) return;
            TransferProgress.Value = 100d * value.Completed / value.Total;
            TransferText.Text = value.Completed == value.Total ? T("Checking game files…") :
                $"{Size(value.Completed)} / {Size(value.Total)}";
        });
        await Task.Run(() => library.Install(feed, release, automatic, progress, token), token);
        RefreshLocal();
        needsRepair = false;
        Ready();
    }

    Task Play(bool offline) => Run(async token =>
    {
        failure = "Unable to start";
        var slot = local!.Active;
        var online = offline ? null : latest ?? throw new InvalidDataException("Check for updates first.");
        Display("Verifying game files", offline ? "Preparing offline play." : "Checking the selected multiplayer build.");
        await Task.Run(() => library.Play(slot, online, launch, token), token);
        if (offline) Offline("Game started offline", "Check for updates before playing online.");
        else Ready();
    });

    async Task Run(Func<CancellationToken, Task> work)
    {
        if (operation != null) return;
        if (SettingsPanel.Visibility == Visibility.Visible) ShowSettings(false);
        failure = "Action failed";
        using var source = new CancellationTokenSource();
        operation = source;
        try { await work(source.Token); }
        catch (Exception ex)
        {
            if (ex is DamagedGameException) needsRepair = true;
            try { RefreshLocal(); }
            catch { local = null; }
            var detail = ex switch
            {
                OperationCanceledException when source.IsCancellationRequested => "Cancelled. No game was started.",
                OperationCanceledException => "The request timed out. Check your connection and retry.",
                HttpRequestException { StatusCode: HttpStatusCode.Forbidden or HttpStatusCode.TooManyRequests } =>
                    "GitHub is limiting requests. Please try again later.",
                HttpRequestException => "Couldn’t reach GitHub. Check your connection and retry.",
                InvalidDataException or DamagedGameException or BackupException => ex.Message,
                CryptographicException => "The publisher signature could not be verified.",
                IOException or UnauthorizedAccessException =>
                    "Check disk space, folder permissions and whether another launcher is running.",
                System.ComponentModel.Win32Exception => "Windows could not start the game. Check your system requirements.",
                _ => "Game or release data could not be read. Check for updates again."
            };
            Offline(source.IsCancellationRequested ? "Cancelled" : failure, detail, ex.Data["value"]);
        }
        finally
        {
            operation = null;
            if (closing) Close();
        }
    }

    async void PrimaryClick(object sender, RoutedEventArgs e)
    {
        await (choice switch
        {
            Choice.Install => Run(Download),
            Choice.Online => Play(false),
            Choice.Offline => Play(true),
            _ => Check(false)
        });
    }

    async void CheckClick(object sender, RoutedEventArgs e) => await Check(false);
    async void OfflineClick(object sender, RoutedEventArgs e) => await Play(true);
    void CancelClick(object sender, RoutedEventArgs e) => operation?.Cancel();

    async void AutoClick(object sender, RoutedEventArgs e)
    {
        if (local == null) return;
        await Run(_ =>
        {
            library.SetAutomatic(AutoUpdate.IsChecked == true);
            RefreshLocal();
            return Task.CompletedTask;
        });
    }

    async void RollbackClick(object sender, RoutedEventArgs e) => await Run(async token =>
    {
        failure = "Restore failed";
        Display("Restoring game", "Checking build {0} before switching.", value: local!.Previous!.Version);
        await Task.Run(() => library.Restore(token), token);
        RefreshLocal();
        needsRepair = false;
        Offline("Build restored", "Automatic updates are off. Check for updates to play online.");
    });

    void DragTitle(object sender, MouseButtonEventArgs e)
    {
        if (e.LeftButton == MouseButtonState.Pressed) DragMove();
    }

    void MinimizeClick(object sender, RoutedEventArgs e) => WindowState = WindowState.Minimized;
    void CloseClick(object sender, RoutedEventArgs e) => Close();

    void ShowSettings(bool visible)
    {
        SettingsPanel.Visibility = ShowIf(visible);
        if (visible) (language == "nl" ? Dutch : English).Focus();
        else SettingsButton.Focus();
    }

    void SettingsClick(object sender, RoutedEventArgs e) =>
        ShowSettings(SettingsPanel.Visibility != Visibility.Visible);

    void LanguageClick(object sender, RoutedEventArgs e)
    {
        language = sender == Dutch ? "nl" : "en";
        RefreshText();
        try { library.SaveLanguage(language); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            ShowSettings(false);
            Display("Action failed", "Could not save your language. Check folder permissions.", choice, label);
        }
    }

    async void VerifyClick(object sender, RoutedEventArgs e) => await Run(async token =>
    {
        var (action, caption, slot) = (choice, label, local!.Active);
        failure = "Checking game files failed";
        Display("Verifying game files", "");
        await Task.Run(() => library.CheckFiles(slot, token), token);
        needsRepair = false;
        Display("Files verified", "Game files match the signed release.", action, caption);
    });

    void NotesClick(object sender, RoutedEventArgs e)
    {
        try
        {
            Process.Start(new ProcessStartInfo("https://github.com/J3vb/Call-Of-ProMod/releases")
                { UseShellExecute = true })?.Dispose();
        }
        catch (System.ComponentModel.Win32Exception)
        {
            if (operation == null) Display("Action failed", "Could not open the patch notes.", choice, label);
        }
    }

    void FolderClick(object sender, RoutedEventArgs e)
    {
        try
        {
            string windows = Environment.GetFolderPath(Environment.SpecialFolder.Windows);
            if (!Path.IsPathFullyQualified(windows)) throw new IOException();
            Process.Start(new ProcessStartInfo(Path.Combine(windows, "explorer.exe"))
            {
                UseShellExecute = false,
                ArgumentList = { library.GameFolder(local!.Active) }
            })?.Dispose();
        }
        catch (Exception ex) when (ex is IOException or InvalidDataException or UnauthorizedAccessException
                                  or System.ComponentModel.Win32Exception or System.Text.Json.JsonException)
        {
            Display("Action failed", "Could not open the game folder.", choice, label);
        }
    }
}
