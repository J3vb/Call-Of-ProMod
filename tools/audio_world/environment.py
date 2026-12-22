"""Bullets, grenades, the places of the maps and what is heard there now and then."""

from .layers import *
from .movement import gear


def snap(i, rng):
    """The first millisecond of a hit."""
    shots = cuts("22pistol-targetside-148828", 2, .35, .5, cleaned=False) + loads("fireworks-shot-0{}", (1, 2, 3))
    return fade(decay(highpass(pitch(shots[i % 5], rng.uniform(1.05, 1.35)), 900), .07), .0003, .02)


def rocks():
    return loads("break-rock-falling-0{}", range(1, 10)) + loads("break-rock-breaking-0{}", (1, 2, 3))


def grains():
    return loads("terrain-sand-left-{}", (1, 2, 3)) + loads("terrain-sand-right-{}", (1, 2, 3))


def blows():
    return loads("break-hit-{:02}", (1, 6, 8, 12)) + loads("kenney-impact-impact-mining-00{}", range(5))


def thud(i, db):
    return level(decay(lowpass(pitch(attack(blows()[i % 9]), .7), 240), .3), db)


def stone(i, rng):
    smash = load("concrete-and-glass-breaking-in-dumpster-321143", 0, .7)
    return drive(mix((level(snap(i, rng), -15), 0),
                     (level(decay(pitch(attack(blows()[(i * 2) % 9]), rng.uniform(.9, 1.15)), .25), -15), 0),
                     (level(decay(highpass(pitch(smash, rng.uniform(1., 1.25)), 700), .3), -22), .004), (thud(i, -28), 0),
                     (level(highpass(rocks()[(i * 5) % 12], 600), -28), rng.uniform(.05, .09)),
                     (level(highpass(rocks()[(i * 7 + 3) % 12], 900), -33), rng.uniform(.2, .3)),
                     (level(decay(lowpass(grains()[i % 6], 5000), .5), -30), .015)), 1.5)


def steel(i, rng):
    sheet = loads("hardware-metal-hit-0{}", range(1, 6))
    heavy = loads("kenney-impact-impact-metal-heavy-00{}", range(5))
    ring = loads("clang-cast-iron-clangs-{}", (1, 10, 13, 16, 17, 18))
    return drive(mix((level(snap(i, rng), -16), 0), (level(attack(pitch(sheet[i % 5], rng.uniform(.85, 1.1))), -15), 0),
                     (level(decay(attack(pitch(heavy[(i * 2) % 5], rng.uniform(.9, 1.2))), .5), -19), .001),
                     (level(decay(attack(highpass(pitch(ring[i % 6], rng.uniform(1.1, 1.5)), 700)), .7), -26), .002),
                     (thud(i, -28), 0), (level(highpass(rocks()[(i * 5 + 2) % 12], 2000), -36), .08)), 1.5)


def plank(i, rng):
    knock = loads("break-wood-hit-0{}", (1, 3)) + loads("hardware-wood-hit-0{}", (1, 2, 3, 4))
    split = cuts("wood-breaking-109359", 5, .35, .1, .4, cleaned=False)
    twigs = loads("equipment-wood-twigs-break-0{}", (1, 2)) + loads("hardware-wood-breaking-0{}", (1, 2))
    return drive(mix((level(snap(i, rng), -18), 0), (level(attack(pitch(knock[i % 6], rng.uniform(.85, 1.1))), -15), 0),
                     (level(attack(pitch(split[i % 5], rng.uniform(1, 1.2))), -17), .002),
                     (level(decay(highpass(twigs[i % 4], 700), .6), -25), .03), (thud(i, -26), 0)), 1.5)


def punches():
    return loads("kenney-impact-impact-soft-heavy-00{}", range(5))


def earth(i, rng):
    stones = cuts("walking-fast-on-stones-249922", 16, .34, .22, .5)
    return drive(mix((level(snap(i, rng), -23), 0),
                     (level(decay(highpass(attack(pitch(punches()[i % 5], rng.uniform(.9, 1.1))), 90), .22), -17), 0),
                     (level(decay(pitch(grains()[(i * 2) % 6], .8), .5), -18), .003),
                     (level(decay(lowpass(pitch(stones[i], .9), 7000), .4), -23), .02),
                     (level(grains()[(i * 2 + 3) % 6], -30), .14), (thud(i, -23), 0)), 1.5)


