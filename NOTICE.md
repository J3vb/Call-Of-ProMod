# License scope and provenance

## Independent work

The [MIT license](LICENSE) applies to independent Call Of ProMod code, tests and scripts, including `tools/`, the automation workflow scripts and the original `Movement/` and `Tests/` files in `CallOfProMod/Source/CallOfProMod/`. Retain the MIT copyright and permission notice when redistributing this work. It allows commercial use.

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

## Front end

The project team created the two original illustrations in `CallOfProMod/Resources/FrontEnd/` for this game using OpenAI ImageGen. [The art brief](docs/ui/artwork.md) records the prompts. The original PNGs are used unchanged. The game draws its controls, typography, score data and rain separately. No third-party game screenshots, emblems or fonts are embedded in these files. The project makes these two images available under the [MIT license](LICENSE) to the extent it holds rights in them. Keep that notice with redistributed copies. The license grants no trademark rights. Runtime fonts come from Unreal and remain subject to the applicable engine notices.

## Local map studies

The project team authored the [Crash](ArtSource/Environments/Crash/README.md) and [Wawa](ArtSource/Environments/Wawa/README.md) studies in Blender and Unreal from user-provided references. The linked notes describe the sources, modifications and limits. Keep these studies and their previews local pending redistribution and attribution review.

`Crash.png`, `Wawa.png` and `Training.png` in `CallOfProMod/Resources/FrontEnd/` are unmodified Unreal captures of the local levels. Training shows the Epic template content described above. These captures are separate from the two original front-end illustrations. No additional rights are granted for the depicted designs or Epic content.

## Further imports

Document author, source, applicable license, permitted redistribution, modifications and required attribution in this file or a referenced notice before committing assets. Keep restricted marketplace files, personal libraries and other games' content out of the public tree. Third-party material remains subject to its own terms.

## Project audio

[Audio provenance](docs/audio/README.md#provenance) identifies the original project banks and their per-bank source records. External samples, recordings and Epic template sounds are excluded. This reference grants no additional rights.

## Field collection

The [Field impact marks](docs/impacts.md) are original procedural artwork.
The linked notes document the authoring script, two Unreal packages, sources
and applicable terms.

The Call Of ProMod Character & Weapon Art Team authored the Field operator,
Alder and Kestrel models, motions, texture atlas and renders procedurally with
Codex for this project. The [MIT license](LICENSE) covers these original works
in `ArtSource/` and their previews in `docs/art/` as well as the generators in
`tools/art/`. Commercial use, changes and redistribution are permitted with
the copyright and permission notice in LICENSE. No separate credit is required.

The 51 operator and weapon packages in the five [Field import folders](docs/art/Import.md)
contain these same original works, converted for use in Unreal Engine 5.9.
The two separately documented impact packages are outside this count.
The imported content retains the attribution and terms above. The Epic
terms in this notice continue to apply to Unreal Engine technology.

The [arsenal import](tools/art/import_arsenal.py) adds seven separate packages.
The [Shrike](docs/art/SpecOps/README.md), [Osprey](docs/art/Demolitions/README.md)
and [Alder scope](docs/art/AlderScope/README.md) conversions retain their
respective Field notices. The [Harrier](docs/art/Sidearm/README.md) mesh and
skeleton are supplied for publication with this project. No additional reuse
license is granted for the Harrier artwork. Epic terms still apply to the engine.

The historical equipment reference supplied for art direction is excluded.
No pixels, insignia, game meshes, Epic skeleton data, motion capture or
third-party texture samples were imported. The bone names support mapping
to Unreal rigs. Blender and FFmpeg are build tools and are not distributed.

[Concept.png](docs/art/Concept.png) is an AI-generated illustration made
with OpenAI image generation using the team's Field and Weapons renders as
visual inputs. It is included under the same terms to the extent rights
apply. It supplies no game textures, model geometry or motion data.
