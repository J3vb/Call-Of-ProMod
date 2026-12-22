"""Shared handling of the older-era guns. A gun file gives the measurements of its model, this file the motion.

Change TEMPO to slow down every one of these guns at once. A gun file can add its own TEMPO per clip, which
multiplies this one. Recoil, lift and shake of all weapons are in style.py.
"""

from clip import Clip, chain
import grips
from hands import Tip

TEMPO = {"Reload": 1.0, "ReloadEmpty": 1.0, "ReloadStart": 1.0, "ReloadRound": 1.0, "ReloadEnd": 1.0, "Draw": 1.0}

ZERO = (0, 0, 0), (0, 0, 0)
# Directions of the right elbow while it works the bolt.
ELBOW = (-.35, -1, -.25)
HIGH = (-.2, -1, .45)


def _paced(clip, factor):
    def row(keys):
        return [(key[0] * factor, *key[1:]) for key in keys]

    for track in [clip.track, *[p[0] for p in clip.parts.values()], *clip.poles.values()]:
        track.times = [t * factor for t in track.times]
    clip.palms = {side: row(keys) for side, keys in clip.palms.items()}
    clip.shapes = {side: row(keys) for side, keys in clip.shapes.items()}
    clip.scales = {bone: [(a * factor, b * factor) for a, b in spans] for bone, spans in clip.scales.items()}
    clip.jolts = [(start * factor, *rest) for start, *rest in clip.jolts]
    clip.events = {name: when * factor for name, when in clip.events.items()}
    clip.seconds *= factor
    return clip


def tune(clips, own=None):
    """Apply the tempo above and that of one gun."""
    for clip in clips:
        if not isinstance(clip, Clip):
            tune([c for c in clip.clips if "tuned" not in vars(c)], own)
            clip.seconds = sum(c.seconds for c in clip.clips)
            continue
        if "tuned" in vars(clip):
            continue
        clip.tuned = True
        factor = TEMPO.get(clip.name, 1) * (own or {}).get(clip.name, 1)
        if factor != 1:
            _paced(clip, factor)
    return clips


def back(cm, turn=0):
    return (-cm, 0, 0), (turn, 0, 0)


def plus(a, b):
    return tuple(p + q for p, q in zip(a, b))


def draw(seconds=.5, bolt=None):
    clip = Clip("Draw", seconds).gun(
        (0, (-7, -4, -30), (-20, 32, 16)), (seconds * .55, (-.5, -.4, -2.5), (-4, 1, 2.5)),
        (seconds * .76, (.3, .1, .6), (1, -1.3, -.4)), (seconds, *ZERO))
    return clip.part("bolt", (0, *bolt)) if bolt else clip


# Bolt-action rifles

