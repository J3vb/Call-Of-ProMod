// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

using UnrealBuildTool;
using System.IO;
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
			"SlateCore", "RenderCore", "OnlineBase", "Sockets", "EngineSettings", "PhysicsCore"
		});
		RuntimeDependencies.Add("$(ProjectDir)/Resources/FrontEnd/*.png", StagedFileType.UFS);

		// Uncomment if you are using online features
		// PrivateDependencyModuleNames.Add("OnlineSubsystem");

		// To include OnlineSubsystemSteam, add it to the plugins section in your uproject file with the Enabled attribute set to true
	}
}
