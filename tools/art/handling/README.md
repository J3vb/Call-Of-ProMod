# First-person weapon clips

One small file per weapon in [guns](guns) describes how the hands and the moving parts work it. `run.py` turns that into clips for the arms and the weapon, checks the wrists and renders what the player sees.

```sh
python tools/art/handling/run.py tools/art/handling/guns/kestrel.py OUT --clips Reload --sheet 12
python tools/art/handling/run.py tools/art/handling/guns/kestrel.py OUT --export
python tools/art/handling/run.py tools/art/handling/guns/kestrel.py OUT --video --reel "Draw,Hold:.4,Fire:.085*5,Fire,Reload"
```

It runs in Blender 4.3 or later, or in Python with the `bpy` package. `--weapons` and `--arms` point to other source files. `--view left`, `right`, `front`, `top` and `under` look at the hands from outside. `--times .3,.5` renders chosen moments.

## Clips

| Name | Use | Ends in |
| --- | --- | --- |
| Hold | Resting grip | |
| Fire, FireLast | One shot at 60 Hz. The next shot may cut it short. FireLast leaves the bolt or slide open | Hold |
| Cycle | A shot with its bolt or pump stroke, recoil included | Hold |
| Reload, ReloadEmpty | Magazine change. ReloadEmpty starts with the bolt open and closes it | Hold |
| ReloadStart, ReloadRound, ReloadEnd | Round by round. ReloadStart loads the first round, ReloadRound repeats | Each other, then Hold |
| Draw | Bringing the weapon up | Hold |

`AS_FieldFP_<Gun>_<Clip>` holds the arms, `AS_<Gun>_<Clip>` the parts of the gun. Both have the same length. Their times follow the ProMod values in the weapon table, the standard rules stretch them. The printed events say when a magazine or round counts, for the sounds.

## Changing the feel

[style.py](style.py) holds the recoil, the lift during a reload, the shake and the place on the screen for all weapons at once. The `kick` in a gun file sets the recoil of one weapon. Reload lengths come from the weapon table of the game, and each gun file repeats the ProMod value of its weapon, or the standard value when no ProMod class carries it.

## Writing a gun file

[family.py](family.py) has complete sets for weapons that work alike: `rifle` with `catch`, `right_handle` or `left_handle` for the empty reload, `pistol`, `bolt_rifle` and `shells`. A new weapon then only needs the places of its magazine and handle. [families.py](families.py) does the same for the older weapons. For anything else, build the clips by hand:


- Centimetres and degrees in gun space: grip at the origin, +X forward, +Y left, +Z up. Times are seconds.
- `gun` moves the whole weapon from its Hold, `part` moves one bone, `jolt` adds a knock that rings out, `show` hides a loose part outside its spans.
- `hand` keys name an anchor bone, the palm centre, the direction of straight fingers and the direction the palm looks. The builder derives the thumb side, so a hand cannot come out mirrored. A palm follows its anchor. Two equal keys keep it there. `(seconds, "hold", "pump")` keeps the resting grip on a moving part. `Tip(x, y, z)` places the point between thumb and index finger instead of the palm.
- `"hit"` as the last word of a key stops dead, for metal on metal. `"go"` leaves at speed.
- `fingers` keys name a shape. Elbows need no keys: they point low and out. `pole` overrules that.

`run.py` warns when a hand cannot reach its place, or when a wrist bends or turns too far. Look at every contact from outside as well.
