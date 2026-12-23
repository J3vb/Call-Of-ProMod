"""Clips shared by weapons that work the same way. A gun file fills in places and times.

Times run in shares: up to `seat` the old magazine leaves and the new one goes in, the tail after it
closes the bolt and brings the weapon down.
"""

from math import cos, radians, sin

from clip import Clip, chain
from hands import Tip

ZERO = (0, 0, 0), (0, 0, 0)
STILL = (0, 0, 0)
ELBOW = (-.35, -1, -.25)
TILT = (6, 2.5, 2.5), (-24, -2, 3)


def add(a, b, k=1):
    return tuple(x + k * y for x, y in zip(a, b))


def scaled(pose, k):
    return tuple(tuple(k * x for x in part) for part in pose)


# Shots and drawing

def shots(kick, travel, rate=.2, climb=1, opens=True, slide=False, bone="bolt"):
    """Fire and FireLast. `kick` weighs the push of the shot, `travel` is the way of the bolt."""
    back = min(.033, rate / 3)
    open_ = (travel, 0, 0), STILL
    out = []
    for name, seconds in (("Fire", .3 if slide else .2), ("FireLast", .3 if slide else .25)):
        clip = Clip(name, seconds, fps=60)
        if slide:
            clip.gun((0, *ZERO), (.033, *scaled(((-2.6, .1, 1), (1.2, -7, -1)), kick)), (.083, *scaled(((-2, .1, 1.5), (-.8, -8.5, -.6)), kick)),
                     (.2, *scaled(((-.1, 0, -.1), (.2, .9, .2)), kick)), (seconds, *ZERO))
        else:
            clip.gun((0, *ZERO), (.033, *scaled(((-1.5, .05, .12), (.5, -.9 * climb, -.25)), kick)),
                     (.09, *scaled(((-.5, 0, .05), (-.25, -.35 * climb, .1)), kick)), (seconds, *ZERO))
        if travel:
            stays = name == "FireLast" and opens
            keys = [(0, *ZERO, "go"), (back, *open_)]
            clip.part(bone, *keys, *([] if stays else [(max(back * 2, .067), *ZERO, "hit")]))
        out.append(clip)
    return out


def draw(seconds=.4667, pistol=False):
    k = seconds / (.4 if pistol else .4667)
    if pistol:
        return Clip("Draw", seconds).gun(
            (0, (-10, -4, -20), (-15, 48, 10)), (.2 * k, (-1, -.3, -1.6), (-3, 3, 2)), (.29 * k, (.4, 0, .5), (.6, -2.2, -.3)),
            (seconds, *ZERO)).hand(
            "l", (0, "gun", (1, 7, -9), (.1, -.9, -.1), (.1, -.2, .95)), (.13 * k, "gun", (.5, 5, -6.5), (.1, -.9, .1), (0, -.1, 1)),
            (.27 * k, "hold")).fingers("l", (0, "open"), (.14 * k, "open"), (.27 * k, "hold"))
    return Clip("Draw", seconds).gun(
        (0, (-7, -4, -30), (-22, 32, 16)), (.25 * k, (-.5, -.4, -2.5), (-4, 1, 2.5)), (.34 * k, (.3, .1, .6), (1, -1.3, -.4)),
        (seconds, *ZERO))


# Magazines

class Magazine:
    """How a box magazine leaves the gun and where the hand takes it.

    `grab` is the palm on the left of the magazine. `free` is the pose, from its rest, where it is
    clear of the well: `pull` straight down along the well, or `rock` around the front lug.
    """

    def __init__(self, grab, fingers=(.97, 0, .22), facing=(.12, -1, .08), pull=(.9, .1, -7), rock=0, pivot=None):
        self.palm = "magazine", grab, fingers, facing
        self.near = "magazine", add(grab, (1.1, 5.1, -2.3)), (.93, -.1, .3), (.1, -1, .15)
        self.rock, self.pivot = rock, pivot
        self.free = (tuple(k * .12 for k in pull) if rock else pull), (0, -rock or -4, 0)
        self.clear = add(pull, (-.5, 4.4, -10)), (5, 7 - rock * .5, 6)
        self.drop = add(pull, (-1.9, 4.9, -12)), (4, 6 - rock * .5, 6)

    def move(self, clip, s):
        """Out and in again, seated at s."""
        k = min(1.12, s / 1.36)
        pouch = (-14, 14, -44), (18, 32, 10)
        near = (add(self.clear[0], self.free[0], -.0)), self.clear[1]
        ready = (add(self.free[0], (.2, .15, -1.4 if not self.rock else -.9)), add(self.free[1], (1, 1, 0)))
        keys = [(0, *ZERO), (.36 * k, *ZERO, "go"), (.48 * k, *self.free), (.62 * k, *self.drop), (.82 * k, *pouch),
                (s - .50 * k, *pouch), (s - .27 * k, *near), (s - .13 * k, *ready), (s - .07 * k, *self.free), (s, *ZERO, "hit")]
        return clip.part("magazine", *keys, pivot=self.pivot).jolt(.37 * k, (0, 0, -.35), (1.2, .5, 0)).jolt(
            s, (0, 0, .7), (-2.2, -1.6, .4)).event("magazine out", .37 * k).event("magazine in", s)


