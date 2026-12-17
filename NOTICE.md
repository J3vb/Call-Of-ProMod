# License scope and provenance

## Independent work

The [MIT license](LICENSE) applies to independent Call Of ProMod code, tests and scripts, including `tools/`, the automation workflow scripts and `CallOfProMod/Source/CallOfProMod/Tests/`. Retain the MIT copyright and permission notice when redistributing this work. It allows commercial use.

## Epic Games

Unreal(R) Engine, Copyright 1998 - 2026, Epic Games, Inc. All rights reserved.

Epic code, related content and derivatives are **Licensed Technology**. Recipients may use that material only under the [Unreal Engine End User License Agreement](LICENSES/UnrealEngine/LICENSE.txt), including its provisions on Modified Code. That file is an unchanged copy of [Epic's UE 5.9 LICENSE.txt](https://github.com/UnrealEngine/UnrealEngine/blob/5.9/LICENSE.txt), dated 10 December 2026. Preserve it and all applicable notices on redistribution. See also the [official agreement](https://www.unrealengine.com/eula/unrealengine).

The initial project was generated from **Games → First Person → C++**, UE 5.9.0. This scope includes the template-derived module, targets, build rules, descriptor, configuration, Blueprints, maps and associated content under `CallOfProMod/`. The standalone tests above use Unreal APIs. The MIT grant does not cover the template or changes derived from Epic code.

| Installed template source under `Templates/` | Project content at import | Files |
| --- | --- | ---: |
| `TP_FirstPerson/Content` | FirstPerson, variants and external actor/object packages | 349 |
| `TemplateResources/High/Characters/Content` | Characters | 128 |
| `TemplateResources/High/LevelPrototyping/Content` | LevelPrototyping | 29 |
| `TemplateResources/High/Input/Content` | Input | 9 |
| `TemplateResources/Standard/Weapons/Content` | Weapons | 27 |

These 542 binary files matched the installed template sources by SHA-256 at import. Some contain Epic's original source import paths. No engine distribution is included.

## Lockyard

The project authored the [Lockyard kit, layout and tools](tools/maps/lockyard/)
and [design drawings and previews](docs/maps/lockyard/) for this contribution.
They are independent work under the [MIT license](LICENSE). Their redistribution
requires the MIT notice. See the [asset register](docs/maps/lockyard/art.md)
for the generation process, tool dependencies and engine content referenced
by locally generated levels.

## Further imports

Document author, source, applicable license, permitted redistribution, modifications and required attribution in this file or a referenced notice before committing assets. Keep restricted marketplace files, personal libraries and other games' content out of the public tree. Third-party material remains subject to its own terms.
