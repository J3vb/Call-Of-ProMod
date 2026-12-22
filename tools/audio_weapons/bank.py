"""Handling of the weapons: reloads, bolts and switching. The shots are in the shots folder. Each recipe is one take."""

from .synthesis import Voice

# Pitch of the mechanism.
PITCH = {"Kestrel": 1.05, "Alder": .78, "Harrier": 1.20, "Shrike": 1.36, "Osprey": .67}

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
    if action in CONTACTS:
        tail, level, _ = CONTACTS[action]
        v = Voice(LEAD + tail, seed, PITCH[name] if name in PITCH else COMMON_PITCH)
        contact(v, name, action)
        return v.finish(level, 1.06)
    v = Voice({"Switch": 14 / 30, "Equip": .3}[action], seed, PITCH[name])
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
    for name in PITCH:
        for action in ("Switch", "Equip"):
            for take in (1, 2):
                yield name, action, take
    for name, actions in VOICED.items():
        for action in actions:
            for take in range(1, CONTACTS[action][2] + 1):
                yield name, action, take
