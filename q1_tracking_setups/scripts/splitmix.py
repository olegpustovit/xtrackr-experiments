"""The random number rule used by the xtrackr simulation (SplitMix64), ported to Python.

xtrackr draws every random value from a stream keyed by (seed, session id, purpose).
We need the same streams here for two things:
  * to pick the same deterministic sample of sessions as `xtrackr replay sample`;
  * to rebuild the event IDs and order IDs that the simulation gives to each input event,
    so that we can look up each purchase in the database after a run.
Source: crates/xtrackr/src/replay/world.rs at the pinned xtrackr version.
"""

import uuid

MASK = (1 << 64) - 1

# Stream numbers, as in world.rs.
SAMPLE_STREAM = 0
GROUP_STREAM = 1
USER_STREAM = 2
ID_STREAM = 3


class SplitMix64:
    __slots__ = ("state",)

    def __init__(self, state: int):
        self.state = state & MASK

    @classmethod
    def keyed(cls, seed: int, session: int, stream: int) -> "SplitMix64":
        key = cls((session & MASK) ^ ((stream * 0xD1B54A32D192ED03) & MASK))
        return cls(seed ^ key.next())

    def next(self) -> int:
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        value = self.state
        value = ((value ^ (value >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        value = ((value ^ (value >> 27)) * 0x94D049BB133111EB) & MASK
        return value ^ (value >> 31)

    def uniform(self) -> float:
        """A number in [0, 1). xtrackr compares it with a probability."""
        return (self.next() >> 11) / float(1 << 53)

    def uuid_int(self) -> int:
        """A version 4 UUID as a 128-bit integer, as uuid::Builder::from_random_bytes builds it."""
        value = (self.next() << 64) | self.next()
        value &= ~(0xF << 76)
        value |= 0x4 << 76  # version 4
        value &= ~(0x3 << 62)
        value |= 0x2 << 62  # RFC 4122 variant
        return value


def uuid_text(value: int) -> str:
    return str(uuid.UUID(int=value))


def keep_in_sample(seed: int, session: int, per_million: int) -> bool:
    """The rule of `xtrackr replay sample`."""
    return SplitMix64.keyed(seed, session, SAMPLE_STREAM).next() % 1_000_000 < per_million
