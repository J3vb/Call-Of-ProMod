"""How the menu cues and the menu loop are built from recordings. Times are in seconds, levels in dB."""

import numpy as np

from audio_match.engine import at, decay, drive, fade, front, high, layer, low, press, room, tune
from .cues import BAR, BARS, CUES


class Score:
    def __init__(self, clip):
        self.clip = clip

    def knock(self, tuning=0., cut=500, seconds=.06):
        """The body under a click, so it feels like something was pressed."""
        return decay(low(tune(front(self.clip("soft-hit-1")), tuning), cut), seconds)

    def navigate(self, take):
        c = self.clip
        turn = (0, .7, -.8, 1.3)[take - 1]
        x = layer(.06, (0, at(decay(tune(front(c("click-3")), turn), .02), -18)),
                  (.0, at(decay(tune(front(c("switch-13")), turn - 2), .012), -25)))
        return drive(x, 2.5)

    def select(self, take):
        c = self.clip
        turn = (0, .8, -.9)[take - 1]
        return drive(layer(.16, (0, at(decay(tune(front(c("switch-7")), turn - 2), .05), -17)),
                     (.0, at(self.knock(6 + turn), -17)),
                     (.032, at(decay(tune(front(c("click-3")), turn - 4), .03), -18))), 1.8)

    def confirm(self, take):
        c = self.clip
        x = layer(.36, (0, at(decay(front(c("switch-7")), .04), -18)),
                  (.055, at(tune(front(c("metal-latch")), take - 3), -14)),
                  (.055, at(self.knock(2 + take, 600, .1), -13)))
        return drive(room(x, .12, .35), 1.4)

    def cancel(self, take):
        c = self.clip
        return drive(layer(.2, (0, at(decay(tune(front(c("switch-2")), -5 + take), .05), -17)),
                     (.0, at(self.knock(3), -18)), (.05, at(decay(tune(front(c("click-3")), -6 + take), .03), -20))), 1.8)

    def error(self, take):
        """A locked door handle: it moves, and it stops."""
        c = self.clip
        stop = layer(.12, (0, at(decay(tune(front(c("metal-hit-1")), -9 + take), .05), -17)),
                     (0, at(self.knock(-2 + take, 700, .07), -13)))
        return drive(layer(.3, (0, stop), (.1, stop * .85)), 1.5)

    def connect(self, take):
        """A plug goes in and the line comes up."""
        c = self.clip
        buzz = tune(c("microwave-beep", .458, .96), -10)
        x = layer(.75, (0, at(tune(front(c("button-2")), take - 2), -15)), (.0, at(self.knock(1), -17)),
                  (.17, at(decay(front(c("switch-2")), .04), -20)),
                  *((.24 + .1 * i, at(fade(buzz, .008, .0015, .05), -22)) for i in range(3)),
                  (.56, at(decay(tune(front(c("metal-latch")), 2), .1), -18)))
        return room(x, .1, .3)

    def team(self, take):
        """A stamp on the roster, heavy enough to be a decision."""
        c = self.clip
        x = layer(.8, (0, at(decay(tune(front(c("deep-drum")), 3), .22), -12)),
                  (0, at(decay(tune(front(c("tom")), 1), .25), -13)),
                  (0, at(tune(front(c("metal-slam")), -2 + take), -13)),
                  (.0, at(tune(front(c("metal-close"), near=.03), -1), -17)))
        return drive(room(x, .3, .8), 1.5)

    def outfit(self, take):
        """Cloth, sling and the click of a weapon that is ready."""
        c = self.clip
        cloth = front(c(f"cloth-{take}"), threshold=.3)
        belt = [c("buckle-5"), c("belt-1", .5), c("belt-2", .45)][take - 1]
        x = layer(.55, (0, at(fade(tune(cloth, -2), .1, .002, .3), -15)),
                  (.1, at(drive(tune(front(belt), -2), 3), -17)),
                  (.22, at(decay(tune(front(c("metal-latch")), -3 + take), .1), -15)),
                  (.29, at(tune(front(c("metal-close"), near=.03), take - 2), -14)),
                  (.29, at(self.knock(1 + take, 500, .09), -14)))
        return drive(room(x, .12, .35), 1.5)

    def music(self):
        """Waiting for the match: bowed low strings, far drums and a clock."""
        c = self.clip
        n = BAR * BARS
        out = np.zeros((2, n))

        def lay(x, bar, gain, pan=0.):
            """Everything past the last bar comes back at the first."""
            x = at(x, gain)
            i = (round(bar * BAR) + np.arange(len(x))) % n
            np.add.at(out[0], i, x * np.sqrt((1 - pan) / 2))
            np.add.at(out[1], i, x * np.sqrt((1 + pan) / 2))

        def bow(semitones, seconds, dark):
            x = press(tune(c("cello-d2", .3, 3.35), semitones), .5, .2)
            return low(fade(x, .9, .7, seconds), dark, 1)

        roots = (0, 0, -4, -2, 0, 0, -7, -5)
        for i, root in enumerate(roots * 2):
            later = i >= 8
            for half in (0, .5):
                lay(bow(root, 2.6, 700 if not later else 1100), i + half, -21, -.15)
            lay(bow(root + 7, 2.9, 1300), i + .02, -27, -.55)
            lay(bow(root + 12, 2.6, 1700), i + .25, -28 if not later else -25, .5)
            if later:
                lay(bow((12, 15, 12, 10, 12, 17, 15, 14)[i - 8] + 0, 2.3, 2200), i + .5, -27, .3)
        far = room(layer(1.8, (0, at(decay(tune(front(c("deep-drum")), 0), .5), -12)),
                         (0, at(decay(tune(front(c("tom")), -3), .4), -13))), .9, 1.7, damp=1500)
        tap = room(layer(.9, (0, at(decay(tune(front(c("snare-off")), -5), .12), -14))), .6, .8, damp=2200)
        tock = high(decay(front(c("clock-tock", .98)), .06), 700)
        strings = room(fade(c("piano-strings"), .8, 0, 3.4), .6, 2., damp=2200)
        for bar in range(BARS):
            lay(far, bar, -17)
            if bar % 2:
                lay(far, bar + .625, -22)
            if bar % 4 == 3:
                for step, gain in ((.75, -26), (.8125, -28), (.875, -24)):
                    lay(tap, bar + step, gain, .25)
            if bar >= 4:
                for step in range(8):
                    lay(tock, bar + step / 8, -34 if step % 2 else -30, .4 if step % 2 else -.4)
            if bar % 4 == 0:
                lay(tune(strings, -5), bar, -26, -.3)
        out = np.tanh(out / np.abs(out).max() * 1.3)
        return np.stack([x - x.mean() for x in out])


def perform(clip):
    """Name, samples and peak of every cue."""
    score = Score(clip)
    for action, count, peak, method in CUES:
        for take in range(1, count + 1):
            yield f"{action}{take:02d}", getattr(score, method)(take), peak