LIFTED = (4.5, 5.1, 7.8), (41, -24, 13)


def lift(s, up=LIFTED):
    """The gun comes up and rolls its magazine to the free hand. Small moves keep it alive."""
    k = min(1.12, s / 1.36)
    p, a = up
    return [(0, *ZERO), (.14 * k, (1, 1.2, 1.2), (.3 * a[0], .12 * a[1], .3 * a[2])),
            (.34 * k, add(p, (-.1, -.1, -.2)), add(a, (-2, 0, 1))), (.42 * k, add(p, (-.1, .1, -.8)), add(a, (1, 1, 1))),
            (.58 * k, add(p, (.2, -.2, .5)), add(a, (-2, -2, 0))), (.92 * k, add(p, (-.1, 0, .2)), add(a, (2, -1, -1))),
            (s - .1 * k, add(p, (0, .1, -.6)), add(a, (4, 1, -.5))), (s + .05, add(p, (.3, -.1, 1.1)), add(a, (2, -2, 0)))]


def settle(end, tail):
    """The last part of every reload: down, a little too far, and still."""
    return [(end - .37 * tail, (1.2, 1.2, 1.8), (11, -5, 4)), (end - .16 * tail, (-.2, 0, -.5), (-1, 1.2, -.3)), (end, *ZERO)]


def change(name, seconds, seat, mag, up=LIFTED):
    """Magazine change with a round in the chamber."""
    s, tail = seat, min(seconds - seat, .95)
    k = min(1.12, s / 1.36)
    after = [(seconds - .75 * tail, add(up[0], (-.3, -.6, -.4)), add(up[1], (-3, 3, -1)))] if seconds - .75 * tail > s + .1 else []
    return mag.move(Clip(name, seconds), s).gun(*lift(s, up), *after, *settle(seconds, tail)).hand(
        "l", (0, "hold"), (.17 * k, *mag.near), (.30 * k, *mag.palm), (s + .07, *mag.palm), (s + .2, *mag.near), (seconds - .25 * tail, "hold"),
    ).fingers("l", (0, "hold"), (.12 * k, "open"), (.24 * k, "open"), (.34 * k, "magazine"), (s + .06, "magazine"),
              (s + .16, "open"), (seconds - .46 * tail, "open"), (seconds - .25 * tail, "hold"))


def _opening(clip, mag, s, rest):
    k = min(1.12, s / 1.36)
    return [(0, "hold"), (.17 * k, *mag.near), (.30 * k, *mag.palm), (s + .07, *mag.palm), *rest], [
        (0, "hold"), (.12 * k, "open"), (.24 * k, "open"), (.34 * k, "magazine"), (s + .06, "magazine")]


def catch(seconds, seat, mag, button, travel, up=LIFTED):
    """Empty: a bolt catch on the left of the receiver, pushed with the heel of the hand."""
    s, u = seat, min(1.25, (seconds - seat) / 1.007)
    place = "gun", button, (.9, 0, .5), (.1, -1, -.15)
    before = "gun", add(button, (.6, 4.6, -3.1)), (.92, -.1, .45), (.1, -1, 0)
    clip = mag.move(Clip("ReloadEmpty", seconds), s)
    hand, fingers = _opening(clip, mag, s, [(s + .2 * u, *before), (s + .31 * u, *place, "hit"), (s + .37 * u, *place),
                                            (s + .5 * u, *before), (seconds - .167 * u, "hold")])
    back = (travel, 0, 0), STILL
    return clip.gun(
        *lift(s, up), (s + .2 * u, *up), (s + .36 * u, add(up[0], (-.1, -.3, 0)), add(up[1], (-4, 2, -2))),
        (s + .44 * u, add(up[0], (-.3, -.6, -.4)), add(up[1], (-7, 3, -3.5))), *settle(seconds, .9 * u)[0:]).hand("l", *hand).fingers(
        "l", *fingers, (s + .18 * u, "flat"), (s + .4 * u, "flat"), (s + .55 * u, "open"), (s + .7 * u, "open"), (seconds - .167 * u, "hold"),
    ).part("bolt", (0, *back), (s + .32 * u, *back, "go"), (s + .37 * u, *ZERO, "hit")).jolt(
        s + .31 * u, (0, -.5, 0), (2, 0, -1.4)).event("bolt closes", s + .37 * u)


