"""What a gun file describes. Standard library only, so that the repository checks can read it."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Part:
    """A steel part heard with a shot: the loudest strike in a handling recording."""
    seconds: float  # After the shot.
    file: str
    gain: float = 1.
    pitch: float = 0.


@dataclass(frozen=True)
class Shot:
    """Recordings by their name in the library, and what is done to them. Pitch is in semitones."""
    near: tuple[str, ...]  # The front of the blast.
    body: tuple[str, ...]  # A longer recording under it: "mid" or "behind shooter" files.
    far: tuple[str, ...]
    dry: tuple[str, ...]
    parts: tuple[Part, ...] = ()
    pitch: float = 0.
    far_pitch: float | None = None  # The same as pitch when left out.
    dry_pitch: float = 0.
    seconds: float = .32  # Length of the close shot. The tail of the room or street is a separate sound.
    density: float = .56  # 0 keeps the recorded, very thin decay. Higher holds the body up behind the front.
    body_gain: float = .8
    tone: tuple[tuple[float, float], ...] = ()  # Points of (hertz, decibel). Straight lines between them.
    crack: float = 0.  # Extra decibels on the first 4 ms above 2 kHz.
    # A falling low sine: start and end in hertz, level against the blast, seconds to fall to a third.
    thump: tuple[float, float, float, float] = (150., 55., .2, .045)
    fronts: tuple[tuple[float, float], ...] = ()  # More blast fronts, as (delay, gain). Brakes and flash hiders.
    rasp: tuple[float, float] = (0., 0.)  # Flutter of the gas: hertz and depth from 0 to 1.
    loud: float = -27.  # Loudness in decibels over 400 ms. The engine saturates the shot until it gets there.
    action: float = .16  # Level of the parts in the sound everybody hears.
    stock: float = 180.  # Hertz of the knock in the shoulder.
    level: float = .55  # Peak. At most .57.