def pane(i, rng):
    crash = loads("break-glass-breaking-0{}", (1, 3, 4, 6, 2, 5))
    knock = loads("kenney-impact-impact-glass-heavy-00{}", range(5))
    shards = loads("break-glass-falling-0{}", (1, 2, 3, 4))
    return drive(mix((level(snap(i, rng), -18), 0), (level(attack(pitch(knock[i % 5], rng.uniform(.9, 1.1))), -18), 0),
                     (level(decay(attack(pitch(crash[i], rng.uniform(.92, 1.08))), 1.), -16), .001),
                     (level(shards[i % 4], -26), rng.uniform(.12, .2)), (thud(i, -31), 0)), 1.4)


def fabric(i, rng):
    flap = loads("kenney-rpg-cloth-{}", (1, 2, 3, 4)) + [load("household-cloth-04"), load("household-cloth-05")]
    return drive(mix((level(snap(i, rng), -25), 0),
                     (level(decay(attack(pitch(punches()[i % 5], rng.uniform(1.05, 1.3))), .2), -17), 0),
                     (level(highpass(flap[i], 400), -24), .01)), 1.5)[:frames(.4)]


def snow(i, rng):
    press = cuts("foley-snow-footsteps-187381", 14, .34, .2, .45)
    crunch = cuts("steps-on-snow-passing-by-422630", 12, .32, .2, .45)
    return drive(mix((level(snap(i, rng), -26), 0),
                     (level(decay(attack(pitch(punches()[i % 5], rng.uniform(.95, 1.15))), .22), -18), 0),
                     (level(decay(attack(pitch(crunch[i], 1.1)), .3), -20), 0), (level(fade(press[i + 6], .06, .1), -28), .06), (thud(i, -25), 0)), 1.5)


IMPACTS = {"Metal": (steel, -14), "Stone": (stone, -14), "Sand": (earth, -15), "Wood": (plank, -14),
           "Glass": (pane, -14.5), "Fabric": (fabric, -18), "Snow": (snow, -16)}

TOUCHES = {"Metal": ["kenney-impact-impact-metal-light-000", "kenney-impact-impact-metal-light-001",
                     "kenney-impact-impact-tin-medium-000", "kenney-impact-impact-tin-medium-003"],
           "Stone": ["break-rock-hit-01", "break-hit-09", "break-hit-10", "break-hit-11"],
           "Sand": ["terrain-sand-left-1", "terrain-sand-right-1", "terrain-sand-left-3", "terrain-sand-right-3"],
           "Wood": [f"kenney-impact-impact-wood-light-00{n}" for n in range(4)],
           "Glass": [f"kenney-impact-impact-glass-light-00{n}" for n in range(4)],
           "Fabric": [f"armor-step-cloth-{n}" for n in range(1, 5)],
           "Snow": [f"kenney-impact-footstep-snow-00{n}" for n in range(4)]}


def contact(material, i, rng):
    x = pitch(load(TOUCHES[material][i]), rng.uniform(.9, 1.05))
    return finish(mix((level(x, -20), 0), (level(lowpass(pitch(attack(blows()[i]), .9), 500), -32), 0)), -30)


def frag(i, rng):
    name, speed = [("explosion-001-268557", .97), ("explosion-002-268556", 1.05), ("explosion-001-268557", .88),
                   ("explosion-002-268556", .93)][i]
    body = fade(pitch(attack(load(name)), speed)[:frames(3.2)], .0005, 1.2)
    t = np.arange(len(body)) / RATE
    body *= .75 * 10 ** (-t / .16) + .42 * 10 ** (-t / 1.3)
    bang = attack(load("fireworks-bang-02" if i % 2 == 0 else "fireworks-bang-06"))
    low = lowpass(pitch(attack(load("booms-401630", 0, 1.3)), .8), 110)
    debris = fade(highpass(load("explosion-with-debris-367622", 1.9, 4.9), 900), .4, .8)
    layers = [(level(highpass(bang, 250), -9), 0), (level(body, -10), .002), (low / abs(low).max() * .6, .004),
              (level(debris, -31), .35)]
    for j in range(9):
        stone = highpass(pitch(rocks()[(i * 4 + j * 5) % 12], rng.uniform(.7, 1.1)), 500)
        layers.append((level(stone, -27 - j * 1.3), .3 + j * .17 + rng.uniform(0, .12)))
    return finish(drive(mix(*layers) * 1.1, 1.3)[:frames(3.3)], -11.5, release=.5)


