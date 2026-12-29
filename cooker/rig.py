"""Where the club's lights hang (x, z in studs, read from the place) and how the game orders them.

The game numbers each group's lights left to right, and moves every effect in mirrored columns counted from the
middle of the room outwards. This module does the same, so the app can name the right lights and preview them."""
from functools import lru_cache


def _floor():
    full = [-35, -29, -23, -17, -12, -6, 0, 6, 12, 17, 23, 29, 35]
    inner = [-12, -6, 0, 6, 12]
    outer = [-35, -29, -23, -17, 17, 23, 29, 35]
    mid, ends = [-17] + inner + [17], [-35, -29, -23, 23, 29, 35]
    columns = {-35: [-17, -12, 12, 17], -29: full[2:11], -23: full[1:12], -17: outer + inner, -12: mid + ends, -6: mid + ends,
               0: full, 6: ends + mid, 12: ends + mid, 17: inner + outer, 23: full[1:12], 29: full[2:11], 35: [-17, -12, 12, 17]}
    return [(x, z) for x, zs in columns.items() for z in zs]


def _tubes():
    side = list(range(-20, 21, 5))
    across = [(x, z) for x in range(-22, 23, 4) for z in (-26, 26)]
    return [(-39, z) for z in side] + across + [(39, z) for z in side]


POINTS = {
    "DANCE_FLOOR": _floor(),
    "PIXEL_TUBES": _tubes(),
    "MOVING_HEADS": [(-34, -18), (-34, 18), (-34, 0), (-22, 32), (-22, -32), (0, -32), (0, 32), (22, -32), (22, 32), (34, 18), (34, 0), (34, -18)],
    "SPOTLIGHTS": [(-50, -22), (-50, 22), (-19, -31), (-19, 31), (-6, -54), (6, -54), (19, 31), (19, -31), (50, 22), (50, -22)],
    "BLINDERS": [(-19, -31), (-17, 31), (-8, 31), (-6, -31), (8, -31), (8, 31), (17, 31), (19, -31)],
    "STROBES": [(-34, -9), (-34, 9), (-28, -31), (-28, 32), (28, -31), (28, 32), (35, -9), (35, 9)],
    "LASERS": [(-33, 0), (-32, -29), (-32, 29), (-14, -31), (-14, 31), (14, -31), (14, 31), (32, -29), (32, 29), (34, 0)],
}


def units(points):
    """One dict per light, in the order given, with its ranks: lr (left to right), col (0 = middle), row (0 = stage end),
    ring (0 = closest to the centre of the floor) and mirror (lr of the light on the other side)."""
    out = [{"x": x, "z": z} for x, z in points]

    def cluster(value, field, gap=2.5):
        n, last = 0, None
        for u in sorted(out, key=value):
            v = value(u)
            if last is not None and v - last > gap:
                n += 1
            u[field], last = n, v
        return n + 1

    for rank, u in enumerate(sorted(out, key=lambda u: (u["x"] * 1000 + u["z"], u["x"], u["z"]))):
        u["lr"] = rank
    cols = cluster(lambda u: abs(u["x"]), "col")
    rows = cluster(lambda u: u["z"], "row")
    rings = cluster(lambda u: (u["x"] ** 2 + u["z"] ** 2) ** 0.5, "ring", 1.5)
    for u in out:
        u["cols"], u["rows"], u["rings"] = cols, rows, rings
        twin = min(out, key=lambda v: (v["x"] + u["x"]) ** 2 + (v["z"] - u["z"]) ** 2)
        u["mirror"] = twin["lr"] if (twin["x"] + u["x"]) ** 2 + (twin["z"] - u["z"]) ** 2 < 16 else u["lr"]
    return out


@lru_cache(maxsize=None)
def group(name):
    return units(POINTS[name])


def count(name):
    return len(POINTS[name])


def fixtures(name, field, low, high):
    """The numbers (1-based, left to right) of the lights whose `field` rank is in [low, high): always both sides."""
    return sorted(u["lr"] + 1 for u in group(name) if low <= u[field] < high)


def steps(name, field):
    return group(name)[0][field + "s"]
