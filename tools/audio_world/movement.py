"""Footsteps, ladders, stances and bodies."""

from .layers import *

STEPS = {"Walk": 8, "Sprint": 8, "Soft": 6, "Stop": 3, "Jump": 3, "Land": 4}


def boots():
    return cuts("footsteps-boots-392483", 9, .24, .18, .5)


def cloth():
    return (loads("kenney-rpg-cloth-{}", (1, 2, 3, 4)) + loads("equipment-cloth-pouch-shake-0{}", (1, 2)) +
            [load("kenney-rpg-cloth-belt"), load("kenney-rpg-cloth-belt-2")])


def gear(rng, seconds, db, take=None):
    """A piece of cloth, a pouch or a belt that moves along."""
    x = cloth()[rng.integers(8) if take is None else (take * 3 + 1) % 8]
    start = int(rng.uniform(0, max(1, len(x) - seconds * RATE)))
    return level(fade(highpass(x[start:start + frames(seconds)], 500), .02, .08), db)


def rustle(i, seconds):
    """Heavy cloth: one piece played slowly, and a second while the body keeps moving."""
    piece = loads("kenney-rpg-cloth-{}", (1, 2, 3, 4))
    first, second = pitch(piece[i % 4], .62), pitch(piece[(i + 1 + i // 4) % 4], .72)
    return fade(mix((level(first, -20), 0), (level(second, -22), seconds * .4))[:frames(seconds)], .02, .1)


def concrete(run, i, rng):
    if run:
        takes = cuts("footsteps-tile-male-tennis-shoes-fast-pace-170501", 8, .3)
        return .88, lambda x: bell(bell(x, 2600, 3), 420, -3), -7, takes[i % 8]
    takes = cuts("footsteps-tile-male-sneakers-fast-pace-170505", 8, .3)
    return .84, lambda x: bell(x, 3000, 2), -7, takes[i % 8]


def wood(run, i, rng):
    boot = [fade(x[:frames(.3)], .002, .06) for x in
            cuts("wood-footstep-leather-boot-405112", 10, .45, .3, cleaned=False)]
    deck = [fade(x[:frames(.27)], .004, .08) for x in cuts("footsteps-wooden-dock-low-boomy-275252", 8, .4, .3)]
    i += 5 * run
    x, y = level(boot[i % 10], -20), level(highpass(deck[i % 8], 70), -27)
    a, b = abs(x).argmax() / RATE, abs(y).argmax() / RATE
    board = mix((x, max(0, b - a)), (y, max(0, a - b)))
    return (.97, lambda x: bell(x, 1800, 3), -7, board) if run else (.92, None, -9, board)


def metal(run, i, rng):
    foot = [load("footstep-metal-421134"), load("footstep-metal-crouch-421147")]
    foot.append(mix((level(foot[0], -20), 0), (level(pitch(foot[1], .85), -24), 0)))
    plate = loads("kenney-impact-impact-metal-light-00{}", range(5)) + loads("kenney-impact-impact-plate-medium-00{}", range(5))
    i += 2 * run
    x = level(highpass(foot[i % 3], 60), -20)
    y = level(decay(pitch(plate[(i * 3 + 5 * run) % 10], rng.uniform(.5, .62)), .45), -27 if run else -30)
    return rng.uniform(.88, 1.04), None, -8 if run else -9, mix((x, 0), (y, abs(x).argmax() / RATE))


def gravel(run, i, rng):
    takes = cuts("walking-fast-on-stones-249922", 16, .34, .22, .5)
    return ((.9 if run else .8), lambda x: bell(lowpass(x, 11000 if run else 9000, 1), 900, 4), -7 if run else -8,
            takes[i % 8 + 8 * run])


def grit():
    return loads("terrain-sand-left-{}", (1, 2, 3)) + loads("terrain-sand-right-{}", (1, 2, 3))


def sand(run, i, rng):
    stones = cuts("walking-fast-on-stones-249922", 16, .34, .22, .5)
    i += 8 * run
    x, y = level(grit()[i % 6], -20), level(pitch(grit()[(i * 5 + 2) % 6], .8), -24)
    z = level(lowpass(stones[(i * 3 + 1) % 16], 5000), -31)
    return (.88 if run else .82), lambda x: bell(lowpass(x, 7500, 1), 500, 4), -6, mix((x, 0), (y, .01), (z, .01))


def dirt(run, i, rng):
    turf = loads("kenney-impact-footstep-grass-00{}", (0, 1, 2, 4))
    stones = cuts("walking-fast-on-stones-249922", 16, .34, .22, .5)
    i += 8 * run
    x = level(fade(attack(lowpass(turf[i % 4], 6000), .05)[:frames(.34)], .004, .1), -20)
    y = level(lowpass(pitch(stones[(i * 5 + 2) % 16], .85), 6500), -23)
    z = level(decay(pitch(grit()[(i * 5 + i // 4) % 6], 1.1), .4), -26)
    a, b = abs(x).argmax() / RATE, abs(y).argmax() / RATE
    return (1. if run else .9), lambda x: bell(x, 2400, 3), -6, mix((x, max(0, b - a)), (y, max(0, a - b)), (z, .01))


def snow(run, i, rng):
    press = loads("kenney-impact-footstep-snow-00{}", range(5))
    i += 8 * run
    x = level(decay(press[i % 5], .3, .13), -20)
    y = level(decay(pitch(press[(i * 2 + 1 + i // 5) % 5], .74), .35, .13), -22)
    a, b = abs(x).argmax() / RATE, abs(y).argmax() / RATE
    return (.95 if run else .88), lambda x: bell(x, 1600, 3), -8, mix((x, max(0, b - a)), (y, max(0, a - b)))


SURFACES = {"Concrete": concrete, "Wood": wood, "Metal": metal, "Gravel": gravel, "Sand": sand, "Dirt": dirt, "Snow": snow}


def tread(surface, run, i, rng, heavy=1., weight=0.):
    """One shoe on the ground: the recorded step, the weight of a boot under it and a little gear."""
    speed, tone, thump, x = SURFACES[surface](run, i, rng)
    x = pitch(x, speed * heavy * rng.uniform(.96, 1.04))
    if tone:
        x = tone(x)
    x = level(x, -20)
    peak = abs(highpass(x, 200)).argmax()
    x = fade(x[max(0, peak - frames(.028 if run else .07)):], .006, .05)
    if run:
        x = decay(x, .55, .1)
    low = lowpass(pitch(boots()[i % 9], rng.uniform(.85, .95)), 260)
    low *= ratio((-9 if run else -13) + thump + 7 + weight) / abs(low).max()
    at = abs(x[:frames(.12)]).argmax() / RATE
    body = mix((x, .01), (low, max(0, .01 + at - abs(low).argmax() / RATE)),
               (gear(rng, .26 if run else .2, -34 if run else -40, i), .01 + at + rng.uniform(0, .05)))
    return drive(body, 1.6 if run else 1.2)[:frames(.36 if run else .4)]


def step(surface, action, i, rng):
    if action == "Walk":
        return finish(tread(surface, 0, i, rng), -23)
    if action == "Sprint":
        return finish(tread(surface, 1, i, rng), -20)
    if action == "Soft":
        # The foot is put down slowly, so the hard first contact is gone.
        x = lowpass(tread(surface, 0, i + 2, rng, .92, -8), 3200, 1)
        return finish(fade(drive(x / abs(x).max(), 1.8), .02, .08), -33)
    if action == "Stop":
        slide = loads("terrain-stone-left-{}", (1, 2, 3)) if surface in ("Concrete", "Wood", "Metal") else \
            loads("terrain-sand-right-{}", (1, 2, 3))
        first, second = tread(surface, 0, i, rng, .95, 2), tread(surface, 0, i + 4, rng)
        return finish(mix((first, 0), (level(highpass(pitch(slide[i], .9), 400), -31), .05),
                          (second * ratio(-5), .14), (gear(rng, .3, -33), .08)), -24, release=.08)
    if action == "Jump":
        push = pitch(load("equipment-boots-leather-jump-01"), (1., .88, 1.12)[i])
        return finish(mix((tread(surface, 1, i + 5, rng, .95, 2), 0), (level(highpass(push, 200), -29), .01),
                          (gear(rng, .34, -30), .03)), -23, release=.1)
    left, right = tread(surface, 1, i, rng, .84, 7), tread(surface, 1, i + 3, rng, .9, 5)
    return finish(drive(mix((left, 0), (right * ratio(-2), rng.uniform(.028, .05)), (gear(rng, .4, -27, i), .04),
                            (gear(rng, .3, -31), .12)), 1.3), -19.5, release=.1)


def shift(i, rng):
    return finish(mix((gear(rng, .3, -20, i), 0), (gear(rng, .28, -24, i + 3), .06)), -30, release=.08)


def crouch(i, rng):
    foot = highpass(boots()[i], 90)
    return finish(mix((level(rustle(i, .5), -20), 0), (level(foot, -26), .16), (gear(rng, .3, -23), .1)), -29, release=.1)


def prone(i, rng):
    soft = loads("kenney-impact-impact-soft-heavy-00{}", range(4))
    dust = loads("terrain-sand-left-{}", (1, 2, 3))
    return finish(mix((level(highpass(rustle(i, .9), 110), -22), 0), (level(decay(lowpass(soft[i], 1500), .35), -20), .24),
                      (level(decay(lowpass(soft[(i + 1) % 4], 900), .35), -24), .36), (level(dust[i % 3], -27), .3),
                      (gear(rng, .4, -23, i), .22)), -27, release=.15)


def rise(i, rng):
    return finish(mix((level(pitch(rustle(i + 2, .5), 1.12), -20), 0), (gear(rng, .34, -22, i + 1), .08),
                      (level(highpass(boots()[i + 4], 120), -29), .2)), -30, release=.1)


def crawl(i, rng):
    slide = loads("terrain-sand-left-{}", (1, 2, 3)) + loads("terrain-sand-right-{}", (1, 2, 3))
    knee = loads("kenney-impact-impact-soft-medium-00{}", range(5))
    return finish(mix((level(fade(highpass(rustle(i, .42), 110), .05, .12), -20), 0), (level(lowpass(pitch(slide[i], .8), 5000), -22), .05),
                      (level(lowpass(knee[i % 5], 1200), -23), .12), (gear(rng, .25, -26), .15)), -32, release=.12)


def rung(i, rng):
    foot = [load("footstep-metal-421134"), load("footstep-metal-crouch-421147")][i % 2]
    bar = loads("kenney-impact-impact-metal-medium-00{}", range(5)) + loads("hardware-metal-hit-0{}", (1, 3, 5))
    x = attack(pitch(bar[i], rng.uniform(.6, .75)))
    return finish(mix((level(highpass(pitch(foot, rng.uniform(1.05, 1.2)), 90), -20), 0), (level(decay(x, .4), -23), .012),
                      (level(highpass(boots()[i], 300), -26), .005), (gear(rng, .25, -31), .08)), -24, release=.08)


def mount(i, rng):
    hand = loads("kenney-impact-impact-soft-medium-00{}", (0, 2, 4))
    return finish(mix((level(hand[i], -24), 0), (rung(i + 3, rng) * ratio(3), .06), (rung(i + 5, rng), .24),
                      (gear(rng, .35, -27), .1)), -24, release=.1)


def grab(i, rng):
    hand = loads("kenney-impact-impact-punch-medium-00{}", range(4))
    scrape = [load("terrain-stone-left-1"), load("terrain-stone-right-1"), load("terrain-stone-left-3"), load("terrain-stone-right-2")]
    return finish(mix((level(highpass(attack(pitch(hand[i], 1.15)), 120), -22), 0), (level(highpass(scrape[i], 500), -28), .03),
                      (gear(rng, .35, -25, i), .06)), -25, release=.1)


def over(i, rng):
    return finish(mix((level(highpass(rustle(i, .6), 110), -21), 0), (level(highpass(boots()[i + 3], 100), -24), .24), (gear(rng, .4, -23, i), .05)),
                  -26, release=.12)


def hit(i, rng):
    """A bullet in a vest: a dull smack and cloth, no blood and no voice."""
    fist = loads("kenney-impact-impact-punch-heavy-00{}", range(4)) + loads("kenney-impact-impact-punch-medium-00{}", (0, 2))
    slap = loads("break-hit-0{}", (3, 5, 9))
    return finish(drive(mix((level(decay(attack(pitch(fist[i], rng.uniform(.95, 1.15))), .22), -15), 0),
                            (level(decay(highpass(attack(pitch(slap[i % 3], 1.2)), 900), .06), -20), 0),
                            (gear(rng, .2, -28), .015)), 1.6)[:frames(.3)], -19, release=.1)


def fall(i, rng):
    soft = loads("kenney-impact-impact-soft-heavy-00{}", range(5))
    metal = loads("break-metal-falling-0{}", (2, 3, 4, 5)) + [load("hardware-metal-falling-02", 0, .6)]
    second = rng.uniform(.15, .22)
    return finish(drive(mix((level(decay(pitch(soft[i], .85), .3), -17), 0), (level(boots()[i], -24), .02),
                            (level(decay(pitch(soft[(i + 2) % 5], .95), .3), -20), second), (level(highpass(rustle(i, .7), 110), -25), .02),
                            (gear(rng, .4, -25, i), second), (level(highpass(metal[i], 800), -33), second + .03)), 1.4),
                  -20, release=.2)


def swing(i, rng):
    """An arm and a short blade through the air. The sleeve and pouches follow."""
    arm = glide(load(f"swishes-swish-{(7, 9, 3, 4)[i]}"), .75, .5, .1)
    return finish(mix((level(highpass(arm, 250), -18), 0), (gear(rng, .28, -27, i), .02)), -28, release=.1)


def hard_land(i, rng):
    soft = loads("kenney-impact-impact-soft-heavy-00{}", (1, 3, 4))
    return finish(drive(mix((level(decay(pitch(soft[i], .8), .3), -18), 0), (level(pitch(load("equipment-boots-leather-jump-01"), (.8, .9, 1.)[i]), -23), 0), (gear(rng, .4, -22, i), .05)), 1.4),
                  -21, release=.15)


CUES = {f"{surface}.{action}": (count, lambda i, rng, s=surface, a=action: step(s, a, i, rng))
        for surface in SURFACES for action, count in STEPS.items()}
CUES |= {"Gear.Shift": (6, shift), "Stance.Crouch": (4, crouch), "Stance.Prone": (4, prone), "Stance.Rise": (4, rise),
         "Stance.Crawl": (6, crawl), "Ladder.Rung": (8, rung), "Ladder.Mount": (3, mount), "Climb.Grab": (4, grab),
         "Climb.Over": (4, over), "Body.Hit": (6, hit), "Body.Fall": (5, fall), "Body.HardLand": (3, hard_land),
         "Melee.Swing": (4, swing)}