def frag_far(i, rng):
    """A few streets away only the weight and the roll are left."""
    near = ["cannon-boom10-186930", "explosion-principal-392997", "explosion-pas-401628"][i]
    boom = lowpass(attack(load(near), .01), 1100, 1)
    roll = lowpass(load("distant-explosion-132861", 0, 3.), 700)
    x = mix((level(decay(boom, 1.8), -15), 0), (level(decay(roll, 2.2), -24), .02),
            (level(decay(lowpass(pitch(attack(load("explosion-001-268557", 0, 3.)), .75 + .06 * i), 500), 1.9), -20), .003))
    return finish(fade(x[:frames(2.6)], .002, 1.), -18, release=.8)


def flash(i, rng):
    crack = attack(load(["fireworks-bang-01", "fireworks-bang-03", "fireworks-bang-07", "fireworks-bang-08"][i]), .001)
    pop = attack(load("big-firecracker-414515", 0, .9), .001)
    tin = load(["break-metal-falling-02", "break-metal-falling-03", "break-metal-falling-04", "break-metal-falling-05"][i])
    x = mix((level(decay(highpass(crack, 200), .8), -10), 0), (level(decay(snap(i, rng), .3), -13), 0),
            (level(decay(pop, .6), -15), .001), (level(highpass(tin, 900), -33), .45))
    return finish(drive(x, 1.6)[:frames(1.3)], -12.5, release=.4)


def flash_far(i, rng):
    name = ["distant-firework-372077", "fireworks-bang-04", "fireworks-bang-09"][i]
    x = decay(lowpass(attack(load(name), .006), 1500, 1), 1.1)
    return finish(x[:frames(1.2)], -22, release=.4)


def ringing(i, rng):
    """The ear after a flash. No microphone hears this, so it is the one cue made of tones. Soft for headphones."""
    t = np.arange(frames(3.)) / RATE
    x = sum(a * np.sin(2 * np.pi * hz * t + p) for hz, a, p in ((3150, .5, 0), (3163, .4, 1.3), (4720, .14, 2.1)))
    return finish(x * (1 - np.exp(-t / .05)) * np.exp(-t / .9), -30, release=1.)


def smoke(i, rng):
    pop = load("smoke-bomb-332602", .02, .5)
    hiss = pitch(load("j7-fire-extinguisher-371839", 4., 7.4), [1., .9][i])
    t = np.arange(len(hiss)) / RATE
    hiss = fade(highpass(even(hiss), 300) * (.35 + .65 * np.exp(-t / .8)), .08, 1.4)
    return finish(mix((level(decay(pop, .5), -20), 0), (level(hiss, -20), .02))[:frames(3.3)], -23, release=.9)


def throw(i, rng):
    pin = pitch(load(["kenney-impact-impact-metal-light-002", "kenney-impact-impact-metal-light-004",
                      "kenney-impact-impact-tin-medium-002", "break-metal-hit-01"][i]), 1.5)
    arm = load(["swing-367182", "whoosh-325261", "woosh-stick-swung-in-the-air-352719", "bamboo-bamboo-swoosh-10"][i])
    lever = pitch(load(["break-metal-falling-03", "break-metal-falling-04", "break-metal-falling-05", "break-metal-hit-04"][i]), 1.4)
    return finish(mix((level(highpass(pin, 900), -22), 0), (gear(rng, .3, -24, i), .05), (level(lowpass(arm, 3500), -23), .14),
                      (level(highpass(lever, 1200), -27), .24))[:frames(.65)], -27, release=.12)


