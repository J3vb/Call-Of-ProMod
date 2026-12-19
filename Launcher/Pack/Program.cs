using ProMod.Pack;
using ProMod.Launcher;

if (args.Length != 2)
{
    Console.Error.WriteLine("Usage: dotnet run --project Launcher/Pack -- <packaged-Windows-folder> <new-output-folder>");
    return 2;
}

try
{
    Builder.Build(Package.ReadVersion(Package.VersionFile), args[0], args[1]);
    Console.WriteLine("Unsigned package ready. Review the files and sign the exact manifest bytes offline.");
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine($"Packaging failed: {error.Message}");
    return 1;
}
