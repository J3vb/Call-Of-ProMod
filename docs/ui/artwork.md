# Front-end artwork

The first two project assets were generated with the built-in OpenAI ImageGen tool from text. The supplied screenshots guided the interaction design. They are not shipped with the project. See the [notice](../../NOTICE.md#front-end).

## [Lockyard](../../CallOfProMod/Resources/FrontEnd/Lockyard.png)

```text
Use case: stylized-concept
Asset type: Full bleed 16:9 horizontal video game title screen background plate ONLY. Aim for 2560x1440. Original cinematic military key art, an extraordinary atmospheric grounded photograph, timeless analog film grain, richly detailed, like a prestige war film still. This is purely artwork. Absolutely no text, titles, symbols, UI, logos, watermark, overlays or borders.
Composition: Entire LEFT 40 percent of frame must stay nearly black indigo charcoal, very low-contrast, atmospheric shadow of the inside of a massive dark brick archway with faint rain and rolling blue-gray smoke. No direct lights or figures or architectural detail there, empty for an interface added later. Darkness naturally transitions into a dramatic vista in the right 60%.
On the RIGHT at x=72%, a strong imposing focal silhouette of one modern reconnaissance soldier, shown from the back and in slight profile looking to the right, dark weathered tactical helmet with straps and headset, scrim scarf, detailed rain-wet modern plate carrier and gloves, carrying a slung carbine muzzle down, standing watch on a wet iron canal lock gate bridge in Belgium. Hero fills most of the height (head 17% from top, lower legs cut off bottom), outline separated beautifully against luminous fog and sky, back and cheek almost black, thin pale silver-blue edge light and a touch of burnt amber rim. To the right behind him, much smaller, a second soldier emerging from rolling mist at x=87%, a spectral historical counterpart wearing a plain round WWII steel helmet and long wool overcoat, carrying a wood rifle, also seen from the back. Both anonymous, natural silhouettes, anatomically grounded. No flags or badges.
Midground visible through fog between darkness and soldier around x=52%: rugged Flemish red brick industrial mill with a single luminous round clock in its triangular gable, waterwheel, narrow smokestack. Thin iron bridge railings, wet cobbles, and glints of orange light reflecting in dark canal water. Silhouetted factories trail away in distance. Blue hour just after a downpour, storm clouds and silver volumetric mist shot through with the last small band of apricot sunset. A few faint amber sparks and rain motes. Restrained palette of inky blue-black and slate, silver smoke, warm copper pin-lights in distant windows. Very graphic darks and glorious diffused backlight. Cinematic chiaroscuro, layered depth, deliberately quiet, powerful and composed. No sci-fi, no helicopter, no explosions, no neon, no cartoon or glossy plastic, no frame or letterbox.
```

## [Wordmark](../../CallOfProMod/Resources/FrontEnd/Wordmark.png)

```text
Use case: logo-brand
Asset type: original wordmark art asset for the existing game's start menu. TRANSPARENT alpha background. Wide landscape 3:1 canvas or similar, tightly trimmed so the logo fills frame edge to edge, small even margin. NO background.
Text verbatim on two lines:
CALL OF
PROMOD
Make a custom premium, minimalist, heavily condensed military industrial typographic lockup for a dark and gritty historical / modern tactical shooter game. Precise frontal flat print, sharp outline. Very wide composition. Top line "CALL OF" in much smaller widely tracked uppercase, horizontally centered, in weathered antique ivory, flanked by long thin amber rules to either side. Below that, dominant huge "PROMOD" in a single, extremely heavy uppercase tall and condensed custom squared-off geometric block type, subtle angled 45 degree chamfer cuts in corners and a few thin stencil cuts echoing iron bridge engineering. The first three letters "PRO" are warm off-white bone (#F6F1E3), then "MOD" in copper amber (#FFB15C), no space. The O letters distinctive squarish with chamfered corners. Very fine slightly distressed screenprinted paint with scattered tiny specks of wear, retain bold solid shapes. Perfectly legible, flat two ink, matt. Only those two lines. Bespoke typography should carry everything. No other emblem, no additional text, no mockup, no black ink, no background. No shadows, no bevel, no border, no gradient, no glowing edges, no 3D perspective. Do not copy any game branding.
```

## Weapons

[weapon_drawings.py](../../tools/art/weapon_drawings.py) draws every weapon from the project's own model in `ArtSource/Weapons`, seen from the right. It reduces the model to flat steel and wood tones with dark contours. Nothing comes from photographs or other games.

| File in `Resources/FrontEnd` | Use |
| --- | --- |
| `Weapons/<Name>.png` | Class page and loadouts. A weapon with a separate scope is named after the scope. |
| `WeaponSmall.png` | The sidearm on the class page. |
| `WeaponMarks.png` | White marks for the kill list. The game tints them. |

Both sheets have one cell per weapon ID. The script also writes `UI/WeaponMarks.h` with the width of each mark. Run it again after changing a model or adding a row to `FieldWeapons.h`:

```sh
git lfs pull --include="ArtSource/Weapons/**/*.fbx,ArtSource/Weapons/**/*_BC.png"
python -m pip install bpy numpy pillow scipy
python tools/art/weapon_drawings.py
```

It takes about a minute. `tools/check.py` fails when a weapon has no drawing.