GROUND = {"Hard": ["kenney-impact-impact-mining-00{1}", 1.25, -20], "Metal": ["kenney-impact-impact-plate-heavy-00{1}", .9, -17],
          "Wood": ["kenney-impact-impact-wood-{}-00{}", .9, -16], "Soft": ["kenney-impact-impact-soft-{}-00{}", .9, -16]}


def bounce(ground, i, rng):
    """A small steel body on the ground, and its second touch."""
    name, speed, db = GROUND[ground]
    can = (loads("kenney-impact-impact-tin-medium-00{}", range(5)))[i]
    case = loads("break-metal-hit-0{}", (1, 3, 4, 5, 6))[i]
    floor = decay(attack(pitch(load(name.format(("medium", "heavy")[i % 2], i)), speed * (1., .8, 1.2, .9, 1.4)[i])), .5 if ground == "Metal" else .3)
    dull = -9 if ground == "Soft" else 0
    again = rng.uniform(.09, .14)
    layers = [(level(floor, db), 0), (level(attack(pitch(case, rng.uniform(1.15, 1.3))), -20 + dull), 0),
              (level(attack(pitch(can, 1.2)), -24 + dull), .001), (level(attack(pitch(can, 1.35)), -32 + dull), again)]
    if ground == "Soft":
        layers.append((level(grains()[i], -19), .004))
    return finish(mix(*layers)[:frames(.5)], -23, release=.1)


def crack(i, rng):
    """A rifle bullet breaks the sound barrier beside the ear and drags the air along."""
    shots = cuts("22pistol-targetside-148828", 2, .35, .5, cleaned=False) + loads("fireworks-shot-0{}", (1, 2, 3))
    whip = [load("bamboo-whip-191766", .28, .6), load("swish-whip-254871", .2, .6), load("throwing-whip-effect-346373")][i % 3]
    air = loads("swishes-swish-{}", (1, 3, 5, 7, 9, 11))[i]
    first = fade(decay(highpass(attack(pitch(shots[i % 5], rng.uniform(1.3, 1.7)), .0008), 1400), .05), .0002, .02)
    return finish(mix((level(first, -14), 0), (level(decay(highpass(attack(pitch(whip, 1.4)), 900), .15), -20), 0),
                      (level(glide(air, 1.5, .7, .04), -26), .008),
                      (level(decay(lowpass(first, 2500), .3), -30), rng.uniform(.03, .05)))[:frames(.32)], -19, release=.08)


def whiz(i, rng):
    names = ["woosh-high-short-01-425694", "swosh-35-60022", "quick-swhooshing-noise-372899", "swoosh-sound-1-347546",
             "swoosh-sound-2-347550", "mxl993-yarstick-swoosh-6-192054"]
    air = highpass(load(names[i]), 500)
    top = abs(np.convolve(air ** 2, np.ones(480), "same")).argmax()
    air = fade(air[max(0, top - frames(.12)):top + frames(.3)], .03, .12)
    return finish(glide(air, rng.uniform(2., 2.4), rng.uniform(.95, 1.2), .06), -21, release=.08)


def ricochet(i, rng):
    """Struck metal played with a falling speed: the bent bullet sings while it tumbles away."""
    ring = [load(f"clang-cast-iron-clangs-{n}", 0, 1.5) for n in (3, 5, 7, 9, 12, 19, 22, 27)][i]
    whistle = load(["tiny-rocket-140726", "rocket-whistle2-186931"][i % 2], 0, .9)
    song = highpass(attack(ring), 1200)
    t = np.arange(len(song)) / RATE
    song = song * (1 + .5 * np.sin(2 * np.pi * rng.uniform(34, 52) * t)) * (1 - np.exp(-t / .02))
    away = glide(song, rng.uniform(2.6, 3.4), rng.uniform(1.1, 1.5), .22)
    x = mix((level(snap(i, rng), -19), 0), (level(decay(fade(away, .01, .2), .9), -20), .004),
            (level(decay(glide(highpass(whistle, 1500), 1.5, .7, .2), .6), -25), .01),
            (level(highpass(rocks()[i], 900), -29), .02))
    return finish(x[:frames(rng.uniform(.6, .9))], -21, release=.25)


