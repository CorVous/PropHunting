"""Builds Assets/Resources/PropHunt/models_handmade.bytes: the twelve small props no pack on the mirror has (tool wall,
trough, mailbox, watering can, garden tap, mop, broom, shed, laundry basket, towels, shoes, fuel pump), modelled here
in the rounded, chunky style of the KayKit and Kenney packs. They were plain boxes before (2026-12-21).

    python Tools/make_handmade.py [out.bytes] [--sheet picture.png]

Each keeps the old model's name and lies exactly in the old model's bounds, so the generator's sizes and the maps do
not change. PropPrefabBaker.LoadReplacements reads the file after models.bytes and models_quaternius.bytes. To put a
change in the project without the full bake, use PropHunt > Update handmade props (PropPrefabBaker.cs).
Plain code, no generator models: metres, +Y up, front +Z, base at y 0."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import quaternius_lib as qlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'Assets', 'Resources', 'PropHunt')
OUT = os.path.join(RES, 'models_handmade.bytes')
PUMP = ((-0.30, 0.0, -0.20), (0.36, 1.70, 0.20))      # the old pump was made in PropPrefabBaker, not in models.bytes

WOOD, WOOD_D, WOOD_L = (201, 151, 104), (160, 112, 74), (226, 184, 136)
RED, RED_D, RED_L = (196, 84, 72), (150, 62, 56), (214, 108, 92)
STEEL, STEEL_D, STEEL_L = (126, 134, 146), (88, 94, 104), (176, 184, 194)
WHITE, WHITE_D = (236, 236, 228), (208, 208, 200)
BLUE, BLUE_D, BLUE_L = (92, 156, 176), (66, 118, 138), (134, 188, 204)
GREEN, GREEN_D = (78, 150, 96), (60, 122, 78)
YELLOW, DARK = (236, 200, 84), (52, 54, 62)


# ------------------------------------------------------------------ building
class Model:
    """closed pieces, each a list of polygons over its own points; a piece's faces are turned to point outward"""
    def __init__(self): self.v, self.n, self.c = [], [], []

    def add(self, P, F, col, crease=40.0, M=None, inside=False, hide=None):
        """P points, F polygons (index lists), col one colour or one per polygon; normals are shared across edges
        flatter than `crease` degrees; faces turned toward `hide` (a direction in the piece's own frame) are left out"""
        P = np.asarray(P, dtype=float)
        if M is not None: P = P @ M[:3, :3].T + M[:3, 3]
        many = isinstance(col, list)
        T, C = [], []
        for i, f in enumerate(F):
            for k in range(1, len(f) - 1):
                T.append((f[0], f[k], f[k + 1])); C.append(col[i] if many else col)
        T = np.array(T); C = np.array(C, dtype=np.uint8)
        tv = P[T]
        if (np.einsum('ij,ij->i', tv[:, 0], np.cross(tv[:, 1], tv[:, 2])).sum() < 0) != inside:
            T = T[:, ::-1]; tv = P[T]
        cr = np.cross(tv[:, 1] - tv[:, 0], tv[:, 2] - tv[:, 0]); l = np.linalg.norm(cr, axis=1)
        ok = l > 1e-10; T, C, tv, cr, l = T[ok], C[ok], tv[ok], cr[ok], l[ok]
        fn = cr / l[:, None]
        if hide is not None:
            h = np.asarray(hide, float) if M is None else M[:3, :3] @ np.asarray(hide, float)
            ok = fn @ (h / np.linalg.norm(h)) < 0.99; T, C, tv, cr, fn = T[ok], C[ok], tv[ok], cr[ok], fn[ok]
        _, wid = np.unique(np.round(P, 5), axis=0, return_inverse=True); wid = np.asarray(wid).reshape(-1)
        at = {}
        for t in range(len(T)):
            for k in range(3): at.setdefault(int(wid[T[t, k]]), []).append(t)
        cc = math.cos(math.radians(crease)); nn = np.zeros((len(T), 3, 3))
        for t in range(len(T)):
            for k in range(3):
                near = at[int(wid[T[t, k]])]
                s = sum(cr[u] for u in near if fn[u] @ fn[t] >= cc)
                nn[t, k] = s / np.linalg.norm(s)
        self.v.append(tv.reshape(-1, 3)); self.n.append(nn.reshape(-1, 3)); self.c.append(np.repeat(C, 3, 0))

    def entry(self, name, mn, mx):
        """the model stretched the last few millimetres to the old bounds, equal corners shared"""
        v, n, c = np.concatenate(self.v), np.concatenate(self.n), np.concatenate(self.c)
        lo, hi = v.min(0), v.max(0); mn, mx = np.array(mn, float), np.array(mx, float)
        s = (mx - mn) / (hi - lo)
        if np.abs(s - 1).max() > 0.12: print('  %s is stretched: %s (made %s .. %s)' % (name, np.round(s, 3), np.round(lo, 3), np.round(hi, 3)))
        v = (v - lo) * s + mn
        n = n / s; n /= np.linalg.norm(n, axis=1)[:, None]
        key = np.concatenate([np.round(v * 1e5), np.round(n * 127), c], 1).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        return dict(name=name, parent='', pivot=(0.0, 0.0, 0.0), mn=tuple(mn), mx=tuple(mx), v=v[first], n=n[first], c=c[first], t=np.asarray(inv).reshape(-1))


def move(x=0, y=0, z=0):
    M = np.eye(4); M[:3, 3] = (x, y, z); return M


def turn(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); M = np.eye(4)
    i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]
    M[i, i] = c; M[j, j] = c; M[i, j] = -s; M[j, i] = s
    return M


