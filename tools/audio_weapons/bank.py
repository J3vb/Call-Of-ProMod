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

# Clip lengths for Field. Study timings below are for listening only.
RELOAD = {"Kestrel": 36 / 30, "Alder": 31 / 30, "Harrier": .98, "Shrike": 1.08, "Osprey": .59}
CADENCE = {"Kestrel": .1, "Alder": 31 / 30, "Harrier": .31, "Shrike": .075, "Osprey": .96}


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


def alder(v, reload):
    length = 31 / 30
    v.slide(.005, .205, .056, 340, 5)
    v.knock(length * .16, .40, 590)
    v.slide(length * .16, .082, .11, 1500, 7)
    v.knock(length * .24, .88, 730, .021)
    v.slide(length * .24, .145, .17, 1070, 16)
    v.knock(length * .38, 1.16, 329, .031)
    v.knock(.409, .46, 827)
    if reload:
        # Manual top-up detail in the pause. The automatic cycle has no refill.
        v.slide(.421, .135, .12, 1760, 8)
        v.knock(v.jitter(.489, .028), .55, 917, .024)
        v.knock(.545, .64, 477)
    v.slide(length * .56, .145, .17, 1280, 14)
    v.knock(length * .70, 1.02, 506)
    v.slide(.727, .085, .092, 2040, 5)
    v.knock(length * .79, 1.33, 263, .028)
    v.knock(.831, .39, 856)
    v.slide(.836, .178, .062, 430, 4)


def magazine(v):
    v.slide(.01, .28, .049, 385, 8)
    v.knock(.219, .39, 288)
    v.knock(.300, .88, 640)
    v.knock(.321, .54, 937)
    v.slide(.324, .194, .13, 930, 11)
    v.knock(.514, .62, 341)
    v.knock(v.jitter(.55, .023), .32, 810)
    v.slide(.532, .194, .088, 305, 8)
    v.knock(.668, .56, 548)
    v.slide(.663, .201, .125, 1410, 13)
    v.knock(.864, 1.23, 249, .026)
    v.knock(.878, .81, 774)
    v.knock(.918, .28, 651)
    v.slide(.936, .248, .065, 410, 6)
    v.knock(1.095, .32, 266)


def study_reload(v, name):
    if name == "Harrier":
        v.slide(0, .209, .083, 331, 4)
        v.knock(.137, .8, 820)
        v.slide(.167, .162, .129, 1370, 10)
        v.knock(.281, .41, 721)
        v.slide(.318, .259, .092, 463, 8)
        v.knock(.496, .57, 338)
        v.slide(.499, .123, .12, 1440, 9)
        v.knock(.623, 1.13, 293)
        v.knock(.637, .6, 780)
        v.slide(.68, .156, .11, 1910, 7)
        v.knock(.769, .77, 517)
        v.knock(.836, 1.12, 438)
    elif name == "Shrike":
        v.slide(.003, .227, .07, 472, 7)
        v.knock(.167, .68, 531)
        v.knock(.203, .42, 315)
        v.slide(.204, .240, .104, 917, 15)
        v.knock(.372, .46, 216)
        v.slide(.403, .289, .077, 440, 9)
        v.knock(.621, .64, 502)
        v.slide(.64, .117, .143, 1250, 8)
        v.knock(.765, 1.19, 356)
        v.knock(.811, .61, 629)
        v.slide(.834, .232, .081, 567, 9)
        v.knock(.961, .56, 278)
    else:
        # One shell at a time, independently interruptible between inserts.
        v.slide(.003, .245, .096, 334, 9)
        v.knock(.143, .66, 689)
        v.slide(.165, .144, .1, 960, 8)
        v.knock(.268, .53, 530)
        v.knock(.324, 1.05, 367)
        v.knock(.362, .81, 1104, .034)
        v.slide(.372, .204, .082, 471, 7)


def pump(v):
    v.knock(.003, .54, 710)
    v.slide(.012, .178, .216, 1120, 19)
    v.slide(.035, .121, .128, 502, 8)
    v.knock(.162, 1.1, 302)
    v.knock(.187, .88, 551)
    v.knock(v.jitter(.222, .04), .41, 1085, .031)
    v.slide(.258, .169, .224, 1790, 16)
    v.knock(.308, .38, 375)
    v.knock(.415, 1.23, 392, .031)
    v.knock(.447, .89, 798)
    v.slide(.456, .117, .1, 317, 5)


def make(name, action, take):
    seed = f"field/{name}/{action}/{take}"
    if action in ("ShotWorld", "ShotLocal"):
        return shot(name, seed, action == "ShotLocal")
    durations = {"Dry": .14, "Switch": 14 / 30, "Equip": .3,
                 "Reload": RELOAD[name], "Bolt": 31 / 30, "Pump": .58}
    v = Voice(durations[action], seed, PROFILES[name][-1])
    if action == "Dry":
        v.knock(0, .39, 832, .01)
        v.knock(v.jitter(.014), 1.06, 529, .016)
        v.knock(v.jitter(.033), .24, 1082, .012)
        return v.finish(.18, .96)
    if action in ("Switch", "Equip"):
        switching = action == "Switch"
        if switching:
            v.slide(.001, .21, .134, 458, 12)
            v.knock(v.jitter(.126), .66, 412)
        offset = 7 / 30 if switching else 0
        v.slide(offset, .226, .12, 728, 13)
        v.knock(offset + v.jitter(.137), .81, 254)
        v.knock(offset + .168, .49, 786)
        return v.finish(.20, .96)
    if name == "Alder":
        alder(v, action == "Reload")
    elif name == "Kestrel":
        magazine(v)
    elif action == "Pump":
        pump(v)
    else:
        study_reload(v, name)
    return v.finish(.27, 1.06)


def catalog():
    for name in PROFILES:
        counts = {"ShotWorld": 8 if name in ("Kestrel", "Shrike") else 5, "ShotLocal": 4,
                  "Dry": 3, "Switch": 2, "Equip": 2, "Reload": 3}
        if name == "Alder":
            counts["Bolt"] = 3
        if name == "Osprey":
            counts["Pump"] = 3
        for action, count in counts.items():
            for take in range(1, count + 1):
                yield name, action, take
