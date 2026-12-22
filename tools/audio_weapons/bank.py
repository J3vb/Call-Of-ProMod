"""Weapon-specific voicing and cues. Each recipe produces one independent take."""

from .synthesis import Voice

# Duration, pressure fundamental, gas band, crack band, gas decay, mechanism pitch.
PROFILES = {
    "Kestrel": (.31, 123, 540, 2950, .032, 1.05),
    "Alder": (.52, 79, 295, 1820, .056, .78),
    "Harrier": (.31, 108, 665, 3780, .031, 1.20),
    "Shrike": (.185, 218, 1120, 2480, .016, 1.36),
    "Osprey": (.70, 64, 179, 1250, .077, .67),
}

CADENCE = {"Kestrel": .1, "Alder": 31 / 30, "Harrier": .31, "Shrike": .075, "Osprey": .96}

# Every contact sounds this far into its clip, so the game can start it early. The slide before it stays audible.
LEAD = .2
# What the hands touch during a reload or between shots. Seconds after the contact, level and takes.
CONTACTS = {
    "MagazineOut": (.30, .21, 3), "MagazineIn": (.26, .27, 3), "BoltOpen": (.20, .24, 3), "BoltClosed": (.24, .27, 3),
    "ClipIn": (.15, .17, 3), "ClipOut": (.70, .20, 3), "RoundIn": (.16, .19, 4), "RoundsIn": (.20, .23, 3),
    "BoxOut": (.45, .23, 3), "BoxIn": (.40, .27, 3), "CoverOpen": (.25, .22, 3), "CoverShut": (.24, .27, 3),
    "BarrelOpen": (.24, .25, 3), "CasesOut": (.62, .18, 3), "BarrelShut": (.22, .27, 3),
}
MAGAZINE = "MagazineOut", "MagazineIn", "BoltOpen", "BoltClosed"
# Weapons without a sound of their own for a contact share the common one.
VOICED = {"Kestrel": MAGAZINE, "Alder": MAGAZINE, "Harrier": MAGAZINE, "Shrike": MAGAZINE,
          "Osprey": ("RoundIn", "BoltOpen", "BoltClosed"),
          "Common": ("ClipIn", "ClipOut", "RoundIn", "RoundsIn", "BoxOut", "BoxIn", "CoverOpen", "CoverShut",
                     "BarrelOpen", "CasesOut", "BarrelShut")}
COMMON_PITCH = .92


def shoulder(v, name, low):
    """Additive stock conduction, breech movement and return, no second report."""
    v.knock(.0004, .58, 682, .012)
    v.mode(.002, low * 1.45, .72, .019)
    v.noise(.001, low * .88, .97, .44, .029, .003)
    v.knock(v.jitter(.019), .89, 366)
    if name in ("Kestrel", "Shrike", "Harrier"):
        travel, pin = {"Kestrel": (.064, 710), "Shrike": (.043, 528), "Harrier": (.09, 419)}[name]
        v.slide(.023, travel - .023, .11, 1980, 7)
        v.knock(v.jitter(travel, .065), 1.05, pin, .012)
        if name == "Harrier":
            v.knock(.108, .86, 862, .019)
    else:
        v.noise(.011, 385, 1.25, .24, .034)
        v.knock(v.jitter(.048), .49, 245, .027)
        if name == "Osprey":
            v.noise(.026, 134, 1.85, .55, .045)
            v.knock(.068, .79, 382)
    return v.finish(.29, .83)