def right_handle(seconds, seat, mag, knob, travel, opens=False, up=LIFTED, tilt=TILT):
    """Empty: a handle on the right. The left hand takes the gun back, the right hand pulls and lets go."""
    s, u = seat, (seconds - seat)
    at = lambda share: s + share * u
    grip = "bolt", Tip(*knob, "bolt"), (.9, .3, -.25), (-.15, .85, .5)
    reach = "bolt", Tip(*add(knob, (-2.1, -3.3, -.8)), "bolt"), (.9, .25, -.2), (-.1, .9, .4)
    away = "gun", Tip(*add(knob, (travel - 3, -4.5, .3)), "bolt"), (.9, .25, -.2), (-.1, .9, .4)
    clip = mag.move(Clip("ReloadEmpty", seconds), s)
    hand, fingers = _opening(clip, mag, s, [(at(.12), *mag.near), (at(.29), "hold")])
    back = (travel, 0, 0), STILL
    first = [(0, *back), (at(.49), *back)] if opens else [(0, *ZERO), (at(.49), *ZERO)]
    # A bolt that waits open only needs a short tug.
    pull = [(at(.56), (travel - .8, 0, 0), STILL)] if opens else [(at(.60), *back, "hit"), (at(.63), *back, "go")]
    shut = at(.61) if opens else at(.675)
    if opens:
        grip = ("bolt", Tip(*knob, "bolt"), *grip[2:])
    release = shut - .045 * u
    return clip.gun(
        *lift(s, up), (at(.2), add(scaled((up[0], STILL), .6)[0], (1, 1, 0)), (12, -12, 8)), (at(.42), *tilt),
        (at(.58), add(tilt[0], (-1.3, -.1, .2)), add(tilt[1], (-2, -2.2, -1))), (shut + .03, add(tilt[0], (.8, 0, -.2)), add(tilt[1], (1, 1, 0))),
        (at(.84), (1.2, .6, .4), (-5, 0, .8)), (at(.93), (-.1, 0, -.4), (.8, .9, -.2)), (seconds, *ZERO)).hand("l", *hand).fingers(
        "l", *fingers, (at(.1), "open"), (at(.2), "open"), (at(.29), "hold")).hand(
        "r", (0, "hold"), (at(.28), "hold"), (at(.40), *reach), (at(.47), *grip), (release, *grip), (release + .09, *away), (at(.88), "hold"),
    ).fingers("r", (0, "hold"), (at(.28), "hold"), (at(.36), "open"), (at(.42), "open"), (at(.48), "bolt"), (release, "bolt"),
              (release + .07, "open"), (at(.8), "open"), (at(.88), "hold"),
    ).part("bolt", *first, *pull, (shut, *ZERO, "hit")).jolt(shut, (.5, 0, 0), (0, 1, -.5)).event("bolt open", at(.56 if opens else .60)).event("bolt closes", shut)


def left_handle(seconds, seat, mag, knob, travel, slap=False, fingers=(.45, -.75, .35), facing=(-.62, -.6, 0), up=LIFTED,
                pose=((3, 2, 4.5), (14, -13, 4)), pivot=None, reach=(1.5, 5, 0), handle="bolt"):
    """Empty: a handle that the left hand reaches. With `slap` it locks at the back and a blow sets it free.

    `handle` is its bone, for a handle that stays still while the gun fires.
    """
    s, u = seat, seconds - seat
    at = lambda share: s + share * u
    clip = mag.move(Clip("ReloadEmpty", seconds), s)
    grip = handle, Tip(*knob, "bolt"), fingers, facing
    near = handle, Tip(*add(knob, reach), "bolt"), fingers, facing
    back = (travel, 0, 0), STILL
    lock = (travel, 0, 0), (32, 0, 0)
    if slap:
        spot = add(knob, (travel, 1.2, 0))
        above = "gun", add(spot, (.5, 3.5, 9)), (.45, -.8, .25), (.1, -.35, -.95)
        hit = "gun", add(spot, (0, .4, 2.6)), (.5, -.8, -.1), (.05, -.3, -1)
        after = "gun", add(spot, (0, 5, -4)), (.6, -.7, -.2), (.1, -.7, -.7)
        rest = [(at(.13), *near), (at(.22), *grip), (at(.41), *grip), (at(.52), *above), (at(.55), *above), (at(.60), *hit, "hit"),
                (at(.68), *after), (at(.87), "hold")]
        shapes = [(at(.1), "open"), (at(.16), "open"), (at(.23), "bolt"), (at(.40), "bolt"), (at(.48), "flat"), (at(.66), "flat"),
                  (at(.72), "open"), (at(.78), "open"), (at(.87), "hold")]
        bolt = [(0, *ZERO), (at(.24), *ZERO), (at(.36), *back, "hit"), (at(.40), *lock), (at(.595), *lock, "go"), (at(.63), *ZERO, "hit")]
        shut = at(.63)
        track = [(at(.12), *pose), (at(.36), add(pose[0], (-1.4, .2, .3)), add(pose[1], (1, -2, 1.5))), (at(.54), add(pose[0], (0, .2, .8)), add(pose[1], (-2, 0, 0))),
                 (at(.62), add(pose[0], (0, 0, -.9)), add(pose[1], (4, 2.5, -1)))]
    else:
        away = "gun", Tip(*add(knob, (travel - 2.5, 4, .6)), "bolt"), fingers, facing
        rest = [(at(.16), *near), (at(.30), *grip), (at(.50), *grip), (at(.60), *away), (at(.84), "hold")]
        shapes = [(at(.12), "open"), (at(.22), "open"), (at(.31), "bolt"), (at(.49), "bolt"), (at(.58), "open"), (at(.72), "open"),
                  (at(.84), "hold")]
        bolt = [(0, *ZERO), (at(.32), *ZERO), (at(.47), *back, "hit"), (at(.50), *back, "go"), (at(.545), *ZERO, "hit")]
        shut = at(.545)
        track = [(at(.18), *pose), (at(.47), add(pose[0], (-1.5, .1, .3)), add(pose[1], (1, -2, 1.5))),
                 (at(.57), add(pose[0], (.8, 0, -.2)), add(pose[1], (0, 1, -.5)))]
    hand, shape = _opening(clip, mag, s, rest)
    return clip.gun(*lift(s, up), *track, (at(.84), *scaled(pose, .25)), (at(.93), (-.1, 0, -.4), (-.8, .9, -.2)), (seconds, *ZERO)).hand(
        "l", *hand).fingers("l", *shape, *shapes).part("bolt", *[(t, move, STILL, *word) for t, move, _, *word in bolt]).part(handle, *bolt, pivot=pivot).jolt(shut, (.5, 0, -.2), (0, 1, .5)).event("bolt open", at(.36 if slap else .47)).event("bolt closes", shut)


