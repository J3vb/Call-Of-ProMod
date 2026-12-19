using System.IO;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text.Json;
using System.Windows;

namespace ProMod.Launcher;

public partial class MainWindow
{
    sealed class LogRow(LogDay day, string label)
    {
        public LogDay Day { get; } = day;
        public string Label { get; } = label;
        public bool Selected { get; set; }
    }

    LogRow[] logs = [];
    bool exporting;

    void Begin(SupportEvent action)
    {
        stage = action;
        Support.Record(action);
    }

    // Only the category leaves the UI. No messages, arguments or exception
    // payloads are passed to the writer, even for an unfamiliar exception.
    SupportEvent Failure(Exception error, bool cancelled) => error switch
    {
        OperationCanceledException => cancelled ? SupportEvent.Cancelled : SupportEvent.Timeout,
        HttpRequestException { StatusCode: HttpStatusCode.Forbidden or HttpStatusCode.TooManyRequests } =>
            SupportEvent.RateLimit,
        HttpRequestException => SupportEvent.Network,
        CryptographicException => SupportEvent.Signature,
        InvalidDataException when error.Data[typeof(SupportEvent)] is SupportEvent code => code,
        DamagedGameException => SupportEvent.InvalidFiles,
        BackupException => SupportEvent.BackupFailed,
        UnauthorizedAccessException => SupportEvent.AccessDenied,
        IOException { HResult: unchecked((int)0x80070070) } => SupportEvent.DiskFull,
        IOException => SupportEvent.Storage,
        System.ComponentModel.Win32Exception => SupportEvent.StartupFailed,
        InvalidDataException or JsonException => stage switch
        {
            SupportEvent.Checking => SupportEvent.InvalidRelease,
            SupportEvent.Installing or SupportEvent.Updating or SupportEvent.Repairing => SupportEvent.InvalidDownload,
            _ => SupportEvent.InvalidFiles
        },
        _ => SupportEvent.Unexpected
    };

    void RefreshSupportText()
    {
        SupportTitle.Text = T("Support logs");
        SupportHint.Text = T("Only validated events from the daily logs you select go into a local ZIP in Diagnostics. Nothing is sent.");
        OpenLogsButton.Content = T("Open folder");
        ExportButton.Content = T("Export selected");
        NoLogsText.Text = T("No support logs yet.");
        if (SettingsPanel.Visibility == Visibility.Visible) LoadLogs(keepSelection: true);
    }

    void LoadLogs(bool keepSelection = false)
    {
        ExportStatus.Text = "";
        logs = Support.Available().Select(day => new LogRow(day,
            $"{day.Date.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture)}     {T(day.Component)}")
        {
            Selected = keepSelection && logs.Any(row => row.Selected && row.Day == day)
        }).ToArray();
        LogsList.ItemsSource = logs;
        ExportButton.IsEnabled = logs.Any(row => row.Selected);
    }

    void SelectionClick(object sender, RoutedEventArgs e)
    {
        ExportStatus.Text = "";
        ExportButton.IsEnabled = logs.Any(row => row.Selected);
    }

    void OpenLogsClick(object sender, RoutedEventArgs e)
    {
        try { Support.OpenFolder(openDirectory); }
        catch (Exception)
        {
            Support.Record(SupportEvent.OpenFailed);
            ExportStatus.Text = T("Could not open the diagnostics folder.");
        }
    }

    async void ExportClick(object sender, RoutedEventArgs e)
    {
        var selected = logs.Where(row => row.Selected).Select(row => row.Day).ToArray();
        if (selected.Length == 0 || exporting) return;
        exporting = true;
        SettingsPanel.IsEnabled = false;
        ExportStatus.Text = T("Preparing local ZIP…");
        try
        {
            var result = await Task.Run(() => Support.Export(selected));
            ExportStatus.Text = result.Name == null ? T("No approved events found in the selected logs.") :
                T("Saved {0} in Diagnostics. Nothing was sent.").Replace("{0}", result.Name) +
                (result.Skipped ? " " + T("Some entries were skipped.") : "");
        }
        catch (Exception)
        {
            Support.Record(SupportEvent.ExportFailed);
            ExportStatus.Text = T("Could not export. Check permissions and free space.");
        }
        finally
        {
            exporting = false;
            SettingsPanel.IsEnabled = true;
            if (closing) Close();
        }
    }
}