def shot(name, seed, local):
    duration, low, bark, crack, decay, pitch = PROFILES[name]
    v = Voice(.17 if local else duration, seed, pitch)
    if local:
        return shoulder(v, name, low)

    # Pressure front, two vent transients, turbulent exhaust, low barrel modes.
    low = v.jitter(low, .055)
    v.mode(0, low * 1.92, 1.13, .006)
    v.mode(.001, low, .76, decay * .63)
    front = .56 if name == "Osprey" else 1.
    v.noise(0, crack, .93, .97 * front, .010)
    v.noise(.0002, 6350, .93, .56 * front, .006)
    for delay, gain in ((.0024, .67), (.009, .41)):
        v.noise(v.jitter(delay, .48), bark * 2.8, .91, gain, decay * .33)
    v.noise(.001, bark, 1.33, .61, decay * .81)
    v.noise(.003, low * 1.38, 1.24, .62, decay, .004)
    v.noise(.006, 870, .76, .29, decay * 1.55, .005)
    v.noise(.014, low * .88, 1.23, .29, decay * 1.42, .009)
    v.noise(.008, 3180, 1.35, .145, decay * 1.08, .003)
    for i in range(6):
        delay = v.jitter((.53 + .29 * i) * decay)
        v.noise(delay, v.jitter(bark * 2.8, .51), 1.6, .25 / (i + 1), decay * .58)
    if name == "Alder":
        v.noise(.004, 3930, 1.52, .45, .023)
        v.noise(v.jitter(.023), 440, 2.1, .34, .042)
        v.mode(.012, 183, .28, .032)
    elif name == "Kestrel":
        v.noise(v.jitter(.012), 2320, 1.55, .44, .016)
        v.mode(.009, 739, .19, .019)
    elif name == "Harrier":
        # A sharp second vent and a blunt, short upper-mid report.
        v.noise(v.jitter(.006), 5600, 1.27, .73, .010)
        v.noise(.009, 330, 2.45, .79, .023)
        v.mode(.003, 853, .39, .016)
        v.knock(v.jitter(.087, .055), .34, 785, .017)
    elif name == "Shrike":
        # Tight chest and a narrow, airy rasp above the rapid return.
        v.noise(.003, 1590, 2.4, .82, .016)
        v.noise(.011, 5300, 1.5, .28, .012)
        v.mode(.006, 482, .52, .015)
        v.mode(.013, 3092, .22, .010)
    else:
        # A longer rolling low end and a ragged front for the pump.
        v.noise(.014, 103, 1.8, .77, .078, .004)
        for i in range(5):
            v.noise(v.jitter(.004 + i * .009), 2070, .88, .48, .023)
        v.noise(.033, 614, 1.3, .52, .083)
        v.noise(.044, 235, 1.9, .51, .064)
    return v.finish(v.jitter(.49 if name == "Shrike" else .55, .045), .94)


def bolt(v, name, opens):
    """The bolt, slide or pump stops at LEAD, at the back when it opens and in front when it closes."""
    at = LEAD
    if name == "Alder":
        if opens:
            v.knock(at - .155, .46, 640, .014)
            v.slide(at - .125, .125, .17, 1070, 14)
            v.knock(at, 1.16, 329, .031)
            v.knock(at + .016, .46, 827)
        else:
            v.slide(at - .185, .07, .15, 1280, 8)
            v.knock(at - .112, .93, 506)
            v.slide(at - .085, .08, .092, 2040, 5)
            v.knock(at, 1.33, 263, .028)
            v.knock(at + .015, .39, 856)
            v.slide(at + .03, .15, .045, 430, 3)
    elif name == "Osprey":
        if opens:
            v.knock(at - .15, .5, 710)
            v.slide(at - .14, .138, .216, 1120, 15)
            v.knock(at, 1.1, 302)
            v.knock(at + .024, .84, 551)
        else:
            v.slide(at - .11, .108, .224, 1790, 12)
            v.knock(at, 1.23, 392, .031)
            v.knock(at + .031, .85, 798)
            v.slide(at + .045, .12, .08, 317, 4)
    else:
        heavy = name == "Harrier"
        low = {"Kestrel": 408, "Shrike": 455, "Harrier": 361}[name]
        if opens:
            v.knock(at - .105, .27, 1180, .009)
            v.slide(at - .1, .098, .15, 1620, 11)
            v.knock(at, .95, low, .019)
            v.knock(at + .011, .47, 940)
        else:
            v.slide(at - .055, .054, .15, 2060, 6)
            v.knock(at, 1.22, low * 1.13, .017)
            v.knock(at + (.009 if heavy else .013), .74, 862, .019 if heavy else .014)
            v.knock(at + .041, .2, 1350, .012)


