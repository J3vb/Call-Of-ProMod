"""What the gun tables describe. Standard library only, so that the repository checks can read it."""

from dataclasses import dataclass

# Every contact sounds this far into its clip, so the game can start it early. The slide before it stays audible.
LEAD = .2
# In the order of EContact in the game. The first fifteen come from the weapon clips.
CONTACTS = ("MagazineOut", "MagazineIn", "BoltOpen", "BoltClosed", "ClipIn", "ClipOut", "RoundIn", "RoundsIn", "BoxOut",
            "BoxIn", "CoverOpen", "CoverShut", "BarrelOpen", "CasesOut", "BarrelShut", "Draw", "Holster")


@dataclass(frozen=True)
class Hit:
    """One layer: a contact in a recording. Take 1 uses the first place, take 2 the second and so on."""
    places: str  # "C_10:309 D_2:2055": recording and milliseconds of the contact.
    gain: float = 1.
    pitch: float = 0.  # Semitones. Lower is a bigger, heavier part.
    at: float = 0.  # Seconds after the moment of the animation.
    before: float = .19  # Seconds of the recording kept before and after the contact.
    after: float = .30

    def list(self):
        return [(name, int(ms)) for name, ms in (place.split(":") for place in self.places.split())]


@dataclass(frozen=True)
class Contact:
    """What the hands touch at one moment of a reload."""
    hits: tuple[Hit, ...]
    loud: float = -32.  # Loudness in decibels over 400 ms.
    tail: float = .28  # Seconds kept after the contact.
    # A falling low sine under the contact: start and end in hertz, level and seconds to fall to a third.
    weight: tuple[float, float, float, float] = (0., 0., 0., 0.)
    density: float = .24  # Higher holds up the small sounds around the contact.
    # The same contacts an octave lower, below 1100 Hz. The recordings are so close that they have no body.
    body: float = .4
    tone: tuple[tuple[float, float], ...] = ()  # Points of (hertz, decibel).
    ring: tuple[tuple[float, float, float], ...] = ()  # Free steel: hertz, level and seconds to fall to a third.
    takes: int = 2


# What the part is made of.
STEEL = (900., 0.), (3500., 2.), (9000., 2.)
PLASTIC = (400., 2.), (1800., 1.), (4500., -2.), (9000., -5.)
WOOD = (250., 3.), (900., 2.), (3500., -1.), (9000., -3.)


def mag_out(*hits, loud=-33.5, tail=.32, **more):
    return Contact(hits, loud, tail, density=.3, **more)


def mag_in(*hits, loud=-31., tail=.26, weight=(150., 78., .16, .035), **more):
    return Contact(hits, loud, tail, weight, **more)


def opens(*hits, loud=-32., tail=.22, **more):
    return Contact(hits, loud, tail, density=.28, **more)


def shuts(*hits, loud=-31., tail=.24, weight=(190., 95., .10, .025), **more):
    return Contact(hits, loud, tail, weight, **more)


def bolt(up, back, forward, down, pitch, **more):
    """A bolt that is worked by hand: up and back, then forward and down. One movement per sound."""
    return {
        "BoltOpen": Contact((Hit(up, .75, pitch, -.14, .05, .1), Hit(back, 1., pitch, 0., .13)),
                            -31.5, .22, (210., 110., .08, .02), .26, takes=4, **more),
        "BoltClosed": Contact((Hit(forward, .8, pitch, -.095, .1, .1), Hit(down, 1., pitch - .5, 0., .05)),
                              -31., .24, (160., 80., .14, .03), takes=4, **more),
    }


def pump(back, forward, pitch, **more):
    return {
        "BoltOpen": Contact((Hit(back, 1., pitch, before=.18),), -31.5, .2, (170., 90., .10, .025), .26, takes=4, **more),
        "BoltClosed": Contact((Hit(forward, 1., pitch, before=.18),), -30.5, .24, (150., 75., .16, .035), takes=4, **more),
    }


def rounds(*hits, loud=-33., tail=.22, **more):
    return Contact(hits, loud, tail, density=.3, takes=4, **more)


def strip(places, pitch):
    """Five cartridges push each other down, then the last one snaps under the lip."""
    names = places.split()
    turn = [" ".join(names[i % len(names):] + names[:i % len(names)]) for i in range(5)]
    small = tuple(Hit(turn[i], .3 + .05 * i, pitch + 2., -.15 + .034 * i, .02, .05) for i in range(4))
    return Contact((*small, Hit(turn[4], 1., pitch, 0., .02)), -32., .22, (180., 95., .10, .025), .3)


def draw(order, places, pitch=0., gain=.7):
    """Raising the gun: sleeves and gloves, slower for a heavy gun, and something on it that rattles."""
    sleeves = " ".join(f"cloth{n}:0" for n in order)
    return Contact((Hit(sleeves, .55, -3. + .4 * pitch, -.05, .12, .3), Hit(places, gain, pitch, .1, .05, .16)), -36., .28, body=0.)
