"""Where the club's lights hang (x, z in studs, read from the place) and how the game orders them.

The game numbers each group's lights left to right, and moves every effect in mirrored columns counted from the
middle of the room outwards. This module does the same, so the app can name the right lights and preview them."""
from functools import lru_cache


def _floor():
    """The 139 tiles sit on two grids a few tenths of a stud apart. The difference decides how the game numbers them."""
    span = lambda first, count: [round(first + 5.8 * k, 1) for k in range(count)]
    inner = [-17, -12, -6, 0, 6, 12, 17]
    ends = [-34.8, -29, -23.2, 23.2, 29, 34.8]
    half = {34.8: [-17.4, -11.6, 11.6, 17.4], 29: span(-23.2, 9), 23.2: span(-29, 11),
            17.4: [-34.8, -29, -23.2, -17.4, 17.4, 23.2, 29, 34.8], 17: inner[1:-1], 12: inner, 11.6: ends, 6: inner, 5.8: ends}
    columns = {sign * x: zs for x, zs in half.items() for sign in (-1, 1)}
    columns[0] = sorted(ends + inner[1:-1] + [-17, 17])
    return [(x, z) for x in sorted(columns) for z in columns[x]]


def _tubes():
    side = list(range(-20, 21, 5))
    across = [(x, z) for x in range(-22, 23, 4) for z in (-26, 26)]
    return [(-39, z) for z in side] + across + [(39, z) for z in side]


POINTS = {
    "DANCE_FLOOR": _floor(),
    "PIXEL_TUBES": _tubes(),
    "MOVING_HEADS": [(-34.16, -18.33), (-34.16, 18.33), (-34.13, 0), (-22.3, 31.88), (-22.17, -32.14), (0, -32.15), (0, 31.91), (22.17, -32.14),
                     (22.3, 31.88), (34.13, 0), (34.16, -18.33), (34.16, 18.33)],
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
    """The group's lights in the game's order: group(name)[n - 1] is fixture number n."""
    return sorted(units(POINTS[name]), key=lambda u: u["lr"])


def count(name):
    return len(POINTS[name])


def fixtures(name, field, low, high):
    """The numbers (1-based, left to right) of the lights whose `field` rank is in [low, high): always both sides."""
    return sorted(u["lr"] + 1 for u in group(name) if low <= u[field] < high)


def steps(name, field):
    return group(name)[0][field + "s"]
