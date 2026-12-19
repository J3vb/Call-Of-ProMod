"""Build local listening comparisons from the actual delivered PCM files."""

from sound import ASSETS, PREVIEW, add, db, edges, frames, gain, read, rms, silence, write


def excerpt(file, before, after):
    channels = read(ASSETS / file)
    parts = []
    for x in channels:
        part = x[-frames(before):] + x[:frames(after)]
        edges(part, .16, .34)
        parts.append(part)
    return parts


def demo(name, channels, boost):
    out = [gain(x, 10 ** (boost / 20)) for x in channels]
    peak = max(max(map(abs, x)) for x in out)
    print(f"{name} peak {db(peak):.2f} dBFS, left RMS {db(rms(out[0])):.2f} dBFS")
    if db(peak) > -4:
        raise ValueError(f"{name} has insufficient headroom")
    write(PREVIEW / f"Environment_{name}.wav", *out)


def contrast():
    """Repeat an identical dry sequence over the raw wrap, with no fade at the join."""
    dry = silence(4)
    for i, material in enumerate(("Metal", "Stone")):
        for j, action in enumerate(("Contact01", "Impact01", "Contact02", "Impact02")):
            cue, = read(ASSETS / f"{material}/{action}.wav")
            add(dry, cue, .20 + i * 1.94 + j * .46)
    mix = []
    for bed in excerpt("Courtyard/Air.wav", 2, 5):
        x = silence(11)
        add(x, dry)
        add(x, bed, 4)
        add(x, dry, 7)
        mix.append(x)
    demo("Contrast", mix, 3)


def spaces():
    scenes = [("Courtyard/Air", "Courtyard/Bird"),
              ("Rooftops/Traffic", "Rooftops/Canvas"),
              ("Training/Room", "Training/Vent")]
    mix = [silence(21), silence(21)]
    for i, (bed, detail) in enumerate(scenes):
        for channel, part in zip(mix, excerpt(bed + ".wav", 1.5, 5.5)):
            add(channel, part, i * 7)
        for j in range(3):
            cue, = read(ASSETS / f"{detail}{j + 1:02}.wav")
            for channel in mix:
                add(channel, cue, i * 7 + 2.45 + j * 1.47)
    demo("Spaces", mix, 11)


def surfaces():
    mix = silence(20)
    for i, material in enumerate(("Metal", "Stone", "Sand", "Wood")):
        for j in range(4):
            for action, offset in (("Contact", .15), ("Impact", .67)):
                cue, = read(ASSETS / f"{material}/{action}{j + 1:02}.wav")
                add(mix, cue, i * 5 + j * 1.21 + offset)
    demo("Surfaces", [mix], 4)


if __name__ == "__main__":
    contrast()
    spaces()
    surfaces()
