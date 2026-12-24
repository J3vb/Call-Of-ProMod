"""Offline stereo approximation. No device access or playback."""

from array import array
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[2]
RATE = 48000
PROFILES = ("fire", "handling", "step", "heavy", "soft", "objective", "ambience", "menu", "impact", "tail",
            "passby", "bounce", "body", "blaze")


COVERS = ("open", "edge", "wall", "deep")


def build(folder):
    exe = Path(folder) / ("mix.exe" if sys.platform == "win32" else "mix")
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-pedantic",
                    "-I", ROOT / "CallOfProMod/Source/CallOfProMod", Path(__file__).with_name("MixTests.cpp"),
                    "-o", exe], check=True, timeout=90)
    return exe


def policy():
    """Exercise the portable C++ policy and use its actual settings."""
    with tempfile.TemporaryDirectory() as folder:
        lines = subprocess.check_output([build(folder)], text=True, timeout=15).splitlines()
    return [float(v) for v in lines[0].split()], dict(zip(
        PROFILES, [tuple(map(float, row.split())) for row in lines[1:]], strict=True))


def pcm(cue, frames):
    with wave.open(str(cue.path), "rb") as source:
        samples = array("h", source.readframes(frames))
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


class Scene:
    def __init__(self, seconds, settings):
        self.samples = array("d", [0.]) * (seconds * RATE * 2)
        constants, self.profiles = settings
        self.constants = constants[:4]
        self.covers = dict(zip(COVERS, zip(constants[4::2], constants[5::2]), strict=True))

    def add(self, time, samples, channels, profile, cm=None, pan=0., blocked=False):
        """Blocked is the plain wall. A name from COVERS picks another kind of cover."""
        omni, directional, muffle, hz = self.constants
        if isinstance(blocked, str):
            muffle, hz = self.covers[blocked]
            blocked = hz > 0
        _, inner, outer, gain, *_ = self.profiles[profile]
        if cm is not None:
            if channels != 1 or outer <= inner:
                raise ValueError("Spatial comparison needs a mono source and a distance profile")
            gain *= max(0., min(1., (outer - cm) / (outer - inner)))
            pan *= max(0., min(1., (cm - omni) / (directional - omni)))
            if blocked:
                gain *= muffle
        if gain <= 0:
            return
        left, right = gain * math.sqrt((1 - pan) / 2), gain * math.sqrt((1 + pan) / 2)
        alpha = 1 - math.exp(-2 * math.pi * hz / RATE)
        low = 0.
        start = round(time * RATE) * 2
        for i in range(min(len(samples) // channels, (len(self.samples) - start) // 2)):
            j = start + i * 2
            if channels == 2:
                self.samples[j] += gain * samples[2 * i]
                self.samples[j + 1] += gain * samples[2 * i + 1]
                continue
            sample = samples[i]
            if blocked:
                low += alpha * (sample - low)
                sample = low
            self.samples[j] += sample * left
            self.samples[j + 1] += sample * right

    def save(self, path):
        # Fade out a truncated ambience bed. Preserve all relative levels.
        for i in range(RATE // 4):
            self.samples[-1 - i] *= (i // 2) / (RATE / 8)
        peak = round(max(map(abs, self.samples))) / 32768
        if not 0 < peak <= .25:
            raise ValueError(f"{path.name}: silent or above the -12 dBFS preview limit")
        data = array("h", map(round, self.samples))
        if sys.byteorder != "little":
            data.byteswap()
        path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(path), "wb") as target:
            target.setparams((2, 2, RATE, 0, "NONE", ""))
            target.writeframes(data.tobytes())
        print(f"{path.name}: {len(data) / RATE / 2:.1f} s, peak {20 * math.log10(peak):.1f} dBFS")


def comparison(scene, samples, offset, profile, near, far):
    for i, (distance, pan, blocked) in enumerate((
        (near, -.85, False), (near, .85, False), (near, 0, False),
        (far, 0, False), (near, 0, True), (near, 0, False),
    )):
        scene.add(offset + i, samples, 1, profile, distance, pan, blocked)


def probe(out):
    # Original damped two-tone woodblock for checking routing without assets.
    samples = array("h")
    for i in range(RATE // 4):
        t = i / RATE
        ring = math.sin(math.tau * 490 * t) + .55 * math.sin(math.tau * 4100 * t)
        samples.append(round(14000 * min(1., 900 * t) * math.exp(-25 * t) * ring))
    scene = Scene(7, policy())
    comparison(scene, samples, .5, "step", 200, 1500)
    scene.save(out / "Probe.wav")


def render(cues, out):
    settings = policy()

    def get(key, spatial):
        if key not in cues or cues[key].spatial != spatial:
            raise ValueError(f"Expected {key} with spatial={spatial}")
        return cues[key]

    distance = Scene(13, settings)
    comparison(distance, pcm(get("Movement.Concrete.Walk01", True), RATE), .5, "step", 200, 1500)
    comparison(distance, pcm(get("Shots.Kestrel.World01", True), RATE), 6.5, "fire", 500, 8000)
    distance.save(out / "Distance.wav")

    scene = Scene(11, settings)

    def place(time, key, profile, cm=None, pan=0., blocked=False):
        cue = get(key, cm is not None)
        scene.add(time, pcm(cue, RATE * 11), cue.channels, profile, cm, pan, blocked)

    place(.2, "Interface.Menu.Select01", "menu")
    place(.8, "Environment.Courtyard.Air", "ambience")
    for i in range(12):
        place(1.35 + i / 3, f"Movement.Concrete.Walk0{1 + i % 4}", "step",
              220 + abs(i - 6) * 165, (i - 6) / 7, i < 3)
    for i in range(7):
        place(3.2 + i, f"Match.Case.Tick0{1 + i % 3}", "objective", 600, .4)
    for i in range(3):
        place(4.1 + .1 * i, f"Shots.Kestrel.World0{i + 1}", "fire", 3200, -.7)
    place(4.37, "Environment.Stone.Impact01", "ambience", 400, .75)
    place(6.7, "Shots.Kestrel.World04", "fire", 3200, -.7, True)
    place(8.2, "Shots.Kestrel.World05", "fire", 3200, -.7)
    scene.save(out / "Courtyard.wav")


def rooms(cues, out):
    """The same steps and shots twice: first as a ProMod match plays them, then with corners, thick walls and rooms."""
    settings = policy()
    # Each place: distance, side, what the straight line meets, what stands there, and the width of the room.
    places = ((500, -.5, False, "open", 7.), (700, .6, True, "edge", 7.), (700, .6, True, "wall", 5.), (900, -.6, True, "deep", 5.))
    scene = Scene(33, settings)
    with tempfile.TemporaryDirectory() as folder:
        exe = build(folder)

        def ring(samples, metres):
            text = "\n".join(str(v / 32768) for v in samples)
            lines = subprocess.check_output([exe, "room", str(metres)], input=text, text=True, timeout=30)
            return array("d", [float(v) * 32768 for v in lines.split()])

        for pas, start in ((False, .3), (True, 17.)):
            for number, (cm, pan, blocked, cover, metres) in enumerate(places):
                way = cover if pas else blocked
                for step in range(5):
                    samples = pcm(cues[f"Movement.Concrete.Walk0{1 + step % 4}"], RATE)
                    scene.add(start + number * 2.2 + step / 3, ring(samples, metres) if pas else samples, 1, "step", cm, pan, way)
                for shot in range(3):
                    scene.add(start + 9 + number * 1.7 + shot * .1, pcm(cues[f"Shots.Kestrel.World0{shot + 1}"], RATE * 3), 1,
                              "fire", cm, pan, way)
                scene.add(start + 9.2 + number * 1.7, pcm(cues["Shots.TailCarbine.Indoor01"], RATE * 2), 1, "tail", cm, pan, way)
    scene.save(out / "Rooms.wav")
