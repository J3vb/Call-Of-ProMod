using System.Text;
using ProMod.Pack;
using ProMod.Launcher;

try
{
    switch (args)
    {
        case ["keygen", var privateKey, var publicKey]:
            string password = Password("New password: ");
            if (Password("Repeat password: ") != password) throw new InvalidDataException("The passwords differ.");
            Console.WriteLine($"Public key SHA-256: {Signing.CreateKey(privateKey, publicKey, password)}");
            Console.WriteLine("Back up the private key and its password. Without them no launcher accepts a new release.");
            return 0;
        case ["sign", var package, var privateKey, var publicKey]:
            var signed = Signing.Sign(package, privateKey, File.ReadAllBytes(publicKey), Password("Password: "));
            Console.WriteLine($"Signed {signed.Version}. The signature matches the public key.");
            return 0;
        case ["fingerprint", var publicKey]:
            Console.WriteLine(Signing.Fingerprint(File.ReadAllBytes(publicKey)));
            return 0;
        case [var input, var output]:
            Builder.Build(Package.ReadVersion(Package.VersionFile), input, output);
            Console.WriteLine("Unsigned package ready. Review the files before signing.");
            return 0;
        default:
            Console.Error.WriteLine("""
                Usage:
                  Pack <packaged-Windows-folder> <new-output-folder>
                  Pack keygen <new-private.pem> <new-public.der>
                  Pack sign <package-folder> <private.pem> <public.der>
                  Pack fingerprint <public.der>
                """);
            return 2;
    }
}
catch (Exception error)
{
    Console.Error.WriteLine($"Failed: {error.Message}");
    return 1;
}

// Never take the password as an argument. Arguments end up in shell history.
static string Password(string prompt)
{
    Console.Error.Write(prompt);
    if (Console.IsInputRedirected) return Console.ReadLine() ?? "";
    var text = new StringBuilder();
    while (Console.ReadKey(intercept: true) is { Key: not ConsoleKey.Enter } key)
    {
        if (key.Key == ConsoleKey.Backspace) text.Length = Math.Max(0, text.Length - 1);
        else if (!char.IsControl(key.KeyChar)) text.Append(key.KeyChar);
    }
    Console.Error.WriteLine();
    return text.ToString();
}
