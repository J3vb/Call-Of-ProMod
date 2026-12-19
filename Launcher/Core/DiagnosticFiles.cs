using Microsoft.Win32.SafeHandles;
using System.Runtime.InteropServices;

namespace ProMod.Launcher;

// Keep directory handles open without delete sharing for each operation. Open
// each path component itself, never a junction/symlink target, including when
// the last component is created between enumeration and opening a file.
internal sealed class DiagnosticFiles : IDisposable
{
    const uint OpenReparsePoint = 0x00200000, BackupSemantics = 0x02000000;
    const uint ListDirectory = 1, ReadAccess = 0x80000000, WriteAccess = 0x40000000, DeleteAccess = 0x10000;
    const int SharingViolation = 32, FileDispositionInfo = 4;
    readonly List<SafeFileHandle> directories = [];
    readonly string root;

    [StructLayout(LayoutKind.Sequential)]
    struct Information
    {
        public FileAttributes Attributes;
        public System.Runtime.InteropServices.ComTypes.FILETIME Created, Accessed, Modified;
        public uint Volume, SizeHigh, SizeLow, Links, IndexHigh, IndexLow;
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern SafeFileHandle CreateFileW(string path, uint access, FileShare share,
        IntPtr security, FileMode mode, uint flags, IntPtr template);

    [DllImport("kernel32.dll")]
    static extern bool GetFileInformationByHandle(SafeFileHandle file, out Information info);

    [DllImport("kernel32.dll")]
    static extern bool SetFileInformationByHandle(SafeFileHandle file, int type, ref int data, uint size);

    public DiagnosticFiles(string folder, bool create)
    {
        root = Path.GetFullPath(folder);
        if (!OperatingSystem.IsWindows() || root[1] != ':' || new DriveInfo(root).DriveType != DriveType.Fixed)
            throw new IOException();

        try
        {
            var parents = new Stack<string>();
            for (var dir = new DirectoryInfo(root); dir.Parent != null; dir = dir.Parent)
                parents.Push(dir.FullName);
            while (parents.TryPop(out var path))
            {
                var handle = OpenDirectory(path);
                if (handle.IsInvalid && create && Marshal.GetLastPInvokeError() == 2)
                {
                    handle.Dispose();
                    Directory.CreateDirectory(path);
                    handle = OpenDirectory(path);
                }
                directories.Add(handle);
                Check(handle, directory: true);
            }
        }
        catch
        {
            Dispose();
            throw;
        }
    }

    static SafeFileHandle OpenDirectory(string path) => CreateFileW(path, ListDirectory, FileShare.ReadWrite,
        IntPtr.Zero, FileMode.Open, OpenReparsePoint | BackupSemantics, IntPtr.Zero);

    static void Check(SafeFileHandle handle, bool directory)
    {
        if (handle.IsInvalid || !GetFileInformationByHandle(handle, out var info) ||
            info.Attributes.HasFlag(FileAttributes.ReparsePoint) ||
            info.Attributes.HasFlag(FileAttributes.Directory) != directory || !directory && info.Links != 1)
            throw new IOException();
    }

    public IEnumerable<string> Names() =>
        Directory.EnumerateFiles(root, "*.log", SearchOption.TopDirectoryOnly).Select(p => Path.GetFileName(p));

    public FileStream Open(string name, bool append = false, bool remove = false, bool create = false)
    {
        if (Path.GetFileName(name) != name || name.Contains(':')) throw new IOException();
        var mode = create ? FileMode.CreateNew : append ? FileMode.OpenOrCreate : FileMode.Open;
        var access = ReadAccess | (append || create ? WriteAccess : 0) | (remove || create ? DeleteAccess : 0);
        for (int attempt = 0; ; attempt++)
        {
            // Exclusive access covers the length check and the complete append.
            var handle = CreateFileW(Path.Combine(root, name), access, FileShare.None, IntPtr.Zero,
                mode, OpenReparsePoint, IntPtr.Zero);
            if (handle.IsInvalid && Marshal.GetLastPInvokeError() == SharingViolation && attempt < 12)
            {
                handle.Dispose();
                Thread.Sleep(5);
                continue;
            }

            try
            {
                Check(handle, directory: false);
                // A case-insensitive open can resolve a user's .LOG lookalike.
                if (!Directory.EnumerateFiles(root, name).Any(path => Path.GetFileName(path) == name))
                    throw new IOException();
                return new FileStream(handle, append || create ? FileAccess.ReadWrite : FileAccess.Read);
            }
            catch
            {
                handle.Dispose();
                throw;
            }
        }
    }

    // Delete only the file whose handle and contents were already checked.
    public static void Remove(FileStream file)
    {
        Check(file.SafeFileHandle, directory: false);
        int delete = 1;
        if (!SetFileInformationByHandle(file.SafeFileHandle, FileDispositionInfo, ref delete, sizeof(int)))
            throw new IOException();
    }

    public void Dispose()
    {
        foreach (var handle in directories) handle.Dispose();
    }
}