# Pistols

def pistol(seconds, empty, seat, travel, kick, foot=(-3.4, 1.9, -8.6), slope=.165):
    """Sidearms with the magazine in the grip and a slide that stays open."""
    s, k = seat, seat / 1.3
    open_ = (travel, 0, 0), STILL
    grab = "magazine", foot, (.86, -.45, .1), (.1, -.62, .78)
    pouch = (-12, 13, -34), (20, 25, 10)
    along = lambda d, side=0: (-slope * d, side, -.986 * d)

    def swap(clip):
        return clip.part(
            "magazine", (0, *ZERO), (.30 * k, *ZERO), (.42 * k, along(4), STILL), (.60 * k, (-7, -1, -40), (10, 30, 0), "hit"), (.62 * k, *pouch),
            (s - .52 * k, *pouch), (s - .24 * k, along(16, 3), (4, 8, 4)), (s - .12 * k, along(8.2, .2), (0, 1, 0)), (s - .06 * k, along(6.5), STILL),
            (s, *ZERO, "hit"),
        ).show("magazine", (0, .60 * k), (s - .5 * k, 9)).hand(
            "l", (0, "hold"), (.16 * k, "gun", (-3, 9, -13), (.75, -.5, .3), (.1, -.7, .7)),
            (.36 * k, "gun", (-13, 14, -30), (.75, -.4, .3), (.1, -.8, .6)), (s - .52 * k, *grab), (s + .06, *grab),
            (s + .15, "gun", (-1, 5.5, -9), (.8, -.55, .2), (.1, -.7, .7)), (s + .36, "hold"),
        ).fingers("l", (0, "hold"), (.1 * k, "open"), (.4 * k, "open"), (s - .5 * k, "magazine"), (s + .05, "magazine"), (s + .13, "open"),
                  (s + .24, "open"), (s + .36, "hold"),
        ).jolt(.31 * k, (0, 0, .25), (0, -1.4, 0)).jolt(s, (0, 0, 1), (-1.5, -3, .5)).event("magazine out", .31 * k).event("magazine in", s)

    raised = [(0, *ZERO), (.12 * k, (-.5, .6, 1), (6, -3, 2)), (.28 * k, (1, 6, 10), (42, -33, 20)), (.34 * k, (1, 6, 10.5), (44, -36, 20)),
              (.7 * k, (.6, 6.4, 9.8), (49, -32, 21)), (s - .1 * k, (.8, 6.4, 9), (50, -31, 21)), (s + .05, (1.2, 6, 11), (47, -36, 20))]
    down = [((.1, .3, .2), (1, -1, .6)), ((0, 0, -.4), (-.6, 1.2, -.2))]
    fast, slow = (seconds - s) / .667, (empty - s) / .8
    reload = swap(Clip("Reload", seconds)).gun(
        *raised, (s + .2 * fast, (.8, 5, 8.6), (36, -27, 16)), (s + .44 * fast, *down[0]), (s + .54 * fast, *down[1]), (seconds, *ZERO))
    shut = s + .35 * slow
    last = swap(Clip("ReloadEmpty", empty)).gun(
        *raised, (s + .22 * slow, (.8, 5, 8.8), (36, -27, 16)), (s + .34 * slow, (.6, 3.6, 6.4), (23, -18, 11)), (s + .58 * slow, *down[0]),
        (s + .68 * slow, *down[1]), (empty, *ZERO)).part(
        "bolt", (0, *open_), (shut - .05, *open_, "go"), (shut, *ZERO, "hit")).jolt(shut, (.9, 0, -.2), (0, 2.6, 0)).event("slide closes", shut)
    return [Clip("Hold", 1 / 30), *shots(kick, travel, slide=True), reload, last, draw(.4, True)]


def rifle(seconds, seat, mag, last, kick=1, travel=-6, rate=.09, opens=False, up=LIFTED, pull=.4667):
    """The full set of a weapon with a box magazine. `last` is its ReloadEmpty."""
    return [Clip("Hold", 1 / 30), *shots(kick, travel, rate, opens=opens), change("Reload", seconds, seat, mag, up), last, draw(pull)]


# Bolt rifles that load round by round

UP = (0, 0, 0), (-68, 0, 0)
AWAY = (-9, -15, -13), (-8, 10, 12)


