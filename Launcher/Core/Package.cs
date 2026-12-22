using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text;
using System.Text.RegularExpressions;

namespace ProMod.Launcher;

public sealed record GameFile(string Path, long Size, string Sha256);
public sealed record Manifest(string Version, long ArchiveSize, string ArchiveSha256, GameFile[] Files);

public static class Package
{
    const string Stem = "CallOfProMod-Win64";
    public const string ManifestName = Stem + ".json";
    public const string SignatureName = ManifestName + ".sig";
    public const string Entry = "CallOfProMod/Binaries/Win64/CallOfProMod-Win64-Shipping.exe";
    public const string VersionFile = "GameVersion.txt";
    public const long PartSize = 1L << 30;
    public const int ManifestLimit = 8 << 20;
    public const int SignatureLimit = 128;

    static readonly JsonSerializerOptions Json = new()
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        MaxDepth = 5
    };

    public static string PartName(long totalSize, int zeroBasedIndex) =>
        totalSize <= PartSize ? Stem + ".zip" :
        Stem + ".zip." + (zeroBasedIndex + 1).ToString("D3", CultureInfo.InvariantCulture);

    public static Version ParseVersion(string value)
    {
        if (!Version.TryParse(value, out var version) || version.Major > 9999 ||
            version.Minor > 9999 || version.Build > 9999 ||
            version.Revision is < 1 or > 999999999 || version.ToString(4) != value)
            throw new InvalidDataException("Expected a game version like 0.1.0.1.");
        return version;
    }

    public static string ReadVersion(string path)
    {
        GameFiles.RejectLink(path);
        if (new FileInfo(path).Length > 26)
            throw new InvalidDataException("Invalid GameVersion.txt.");
        string value = Encoding.ASCII.GetString(File.ReadAllBytes(path));
        if (value.EndsWith("\r\n", StringComparison.Ordinal)) value = value[..^2];
        else if (value.EndsWith('\n')) value = value[..^1];
        return ParseVersion(value).ToString(4);
    }

    public static byte[] Serialize(Manifest manifest)
    {
        Validate(manifest);
        var bytes = JsonSerializer.SerializeToUtf8Bytes(manifest, Json);
        if (bytes.Length > ManifestLimit)
            throw new InvalidDataException("The file list is too large.");
        return bytes;
    }

    public static Manifest Verify(byte[] data, byte[] signature, byte[] publicKey)
    {
        if (publicKey.Length == 0)
            throw new InvalidDataException("This launcher has no publisher key. Obtain a trusted launcher build.")
                { Data = { [typeof(SupportEvent)] = SupportEvent.Signature } };
        using var key = ECDsa.Create();
        key.ImportSubjectPublicKeyInfo(publicKey, out int used);
        if (used != publicKey.Length ||
            key.ExportParameters(false).Curve.Oid.Value != ECCurve.NamedCurves.nistP256.Oid.Value ||
            data.Length > ManifestLimit || signature.Length > SignatureLimit ||
            !key.VerifyData(data, signature, HashAlgorithmName.SHA256, DSASignatureFormat.Rfc3279DerSequence))
            throw new InvalidDataException("The publisher signature could not be verified.")
                { Data = { [typeof(SupportEvent)] = SupportEvent.Signature } };

        var manifest = JsonSerializer.Deserialize<Manifest>(data, Json)
            ?? throw new InvalidDataException("Empty release manifest.");
        Validate(manifest);
        return manifest;
    }

    public static bool IsHash(string? hash) =>
        hash is { Length: 64 } && hash.All(char.IsAsciiHexDigitUpper);

    public static void Validate(Manifest manifest)
    {
        ParseVersion(manifest.Version);
        if (manifest.ArchiveSize is <= 0 or > 64 * PartSize || !IsHash(manifest.ArchiveSha256)
            || manifest.Files is not { Length: > 0 and <= 40000 })
            throw new InvalidDataException("Invalid package size, digest or file count.");

        long total = 0;
        var paths = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var file in manifest.Files)
        {
            if (file is null || file.Size is < 0 or > 128 * PartSize ||
                (total += file.Size) > 128 * PartSize || !IsHash(file.Sha256))
                throw new InvalidDataException("Invalid game file size or digest.");
            ValidatePath(file.Path);
            if (!paths.Add(file.Path))
                throw new InvalidDataException("Duplicate file in the release manifest.");
        }
        if (!manifest.Files.Any(f => f.Path == Entry && f.Size > 0) ||
            !manifest.Files.Any(f => f.Path.StartsWith("CallOfProMod/Content/Paks/", StringComparison.Ordinal)
                && f.Path.EndsWith(".pak", StringComparison.OrdinalIgnoreCase) && f.Size > 0))
            throw new InvalidDataException("The package needs the Win64 Shipping executable and cooked game data.");

        var identity = manifest.Files.SingleOrDefault(f => f.Path == VersionFile);
        if (identity == null || !new[] { "", "\n", "\r\n" }.Any(end =>
            identity.Sha256 == Convert.ToHexString(SHA256.HashData(Encoding.ASCII.GetBytes(manifest.Version + end)))
            && identity.Size == manifest.Version.Length + end.Length))
            throw new InvalidDataException("GameVersion.txt does not match the signed release version.");
    }

    // Only the Windows staging layout, using canonical ZIP names. Also exclude
    // short-name aliases, NT device names, alternate streams and user folders.
    static readonly Regex UnsafeName = new(
        @"\A(?:CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]) *(?:\.|\z)|\A(?:Saved|Source|Intermediate|DerivedDataCache|UserData)\z",
        RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

    public static void ValidatePath(string path)
    {
        if (string.IsNullOrEmpty(path) || path.Length > 240 ||
            path.Split('/').Any(s => s.Length == 0 || s[0] is '.' or ' ' || s[^1] is '.' or ' ' ||
                UnsafeName.IsMatch(s) || s.Any(c => !char.IsAsciiLetterOrDigit(c) && !" ._+-()[]@".Contains(c))))
            throw new InvalidDataException("Unsafe Windows file path in game package.");

        if (path is Entry or "CallOfProMod.exe") return;
        if (!path.StartsWith("CallOfProMod/", StringComparison.Ordinal) &&
            !path.StartsWith("Engine/", StringComparison.Ordinal) && path.Contains('/'))
            throw new InvalidDataException("Unexpected top-level game folder.");

        switch (Path.GetExtension(path).ToLowerInvariant())
        {
            case ".txt": case ".json": case ".ini": case ".bin": case ".dat":
            case ".pak": case ".ucas": case ".utoc": case ".sig": case ".ushaderbytecode":
            case ".locres": case ".locmeta": case ".png": case ".ico": case ".bmp":
            case ".mp4": case ".bk2": case ".usm": case ".manifest": case ".version":
            case ".uplugin": case ".modules": case ".metallib": case ".wav":
                return;
            case ".ttf": case ".tps": case ".cur":
                if (path.StartsWith("Engine/Content/", StringComparison.Ordinal)) return;
                goto default;
            case ".dll" when path.Contains("/Binaries/", StringComparison.Ordinal):
                return;
            default:
                throw new InvalidDataException("Unexpected executable or unsupported file in game package.");
        }
    }
}