class Bolt:
    """A rifle worked by hand. `knob` is the middle of the handle at rest, `turn` and `stroke` its travel.

    `clip` and `round` are the moves that bring the loose parts from the butt to their place over the open magazine.
    `parked` is where the bones of clip and round lie at rest.
    """

    def __init__(self, knob, turn=80, stroke=8.5, cycle=1.0333, kick=1.0, clip=None, round=None, parked=None, tilt=0, facing=(-.15, .85, .5)):
        self.up, self.open = back(0, -turn), back(stroke, -turn)
        self.knob = ("bolt", Tip(*knob, "bolt"), (.9, .3, -.25), facing)
        self.reach = ("bolt", Tip(knob[0] - 2, knob[1] - 3.8, knob[2] - 1.1, "bolt"), (.9, .25, -.2), (-.1, .9, .4))
        self.cycle_time, self.kick, self.tilt = cycle, kick, tilt
        self.clip, self.round, self.parked = clip, round, parked or {}

    SIDE = (5, 2.5, 2.5), (-20, -3, 4)

    def recoil(self):
        k = self.kick
        return [(0, *ZERO), (.04, (-4.4 * k, .1, k), (1.8 * k, -3.8 * k, -.8)), (.13, (-2.2 * k, .1, .9), (-.8, -2.6 * k, .4))]

    def fire(self):
        return Clip("Fire", .4, fps=60).gun(*self.recoil(), (.29, (.2, 0, -.15), (.2, .4, 0)), (.4, *ZERO))

    def cycle(self):
        c, up, open_ = self.cycle_time / 1.0333, self.up, self.open
        clip = Clip("Cycle", 1.0333).gun(
            *self.recoil(), (.29, *self.SIDE), (.39, (4.8, 2.6, 2.9), (-25, -3.4, 4.4)), (.51, (3.6, 2.4, 2.8), (-22, -5.4, 3)),
            (.66, (5.8, 2.4, 2.2), (-22, -2, 4)), (.76, (4.8, 2.2, 1.6), (-17, -2.3, 3.4)), (.93, (.2, .3, -.3), (-1, .9, .4)),
            (1.0333, *ZERO),
        ).part("bolt", (0, *ZERO), (.30, *ZERO), (.39, *up), (.41, *up), (.51, *open_, "hit"), (.55, *open_), (.67, *up, "hit"),
               (.69, *up), (.78, *ZERO, "hit"),
        ).jolt(.51, (-.6, 0, 0), (0, -.9, .5)).jolt(.67, (.5, 0, 0), (0, .8, -.4)).hand(
            "r", (0, "hold"), (.07, "hold"), (.2, *self.reach), (.29, *self.knob), (.79, *self.knob), (.86, *self.reach), (.98, "hold"),
        ).fingers("r", (0, "hold"), (.06, "hold"), (.16, "open"), (.21, "open"), (.30, "bolt"), (.79, "bolt"), (.86, "open"),
                  (.89, "open"), (.98, "hold")).pole(
            "r", (0, None), (.1, None), (.28, ELBOW), (.8, ELBOW), (1.0, None)).event("bolt open", .51).event("bolt closed", .78)
        if self.round:
            x, y, z = self.round
            clip.part("round", (0, (x, y, z), (0, 0, 0)), (.42, (x, y, z), (0, 0, 0)), (.51, (x - 6, y - .6, z + .3), (0, 0, 0), "go"),
                      (.60, (x - 9, y - 11, z + 6), (20, -120, 60)), (.74, (x - 13, y - 25, z - 2), (40, -330, 100)),
                      ).show("round", (.41, .73))
        return _paced(clip, c)

    def strips(self, count=1):
        """Reload with one or more strips of five, pushed down with the thumb."""
        x, y, z = self.clip
        px, py, pz = self.parked["clip"]
        seated = (x, y, z), (0, 0, 0)
        above = (x + .4, y - .6, z + 4.4), (-6, 4, 3)
        away = (x - 11.5, y - 17, z - 19.1), (-10, 14, 20)
        down = (x, y, z - 6.4), (0, 0, 0)
        held = ("clip", Tip(px + 2.9, py, pz + 3.8, "clip"), (.82, .32, -.48), (.12, .7, -.7))
        press = ("rounds", Tip(px + 2.3, py, pz + 5.6, "press"), (.78, .34, -.53), (.2, .62, -.76))
        clear = ("gun", Tip(9, -7, 13), (.86, .3, -.4), (.05, .8, -.6))
        fetch = ("gun", Tip(px + 2.9 + away[0][0], -17, -12, "clip"), (.82, .32, -.48), (.12, .7, -.7))
        step = 1.0
        end = 1.44 + step * (count - 1)
        guns = [(0, *ZERO), (.22, *self.SIDE), (.35, (4.8, 2.8, 3), (-25, -4, 5)), (.48, (3.4, 3.6, 3.6), (-22, -9, 6))]
        strip, stack = [(0, *away)], [(0, *away)]
        palms = [(0, "hold"), (.13, *self.reach), (.23, *self.knob), (.49, *self.knob)]
        shapes = [(0, "hold"), (.12, "open"), (.15, "open"), (.24, "bolt"), (.49, "bolt")]
        clip = Clip("Reload", 2.4 + step * (count - 1))
        strip_seen, stack_seen = [], []
        for i in range(count):
            s = step * i
            guns += [(s + .74, (4, 5, 4), (-13, -13, 9)), (s + .98, (4, 5, 4.4), (-12, -14, 9)), (s + 1.08, (4, 5, 3.3), (-13, -11.5, 9)),
                     (s + 1.32, (4, 5, 2.7), (-14, -9.5, 9))]
            palms += [(s + .63, *held), (s + 1.0, *held), (s + 1.09, *press), (s + 1.33, *press)]
            shapes += [(s + .62, "clip"), (s + 1.01, "clip"), (s + 1.08, "press"), (s + 1.34, "press")]
            strip += [(s + .62, *away), (s + .86, *above), (s + .99, *seated, "hit")]
            lean = (x - 1.2 * bool(self.tilt), y, z - 3.4), (0, -self.tilt, 0)
            stack += [(s + .62, *away), (s + .86, *above), (s + .99, *seated, "hit"), (s + 1.10, *seated), (s + 1.21, *lean), (s + 1.30, *down, "hit")]
            clip.jolt(s + .99, (0, 0, -.35), (.6, .5, 0)).jolt(s + 1.30, (0, 0, -.5), (.5, .9, 0))
            clip.event(f"clip in {i + 1}", s + .99).event(f"rounds in {i + 1}", s + 1.30)
            if i + 1 < count:
                # The hand flicks the empty strip away and fetches the next one.
                strip += [(s + 1.34, *seated), (s + 1.38, (x - .5, y - 1, z + 2), (-20, 15, 0)), (s + 1.50, (x - 3, y - 14, z + 6), (-140, 80, 30)),
                          (s + 1.58, (x - 6, y - 24, z - 4), (-250, 130, 50)), (s + 1.59, *away)]
                stack += [(s + 1.58, *down), (s + 1.59, *away)]
                palms += [(s + 1.42, *clear), (s + 1.60, *fetch)]
                shapes += [(s + 1.42, "open"), (s + 1.5, "open")]
                strip_seen.append((s + .6, s + 1.575))
                stack_seen.append((s + .6, s + 1.575))
                s += step
        s = end - 1.44
        guns += [(s + 1.44, (4, 4.8, 3.9), (-16, -11, 8)), (s + 1.62, (4.6, 3.6, 2.8), (-22, -6, 6)), (s + 1.78, (5.8, 2.8, 2.2), (-22, -2, 4.4)),
                 (s + 1.90, (4.8, 2.4, 1.7), (-17, -2.6, 3.6)), (s + 2.2, (.4, .4, -.3), (-2, .8, .6)), (s + 2.4, *ZERO)]
        strip += [(s + 1.72, *seated), (s + 1.76, (x - .5, y - .5, z + 1.4), (-20, 15, 0), "go"), (s + 1.88, (x - 2.5, y - 8, z + 10), (-140, 80, 30)),
                  (s + 2.06, (x - 5.5, y - 20, z - 3), (-330, 170, 60))]
        strip_seen.append((s + .6, s + 2.05))
        stack_seen.append((s + .6, s + 1.74))
        palms += [(s + 1.44, *clear), (s + 1.61, *self.knob), (s + 1.92, *self.knob), (s + 2.0, *self.reach), (s + 2.22, "hold")]
        shapes += [(s + 1.44, "open"), (s + 1.5, "open"), (s + 1.61, "bolt"), (s + 1.92, "bolt"), (s + 2.0, "open"), (s + 2.08, "open"),
                   (s + 2.22, "hold")]
        return clip.gun(*guns).part("clip", *strip).part("rounds", *stack).show("clip", *strip_seen).show("rounds", *stack_seen).part(
            "bolt", (0, *ZERO), (.24, *ZERO), (.35, *self.up), (.37, *self.up), (.48, *self.open, "hit"), (s + 1.64, *self.open),
            (s + 1.79, *self.up, "hit"), (s + 1.81, *self.up), (s + 1.91, *ZERO, "hit"),
        ).jolt(.48, (-.6, 0, 0), (0, -.9, .5)).jolt(s + 1.79, (.5, 0, 0), (0, .8, -.4)).hand("r", *palms).fingers("r", *shapes).pole(
            "r", (0, None), (.3, None), (.62, ELBOW), (.9, HIGH), (s + 1.42, HIGH), (s + 1.62, ELBOW), (s + 2.0, None), (s + 2.4, None),
        ).event("bolt open", .48).event("bolt closed", s + 1.91)

    def singles(self):
        """Rounds one at a time under a scope: start with the first round, one more round, finish."""
        x, y, z = self.round
        px, py, pz = self.parked["round"]
        place, lips = ((x, y, z), (0, 0, 0)), ((x - 1, y - 2, z + 2), (-10, 8, 6))
        well = (x, y, z - 2.6), (0, 0, 0)
        away = (x - 9, y - 15, z - 13), (-8, 10, 12)
        held = ("round", Tip(px + 3.2, py, pz), (.85, .3, -.42), (.1, .72, -.68))
        push = ("gun", Tip(px + x + 3, -.8, pz + z + 1.2), (.85, .3, -.45), (.1, .72, -.68))
        clear = ("gun", (.5, -10, 7), (.88, .3, -.3), (.05, .78, -.62))
        ready = (5, 4, 4.2), (-30, -6, 5)

        def feed(t):
            return [(t - .24, *away), (t - .10, *lips), (t - .05, *place), (t, *well, "hit")]

        start = Clip("ReloadStart", 1.1333).gun(
            (0, *ZERO), (.24, *self.SIDE), (.36, (4.8, 2.6, 3.1), (-25, -3.4, 4.4)), (.48, (3.6, 2.6, 3.4), (-24, -5.4, 4)),
            (.8, (5, 4, 4.4), (-30, -6, 5)), (.97, (5, 4, 3.8), (-31, -5.2, 5)), (1.1333, *ready),
        ).part("bolt", (0, *ZERO), (.25, *ZERO), (.35, *self.up), (.37, *self.up), (.48, *self.open, "hit"),
        ).part("round", (0, *away), *feed(.96)).show("round", (.6, 1.1333)).jolt(.48, (-.6, 0, 0), (0, -.8, .5)).jolt(
            .95, (0, 0, -.3), (.8, .5, 0)).hand(
            "r", (0, "hold"), (.14, *self.reach), (.24, *self.knob), (.49, *self.knob), (.62, *held), (.90, *held), (.97, *push), (1.1333, *clear),
        ).fingers("r", (0, "hold"), (.12, "open"), (.17, "open"), (.25, "bolt"), (.49, "bolt"), (.6, "pinch"), (1.0, "pinch"), (1.1333, "open"),
        ).pole("r", (0, None), (.25, None), (.6, ELBOW), (1.1333, ELBOW)).event("bolt open", .48).event("round in", .96)

        one = Clip("ReloadRound", .4667).gun(
            (0, *ready), (.14, (5.2, 4, 4.6), (-29, -6.5, 5)), (.30, (5, 4, 3.7), (-31, -5.2, 5)), (.4667, *ready),
        ).part("bolt", (0, *self.open)).part("round", *([(0, *well), (.05, *well), (.055, *away)] + feed(.30)[1:])).show(
            "round", (0, .05), (.07, .4667)).jolt(.29, (0, 0, -.3), (.8, .5, 0)).hand(
            "r", (0, *clear), (.08, "gun", Tip(px + 3.2 + away[0][0], -15, -9), (.85, .3, -.42), (.1, .72, -.68)), (.12, *held), (.24, *held), (.31, *push),
            (.4667, *clear),
        ).fingers("r", (0, "open"), (.08, "pinch"), (.33, "pinch"), (.4667, "open")).pole("r", (0, ELBOW)).event("round in", .30)

        end = Clip("ReloadEnd", .7667).gun(
            (0, *ready), (.14, (5, 3, 3.4), (-27, -4.5, 4.5)), (.30, (5.8, 2.6, 2.4), (-23, -2, 4)), (.40, (4.8, 2.3, 1.7), (-17, -2.4, 3.5)),
            (.62, (.2, .3, -.3), (-1, .9, .4)), (.7667, *ZERO),
        ).part("bolt", (0, *self.open), (.17, *self.open), (.30, *self.up, "hit"), (.32, *self.up), (.41, *ZERO, "hit"),
        ).part("round", (0, *well)).show("round", (0, .24)).jolt(.30, (.5, 0, 0), (0, .8, -.4)).hand(
            "r", (0, *clear), (.15, *self.knob), (.42, *self.knob), (.5, *self.reach), (.68, "hold"),
        ).fingers("r", (0, "open"), (.06, "open"), (.15, "bolt"), (.42, "bolt"), (.5, "open"), (.56, "open"), (.68, "hold"),
        ).pole("r", (0, ELBOW), (.15, ELBOW), (.5, None), (.7667, None)).event("bolt closed", .41)
        return [start, one, end]