def contact(v, name, action):
    """One moment of a reload, without the other steps around it."""
    at = LEAD
    if action in ("BoltOpen", "BoltClosed"):
        bolt(v, name, action == "BoltOpen")
    elif action == "MagazineOut":
        v.knock(at - .06, .36, 1090, .010)
        v.knock(at, .86, 640)
        v.knock(at + .021, .5, 937)
        v.slide(at + .022, .17, .13, 930, 10)
        v.slide(at + .1, .18, .05, 385, 5)
    elif action == "MagazineIn":
        v.knock(at - .118, .36, 548)
        v.slide(at - .115, .113, .125, 1410, 10)
        v.knock(at, 1.23, 249, .026)
        v.knock(at + .014, .81, 774)
        v.knock(at + .054, .28, 651)
        v.slide(at + .07, .17, .05, 410, 5)
    elif action == "ClipIn":
        v.slide(at - .09, .088, .12, 1760, 6)
        v.knock(at, .62, 917, .024)
        v.knock(at + .019, .33, 1420, .015)
    elif action == "ClipOut":
        # The empty steel clip leaves on its spring and rings while it turns over.
        v.knock(at, .52, 1240, .016)
        v.slide(at + .002, .05, .13, 2400, 4)
        for hz, level, decay in ((3480, .34, .150), (3527, .21, .118), (5230, .17, .092), (7410, .11, .060), (1910, .10, .045)):
            v.mode(at + .003, hz, v.jitter(level), v.jitter(decay))
    elif action == "RoundIn":
        if name == "Osprey":
            v.slide(at - .16, .14, .1, 960, 8)
            v.knock(at - .056, .5, 530)
            v.knock(at, 1.05, 367)
            v.knock(at + .037, .76, 1104, .03)
        else:
            v.slide(at - .1, .098, .105, 1540, 6)
            v.knock(at, .72, 820, .019)
            v.knock(at + .021, .31, 1360, .014)
    elif action == "RoundsIn":
        # Five cartridges push each other down, then the last one snaps under the lip.
        v.slide(at - .19, .188, .13, 1310, 10)
        for i in range(5):
            v.knock(at - .165 + .031 * i, v.jitter(.26, .3), v.jitter(1130, .12), .008)
        v.knock(at, .95, 477, .021)
        v.knock(at + .018, .5, 917)
    elif action == "BoxOut":
        v.knock(at - .07, .4, 880)
        v.knock(at, .95, 352, .024)
        v.slide(at + .03, .32, .12, 1240, 24)
        v.knock(at + .14, .34, 291, .03)
    elif action == "BoxIn":
        v.slide(at - .17, .165, .12, 1180, 14)
        v.knock(at - .062, .42, 610)
        v.knock(at, 1.3, 212, .034)
        v.knock(at + .017, .84, 702)
        v.slide(at + .06, .26, .1, 1480, 18)
    elif action == "CoverOpen":
        v.knock(at - .05, .42, 1240, .011)
        v.knock(at, .82, 566, .027)
        v.slide(at + .01, .12, .08, 720, 5)
        v.knock(at + .125, .5, 438, .031)
    elif action == "BarrelOpen":
        v.knock(at - .15, .44, 1130, .012)
        v.slide(at - .125, .12, .1, 840, 7)
        v.knock(at, 1.05, 341, .027)
        v.knock(at + .015, .52, 902, .018)
    elif action == "CasesOut":
        # The star lifts six brass cases, which then fall and chime against each other.
        v.slide(at - .05, .048, .1, 1650, 5)
        v.knock(at, .8, 1010, .015)
        for i in range(6):
            start, hz = v.jitter(at + .2 + .043 * i, .02), v.jitter(3300, .22)
            v.knock(start, v.jitter(.11, .3), 1900, .006)
            v.mode(start, hz, v.jitter(.13, .3), .031)
            v.mode(start, hz * 2.41, v.jitter(.05, .3), .017)
    elif action == "BarrelShut":
        v.slide(at - .1, .095, .12, 910, 6)
        v.knock(at, 1.28, 287, .030)
        v.knock(at + .013, .88, 822, .02)
        v.knock(at + .047, .24, 1290, .012)
    else:
        v.slide(at - .13, .12, .07, 690, 5)
        v.knock(at, 1.3, 318, .035)
        v.knock(at + .012, .93, 713, .026)
        v.knock(at + .058, .3, 1180, .014)


def make(name, action, take):
    seed = f"field/{name}/{action}/{take}"
    if action in ("ShotWorld", "ShotLocal"):
        return shot(name, seed, action == "ShotLocal")
    if action in CONTACTS:
        tail, level, _ = CONTACTS[action]
        v = Voice(LEAD + tail, seed, PROFILES[name][-1] if name in PROFILES else COMMON_PITCH)
        contact(v, name, action)
        return v.finish(level, 1.06)
    v = Voice({"Dry": .14, "Switch": 14 / 30, "Equip": .3}[action], seed, PROFILES[name][-1])
    if action == "Dry":
        v.knock(0, .39, 832, .01)
        v.knock(v.jitter(.014), 1.06, 529, .016)
        v.knock(v.jitter(.033), .24, 1082, .012)
        return v.finish(.18, .96)
    switching = action == "Switch"
    if switching:
        v.slide(.001, .21, .134, 458, 12)
        v.knock(v.jitter(.126), .66, 412)
    offset = 7 / 30 if switching else 0
    v.slide(offset, .226, .12, 728, 13)
    v.knock(offset + v.jitter(.137), .81, 254)
    v.knock(offset + .168, .49, 786)
    return v.finish(.20, .96)


def catalog():
    for name in PROFILES:
        counts = {"ShotWorld": 8 if name in ("Kestrel", "Shrike") else 5, "ShotLocal": 4,
                  "Dry": 3, "Switch": 2, "Equip": 2}
        for action, count in counts.items():
            for take in range(1, count + 1):
                yield name, action, take
    for name, actions in VOICED.items():
        for action in actions:
            for take in range(1, CONTACTS[action][2] + 1):
                yield name, action, take