def bolt_rifle(knob, port, throw=9.2, cycle=1.05, each=.4333, opening=1.1333, closing=.7667, bring=5):
    """`knob` is the point between the fingers on the bolt handle, `port` the middle of the round in the magazine.

    `bring` pulls the gun closer, so the left hand keeps its place.
    """
    back = (-throw, 0, 0), (-68, 0, 0)
    grip = "bolt", Tip(*knob, "bolt"), (.9, .3, -.25), (-.15, .85, .5)
    reach = "bolt", Tip(*add(knob, (-2.1, -3.3, -.8)), "bolt"), (.9, .25, -.2), (-.1, .9, .4)
    x = port[0]
    # A cartridge lies hidden in the magazine at rest. These are places from there.
    chamber = (0, -.2, 7.4 - port[2]), STILL
    side = (0, -2.6, port[2]), (-12, 0, 8)
    held = "round", Tip(x, -.3, port[2]), (.85, .3, -.42), (.1, .72, -.68)
    push = "gun", (x - 6.2, -5.5, 11), (.85, .3, -.45), (.1, .72, -.68)
    clear = "gun", (x - 8.3, -10, 7), (.88, .3, -.3), (.05, .78, -.62)

    def near(x, y, z):
        return x - bring, y, z

    tilt = near(*TILT[0]), TILT[1]

    def recoil():
        return [(0, *ZERO), (.04, (-4.2, .1, .9), (1.6, -3.4, -.8)), (.12, (-2.2, .1, .9), (-.8, -2.4, .4))]

    fire = Clip("Fire", .4, fps=60).gun(*recoil(), (.28, (.2, 0, -.15), (.2, .4, 0)), (.4, *ZERO))
    turn = Clip("Cycle", cycle).gun(
        *recoil(), (.3, *tilt), (.40, near(5.8, 2.6, 2.9), (-28, -2.4, 3.5)), (.52, near(4.6, 2.4, 2.7), (-25, -4.4, 2)),
        (.67, near(6.8, 2.4, 2.3), (-25, -1, 3)), (.76, near(5.8, 2.2, 1.7), (-20, -1.5, 2.6)), (.93, (.2, .3, -.3), (-1, .9, .4)), (cycle, *ZERO),
    ).part("bolt", (0, *ZERO), (.31, *ZERO), (.40, *UP), (.42, *UP), (.52, *back, "hit"), (.56, *back), (.68, *UP, "hit"),
           (.70, *UP), (.78, *ZERO, "hit"),
    ).part("round", (0, *ZERO), (.42, *chamber), (.52, (-6, -.6, 2.9), (0, 0, 0), "go"), (.60, (-9, -11, 9), (20, -120, 60)),
           (.72, (-13, -24, 2), (40, -330, 100)), (.74, *ZERO)).show("round", (.41, .72),
    ).jolt(.52, (-.6, 0, 0), (0, -.8, .5)).jolt(.68, (.5, 0, 0), (0, .8, -.4)).hand(
        "r", (0, "hold"), (.06, "hold"), (.2, *reach), (.3, *grip), (.79, *grip), (.86, *reach), (1.0, "hold"),
    ).fingers("r", (0, "hold"), (.06, "hold"), (.16, "open"), (.22, "open"), (.31, "bolt"), (.79, "bolt"), (.86, "open"),
              (.9, "open"), (1.0, "hold")).event("bolt open", .52).event("bolt closed", .78)

    # The opening brings the first round.
    ready = near(6, 3.6, 4.4), (-36, -4.9, 4)
    start = Clip("ReloadStart", opening).gun(
        (0, *ZERO), (.24, *tilt), (.36, near(5.8, 2.6, 3.1), (-28, -2.4, 3.5)), (.48, near(4.6, 2.6, 3.4), (-29, -4.4, 2.5)),
        (.8, near(6, 3.6, 4.6), (-36, -5, 4)), (.97, near(6, 3.6, 3.9), (-37, -4.2, 4)), (opening, *ready),
    ).part("bolt", (0, *ZERO), (.25, *ZERO), (.35, *UP), (.37, *UP), (.48, *back, "hit"),
    ).part("round", (0, *AWAY), (.62, *AWAY), (.82, *side), (.88, *chamber), (.96, *ZERO, "hit"),
    ).show("round", (.6, opening)).jolt(.48, (-.6, 0, 0), (0, -.8, .5)).jolt(.95, (0, 0, -.3), (.8, .5, 0)).hand(
        "r", (0, "hold"), (.14, *reach), (.24, *grip), (.49, *grip), (.62, *held), (.88, *held), (.95, *push), (opening, *clear),
    ).fingers("r", (0, "hold"), (.12, "open"), (.17, "open"), (.25, "bolt"), (.49, "bolt"), (.6, "pinch"), (1.0, "pinch"),
              (opening, "open")).pole("r", (0, None), (.25, None), (.6, ELBOW), (opening, ELBOW)).event("bolt open", .48).event("round in", .96)

    one = Clip("ReloadRound", each).gun(
        (0, *ready), (.13, near(6.2, 3.6, 4.8), (-35, -5.5, 4)), (.27, near(6, 3.6, 3.9), (-37, -4.2, 4)), (each, *ready),
    ).part("bolt", (0, *back)).part("round", (0, *AWAY), (.07, *AWAY), (.18, *side), (.22, *chamber), (.28, *ZERO, "hit"),
    ).show("round", (.05, each)).jolt(.27, (0, 0, -.3), (.8, .5, 0)).hand(
        "r", (0, *clear), (.075, *held), (.22, *held), (.28, *push), (each, *clear),
    ).fingers("r", (0, "open"), (.07, "pinch"), (.3, "pinch"), (each, "open")).pole("r", (0, ELBOW)).event("round in", .27)

    end = Clip("ReloadEnd", closing).gun(
        (0, *ready), (.14, near(5.6, 3, 3.4), (-30, -4, 3.5)), (.30, near(6.8, 2.6, 2.5), (-26, -1, 3)), (.40, near(5.8, 2.3, 1.8), (-20, -1.5, 2.6)),
        (.62, (.2, .3, -.3), (-1, .9, .4)), (closing, *ZERO),
    ).part("bolt", (0, *back), (.17, *back), (.30, *UP, "hit"), (.32, *UP), (.41, *ZERO, "hit"),
    ).jolt(.30, (.5, 0, 0), (0, .8, -.4)).hand(
        "r", (0, *clear), (.15, *grip), (.42, *grip), (.5, *reach), (.68, "hold"),
    ).fingers("r", (0, "open"), (.06, "open"), (.15, "bolt"), (.42, "bolt"), (.5, "open"), (.56, "open"), (.68, "hold")).pole(
        "r", (0, ELBOW), (.15, ELBOW), (.5, None), (closing, None)).event("bolt closed", .41)
    return [Clip("Hold", 1 / 30), fire, turn, start, one, end, chain("Reload", start, one, one, end), draw()]


