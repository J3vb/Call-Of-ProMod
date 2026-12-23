# NVIDIA DLSS

DLSS draws the 3D scene at a lower resolution and rebuilds it with a trained model. It raises frame rate and steadies fine detail. It does not add reflections or change materials and light.

The game finds NVIDIA's plugin by name when it starts. Without the plugin, without an RTX card or with an old driver there is no DLSS row in **Graphics** and the game uses Unreal's own upscaler as before.

| Choice | Render scale |
| --- | ---: |
| Off | the player's own |
| Quality | 67% |
| Balanced | 58% |
| Performance | 50% |
| DLAA | 100% |

DLSS is off until a player picks it. While it is on it sets the render scale. The player's own scale is saved beside it and returns when DLSS is switched off or no longer available.

## Adding the plugin to a build

1. The maintainer downloads the plugin for the exact engine version from [NVIDIA](https://developer.nvidia.com/rtx/dlss) and accepts NVIDIA's licence.
2. Put the `DLSS` and `StreamlineNGXCommon` folders in `CallOfProMod/Plugins/` on the PC that packages the game. Git ignores them there. The project file names `DLSS` as optional, so other checkouts and CI build without it. A plugin made for another engine build has to be compiled for the installed one first.
3. Package as usual. The build then contains NVIDIA's library and players install nothing.

The plugin updates its models over the internet by default. `bAllowOTAUpdate=False` in `DefaultEngine.ini` turns that off, so a build uses the model it was packaged with. Check the log after a plugin update: it must say `DLSS model OTA update disabled`.

Do not commit the plugin. The [licence](https://github.com/NVIDIA/DLSS/blob/main/LICENSE.txt) allows the library in object code inside an application, not on its own, and not in a way that places it under an open source licence. It also asks for NVIDIA attribution and marks on the splash screen, in the about box and in the credits, and for notice to NVIDIA before a commercial release. Settle those points before sharing a build that contains it.

## What DLSS writes on a player's PC

Each start with DLSS rewrites three small files in `C:\ProgramData\NVIDIA\NGX\models\config`, and the log mentions a change of access rights on NVIDIA's folder. This also happens with the updates off and with `-ngxdisableota`. No models were downloaded in that test, with beta 8.9.1 on one PC. It probably comes from NVIDIA's own driver (`_nvngx.dll`); the game has no setting that stops it. Tell players about it when a build with DLSS is shared.

## Not covered

Frame generation, ray reconstruction and DLSS 5 are not connected. Ray reconstruction needs hardware ray traced light, which this project has off because it leaves the rooms of Crash black.

## Check with the plugin

On an RTX card: the row appears, each choice applies and survives a restart, and Off restores the earlier render scale. Then remove the plugin, package again and start with DLSS still saved: the row is gone and the earlier render scale is back. On a card without DLSS the row never appears.
