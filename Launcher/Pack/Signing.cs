using System.Security.Cryptography;
using System.Text.Json;
using ProMod.Launcher;

namespace ProMod.Pack;

public static class Signing
{
    static readonly PbeParameters Protection = new(PbeEncryptionAlgorithm.Aes256Cbc, HashAlgorithmName.SHA256, 600_000);

    public static string CreateKey(string privatePath, string publicPath, string password)
    {
        if (password.Length < 12) throw new InvalidDataException("Use a password of at least 12 characters.");
        for (var dir = new DirectoryInfo(Path.GetDirectoryName(Path.GetFullPath(privatePath))!); dir != null; dir = dir.Parent)
            if (Path.Exists(Path.Combine(dir.FullName, ".git")))
                throw new InvalidDataException("Keep the private key outside a Git checkout.");
        if (Path.Exists(privatePath) || Path.Exists(publicPath)) throw new IOException("A key file already exists. Nothing was changed.");

        using var key = ECDsa.Create(ECCurve.NamedCurves.nistP256);
        byte[] spki = key.ExportSubjectPublicKeyInfo();
        Write(privatePath, System.Text.Encoding.ASCII.GetBytes(key.ExportEncryptedPkcs8PrivateKeyPem(password, Protection)));
        Write(publicPath, spki);
        return Fingerprint(spki);
    }

    public static string Fingerprint(byte[] publicKey) => Convert.ToHexString(SHA256.HashData(publicKey));

    // Check the archive before signing, then check the signature the way the launcher does.
    public static Manifest Sign(string package, string privatePath, byte[] publicKey, string password)
    {
        byte[] data = File.ReadAllBytes(Path.Combine(package, Package.ManifestName));
        var manifest = JsonSerializer.Deserialize<Manifest>(data) ?? throw new InvalidDataException("Empty release manifest.");
        Package.Validate(manifest);

        long size = 0;
        int count = (int)((manifest.ArchiveSize - 1) / Package.PartSize + 1);
        using (var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256))
        {
            var buffer = new byte[1 << 20];
            for (int i = 0; i < count; i++)
            {
                using var part = File.OpenRead(Path.Combine(package, Package.PartName(manifest.ArchiveSize, i)));
                if (part.Length != Math.Min(Package.PartSize, manifest.ArchiveSize - size))
                    throw new InvalidDataException("An archive part has the wrong size.");
                for (int n; (n = part.Read(buffer)) > 0; size += n) hash.AppendData(buffer, 0, n);
            }
            if (size != manifest.ArchiveSize || Convert.ToHexString(hash.GetHashAndReset()) != manifest.ArchiveSha256)
                throw new InvalidDataException("The archive does not match its manifest.");
        }

        using var key = ECDsa.Create();
        key.ImportFromEncryptedPem(File.ReadAllText(privatePath), password);
        byte[] signature = key.SignData(data, HashAlgorithmName.SHA256, DSASignatureFormat.Rfc3279DerSequence);
        manifest = Package.Verify(data, signature, publicKey);
        Write(Path.Combine(package, Package.SignatureName), signature);
        return manifest;
    }

    static void Write(string path, byte[] data)
    {
        using var file = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
        file.Write(data);
    }
}