# Shotguns

def shells(port, slide=6.4, pump=0, each=.5667, opening=1, closing=.7667, cycle=.75, away=0):
    """`port` is the middle of a shell inside the tube. The left hand feeds it from below, `slide` behind that.

    `pump` is the way of the fore end, `away` how much farther from the eye the gun is held.
    """
    def far(x, y, z):
        return x + away, y, z

    ready = far(4, 4.6, 6.6), (47, -13, 9)
    under, gate = ((-slide - .4, .3, -4.4), (0, -8, 0)), ((-slide, 0, .3), (0, -3, 0))
    # Out of sight. The hand fetches every shell here, and the clips of a reload meet here.
    pocket = (-17 - away, 13, -32), (10, 14, 14)
    held = "round", Tip(port[0] - 1.8, .5, port[2] - .9), (.9, -.25, .35), (.25, -.55, .8)
    push = "gun", Tip(port[0] - 4.5, .2, port[2] - 1.6), (.88, -.25, .4), (.25, -.55, .8)

    def feed(clip, t):
        """One shell, in at t."""
        return clip.part("round", (0, *pocket), (max(.01, t - .22), *pocket), (t - .09, *under), (t - .04, *gate), (t + .02, *ZERO, "hit"), (t + .07, *ZERO), (t + .08, *pocket)).part(
            "gate", (0, *ZERO), (t - .09, *ZERO), (t - .045, STILL, (0, -20, 0)), (t + .01, STILL, (0, -20, 0)), (t + .05, *ZERO)).show(
            "round", (max(0, t - .25), t + .03)).jolt(t, (.35, 0, .3), (-1.2, -.7, .3)).event("round in", t)

    back = (-pump, 0, 0), STILL
    kick = [(0, *ZERO), (.04, (-4.4, .1, 1), (1.8, -4.4, -1)), (.13, (-2, .1, .9), (-.6, -2.8, .4))]
    fire = Clip("Fire", .35, fps=60).gun(*kick, (.26, (.2, 0, -.15), (.2, .5, 0)), (.35, *ZERO))
    clips = [Clip("Hold", 1 / 30), fire]
    if pump:
        clips.append(Clip("Cycle", cycle).gun(
            *kick, (.25, (-.6, .4, .6), (4, -3, 1.4)), (.38, (-1.7, .5, .8), (6, -4.4, 1.8)), (.52, (.9, .3, .1), (3, .6, .4)),
            (.62, (.1, 0, -.2), (-.5, .7, -.2)), (cycle, *ZERO)).part(
            "pump", (0, *ZERO), (.21, *ZERO, "go"), (.36, *back, "hit"), (.39, *back, "go"), (.52, *ZERO, "hit")).part(
            "bolt", (0, *ZERO), (.21, *ZERO, "go"), (.36, *back, "hit"), (.39, *back, "go"), (.52, *ZERO, "hit")).jolt(
            .36, (-.4, 0, 0), (0, -.8, .4)).jolt(.52, (.5, 0, 0), (0, .9, -.4)).hand("l", (0, "hold", "pump")).event("pump back", .36).event("pump forward", .52))
    else:
        fire.part("bolt", (0, *ZERO, "go"), (.033, (-6, 0, 0), STILL), (.083, *ZERO, "hit"))

    start = feed(Clip("ReloadStart", opening), .6).gun(
        (0, *ZERO), (.12, (.6, .9, .8), (12, -2, 2)), (.32, far(4, 4.4, 6.6), (45, -14, 9)), (.5, far(4.1, 4.6, 6.3), (48, -12, 9)),
        (.64, far(4.3, 4.6, 7.2), (46, -14, 9)), (opening, *ready)).hand(
        "l", (0, "hold"), (.12, "gun", (port[0] + 1, 8, port[2] - 7), (.8, -.35, .5), (.25, -.55, .8)), (.37, *held), (.53, *held), (.63, *push), (.69, *push), (opening, *held),
    ).fingers("l", (0, "hold"), (.1, "open"), (.24, "open"), (.36, "pinch"), (.66, "pinch"), (.78, "open"), (opening - .06, "open"), (opening, "pinch"))
    one = feed(Clip("ReloadRound", each), .25).gun(
        (0, *ready), (.14, far(3.9, 4.6, 6.3), (48, -12, 9)), (.28, far(4.3, 4.6, 7.1), (46, -14.4, 9)), (each, *ready)).hand(
        "l", (0, *held), (.05, *held), (.18, *held), (.28, *push), (.34, *push), (each, *held)).fingers(
        "l", (0, "pinch"), (.3, "pinch"), (.4, "open"), (each - .06, "open"), (each, "pinch"))
    end = Clip("ReloadEnd", closing).part("round", (0, *pocket)).show("round", (9, 9))
    if pump:
        end.gun((0, *ready), (.24, (1.2, 1.4, 2.2), (14, -7, 4)), (.40, (-.8, .8, 1.4), (7, -5.5, 2)), (.54, (.9, .3, .1), (3, .4, .4)),
                (.65, (.1, 0, -.3), (-.6, .8, -.2)), (closing, *ZERO)).part(
            "pump", (0, *ZERO), (.27, *ZERO, "go"), (.40, *back, "hit"), (.43, *back, "go"), (.54, *ZERO, "hit")).part(
            "bolt", (0, *ZERO), (.27, *ZERO, "go"), (.40, *back, "hit"), (.43, *back, "go"), (.54, *ZERO, "hit")).jolt(
            .54, (.5, 0, 0), (0, .9, -.4)).hand("l", (0, *held), (.24, "hold", "pump"), (closing, "hold", "pump")).fingers(
            "l", (0, "pinch"), (.1, "open"), (.15, "open"), (.24, "hold")).event("pump back", .40).event("pump forward", .54)
    else:
        end.gun((0, *ready), (closing * .62, (.4, .5, .5), (4, -1, .8)), (closing * .84, (-.1, 0, -.3), (-.6, .8, -.2)), (closing, *ZERO)).hand(
            "l", (0, *held), (closing * .8, "hold")).fingers("l", (0, "pinch"), (closing * .3, "open"), (closing * .5, "open"), (closing * .8, "hold"))
    return [*clips, start, one, end, chain("Reload", start, one, one, end), draw()]


