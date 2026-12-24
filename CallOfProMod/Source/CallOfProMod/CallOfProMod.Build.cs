// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

using UnrealBuildTool;
using System.IO;
using EpicGames.Core;
using System.Text.RegularExpressions;

public class CallOfProMod : ModuleRules
{
	public CallOfProMod(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		string VersionFile = Path.GetFullPath(Path.Combine(ModuleDirectory, "../../../GameVersion.txt"));
		ExternalDependencies.Add(VersionFile);
		string GameVersion = File.ReadAllText(VersionFile);
		if (!Regex.IsMatch(GameVersion, @"\A(?:(?:0|[1-9][0-9]{0,3})\.){3}[1-9][0-9]{0,8}(?:\r?\n)?\z"))
		{
			throw new BuildException("GameVersion.txt must contain major.minor.patch.build with a unique positive build number.");
		}
		PrivateDefinitions.Add("PROMOD_GAME_VERSION=\"" + GameVersion.TrimEnd('\r', '\n') + "\"");

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"AIModule",
			"StateTreeModule",
			"GameplayStateTreeModule",
			"UMG",
			"Slate"
		});

		if (Target.bBuildEditor)
		{
			PrivateDependencyModuleNames.Add("UnrealEd");
		}

		PublicIncludePaths.AddRange(new string[] {
			"CallOfProMod",
			"CallOfProMod/Variant_Horror",
			"CallOfProMod/Variant_Horror/UI",
			"CallOfProMod/Variant_Shooter",
			"CallOfProMod/Variant_Shooter/AI",
			"CallOfProMod/Variant_Shooter/UI",
			"CallOfProMod/Variant_Shooter/Weapons"
		});

		PrivateDependencyModuleNames.AddRange(new string[] {
			"SlateCore", "ApplicationCore", "RenderCore", "OnlineBase", "Sockets", "EngineSettings", "PhysicsCore", "Json", "AudioExtensions", "NetworkReplayStreaming"
		});
		RuntimeDependencies.Add("$(ProjectDir)/Resources/FrontEnd/*.png", StagedFileType.UFS);
		RuntimeDependencies.Add("$(ProjectDir)/Resources/FrontEnd/Weapons/*.png", StagedFileType.UFS);

		// Copy only manifest entries into ignored build output. Both targets use
		// the same UFS paths, without maintaining a second set of source assets.
		string AudioRoot = Path.GetFullPath(Path.Combine(ModuleDirectory, "../../../ArtSource/Audio"));
		foreach (string Bank in new[] { "Movement", "Weapons", "Shots", "Match", "Interface", "Environment" })
		{
			string Manifest = Path.Combine(AudioRoot, Bank, "manifest.json");
			string Output = "$(ProjectDir)/Binaries/ProModAudio/" + Bank + "/";
			ExternalDependencies.Add(Manifest);
			RuntimeDependencies.Add(Output + "manifest.json", Manifest, StagedFileType.UFS);
			JsonObject Library = JsonObject.Read(new FileReference(Manifest));
			foreach (JsonObject Cue in Library.GetObjectArrayField("cues"))
			{
				string Name = Cue.GetStringField("file");
				if (!Regex.IsMatch(Name, @"\A(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.wav\z"))
				{
					throw new BuildException("Invalid audio path in " + Bank);
				}
				RuntimeDependencies.Add(Output + Name, Path.Combine(AudioRoot, Bank, Name), StagedFileType.UFS);
			}
		}

		// Uncomment if you are using online features
		// PrivateDependencyModuleNames.Add("OnlineSubsystem");

		// To include OnlineSubsystemSteam, add it to the plugins section in your uproject file with the Enabled attribute set to true
	}
}