def box(m, mn, mx, col, ch=0.008, M=None):
    """a box with its edges cut at 45 degrees; the cut is shaded smooth, so the edge reads as rounded"""
    mn, mx = np.minimum(mn, mx).astype(float), np.maximum(mn, mx).astype(float)
    c, h = (mn + mx) / 2, (mx - mn) / 2
    ch = min(ch, 0.45 * h.min())
    if ch <= 0:
        P = [c + h * (x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        m.add(P, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], col, 30, M); return
    P, idx = [], {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for a in range(3):
                    q = h - ch; q[a] = h[a]
                    idx[(sx, sy, sz, a)] = len(P); P.append(c + q * (sx, sy, sz))
    F = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            f = []
            for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                k = [0, 0, 0]; k[a] = s; k[b] = u; k[d] = w; f.append(idx[(*k, a)])
            F.append(f if s > 0 else f[::-1])
        for u in (-1, 1):
            for w in (-1, 1):                               # the edge along a, between faces b and d
                k0 = [0, 0, 0]; k0[a] = -1; k0[b] = u; k0[d] = w; k1 = list(k0); k1[a] = 1
                f = [idx[(*k0, b)], idx[(*k1, b)], idx[(*k1, d)], idx[(*k0, d)]]
                F.append(f if u * w < 0 else f[::-1])
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                f = [idx[(sx, sy, sz, a)] for a in range(3)]
                F.append(f if sx * sy * sz > 0 else f[::-1])
    m.add(P, F, col, 30, M)


def loft(m, rings, col, crease=40.0, M=None, closed=False):
    """rings of equal length joined one to the next; ends capped, or joined to each other when closed"""
    n = len(rings[0]); P = np.concatenate([np.asarray(r, float) for r in rings]); F, C = [], []
    R = len(rings)
    for i in range(R if closed else R - 1):
        j = (i + 1) % R
        for k in range(n):
            F.append([i * n + k, i * n + (k + 1) % n, j * n + (k + 1) % n, j * n + k])
            C.append(col[i] if isinstance(col, list) else col)
    if not closed:
        F.append(list(range(n))[::-1]); C.append(col[0] if isinstance(col, list) else col)
        F.append([(R - 1) * n + k for k in range(n)]); C.append(col[-1] if isinstance(col, list) else col)
    m.add(P, F, C, crease, M)


def lathe(m, prof, col, seg=16, crease=40.0, M=None, closed=False):
    """profile [(radius, y), ...] turned about Y"""
    a = np.arange(seg) * 2 * math.pi / seg + math.pi / seg
    loft(m, [np.stack([max(r, 1e-4) * np.cos(a), np.full(seg, y), max(r, 1e-4) * np.sin(a)], 1) for r, y in prof], col, crease, M, closed)


def tube(m, path, r, col, seg=8, M=None, closed=False, flat=1.0, crease=50.0):
    """a round bar along a path; r one radius or one per point; flat squashes it across"""
    p = np.asarray(path, float); n = len(p); r = np.broadcast_to(np.asarray(r, float), (n,))
    if closed: d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else: d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    u = np.cross(d[0], (0, 1, 0) if abs(d[0][1]) < 0.9 else (1, 0, 0)); u /= np.linalg.norm(u)
    a = np.arange(seg) * 2 * math.pi / seg + math.pi / seg; rings = []
    for i in range(n):
        u = u - d[i] * (u @ d[i]); u /= np.linalg.norm(u); w = np.cross(d[i], u)
        rings.append(p[i] + r[i] * (np.outer(np.cos(a), u) + flat * np.outer(np.sin(a), w)))
    loft(m, rings, col, crease, M, closed)


def prism(m, poly, z0, z1, col, M=None, ch=0.0, crease=30.0, back=True):
    """a flat outline (x, y) given thickness in z; ch cuts its two rims (only the front one without a back:
    a panel that lies on something)"""
    q = np.asarray(poly, float); n = len(q)
    if ch > 0:
        e = np.roll(q, -1, 0) - q; e /= np.linalg.norm(e, axis=1)[:, None]
        area = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()
        nr = np.stack([-e[:, 1], e[:, 0]], 1) * (1 if area > 0 else -1)
        b = nr + np.roll(nr, 1, 0); b /= np.maximum((b * b).sum(1), 0.5)[:, None] / 2
        q2 = q + b * ch
        rs = [(q2, z0), (q, z0 + ch), (q, z1 - ch), (q2, z1)] if back else [(q, z0), (q, z1 - ch), (q2, z1)]
    else: rs = [(q, z0), (q, z1)]
    # caps as fans from the middle, so an outline may be slightly hollow
    P, F = [], []
    for k, (o, z) in enumerate(rs):
        P += [(x, y, z) for x, y in o]
        if k: F += [[(k - 1) * n + i, (k - 1) * n + (i + 1) % n, k * n + (i + 1) % n, k * n + i] for i in range(n)]
    for k, rev in ((0, True), (len(rs) - 1, False)):
        c = len(P); P.append((*rs[k][0].mean(0), rs[k][1]))
        F += [([c, k * n + (i + 1) % n, k * n + i] if rev else [c, k * n + i, k * n + (i + 1) % n]) for i in range(n)]
    m.add(P, F, col, crease, M, hide=None if back else (0, 0, -1))


def rrect(w, d, r, seg=4):
    """a rounded rectangle's outline, w by d, about the origin"""
    out = []
    for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            out.append((cx * (w / 2 - r) + r * math.cos(a), cy * (d / 2 - r) + r * math.sin(a)))
    return np.array(out)


def flat_ring(o, y): return np.stack([o[:, 0], np.full(len(o), y), o[:, 1]], 1)


def circle(n, r, cx=0, cy=0, a0=0): return [(cx + r * math.cos(a0 + 2 * math.pi * k / n), cy + r * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def bend(pts, r, seg=4):
    """a path with its inner corners rounded to radius r"""
    p = [np.asarray(q, float) for q in pts]; out = [p[0]]
    for i in range(1, len(p) - 1):
        a, b = p[i - 1] - p[i], p[i + 1] - p[i]; la, lb = np.linalg.norm(a), np.linalg.norm(b); k = min(r, la * 0.49, lb * 0.49)
        s, e = p[i] + a / la * k, p[i] + b / lb * k
        for j in range(seg + 1):
            t = j / seg; out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * p[i] + t * t * e)
    out.append(p[-1]); return out


# ------------------------------------------------------------------ the props
def toolwall():
    m = Model()
    # the chest: feet, a body, three drawers with bar pulls, a thick top with a lip
    for x in (-0.68, 0.68):
        for z in (-0.17, 0.14): box(m, (x - 0.06, 0, z - 0.05), (x + 0.06, 0.07, z + 0.05), DARK, 0.012)
    box(m, (-0.78, 0.05, -0.25), (0.78, 0.83, 0.205), RED, 0.022)
    for i, (y0, y1) in enumerate(((0.10, 0.34), (0.36, 0.58), (0.60, 0.79))):
        box(m, (-0.735, y0, 0.19), (0.735, y1, 0.232), RED_L if i == 2 else RED, 0.014)
        y = y1 - 0.055
        tube(m, [(-0.27, y, 0.225), (-0.27, y, 0.255), (0.27, y, 0.255), (0.27, y, 0.225)], 0.0135, STEEL_L, 8)
        box(m, (0.52, y - 0.028, 0.228), (0.66, y + 0.022, 0.238), WHITE, 0.003)
    box(m, (-0.80, 0.82, -0.268), (0.80, 0.885, 0.245), STEEL_D, 0.014)
    # the board: a pale panel in a frame, rows of holes
    box(m, (-0.77, 0.87, -0.262), (0.77, 2.02, -0.236), WOOD_L, 0.004)
    for x in (-0.80, 0.745): box(m, (x, 0.87, -0.268), (x + 0.055, 2.05, -0.212), WOOD_D, 0.010)
    box(m, (-0.80, 1.995, -0.268), (0.80, 2.05, -0.210), WOOD_D, 0.010)
    for i in range(13):
        for j in range(8):
            x, y = -0.66 + i * 0.11, 0.97 + j * 0.135; s = 0.0085
            m.add([(x - s, y, -0.2335), (x, y - s, -0.2335), (x + s, y, -0.2335), (x, y + s, -0.2335)], [[0, 1, 2, 3]], (140, 104, 74), inside=True)
    zb = -0.236
    def peg(x, y): tube(m, [(x, y, zb), (x, y, zb + 0.045)], 0.007, STEEL_D, 6)
    # a hand saw, blade down to the right
    M = move(-0.42, 1.80, zb + 0.022) @ turn('z', -8)
    prism(m, [(-0.13, 0.055), (0.30, 0.02), (0.30, -0.03), (-0.13, -0.085)], -0.005, 0.005, STEEL_L, M)
    prism(m, [(0.30 - 0.43 * k / 16, -0.03 - 0.055 * k / 16 - (0.012 if k % 2 else 0)) for k in range(17)] + [(-0.13, -0.06), (0.30, -0.012)], -0.0045, 0.0045, STEEL, M)
    prism(m, [(-0.11, 0.07), (-0.11, -0.095), (-0.16, -0.10), (-0.175, -0.05), (-0.225, -0.10), (-0.25, -0.075), (-0.235, 0.03), (-0.255, 0.065), (-0.21, 0.085)], -0.014, 0.014, WOOD_D, M, 0.005)
    # a claw hammer hanging by its head
    M = move(-0.55, 1.42, zb + 0.03)
    tube(m, [(0, 0.03, 0), (0, -0.10, 0), (0, -0.20, 0), (0, -0.26, 0)], [0.012, 0.012, 0.017, 0.015], WOOD_D, 8, M)
    lathe(m, [(0.020, -0.105), (0.027, -0.098), (0.027, -0.075), (0.018, -0.062), (0.020, 0.02)], STEEL_D, 10, 40, M @ move(0, 0.045, 0) @ turn('z', -90))
    prism(m, [(0.01, 0.068), (0.05, 0.062), (0.095, 0.022), (0.06, 0.036), (0.01, 0.022)], -0.018, 0.018, STEEL_D, M, 0.004)
    # three spanners, long to short
    for k, (x, L) in enumerate(((-0.30, 0.27), (-0.20, 0.23), (-0.115, 0.19))):
        M = move(x, 1.47, zb + 0.018); w = 0.036 - 0.004 * k
        prism(m, circle(12, w), -0.007, 0.007, STEEL_L, M, 0.002)
        prism(m, circle(6, w * 0.5), 0.006, 0.0085, STEEL_D, M)
        prism(m, [(-0.011, 0), (-0.011, -L), (0.011, -L), (0.011, 0)], -0.006, 0.006, STEEL_L, M, 0.002)
        prism(m, [(-0.012, -L + 0.02), (-w, -L - 0.005), (-w, -L - 0.05), (-w * 0.45, -L - 0.066), (-w * 0.42, -L - 0.024), (w * 0.42, -L - 0.024), (w * 0.45, -L - 0.066), (w, -L - 0.05), (w, -L - 0.005), (0.012, -L + 0.02)], -0.007, 0.007, STEEL_L, M)
    # screwdrivers in a rail
    box(m, (0.05, 1.47, zb - 0.004), (0.37, 1.505, zb + 0.055), WOOD_D, 0.006)
    for k, c in enumerate((RED, YELLOW, BLUE, GREEN)):
        M = move(0.095 + 0.077 * k, 1.505, zb + 0.030)
        lathe(m, [(0.012, 0), (0.019, 0.012), (0.019, 0.075), (0.012, 0.092), (0.004, 0.095)], c, 8, 40, M)
        lathe(m, [(0.0055, -0.14 + 0.02 * k), (0.0055, 0.004)], STEEL_L, 6, 60, M)
    # a spirit level, a roll of tape, a hanging coil of cord
    box(m, (0.10, 1.76, zb), (0.62, 1.835, zb + 0.032), YELLOW, 0.007)
    for x in (0.15, 0.57): box(m, (x - 0.025, 1.775, zb + 0.028), (x + 0.025, 1.82, zb + 0.036), DARK, 0.003)
    box(m, (0.325, 1.785, zb + 0.028), (0.395, 1.812, zb + 0.038), (150, 206, 130), 0.005)
    peg(0.60, 1.52)
    for k in range(3):
        a = np.arange(16) * 2 * math.pi / 16; r = 0.105 - 0.008 * k
        tube(m, np.stack([0.60 + r * np.cos(a), 1.42 + 0.004 * k + r * 1.12 * np.sin(a), np.full(16, zb + 0.014 + 0.013 * k)], 1), 0.010, GREEN if k != 1 else GREEN_D, 6, closed=True)
    # on the top: a vice, a paint tin and a small box
    M = move(-0.52, 0.885, 0.05)
    box(m, (-0.075, 0, -0.085), (0.075, 0.03, 0.085), BLUE_D, 0.008, M); box(m, (-0.05, 0.02, -0.06), (0.05, 0.10, 0.03), BLUE_D, 0.012, M)
    box(m, (-0.07, 0.085, 0.0), (0.07, 0.145, 0.035), BLUE, 0.008, M); box(m, (-0.07, 0.05, 0.062), (0.07, 0.145, 0.10), BLUE, 0.008, M)
    tube(m, [(0, 0.07, 0.02), (0, 0.07, 0.145)], 0.014, STEEL_L, 8, M); tube(m, [(-0.06, 0.07, 0.138), (0.06, 0.07, 0.138)], 0.008, STEEL_L, 6, M)
    M = move(0.52, 0.885, -0.06)
    lathe(m, [(0.066, 0), (0.070, 0.005), (0.070, 0.012), (0.066, 0.016), (0.066, 0.118), (0.071, 0.122), (0.071, 0.134), (0.058, 0.136), (0.056, 0.130), (0.02, 0.130)], [STEEL_L] * 3 + [WHITE] + [STEEL_L] * 5, 16, 35, M)
    box(m, (0.22, 0.885, -0.12), (0.38, 0.965, 0.0), WOOD, 0.008)
    return m


def trough():
    m = Model()
    # three planks a side with gaps between, end boards, two splayed trestles, iron straps, a rim, water
    for s in (-1, 1):
        for k in range(3):
            y0 = 0.225 + k * 0.105; z = 0.186 + k * 0.014
            box(m, (-0.765, y0, s * z), (0.765, y0 + 0.100, s * (z + 0.036)), (WOOD, WOOD_L, WOOD)[k] if s > 0 else (WOOD_L, WOOD, WOOD)[k], 0.009)
        for k in range(2):
            y0 = 0.225 + k * 0.158
            box(m, (s * 0.725, y0, -0.205 - 0.014 * k), (s * 0.768, y0 + 0.153, 0.205 + 0.014 * k), WOOD if k else WOOD_L, 0.009)
        box(m, (-0.80, 0.525, s * 0.196), (0.80, 0.55, s * 0.250), WOOD_D, 0.008)
        box(m, (s * 0.722, 0.525, -0.20), (s * 0.80, 0.549, 0.20), WOOD_D, 0.008)
        for x in (-0.38, 0.38):     # straps bent round the side
            prism(m, [(s * 0.200, 0.215), (s * 0.224, 0.215), (s * 0.258 * 0.965, 0.53), (s * 0.225, 0.53)], x - 0.022, x + 0.022, STEEL_D, turn('y', 90) @ np.diag([-1., 1, 1, 1]), 0.003)
            for y, z in ((0.27, 0.231), (0.375, 0.243), (0.48, 0.2495 - 0.003)):
                lathe(m, [(0.010, 0), (0.010, 0.003), (0.005, 0.006)], STEEL_L, 6, 60, move(x, y, s * (z - 0.004)) @ turn('x', 90 * s))
        # a trestle: two splayed legs, a cross beam under the floor, a stretcher
        x = s * 0.56
        for t in (-1, 1):
            prism(m, [(t * 0.235, 0), (t * 0.165, 0), (t * 0.115, 0.225), (t * 0.185, 0.225)], x - 0.038, x + 0.038, WOOD_D, turn('y', 90), 0.007)
        box(m, (x - 0.045, 0.165, -0.215), (x + 0.045, 0.232, 0.215), WOOD_D, 0.009)
        box(m, (x - 0.02, 0.06, -0.17), (x + 0.02, 0.10, 0.17), WOOD_D, 0.007)
    box(m, (-0.60, 0.065, -0.022), (0.60, 0.10, 0.022), WOOD_D, 0.007)
    box(m, (-0.75, 0.205, -0.195), (0.75, 0.235, 0.195), WOOD_D, 0.006)
    # the water, a little darker at the edge, with two ripples
    box(m, (-0.735, 0.24, -0.208), (0.735, 0.487, 0.208), BLUE, 0.004)
    for x, z, r in ((-0.30, 0.03, 0.10), (-0.30, 0.03, 0.055), (0.36, -0.05, 0.075)):
        a = np.arange(18) * 2 * math.pi / 18
        loft(m, [np.stack([x + (r + o) * np.cos(a), np.full(18, y), z + (r + o) * np.sin(a)], 1) for o, y in ((-0.006, 0.486), (0, 0.4905), (0.006, 0.486))], BLUE_L, closed=True)
    return m


def mailbox():
    m = Model()
    # a post on a mound of stones, with a braced shelf
    box(m, (-0.045, 0, -0.045), (0.045, 1.01, 0.045), WOOD_D, 0.010)
    for x, z, r, h in ((-0.07, 0.05, 0.055, 0.06), (0.065, 0.055, 0.06, 0.075), (0.07, -0.06, 0.055, 0.055), (-0.06, -0.065, 0.062, 0.07), (0.0, 0.10, 0.045, 0.045), (0.0, -0.105, 0.045, 0.05)):
        lathe(m, [(r * 0.9, 0), (r, h * 0.35), (r * 0.72, h * 0.8), (r * 0.3, h)], STEEL if x > 0 else STEEL_L, 7, 20, move(x, 0, z) @ turn('y', 700 * x + 300 * z))
    for s in (-1, 1): prism(m, [(s * 0.04, 0.80), (s * 0.04, 0.86), (s * 0.135, 0.99), (s * 0.175, 0.99)], -0.022, 0.022, WOOD, turn('y', -90), 0.006)
    box(m, (-0.112, 0.985, -0.19), (0.112, 1.018, 0.19), WOOD, 0.007)
    # the box: a rounded top over straight sides, a ribbed front rim, a door that fills the arch
    def arch(w, h0, h1, n=9): return [(-w, h0), (w, h0)] + [(w * math.cos(a), h1 + w * 1.0 * math.sin(a)) for a in np.linspace(0, math.pi, n)]
    B = 1.016
    prism(m, arch(0.100, B, B + 0.125), -0.185, 0.175, RED, None, 0.006, 35)
    prism(m, arch(0.107, B, B + 0.125), 0.150, 0.180, RED_D, None, 0.004, 35)
    prism(m, arch(0.107, B, B + 0.125), -0.190, -0.165, RED_D, None, 0.004, 35)
    prism(m, arch(0.088, B + 0.012, B + 0.125), 0.176, 0.190, RED_L, None, 0.004, 35)
    tube(m, [(-0.022, B + 0.185, 0.188), (-0.022, B + 0.185, 0.198), (0.022, B + 0.185, 0.198), (0.022, B + 0.185, 0.188)], 0.006, STEEL_L, 6)
    prism(m, [(-0.055, B + 0.075), (0.055, B + 0.075), (0.055, B + 0.115), (-0.055, B + 0.115)], 0.188, 0.194, WHITE, None, 0.002)
    prism(m, [(-0.055, B + 0.115), (0, B + 0.090), (0.055, B + 0.115)], 0.193, 0.1965, WHITE_D)
    # the flag, up, on a round pivot
    lathe(m, [(0.017, 0), (0.017, 0.018), (0.010, 0.022)], STEEL_D, 10, 40, move(0.099, B + 0.085, 0.06) @ turn('z', -90))
    box(m, (0.112, B + 0.075, 0.051), (0.121, 1.295, 0.069), YELLOW, 0.003)
    prism(m, [(0.060, 1.30), (0.060, 1.235), (-0.035, 1.235), (-0.015, 1.2675), (-0.035, 1.30)], 0.112, 0.123, YELLOW, np.array([[0, 0, 1., 0], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1]]), 0.002)
    return m


def watering_can():
    m = Model(); Z = -0.055; c = move(0, 0, Z)
    lathe(m, [(0.094, 0), (0.101, 0.006), (0.101, 0.020), (0.096, 0.026), (0.092, 0.115), (0.088, 0.185), (0.093, 0.190), (0.093, 0.203), (0.087, 0.209), (0.080, 0.209), (0.078, 0.196), (0.02, 0.194)],
          [BLUE_D] * 3 + [BLUE] * 2 + [BLUE_D] * 5 + [(58, 74, 84)], 20, 35, c)
    # half the top is closed by a sloping hood
    a = np.linspace(0, math.pi, 11)
    rim = [(0.084 * math.cos(t), 0.203, Z + 0.084 * math.sin(t)) for t in a]; top = [(0.080 * math.cos(t) * 0.92, 0.203 + 0.034 * math.sin(t) ** 0.6 * 0.55 + 0.004, Z + 0.080 * math.sin(t) * 0.80) for t in a]
    P = rim + top + [(0, 0.228, Z)]; n = len(a)
    F = [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)] + [[n + i, n + i + 1, 2 * n] for i in range(n - 1)] + [[0, n, 2 * n], [n - 1, 2 * n, 2 * n - 1], [0, 2 * n, n - 1]] + [[i, 0, i + 1] for i in range(1, n - 1)]
    m.add(P, F, BLUE, 45)
    # the spout: wide at the belly, narrow at the neck, with a stay; the rose is a dish with holes
    d = np.array([0, 0.168, 0.172]); s0 = np.array([0, 0.052, Z + 0.075])
    tube(m, [s0, s0 + d * 0.33, s0 + d * 0.7, s0 + d * 1.0], [0.036, 0.026, 0.018, 0.015], BLUE, 12)
    M = move(*(s0 + d * 0.97)) @ turn('x', 46)
    lathe(m, [(0.014, 0), (0.019, 0.006), (0.044, 0.038), (0.049, 0.042), (0.049, 0.052), (0.040, 0.058), (0.02, 0.063)], [BLUE_D] * 3 + [BLUE_L] * 3, 16, 35, M)
    for r, k in ((0.0, 1), (0.018, 6), (0.034, 10)):
        for i in range(k):
            t = 2 * math.pi * i / k; lathe(m, [(0.0034, 0.05), (0.0034, 0.0650 if r < 0.02 else 0.0650 - (r - 0.02) * 0.25)], DARK, 5, 60, M @ move(r * math.cos(t), 0, r * math.sin(t)))
    tube(m, [(0, 0.196, Z + 0.080), (0, 0.186, Z + 0.158)], 0.0055, BLUE_D, 6)
    # the back handle and the carrying handle over the top
    tube(m, bend([(0, 0.175, Z - 0.082), (0, 0.205, Z - 0.165), (0, 0.150, Z - 0.198), (0, 0.055, Z - 0.150), (0, 0.045, Z - 0.088)], 0.05, 4), 0.0125, BLUE_D, 8)
    tube(m, bend([(0, 0.196, Z - 0.085), (0, 0.300, Z - 0.070), (0, 0.300, Z + 0.055), (0, 0.215, Z + 0.062)], 0.05, 4), 0.0125, BLUE_D, 8)
    return m


def tap():
    m = Model(); zp = -0.203
    # a post with a sloped cap, a copper pipe clipped to it
    box(m, (-0.050, 0, zp - 0.05), (0.050, 0.90, zp + 0.05), WOOD_D, 0.010)
    loft(m, [flat_ring(rrect(w, w, 0.006, 1), y) for w, y in ((0.10, 0.895), (0.112, 0.902), (0.112, 0.918), (0.06, 0.944), (0.03, 0.95))], WOOD, 25, move(0, 0, zp + 0.004))
    PIPE = (190, 122, 84); BR, BR_D = (216, 176, 96), (180, 140, 72)
    tube(m, bend([(0, 0.0, zp + 0.075), (0, 0.76, zp + 0.075), (0, 0.76, zp + 0.13)], 0.04, 4), 0.016, PIPE, 8)
    for y in (0.22, 0.55): box(m, (-0.034, y - 0.013, zp + 0.045), (0.034, y + 0.013, zp + 0.095), STEEL, 0.006)
    # the tap: a hex nut, a body, a spout that turns down, a wheel on a stem
    lathe(m, [(0.027, 0.0), (0.030, 0.004), (0.030, 0.024), (0.027, 0.028)], BR_D, 6, 20, move(0, 0.76, zp + 0.10) @ turn('x', 90))
    tube(m, bend([(0, 0.76, zp + 0.125), (0, 0.76, zp + 0.215), (0, 0.675, zp + 0.222)], 0.045, 5), 0.021, BR, 10)
    lathe(m, [(0.021, 0.0), (0.027, 0.003), (0.027, 0.018), (0.021, 0.021)], BR_D, 10, 35, move(0, 0.668, zp + 0.222))
    lathe(m, [(0.024, 0), (0.024, 0.030), (0.016, 0.038), (0.009, 0.040), (0.009, 0.078)], BR, 10, 35, move(0, 0.765, zp + 0.155))
    a = np.arange(16) * 2 * math.pi / 16
    tube(m, np.stack([0.046 * np.cos(a), np.full(16, 0.842), zp + 0.155 + 0.046 * np.sin(a)], 1), 0.0095, RED, 6, closed=True)
    for t in (0, 90): tube(m, [(-0.044, 0, 0), (0.044, 0, 0)], 0.007, RED, 6, move(0, 0.842, zp + 0.155) @ turn('y', t + 45))
    lathe(m, [(0.014, -0.008), (0.014, 0.010), (0.006, 0.013)], RED_D, 8, 40, move(0, 0.842, zp + 0.155))
    # the hose: one length, from the tap down into a coil on the ground, its nozzle on top
    pts = bend([(0, 0.67, zp + 0.222), (0, 0.50, zp + 0.225), (0.05, 0.20, zp + 0.19), (0.18, 0.105, 0.0)], 0.12, 5)
    cz = 0.030; turns = 3.4; N = int(turns * 18)
    a0 = math.atan2(-cz, 0.19)
    for k in range(N + 1):
        t = k / N; an = a0 + turns * 2 * math.pi * t; r = 0.196 - 0.012 * math.sin(3 * t * math.pi) - 0.030 * (t > 0.66) * min(1, (t - 0.66) * 9)
        y = 0.105 - 0.083 * min(1, t * 1.7) if t < 0.66 else 0.022 + 0.044 * min(1, (t - 0.66) * 6)
        pts.append(np.array([r * math.cos(an) * 1.02, y, cz + r * math.sin(an)]))
    tube(m, pts, 0.0205, GREEN, 8)
    e, f = pts[-1], pts[-1] - pts[-2]; f = f / np.linalg.norm(f)
    tube(m, [e - f * 0.01, e + f * 0.03, e + f * 0.032, e + f * 0.085], [0.025, 0.025, 0.018, 0.012], YELLOW, 8)
    # the second layer of the coil under it
    for r, y, c in ((0.150, 0.021, GREEN_D), (0.108, 0.021, GREEN)):
        b = np.arange(20) * 2 * math.pi / 20
        tube(m, np.stack([r * np.cos(b), np.full(20, y), cz + r * np.sin(b)], 1), 0.0205, c, 8, closed=True)
    return m


def lean(z_top, z_foot, h, y0=0.0):
    """the frame of a stick that leans back: its own Y runs up the stick from the foot"""
    return move(0, y0, z_foot) @ turn('x', -math.degrees(math.atan2(z_foot - z_top, h)))


def mop():
    m = Model(); M = lean(-0.215, 0.085, 1.33)
    L = 1.352
    tube(m, [(0, 0.10, 0), (0, 0.8, 0), (0, L - 0.09, 0)], 0.0155, WOOD_L, 10, M)
    lathe(m, [(0.0165, L - 0.10), (0.0185, L - 0.095), (0.0185, L - 0.012), (0.012, L - 0.002), (0.004, L)], RED, 10, 40, M)
    lathe(m, [(0.017, 0.21), (0.021, 0.205), (0.024, 0.16), (0.040, 0.135), (0.044, 0.12), (0.040, 0.10)], RED, 12, 35, M)
    # the clamp, a white head, and strands that fall from it and spread on the floor
    M2 = M @ move(0, 0.115, 0)
    box(m, (-0.085, -0.018, -0.026), (0.085, 0.022, 0.026), RED_D, 0.010, M2)
    rng = np.random.RandomState(4); o = (M2 @ np.array([0, -0.01, 0, 1]))[:3]
    for ring, (cnt, rad, reach) in enumerate(((17, 0.017, 1.0), (13, 0.018, 0.72), (7, 0.02, 0.36))):
        for i in range(cnt):
            a = 2 * math.pi * (i + 0.5 * ring) / cnt + rng.uniform(-0.09, 0.09)
            dx, dz = math.cos(a), math.sin(a); k = reach * rng.uniform(0.90, 1.0)
            s = o + (dx * 0.072 * reach, 0.004, dz * 0.017)
            q = o + (dx * 0.108 * k, -0.035, dz * 0.052 * k); g = np.array([dx * 0.122 * k, rad * 0.95, o[2] + dz * 0.095 * k + 0.008])
            tube(m, [s, q, (q + g) / 2 + (dx * 0.007, 0, dz * 0.006), g], [rad * 0.75, rad, rad, rad * 0.7], (WHITE, WHITE_D, (222, 222, 214))[(i + ring) % 3], 6)
    return m


def broom():
    m = Model(); M = lean(-0.180, 0.135, 1.39)
    L = 1.412
    tube(m, [(0, 0.30, 0), (0, 0.9, 0), (0, L - 0.012, 0), (0, L, 0)], [0.0155, 0.0155, 0.0155, 0.009], WOOD_L, 10, M)
    tube(m, [(0, L - 0.075, 0), (0, L - 0.045, 0)], 0.0175, BLUE, 10, M)
    # a corn broom: a bound neck, shoulders, then a fan of straw in ridges, three rows of stitching, a ragged foot
    STRAW, STRAW_D, STRAW_L = (222, 186, 104), (190, 152, 80), (236, 206, 132)
    n = 44
    def ring(y, w, d, groove=1.0, jag=0.0):
        out = []
        for k in range(n):
            a = 2 * math.pi * k / n; g = 1.0 if k % 2 else 1 - 0.13 * groove
            x = w * np.sign(math.cos(a)) * abs(math.cos(a)) ** 0.75; z = d * np.sign(math.sin(a)) * abs(math.sin(a)) ** 0.75
            out.append((x * (1 - (1 - g) * 0.4), y + jag * ((k * 7) % 5 - 2) / 2, z * g))
        return out
    prof = [(0.375, 0.021, 0.021, 0.3), (0.330, 0.034, 0.030, 0.6), (0.285, 0.072, 0.036, 1), (0.235, 0.105, 0.038, 1), (0.150, 0.138, 0.040, 1), (0.060, 0.165, 0.045, 1), (0.018, 0.176, 0.048, 1.3)]
    P = np.concatenate([ring(y, w, d, g, 0.010 if i == len(prof) - 1 else 0) for i, (y, w, d, g) in enumerate(prof)]); F, C = [], []
    for i in range(len(prof) - 1):
        for k in range(n):
            F.append([i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k]); C.append((STRAW, STRAW_L, STRAW, STRAW_D)[(k // 2) % 4])
    F.append(list(range(n))[::-1]); C.append(STRAW_D)
    c = len(P); P = np.concatenate([P, [(0, 0.035, 0)]])
    for k in range(n): F.append([(len(prof) - 1) * n + k, (len(prof) - 1) * n + (k + 1) % n, c]); C.append(STRAW_D)
    m.add(P, F, C, 25, M)
    lathe(m, [(0.018, 0.40), (0.0245, 0.398), (0.026, 0.385), (0.026, 0.350), (0.033, 0.340), (0.036, 0.326), (0.030, 0.322)], RED, 14, 35, M)
    for y, w, d in ((0.262, 0.090, 0.0385), (0.225, 0.111, 0.040), (0.188, 0.126, 0.041)):
        a = np.arange(22) * 2 * math.pi / 22
        f = lambda t, p: np.sign(t) * np.abs(t) ** p
        tube(m, np.stack([w * f(np.cos(a), 0.75), np.full(22, y), d * f(np.sin(a), 0.75)], 1), 0.0048, RED, 5, M, True)
    return m


def shed():
    m = Model(); zf, zb = 0.75, -0.75
    top = lambda z: 1.80 + (z + 0.78) / 1.56 * 0.235        # the underside of the roof: high in front
    for x in (-0.84, 0.0, 0.84): box(m, (x - 0.09, 0, -0.77), (x + 0.09, 0.07, 0.77), WOOD_D, 0.012)
    box(m, (-0.99, 0.055, -0.74), (0.99, 0.11, 0.74), WOOD_D, 0.010)
    box(m, (-0.955, 0.10, -0.705), (0.955, 1.78, 0.705), (112, 82, 60), 0.004)      # the dark behind the boards' gaps
    pal = (WOOD, WOOD_L, WOOD, (190, 140, 96), WOOD, (212, 164, 118))
    # upright boards; the side ones are cut to the roof's slope
    k = 0
    for s in (-1, 1):
        N = 8; w = 1.90 / N
        for i in range(N):
            x0 = -0.95 + i * w
            if s > 0 and 2 <= i <= 5: continue                          # the doorway
            box(m, (x0 + 0.005, 0.10, s * 0.70), (x0 + w - 0.005, top(s * 0.70), s * 0.735), pal[(i * 5 + (s > 0)) % 6], 0.007)
        N = 6; w = 1.44 / N
        for i in range(N):
            z0 = -0.72 + i * w; a, b = z0 + 0.005, z0 + w - 0.005
            sd = turn('y', -90)                                         # outline (z, y), thickness along -x
            if s > 0 and i in (2, 3):
                prism(m, [(a, 0.10), (b, 0.10), (b, 1.05), (a, 1.05)], -0.985, -0.95, pal[(i * 5 + 2) % 6], sd, 0.007)
                prism(m, [(a, 1.56), (b, 1.56), (b, top(b)), (a, top(a))], -0.985, -0.95, pal[(i * 5 + 2) % 6], sd, 0.007)
            else: prism(m, [(a, 0.10), (b, 0.10), (b, top(b)), (a, top(a))], *sorted((-s * 0.985, -s * 0.95)), pal[(i * 5 + 2 + s) % 6], sd, 0.007)
    for x in (-1, 1):
        for z in (-1, 1): box(m, (x * 0.90, 0.08, z * 0.665), (x * 1.0, top(z * 0.70) + 0.005, z * 0.76), WOOD_D, 0.012)
    # the window: glass, a frame, a cross bar, a sill
    box(m, (0.95, 1.05, -0.24), (0.968, 1.56, 0.24), (150, 190, 206), 0.003)
    for y in (1.04, 1.53): box(m, (0.955, y, -0.27), (1.005, y + 0.05, 0.27), WHITE, 0.008)
    for z in (-0.27, 0.22): box(m, (0.955, 1.05, z), (1.003, 1.57, z + 0.05), WHITE, 0.008)
    box(m, (0.955, 1.06, -0.016), (0.996, 1.56, 0.016), WHITE, 0.006); box(m, (0.955, 1.29, -0.25), (0.995, 1.322, 0.25), WHITE, 0.006)
    box(m, (0.95, 1.005, -0.30), (1.04, 1.042, 0.30), WHITE, 0.009)
    # the door: five boards, a Z of braces, strap hinges, a latch, a frame round it
    for i in range(5):
        x0 = -0.42 + i * 0.168; box(m, (x0 + 0.004, 0.13, 0.70), (x0 + 0.164, 1.80, 0.745), (WOOD_L, (212, 164, 118))[i % 2], 0.007)
    for y in (0.32, 1.50): box(m, (-0.40, y, 0.74), (0.40, y + 0.12, 0.768), WOOD_D, 0.008)
    ang = math.degrees(math.atan2(1.06, 0.70)); L = math.hypot(1.02, 0.66)
    box(m, (-L / 2, -0.055, 0.74), (L / 2, 0.055, 0.766), WOOD_D, 0.008, move(0, 0.97, 0) @ turn('z', ang))
    for x in (-0.475, 0.425): box(m, (x, 0.10, 0.70), (x + 0.05, 1.86, 0.776), WHITE, 0.009)
    box(m, (-0.50, 1.81, 0.70), (0.50, 1.88, 0.782), WHITE, 0.009)
    for y in (0.38, 1.56):
        prism(m, [(-0.42, y - 0.026), (-0.42, y + 0.026), (-0.12, y + 0.013), (-0.095, y), (-0.12, y - 0.013)], 0.764, 0.776, STEEL_D, None, 0.003)
        tube(m, [(-0.425, y - 0.05, 0.772), (-0.425, y + 0.05, 0.772)], 0.012, STEEL_D, 8)
    box(m, (0.27, 0.93, 0.744), (0.35, 1.13, 0.756), STEEL_D, 0.004)
    tube(m, bend([(0.31, 0.96, 0.75), (0.31, 0.96, 0.795), (0.31, 1.10, 0.795), (0.31, 1.10, 0.75)], 0.02, 3), 0.010, STEEL_L, 6)
    # the roof: a deck and rows of shingles, each row over the one below it, a fascia in front
    al = math.degrees(math.atan2(0.235, 1.56)); R = move(0, 1.80, -0.78) @ turn('x', -al)
    box(m, (-1.075, 0.0, -0.05), (1.075, 0.045, 1.625), WOOD_D, 0.010, R)
    G = ((112, 98, 94), (126, 110, 106), (100, 88, 86), (118, 104, 102)); rows = 6; d = 1.70 / rows; rng = np.random.RandomState(2)
    for r in range(rows):
        z0 = -0.075 + r * d; n = 9; w = 2.2 / n; x = -1.1 - (w / 2 if r % 2 else 0); i = 0
        while x < 1.1 - 1e-6:
            a, b = max(x, -1.1) + 0.004, min(x + w, 1.1) - 0.004
            if b - a > 0.02:
                y = 0.040; T = R @ move(0, y, z0) @ turn('x', 4.0)          # its lower (back) edge lies on the row below
                box(m, (a, 0.012, -0.012 * rng.uniform(0, 1)), (b, 0.046, d + 0.035), G[(i * 3 + r * 2 + rng.randint(2)) % 4], 0, T)
            x += w; i += 1
    box(m, (-1.09, -0.045, 1.615), (1.09, 0.060, 1.650), WOOD, 0.009, R)
    return m


def laundry_basket():
    m = Model()
    # a wicker basket: rows of canes going over and under the uprights, a braided rim and foot, two rope handles
    CANE, CANE_D, CANE_L = (214, 172, 122), (176, 132, 90), (228, 192, 146)
    def outline(y, n=36):
        t = (y - 0.0) / 0.36; w, d = 0.425 + 0.065 * t, 0.305 + 0.065 * t
        o = rrect(w, d, 0.075, 6); q = np.concatenate([o, o[:1]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        u = np.linspace(0, s[-1], n, endpoint=False); p = np.stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])], 1)
        e = np.roll(p, -1, 0) - np.roll(p, 1, 0); nr = np.stack([e[:, 1], -e[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1)[:, None]
        return p, nr
    n = 36; rows = 7; y0, y1 = 0.032, 0.345; h = (y1 - y0) / rows
    p0, _ = outline(0.02, n); p1, _ = outline(0.35, n)
    # the liner: a closed skin just inside the canes, open at the top
    loft(m, [flat_ring(p0 * 0.90, 0.012), flat_ring(p0 * 0.955, 0.012), flat_ring(p1 * 0.965, 0.355), flat_ring(p1 * 0.93, 0.355), flat_ring(p0 * 0.90, 0.10)], [CANE_D, CANE_D, WHITE, WHITE_D], 35)
    for r in range(rows):
        yc = y0 + (r + 0.5) * h; p, nr = outline(yc, n); rings = []
        off = np.where((np.arange(n) // 2 + r) % 2 == 0, 0.0075, -0.0025)
        for dy, k in ((-h * 0.52, -0.008), (-h * 0.24, 0.0055), (h * 0.24, 0.0055), (h * 0.52, -0.008)):
            rings.append(flat_ring(p + nr * (off + k)[:, None], yc + dy))
        loft(m, rings, CANE if r % 2 else CANE_L, 30, closed=True)
    for y, rad, c in ((0.018, 0.018, CANE_D), (0.352, 0.021, CANE_D)):
        p, nr = outline(y, 40); w = np.sin(np.arange(40) * math.pi / 2)
        for s in (-1, 1): tube(m, np.stack([p[:, 0] + nr[:, 0] * 0.006 * s * w, y + 0.007 * s * np.cos(np.arange(40) * math.pi / 2), p[:, 1] + nr[:, 1] * 0.006 * s * w], 1), rad * 0.72, c if s > 0 else CANE, 5, closed=True)
    for s in (-1, 1):
        tube(m, [(s * 0.236, 0.335, z * 0.075) if abs(z) == 1 else (s * 0.250, 0.335 - 0.052 * (1 - z * z), z * 0.075) for z in np.linspace(-1, 1, 9)], 0.010, WHITE, 8)
    # the washing: soft folded lumps, one sleeve over the rim
    def lump(cx, cy, cz, rx, ry, rz, col, yaw=0, seed=0):
        rg = np.random.RandomState(seed); ph = rg.uniform(0, 6.28, 4); R = []
        for i in range(8):
            b = -math.pi / 2 + math.pi * (i + 0.02) / 7.04; ring = []
            for k in range(14):
                a = 2 * math.pi * k / 14; f = 1 + 0.10 * math.sin(3 * a + ph[0] + b) + 0.06 * math.sin(5 * a + ph[1] - 2 * b)
                q = lambda t, e: math.copysign(abs(t) ** e, t)
                ring.append((rx * f * math.cos(b) ** 0.6 * q(math.cos(a), 0.75), ry * (math.sin(b) + 0.10 * math.sin(4 * a + ph[2]) * math.cos(b)), rz * f * math.cos(b) ** 0.6 * q(math.sin(a), 0.75)))
            R.append(ring)
        loft(m, R, col, 65, move(cx, cy, cz) @ turn('y', yaw))
    lump(-0.075, 0.305, -0.03, 0.125, 0.062, 0.105, (150, 190, 222), 20, 1)
    lump(0.095, 0.300, 0.035, 0.105, 0.060, 0.100, WHITE, -15, 2)
    lump(0.05, 0.340, -0.045, 0.085, 0.045, 0.070, (226, 150, 134), 40, 3)
    lump(-0.02, 0.325, 0.07, 0.09, 0.040, 0.055, (240, 214, 140), 5, 5)
    # (the sleeve: a flat band that follows the rim down)
    path = bend([(-0.10, 0.345, 0.05), (-0.115, 0.374, 0.150), (-0.12, 0.366, 0.196), (-0.125, 0.225, 0.183)], 0.03, 4)
    ring = []
    for i, q in enumerate(path):
        t = i / (len(path) - 1); w = 0.045 + 0.012 * t
        d = np.gradient(np.array(path), axis=0)[i]; d /= np.linalg.norm(d); up = np.cross(d, (1, 0, 0)); up *= 1 if up[1] + up[2] > 0 else -1
        ring.append([np.asarray(q) + np.array((x, 0, 0)) + up * y for x, y in ((-w, 0), (-w * 0.7, 0.007), (0, 0.010), (w * 0.7, 0.007), (w, 0), (w * 0.7, -0.005), (-w * 0.7, -0.005))])
    loft(m, ring, (150, 190, 222), 50)
    return m


def towels():
    m = Model()
    # three bath towels, each folded in three: the folds are rolls at the front, the loose edges show at the sides
    def towel(y, h, w, d, col, dark, stripe, yaw, dx):
        M = move(dx, y, 0) @ turn('y', yaw); th = h / 3
        for k in range(3):
            y0 = k * th + 0.0006; y1 = (k + 1) * th - 0.0006; r = (y1 - y0) / 2; s = 0.004 * (k % 2)
            # section in (z, y): a rounded front edge, a softer back one, a crown that sags a little toward the sides
            sec = [(-d / 2 + s, y0 + r * 0.5), (-d / 2 + s + r * 0.4, y0)] + [(d / 2 - r - s + r * math.sin(a), y0 + r - r * math.cos(a)) for a in np.linspace(0, math.pi, 7)] + [(-d / 2 + s + r * 0.4, y1), (-d / 2 + s, y1 - r * 0.5)]
            sec = np.array(sec); R, C = [], []
            xs = [(-w / 2 + s, 0.55, 0), (-w / 2 + s + 0.006, 1, 0)] + ([(-w * 0.32, 1, 0), (-w * 0.32, 1, 1), (-w * 0.20, 1, 1), (-w * 0.20, 1, 0)] if stripe else []) + [(0, 1, 0)] + ([(w * 0.20, 1, 0), (w * 0.20, 1, 1), (w * 0.32, 1, 1), (w * 0.32, 1, 0)] if stripe else []) + [(w / 2 - s - 0.006, 1, 0), (w / 2 - s, 0.55, 0)]
            c = np.array([0, (y0 + y1) / 2])
            for x, f, up in xs:
                q = c + (sec - c) * (1 - (1 - f) * np.array([0.03, 1])) + np.where(up, 1, 0) * np.sign(sec - c) * 0.0009
                R.append(np.stack([np.full(len(q), x), q[:, 1], q[:, 0]], 1))
            for i in range(len(xs) - 1): C.append(stripe if xs[i][2] and xs[i + 1][2] else (dark if k == 1 else col))
            loft(m, R, C + [C[-1]], 50, M)
    towel(0.0, 0.056, 0.322, 0.238, WHITE, WHITE_D, None, 2.0, -0.004)
    towel(0.0565, 0.054, 0.318, 0.234, (150, 190, 222), (126, 168, 204), WHITE, -2.5, 0.005)
    towel(0.111, 0.049, 0.300, 0.226, (226, 150, 134), (204, 126, 112), (244, 214, 196), 1.0, -0.002)
    return m


def shoes():
    m = Model()
    # a pair of trainers: a thick white sole with a bumper, a canvas upper, a tongue, laces and a collar
    UP, UP_D, SOLE = (92, 156, 176), (66, 118, 138), WHITE
    # stations heel to toe: z, half width, height of the upper, how far in its top is, centre shift
    ST = [(-0.140, 0.022, 0.066, 0.55, 0), (-0.133, 0.035, 0.086, 0.60, 0), (-0.110, 0.043, 0.094, 0.62, 0), (-0.070, 0.044, 0.089, 0.60, 0), (-0.030, 0.043, 0.085, 0.55, 0.001), (0.000, 0.0445, 0.076, 0.52, 0.002), (0.040, 0.0475, 0.060, 0.55, 0.004), (0.080, 0.048, 0.048, 0.60, 0.005), (0.112, 0.042, 0.041, 0.60, 0.004), (0.131, 0.029, 0.034, 0.55, 0.002), (0.139, 0.014, 0.028, 0.5, 0.001)]
    def shoe(M, s):
        def outline(grow):
            r = [(s * c + (w + grow), z) for z, w, _, _, c in ST]; l = [(s * c - (w + grow), z) for z, w, _, _, c in ST[::-1]]
            o = np.array(r + l); o[:, 1] *= 1 + grow * 6; return o
        o0, o1 = outline(0.0035), outline(0.0055)
        loft(m, [flat_ring(o0 * 0.97, 0), flat_ring(o0, 0.004), flat_ring(o1, 0.012), flat_ring(o1, 0.021), flat_ring(o0, 0.0255)], [DARK, SOLE, SOLE, SOLE], 35, M)
        a0 = outline(0.0062); loft(m, [flat_ring(outline(0.002), 0.0135), flat_ring(a0, 0.0145), flat_ring(a0, 0.0175), flat_ring(outline(0.002), 0.0185)], RED, 35, M, True)
        # the upper: an arch at each station, white at the toe
        R = []
        for z, w, h, t, c in ST:
            y0 = 0.022; H = h - y0
            R.append([(s * c + x * w, y0 + y * H, z) for x, y in ((1, 0), (1.0, 0.30), (0.93, 0.58), (t + 0.12, 0.88), (t * 0.55, 1.0), (-t * 0.55, 1.0), (-t - 0.12, 0.88), (-0.93, 0.58), (-1.0, 0.30), (-1, 0))])
        loft(m, R, [UP_D, UP_D] + [UP] * 5 + [SOLE] * 3, 45, M)
        # the opening: a dark hollow in a padded collar
        a = np.arange(16) * 2 * math.pi / 16
        el = lambda rx, rz: np.stack([rx * np.cos(a), 0.0940 - 0.0030 * np.sin(a) + 0.002 * np.cos(2 * a), -0.080 + rz * np.sin(a)], 1)
        tube(m, el(0.0275, 0.046), 0.0085, UP_D, 7, M, True)
        q = el(0.0245, 0.043); loft(m, [q + (0, 0.002, 0), (q - (0, 0, -0.080)) * (0.8, 1, 0.8) + (0, -0.004, -0.080), q * (1, 1, 1) + (0, -0.012, 0)], DARK, 35, M)
        # the tongue and four laces, a bow on top
        def upper(z): return np.interp(z, [q[0] for q in ST], [q[2] for q in ST])
        zz = np.linspace(-0.036, 0.052, 6)
        loft(m, [[(s * 0.002 + x, upper(z) + y + (0.011 if i == 0 else 0.003 if i == 1 else 0), z) for x, y in ((0.018, -0.020 if i == 0 else -0.006), (0.0175, 0.000), (0.013, 0.0035), (-0.013, 0.0035), (-0.0175, 0.000), (-0.018, -0.020 if i == 0 else -0.006))] for i, z in enumerate(zz)], SOLE, 40, M)
        for z in (-0.012, 0.007, 0.026, 0.044):
            y = upper(z); tube(m, [(-0.027, y - 0.004, z + 0.002), (-0.012, y + 0.0055, z), (0.014, y + 0.0055, z), (0.029, y - 0.004, z + 0.002)], 0.0036, WHITE_D, 6, M)
        for t in (-1, 1):
            y = upper(-0.018) + 0.008
            tube(m, [(0, y, -0.016), (t * 0.014, y + 0.007, -0.020), (t * 0.026, y + 0.002, -0.014), (t * 0.016, y - 0.0005, -0.009)], 0.0031, WHITE_D, 5, M, True)
        box(m, (-0.007, 0.060, -0.1435), (0.007, 0.098, -0.131), RED, 0.003, M)
    shoe(move(0.060, 0, 0.0) @ turn('y', 2), 1); shoe(move(-0.060, 0, -0.003) @ turn('y', -4), -1)
    return m


def fuel_pump():
    m = Model()
    CREAM = (240, 234, 216)
    # an island plinth, a red cabinet, a cream head with a rounded top; the same face front and back
    box(m, (-0.30, 0, -0.20), (0.30, 0.10, 0.20), STEEL, 0.018)
    box(m, (-0.285, 0.095, -0.185), (0.285, 0.125, 0.185), STEEL_L, 0.010)
    box(m, (-0.255, 0.12, -0.160), (0.255, 1.13, 0.160), RED, 0.024)
    box(m, (-0.262, 1.115, -0.166), (0.262, 1.165, 0.166), STEEL_L, 0.012)
    o = [(-0.255, 1.16), (0.255, 1.16), (0.255, 1.50)] + [(0.155 + 0.10 * math.cos(a), 1.50 + 0.10 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 6)[1:]] + [(-0.155 - 0.10 * math.sin(a), 1.50 + 0.10 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 6)[:-1]] + [(-0.255, 1.50)]
    prism(m, o, -0.158, 0.158, CREAM, None, 0.018, 35)
    # a round sign on top with a drop on it
    lathe(m, [(0.05, 1.585), (0.05, 1.60), (0.03, 1.606)], STEEL_L, 12, 35)
    prism(m, circle(20, 0.082, 0, 1.618), -0.036, 0.036, WHITE, None, 0.008)
    for s in (1, -1):
        F = turn('y', 0 if s > 0 else 180)
        prism(m, circle(20, 0.066, 0, 1.618), 0.034, 0.040, RED, F, 0.002)
        prism(m, [(0, 1.668)] + [(0.027 * math.cos(a), 1.603 + 0.027 * math.sin(a)) for a in np.linspace(0.45, -math.pi - 0.45, 9)], 0.039, 0.044, YELLOW, F, 0.0015)
        # the screen: a dark bezel, two pale readouts with bars for figures, three grade buttons
        prism(m, rrect(0.40, 0.255, 0.03, 3) + (0, 1.365), 0.150, 0.172, STEEL_D, F, 0.006, back=False)
        for y, k in ((1.425, 5), (1.345, 4)):
            prism(m, rrect(0.33, 0.062, 0.008, 2) + (0, y), 0.168, 0.176, (176, 214, 176), F, 0.002, back=False)
            for i in range(k): prism(m, rrect(0.022, 0.036, 0.004, 1) + (0.125 - i * 0.045 - (0.018 if i > 1 else 0), y), 0.174, 0.1785, DARK, F, back=False)
        for i, c in enumerate((GREEN, YELLOW, WHITE)): prism(m, rrect(0.085, 0.034, 0.010, 2) + (-0.11 + 0.11 * i, 1.272), 0.168, 0.182, c, F, 0.004, back=False)
        # the cabinet's panel: a cream band, a card slot with a keypad, vents and a door seam
        prism(m, rrect(0.42, 0.30, 0.02, 3) + (0, 0.925), 0.152, 0.168, CREAM, F, 0.004, back=False)
        prism(m, rrect(0.13, 0.055, 0.008, 2) + (-0.115, 1.00), 0.164, 0.176, STEEL_D, F, 0.003, back=False)
        prism(m, rrect(0.095, 0.010, 0.003, 1) + (-0.115, 1.00), 0.175, 0.179, STEEL_L, F, back=False)
        for i in range(3):
            for j in range(3): prism(m, rrect(0.030, 0.024, 0.005, 1) + (-0.155 + 0.040 * i, 0.932 - 0.033 * j), 0.166, 0.174, STEEL_D, F, back=False)
        prism(m, [(0.02, 0.83), (0.19, 0.83), (0.19, 1.02), (0.02, 1.02)], 0.164, 0.171, YELLOW, F, 0.003, back=False)
        prism(m, [(0.105, 0.99)] + [(0.105 + 0.036 * math.cos(a), 0.905 + 0.036 * math.sin(a)) for a in np.linspace(0.45, -math.pi - 0.45, 9)], 0.170, 0.175, RED, F, 0.0015, back=False)
        prism(m, rrect(0.42, 0.50, 0.02, 3) + (0, 0.46), 0.152, 0.166, RED_L, F, 0.005, back=False)
        for i in range(4): prism(m, rrect(0.26, 0.018, 0.006, 2) + (0, 0.30 + 0.042 * i), 0.160, 0.170, RED_D, F, 0.003, back=False)
        lathe(m, [(0.014, 0), (0.014, 0.008), (0.006, 0.011)], STEEL_L, 8, 40, F @ move(0.17, 0.62, 0.162) @ turn('x', 90))
    # the nozzle in its holster on the side, and the hose: out at the top, down in a loop, up to the grip
    box(m, (0.245, 0.86, -0.055), (0.285, 1.10, 0.055), STEEL_D, 0.010); box(m, (0.25, 0.86, -0.045), (0.335, 0.895, 0.045), STEEL_D, 0.010)
    N = move(0.310, 0.975, 0.0)
    tube(m, bend([(0, -0.085, 0.005), (0, 0.02, 0.005), (0, 0.055, -0.030)], 0.03, 3), [0.012] * 5 + [0.014], STEEL_L, 8, N)
    prism(m, [(-0.040, 0.005), (-0.030, 0.075), (0.040, 0.085), (0.085, 0.035), (0.075, 0.010), (0.035, 0.040), (0.0, 0.0)], -0.022, 0.022, GREEN_D, N @ turn('y', -90), 0.007, 40)
    tube(m, bend([(0, 0.012, 0.012), (0, -0.030, 0.050), (0, 0.010, 0.078)], 0.02, 3), 0.0055, STEEL_L, 6, N)
    lathe(m, [(0.022, 0), (0.026, 0.004), (0.026, 0.022), (0.020, 0.028)], STEEL_L, 10, 35, move(0.245, 1.40, -0.07) @ turn('z', -90))
    tube(m, bend([(0.262, 1.40, -0.07), (0.330, 1.40, -0.075), (0.334, 0.95, -0.135), (0.332, 0.36, -0.10), (0.332, 0.36, 0.085), (0.330, 0.80, 0.135), (0.312, 1.03, 0.078)], 0.13, 6), 0.0165, DARK, 8)
    return m


PROPS = [('gen_toolwall', toolwall), ('gen_trough', trough), ('gen_mailbox', mailbox), ('gen_wateringCan', watering_can), ('gen_tap', tap), ('gen_mop', mop),
         ('gen_broom', broom), ('gen_shed', shed), ('gen_laundryBasket', laundry_basket), ('gen_towels', towels), ('gen_shoes', shoes), ('gen_fuelPump', fuel_pump)]


def main():
    args = sys.argv[1:]; sheet = None
    if '--sheet' in args: i = args.index('--sheet'); sheet = args[i + 1]; del args[i:i + 2]
    out = args[0] if args else OUT
    old = {m['name']: m for m in qlib.load_blob(os.path.join(RES, 'models.bytes'))}
    res = []
    for name, f in PROPS:
        mn, mx = PUMP if name == 'gen_fuelPump' else (old[name]['mn'], old[name]['mx'])
        e = f().entry(name, mn, mx); res.append(e)
        print('%-18s %5d triangles, %5d vertices' % (name, len(e['t']) // 3, len(e['v'])))
    qlib.save_blob(out, res)
    print('wrote', out, os.path.getsize(out), 'bytes')
    if sheet:
        from PIL import Image
        S = 460; im = Image.new('RGB', (S * 6, S * 4), 'white')
        for i, e in enumerate(res):
            for v, yaw in enumerate((35, 215)): im.paste(qlib.render(e, S, yaw, 20), ((i % 3 * 2 + v) * S, i // 3 * S))
        im.save(sheet)


if __name__ == '__main__':
    main()