# Guns with a magazine

class Fed:
    """A gun with a loose magazine.

    `grip` is the palm on the left of the magazine, `out` the way it leaves, `clear` how far until it is free.
    `knob` is the handle, `side` the hand that works it, `stroke` its travel. `ready` and `spent` are the bolt places
    when loaded and when empty. `moves` tells if the handle travels while firing.
    """

    def __init__(self, grip, knob, side="r", stroke=8, open_bolt=False, locks=False, moves=True, out=(0, 0, -1), clear=7, feed="under",
                 interval=.1, kick=1.0, forward=0, facing=(.12, -1, .08), fingers=(.97, 0, .22), roll=1.0, reload=2.3, empty=3.0, bring=0, tug=0, pouch=None, handle="bolt", crank=0):
        self.grip, self.out, self.clear, self.feed, self.kick = grip, out, clear, feed, kick
        self.side, self.interval, self.roll, self.moves = side, interval, roll, moves
        self.times = reload, empty
        self.bring, self.tug, self.pouch = bring, tug, pouch
        rest, rear = ((forward, 0, 0), (0, 0, 0)), ((forward - stroke, 0, 0), (0, 0, 0))
        self.front, self.rear = rest, rear
        self.ready = rear if open_bolt and moves else rest
        self.spent = rear if locks else rest
        self.open_bolt, self.locks = open_bolt, locks
        s = 1 if side == "l" else -1
        x, y, z = knob
        # A handle that is not the bolt itself goes back with the hand and returns with it.
        self.handle, self.crank = handle, crank
        self.guided = handle != "bolt" or not moves
        self.knob = (handle, Tip(x + .4, y + .4 * s, z + .1, "bolt"), (.72, -.55 * s, -.42), (-.35, -.62 * s, -.7))
        self.reach = (handle, Tip(x - 1.5, y + 5 * s, z + 1.4, "bolt"), (.75, -.5 * s, -.4), (-.3, -.65 * s, -.68))
        self.hold_ = ("magazine", grip, fingers, facing)
        near = {"under": (1, 5.3, -2), "above": (.5, 5, 3), "left": (-.5, 3, -5)}[feed]
        self.near = ("magazine", plus(grip, near), fingers, facing)

    def way(self, cm, side=0):
        return tuple(c * cm + s for c, s in zip(self.out, (0, side, 0)))

    def fire(self):
        k = self.kick
        kick = (0, *ZERO), (.03, (-1.5 * k, .05, .14 * k), (.6 * k, -.85 * k, -.3 * k)), (.086, (-.5 * k, 0, .05), (-.3, -.3 * k, .1))
        shots = []
        for name, length in (("Fire", .2), ("FireLast", .25)):
            c = Clip(name, length, fps=60).gun(*kick, (length, *ZERO))
            if self.moves:
                span = min(self.interval, .11)
                if self.open_bolt:
                    keys = [(0, *self.rear, "go"), (span * .3, *self.front, "hit")] + [(span * .85, *self.rear, "hit")] * (name == "Fire")
                else:
                    keys = [(0, *self.front, "go"), (span * .4, *self.rear)] + [(span * .85, *self.front, "hit")] * (name == "Fire" or not self.locks)
                c.part("bolt", *keys)
            shots.append(c)
        return shots

    def lift(self, clip, s, *after):
        r = self.roll
        pose = {"under": ((3.8, 4.7, 7.6), (39, -22, 13)), "above": ((1, 3, -2.5), (12, 3, 6)), "left": ((2, 1.5, 3), (24, -5, 5))}[self.feed]
        (x, y, z), (a, b, c) = pose
        x += self.bring
        a *= r

        k = self.pace(s)

        def at(dx, dy, dz, da, db, dc):
            return (x + dx, y + dy, z + dz), (a + da, b + db, c + dc)

        return clip.gun((0, *ZERO), (.16 * k, (x * .28, y * .26, z * .18), (a * .3, b * .13, c * .3)), (.38 * k, *at(0, 0, 0, -3, 0, 0)),
                        (.47 * k, *at(0, .1, -.7, 0, 1.5, 0)), (.64 * k, *at(.3, -.2, .8, -3, -2, -1)), (min(1.0 * k, s - .2), *at(0, 0, .4, 1, -1, -2)),
                        (s - .1, *at(.1, .1, -.4, 3, 1, -1.5)), (s + .06, *at(.4, -.1, 1.4, 0, -2.5, -1)), *after)

    def change(self, clip, s):
        pouch = {"under": ((-12, 13, -42), (16, 28, 10)), "above": ((-22, 20, -52), (30, 20, 20)), "left": ((-24, 14, -46), (30, 20, 30))}[self.feed]
        pouch = self.pouch or pouch
        c, k = self.clear, self.pace(s)
        far = 20 if self.feed == "under" else c + 9
        aside = 5 if self.feed != "left" else 0
        keys = [(0, *ZERO), (.42 * k, *ZERO, "go"), (.56 * k, self.way(c), (0, -3, 0)), (.72 * k, self.way(far, aside), (4, 6, 6))]
        back_ = [(s - .28, self.way(far - 1, aside * .9), (5, 7, 6)), (s - .13, self.way(c + 1.8, aside * .05), (1, -3, 0)),
                 (s - .08, self.way(c + .2), (0, -2, 0)), (s, *ZERO, "hit")]
        push = [-.7 * v for v in self.out]
        return clip.part("magazine", *keys, (min(.94 * k, s - .54), *pouch), (s - .52, *pouch), *back_).jolt(
            .43 * k, tuple(-.5 * v for v in push), (1.2, .5, 0)).jolt(s, tuple(push), (-2.2, -1.6, .4)).event("magazine out", .43 * k).event("magazine in", s)

    @staticmethod
    def pace(s):
        """A long reload takes its time from the start, so the hands are not out of sight for long."""
        return min(1.3, max(1, s / 1.5))

    def _left(self, clip, s, *after):
        k = self.pace(s)
        clip.hand("l", (0, "hold"), (.2 * k, *self.near), (.35 * k, *self.hold_), (s + .08, *self.hold_), *after)

    def reloads(self):
        full, long = self.times
        s = full - .8
        k = self.pace(s)
        reload = self.change(Clip("Reload", full), s)
        self.lift(reload, s, (s + .2, (3.4, 4.2, 5.4), (30 * self.roll, -17, 10)), (s + .47, (1, 1.2, 1.7), (10, -5, 4)),
                  (s + .64, (-.2, 0, -.5), (-1, 1.2, -.3)), (full, *ZERO)).part("bolt", (0, *self.ready))
        self._left(reload, s, (s + .22, *self.near), (s + .52, "hold"))
        reload.fingers("l", (0, "hold"), (.13 * k, "open"), (.27 * k, "open"), (.38 * k, "magazine"), (s + .07, "magazine"), (s + .18, "open"),
                       (s + .38, "open"), (s + .54, "hold"))

        s = long - 1.5
        k = self.pace(s)
        empty = self.change(Clip("ReloadEmpty", long), s)
        lead = .12 if self.side == "l" else 0
        tilt = ((3, 2.4, 2.4), (-16, -4, 6)) if self.side == "r" else ((2.6, 3, 4), (22, -8, 5))
        (x, y, z), (a, b, c) = tilt
        x += self.tug
        tilt = (x, y, z), (a, b, c)
        self.lift(empty, s, (s + .22, (3.2, 4, 5.4), (28 * self.roll, -15, 9)), (s + .48, *tilt), (s + .62, (x + .8, y, z), (a * 1.1, b + 1, c + .4)),
                  (s + .80, (x - 2, y, z + .4), (a * .95, b - 2.5, c - 1.4)), (s + 1.02, (1.6, 1.6, 1.4), (a * .5, -2.6, 3)),
                  (s + 1.30, (-.1, .1, -.4), (-1, .9, .2)), (long, *ZERO))
        pull = [(0, *self.spent), (s + .62, *self.spent), (s + .80, *self.rear, "hit")]
        if self.locks:
            # Already open: a short tug lets it go.
            tug = (self.rear[0][0] - .6, 0, 0), (0, 0, 0)
            pull = [(0, *self.rear), (s + .66, *self.rear), (s + .78, *tug)]
        let_go = .90
        if not (self.open_bolt and self.moves):
            pull += [(s + let_go - .02, *pull[-1][1:3]), (s + let_go + (.04 if self.moves else .10), *self.front, "hit")]
            if self.moves:
                empty.jolt(s + let_go + .04, (.7, 0, 0), (0, .9, -.4)).event("bolt closed", s + let_go + .04)
        empty.part("bolt", *pull).jolt(s + .8, (-.7, 0, 0), (0, -.9, .5)).event("bolt back", s + .8)
        if self.side == "r":
            self._left(empty, s, (s + .2, *self.near), (s + .46, "hold"))
            empty.fingers("l", (0, "hold"), (.13 * k, "open"), (.27 * k, "open"), (.38 * k, "magazine"), (s + .07, "magazine"), (s + .17, "open"),
                          (s + .33, "open"), (s + .47, "hold"))
        if self.handle != "bolt":
            pulled = (ZERO[0], (0, -self.crank, 0)) if self.crank else self.rear
            empty.part(self.handle, (0, *ZERO), (s + .62, *ZERO), (s + .80, *pulled, "hit"), (s + .86, *pulled), (s + 1.0, *ZERO, "hit"))
        # The hand leaves the handle before the bolt flies home.
        drop = 1.0 if self.guided else .82 if self.open_bolt else .86
        off = ("gun", Tip(self.knob[1][0] + (0 if self.guided else self.rear[0][0]) - 3.5, self.knob[1][1] + 5 * (1 if self.side == "l" else -1), self.knob[1][2] + 2, "bolt"),
               *self.knob[2:4])
        work = [(s + .46, *self.reach), (s + .59, *self.knob), (s + drop, *self.knob), (s + drop + .11, *off), (s + 1.24, "hold")]
        curl = [(s + .43, "open"), (s + .48, "open"), (s + .60, "bolt"), (s + drop + .02, "bolt"), (s + drop + .11, "open"), (s + 1.12, "open"), (s + 1.24, "hold")]
        if self.side == "l":
            out = -.5, 1, -.4
            empty.pole("l", (0, None), (s + .1, None), (s + .45, out), (s + 1.05, out), (s + 1.3, None))
        if self.side == "r":
            empty.hand("r", (0, "hold"), (s + .30, "hold"), *work).fingers("r", (0, "hold"), (s + .30, "hold"), *curl)
        else:
            self._left(empty, s, (s + .2, *self.near), *work)
            empty.fingers("l", (0, "hold"), (.13 * k, "open"), (.27 * k, "open"), (.38 * k, "magazine"), (s + .07, "magazine"), (s + .17, "open"), *curl)
        return [reload, empty]

    def clips(self, seconds=.4667):
        hold = Clip("Hold", 1 / 30).part("bolt", (0, *self.ready))
        return [hold, *self.fire(), *self.reloads(), draw(seconds, self.ready)]


def shifted(clips, bone, move):
    """The same clips for a loose part that rests elsewhere, hidden in the gun, by `move` from its place."""
    for clip in clips:
        if not isinstance(clip, Clip) or bone not in clip.scales:
            continue
        if bone in clip.parts:
            track = clip.parts[bone][0]
            track.values = [type(v)((*plus(v[:3], move), *v[3:])) for v in track.values]
        else:
            clip.part(bone, (0, move, (0, 0, 0)))
        for side, keys in clip.palms.items():
            clip.palms[side] = [
                (k[0], bone, Tip(*(a - b for a, b in zip(k[2], move)), k[2].shape), *k[3:]) if k[1] == bone else k for k in keys]
    return clips


def scoped(rifle, own=None):
    """All clips of a bolt rifle under a scope, which loads round by round."""
    start, one, end = tune(rifle.singles(), own)
    return [*tune([Clip("Hold", 1 / 30), rifle.fire(), rifle.cycle(), draw()], own), start, one, end, chain("Reload", start, one, one, end)]


def like(name, other):
    """Let a second version of a gun use the resting grip of the first."""
    grips.table().setdefault(name, grips.table()[other])
