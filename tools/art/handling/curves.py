"""Key tracks in seconds. Curves pass through every key and never overshoot one."""

from math import exp, sin, tau

from mathutils import Vector


def _slopes(times, values, hits):
    """Monotone tangents per component, arriving and leaving. A hit keeps its speed on arrival."""
    count, size = len(times), len(values[0])
    secants = [(values[i + 1] - values[i]) / (times[i + 1] - times[i]) for i in range(count - 1)]
    zero = Vector.Fill(size, 0)
    arrive, leave = [zero] * count, [zero] * count
    for i in range(count):
        if 0 < i < count - 1:
            a, b = secants[i - 1], secants[i]
            left, right = times[i] - times[i - 1], times[i + 1] - times[i]
            slope = [0 if x * y <= 0 else 3 * (left + right) / ((2 * right + left) / x + (right + 2 * left) / y)
                     for x, y in zip(a, b)]
            arrive[i] = leave[i] = Vector(slope)
        if hits[i] == "hit" and i:
            arrive[i] = secants[i - 1] * 2
        if hits[i] == "go" and i < count - 1:
            leave[i] = secants[i] * 2
    return arrive, leave


def follow(times, values, t, hits=None):
    """Value at t. The values may belong to moving anchors, so nothing is cached here."""
    if t <= times[0] or len(times) == 1:
        return values[0].copy()
    if t >= times[-1]:
        return values[-1].copy()
    i = max(k for k in range(len(times) - 1) if times[k] <= t)
    first, last = max(0, i - 1), min(len(times), i + 3)
    window = slice(first, last)
    arrive, leave = _slopes(times[window], values[window], (hits or [""] * len(times))[window])
    span = times[i + 1] - times[i]
    u = (t - times[i]) / span
    a, b = values[i], values[i + 1]
    m, n = leave[i - first] * span, arrive[i + 1 - first] * span
    return (a * (2 * u**3 - 3 * u**2 + 1) + m * (u**3 - 2 * u**2 + u)
            + b * (3 * u**2 - 2 * u**3) + n * (u**3 - u**2))


class Track:
    """Keys are (seconds, *vectors) with an optional last word: 'hit' stops dead, 'go' leaves at speed."""

    def __init__(self, keys):
        self.times, self.values, self.hits = [], [], []
        for key in keys:
            word = key[-1] if isinstance(key[-1], str) else ""
            parts = key[1:-1] if word else key[1:]
            self.times.append(key[0])
            self.values.append(Vector([x for part in parts for x in part]))
            self.hits.append(word)
        if any(b <= a for a, b in zip(self.times, self.times[1:])):
            raise ValueError(f"Keys out of order: {self.times}")

    def at(self, t):
        return follow(self.times, self.values, t, self.hits)


def ring(t, start, speed, damping):
    """A knock that rings out. Starts at zero, so it adds no jump."""
    age = t - start
    return sin(tau * speed * age) * exp(-damping * age) if age > 0 else 0.0
