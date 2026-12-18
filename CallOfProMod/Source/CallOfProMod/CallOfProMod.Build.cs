// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

using UnrealBuildTool;

public class CallOfProMod : ModuleRules
{
	public CallOfProMod(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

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
			"SlateCore", "RenderCore", "OnlineBase", "Sockets", "EngineSettings"
		});
		RuntimeDependencies.Add("$(ProjectDir)/Resources/FrontEnd/Lockyard.png", StagedFileType.UFS);
		RuntimeDependencies.Add("$(ProjectDir)/Resources/FrontEnd/Wordmark.png", StagedFileType.UFS);

		// Uncomment if you are using online features
		// PrivateDependencyModuleNames.Add("OnlineSubsystem");

		// To include OnlineSubsystemSteam, add it to the plugins section in your uproject file with the Enabled attribute set to true
	}
}