# Belt-fed guns

def belted(seconds, empty, mag, hinge, length, knob, travel, kick=1.5, rate=.09, swing=74, bring=0, away=(0, 0, 0), handle="bolt"):
    """The cover opens at `hinge`, its free end lies `length` behind. Box out, box in, belt on the tray, cover shut.

    `bring` pulls the gun closer when the cover is out of reach, `away` moves it while the box is changed.
    `handle` is the bone of the handle.
    """
    show, work = ((2 - bring, 3.4, 2.6), (15, 3, 8)), (add((3.6, 5, 7), away), (31, -13, 12))
    back = (travel, 0, 0), STILL

    def rim(angle, out=0):
        a = radians(angle)
        return add(hinge, (-length * cos(a) - out * sin(a), 1.2, length * sin(a) - out * cos(a)))

    def body(name, total):
        k = min(seconds / 6, 1.1)
        lifting = (.78, -.6, .1), (.2, -.5, -.8)
        push = (.62, -.72, 0), (-.45, -.3, -.85)
        shut = (.65, -.75, -.1), (.05, -.25, -.95)
        tray = add(hinge, (-length * .55, 0, .6))
        clip = Clip(name, total)
        seat = 3.55 * k
        out = [(t * k, *pose) for t, *pose in (
            (0, *ZERO), (1.72, *ZERO, "go"), (1.9, *mag.free), (2.1, *mag.drop), (2.4, (-14, 16, -46), (18, 24, 10)),
            (2.85, (-14, 16, -46), (18, 24, 10)), (3.2, *mag.clear), (3.38, *mag.free), (3.55, *ZERO, "hit"))]
        clip.part("magazine", *out).part("cover", *[(t * k, STILL, (0, a, 0), *w) for t, a, *w in (
            (0, 0), (.66, 0), (1.04, swing + 4), (1.14, swing), (4.42, swing), (4.68, 0, "hit"))])
        # The palm turns over by way of the side of the gun.
        side = "gun", (hinge[0] - length * .4, 8, hinge[2] - 6), (.88, -.3, .35), (.1, -1, .1)
        hand = [(0, "hold"), (.2 * k, *side), (.4 * k, "gun", Tip(*add(rim(0), (-1, 4, 2))), *lifting)]
        hand += [(t * k, "gun", Tip(*rim(a)), *lifting) for t, a in ((.58, 0), (.67, 2), (.85, swing * .5), (1.04, swing))]
        hand += [(1.42 * k, *mag.near), (1.6 * k, *mag.palm), (3.62 * k, *mag.palm), (3.74 * k, *mag.near),
                 (3.92 * k, "gun", add(tray, (0, 3, 3.4)), *shut), (4.02 * k, "gun", add(tray, (0, 1.4, 1.9)), *shut),
                 (4.12 * k, "gun", add(tray, (.6, 0, 2.1)), *shut), (4.30 * k, "gun", add(rim(swing), (3.4, 1, 1)), *push),
                 (4.43 * k, "gun", add(rim(swing), (1.8, .5, .4)), *push), (4.68 * k, "gun", add(rim(0), (2, 0, 1.7)), *shut, "hit"),
                 (4.78 * k, "gun", add(rim(0), (2, 0, 1.8)), *shut), (4.98 * k, *side), (5.2 * k, "hold")]
        clip.hand("l", *hand).fingers(
            "l", (0, "hold"), (.2 * k, "open"), (.45 * k, "open"), (.58 * k, "pinch"), (1.04 * k, "pinch"), (1.2 * k, "open"), (1.5 * k, "open"),
            (1.64 * k, "magazine"), (3.6 * k, "magazine"), (3.72 * k, "open"), (3.9 * k, "flat"), (4.8 * k, "flat"), (4.95 * k, "open"),
            (5.05 * k, "open"), (5.2 * k, "hold"))
        track = [(t * k, *pose) for t, *pose in (
            (0, *ZERO), (.45, *show), (.8, add(show[0], (0, 0, -.4)), add(show[1], (1, 1.5, 0))), (1.04, add(show[0], (-.3, 0, .7)), add(show[1], (-1, -2, 0))),
            (1.55, *work), (1.95, add(work[0], (.2, -.3, .9)), add(work[1], (-3, -2, 0))), (2.6, add(work[0], (-.1, .1, .1)), add(work[1], (2, 0, -1))),
            (3.42, add(work[0], (0, .1, -.7)), add(work[1], (3, 1.5, 0))), (3.6, add(work[0], (.2, 0, .9)), add(work[1], (0, -1.5, 0))),
            (4.0, *show), (4.42, add(show[0], (0, 0, .3)), show[1]), (4.7, add(show[0], (0, -.1, -1)), add(show[1], (3, 2.5, -1))))]
        clip.jolt(1.73 * k, (0, 0, -.4), (1.4, .5, 0)).jolt(seat, (0, 0, .8), (-2.6, -1.6, .4)).jolt(4.68 * k, (0, 0, -.6), (1, 1.5, 0)).event(
            "cover open", 1.04 * k).event("box out", 1.72 * k).event("box in", seat).event("cover shut", 4.68 * k)
        return clip, track, 5.2 * k

    full, track, held = body("Reload", seconds)
    full.gun(*track, (seconds - .42, (.6, .8, .9), (5, -.5, 2)), (seconds - .18, (-.2, 0, -.5), (-1, 1.2, -.3)), (seconds, *ZERO))
    last, track, held = body("ReloadEmpty", empty)
    at = lambda share: held + share * (empty - held)
    grip = handle, Tip(*knob, "bolt"), (.9, .3, -.25), (-.15, .85, .5)
    reach = handle, Tip(*add(knob, (-2.1, -3.3, -.8)), "bolt"), (.9, .25, -.2), (-.1, .9, .4)
    away = "gun", Tip(*add(knob, (-2, -4.5, -.4)), "bolt"), (.9, .25, -.2), (-.1, .9, .4)
    tilt = (-1, 2, 2), (-17, -1, 2)
    last.gun(*track, (at(.18), *tilt), (at(.46), add(tilt[0], (-1.5, 0, .3)), add(tilt[1], (-2, -2.4, 0))), (at(.6), add(tilt[0], (.6, 0, -.1)), tilt[1]),
             (at(.85), (-.1, 0, -.4), (-1, .9, .3)), (empty, *ZERO)).hand(
        "r", (0, "hold"), (at(0), "hold"), (at(.15), *reach), (at(.25), *grip), (at(.58), *grip), (at(.68), *away), (at(.88), "hold")).fingers(
        "r", (0, "hold"), (at(0), "hold"), (at(.1), "open"), (at(.17), "open"), (at(.26), "bolt"), (at(.57), "bolt"), (at(.66), "open"),
        (at(.76), "open"), (at(.88), "hold")).part(
        "bolt", (0, *ZERO), (at(.27), *ZERO), (at(.43), *back, "hit"), (at(.46), *back), (at(.57), *ZERO, "hit")).jolt(
        at(.43), (-.5, 0, 0), (0, -1, .4)).event("bolt open", at(.43)).event("bolt closes", at(.57))
    last.parts[handle] = last.parts["bolt"]
    # The handle of these guns stays still while firing.
    return [Clip("Hold", 1 / 30), *shots(kick, 0, rate), full, last, draw(.6)]