def bird(i, rng):
    x = [load("single-bird-chirp-233255"), load("starling-bird-short-voice-01-342163"), load("starling-bird-short-voice-03-342161"),
         load("bird-chirping-266832", 0, .8), load("crow-caw-361470"), load("pigeon-flying-153196")][i]
    # Heard from a roof or a tree, never beside the ear.
    return finish(lowpass(highpass(x, 350), 5500, 1), -39, release=.08)


def canvas(i, rng):
    at = (1.2, 2.2, 4.1, 6., 8.3, 10.4)[i]
    x = clean(load("f4-clothes-in-the-wind-371717", at, at + 1.1), 6)
    return finish(fade(lowpass(pitch(x, .8), 4500, 1), .15, .5), -38, release=.4)


def vent(i, rng):
    creak = [load("metal-metal-interaction-1"), load("metal-metal-interaction-2"), load("bus-roof-ventilation-379384"),
             load("material-metal-3"), load("break-metal-falling-01", 0, .9), load("material-metal-7")][i]
    x = lowpass(pitch(creak, .6), 2600, 1)
    # A long duct answers a few times.
    return finish(mix((x, 0), (lowpass(x, 1200) * .45, .07), (lowpass(x, 700) * .25, .16)), -39, release=.3)


def scene(layers, seconds, db, top):
    """A stereo loop. Each side hears another part of the same recordings."""
    overlap = 2.5
    sides = []
    for side in range(2):
        out = np.zeros(frames(seconds))
        for name, gain, low in layers:
            x = even(highpass(load(name), low))
            need = frames(seconds + overlap)
            x = np.roll(loop(x[:len(x) // RATE * RATE], len(x) // RATE - 1, 1.), side * len(x) // 3)
            x = np.resize(x, need)
            out += level_rms(loop(x, seconds, overlap), gain)
        sides.append(lowpass(np.r_[out, out], top)[len(out):])
    left, right = sides
    middle = .32 * (left + right)
    return [level_rms(side * .8 + middle, db) for side in (left, right)]


def level_rms(x, db):
    x = x - x.mean()
    return x * ratio(db) / np.sqrt((x ** 2).mean())


BEDS = {
    # Wawa: a yard between farm buildings, wind through the bushes and birds behind the wall.
    "Courtyard.Air": (23, -36, 3600, [("wind-in-bushes-edited-380941", 0, 90), ("calm-wind-350578", -5, 90),
                                       ("nature-south-of-france-429181", -9, 300)]),
    # Crash: a dry town, wind over the roofs, a far road and thunder that could be artillery.
    "Rooftops.Traffic": (29, -36.5, 3200, [("howth-wind-351503", 0, 80), ("windy-canyon-135447", -2, 70),
                                            ("highway-traffic-235541", -7, 60), ("thunder-in-the-distance-360297", -9, 45)]),
    # Training: an indoor range with its ventilation.
    "Training.Room": (19, -38, 2600, [("air-conditioner-idling-119067", 0, 60), ("exhaust-fan-415925", -4, 60),
                                       ("industrial-fan-132562", -12, 100)]),
}


def bed(name):
    seconds, db, top, layers = BEDS[name]
    return scene(layers, seconds, db, top)


CUES = {"Courtyard.Bird": (6, bird), "Rooftops.Canvas": (6, canvas), "Training.Vent": (6, vent)}
for _name, (_voice, _db) in IMPACTS.items():
    CUES[f"{_name}.Contact"] = 4, lambda i, rng, m=_name: contact(m, i, rng)
    CUES[f"{_name}.Impact"] = 6, lambda i, rng, v=_voice, d=_db: finish(v(i, rng), d, release=.08)
CUES |= {"Frag.Burst": (4, frag), "Frag.Far": (3, frag_far), "Flash.Burst": (4, flash), "Flash.Far": (3, flash_far),
         "Flash.Ringing": (1, ringing), "Smoke.Release": (2, smoke), "Grenade.Throw": (4, throw)}
CUES |= {f"Grenade.Bounce{ground}": (5, lambda i, rng, g=ground: bounce(g, i, rng)) for ground in GROUND}
CUES |= {"Bullet.Crack": (6, crack), "Bullet.Whiz": (6, whiz), "Bullet.Ricochet": (8, ricochet)}
