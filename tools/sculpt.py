"""A small sculpting kit for draw_art.py: figures made of shaded balls, blocks,
limbs and flat pieces, turned into little pictures.

Units are the pixels of a close-up: x to the right of the middle, y up from
the floor, z towards the viewer. Nothing here is used by the game itself.
"""
import numpy as np

LIGHT = np.array((-.42, .62, .66)) / np.linalg.norm((-.42, .62, .66))
HALFV = (LIGHT + (0, 0, 1)) / np.linalg.norm(LIGHT + (0, 0, 1))


def noise3(x, y, z, seed=0):
    """smooth noise, -1 to 1"""
    ix, iy, iz = np.floor(x), np.floor(y), np.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = (f * f * (3 - 2 * f) for f in (fx, fy, fz))
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = np.sin((ix + a) * 127.1 + (iy + b) * 311.7 + (iz + c) * 74.7 + seed * 53.3) * 43758.5453
                out = out + (h - np.floor(h)) * (fx if a else 1 - fx) * (fy if b else 1 - fy) * (fz if c else 1 - fz)
    return out * 2 - 1


class Mat:
    """a material: rgb; spec = shine; rough, grain = strength and size of the
    mottling; glow = lit by itself; fn(x, y, z) -> factor or rgb, a pattern"""
    def __init__(self, rgb, spec=0.0, gloss=18, rough=.10, grain=3.0, glow=0.0, fn=None, line=True):
        self.rgb = np.array(rgb, float)
        self.spec, self.gloss, self.rough, self.grain = spec, gloss, rough, grain
        self.glow, self.fn, self.line = glow, fn, line

    def __mul__(self, k):
        return Mat(self.rgb * k, self.spec, self.gloss, self.rough, self.grain, self.glow, self.fn, self.line)


class Figure:
    def __init__(self):
        self.parts = []                         # (kind, data, material, group)
        self.group = 0

    def part(self):
        """what follows gets a dark edge against what came before"""
        self.group += 1

    def ball(self, c, r, mat, rot=0, p=2.0):
        """c = centre, r = radius or three of them, rot = degrees in the picture,
        p = 2 round ... 6 a block with round corners"""
        r = (r, r, r) if np.isscalar(r) else r
        self.parts.append(('ball', (np.array(c, float), np.array(r, float), np.radians(rot), p), mat, self.group))

    def limb(self, pts, radii, mat, smooth=True):
        """a tube through the points; radii: one, or one per point"""
        pts = np.array(pts, float)
        radii = np.full(len(pts), radii, float) if np.isscalar(radii) else np.array(radii, float)
        n = len(pts)
        a = np.column_stack([pts, radii])
        t = np.linspace(0, n - 1, max(12, int(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() * 1.6)))
        if smooth and n > 2:
            q = np.vstack([2 * a[0] - a[1], a, 2 * a[-1] - a[-2]])
            i = np.minimum(t.astype(int), n - 2)
            f = (t - i)[:, None]
            p0, p1, p2, p3 = q[i], q[i + 1], q[i + 2], q[i + 3]
            s = .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2
                      + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)
            s[:, 3] = np.interp(t, range(n), radii)
        else:
            s = np.column_stack([np.interp(t, range(n), a[:, k]) for k in range(4)])
        self.parts.append(('limb', s, mat, self.group))

    def flat(self, pts, mat, bulge=0.0):
        """a flat piece with these corners; bulge rounds its shading"""
        self.parts.append(('flat', (np.array(pts, float), bulge), mat, self.group))

    # ------------------------------------------------------------------
    def render(self, w, h, scale=1.0, sub=4, edge=.42, thin=.5, bright=1.0):
        """-> h x w x 4 floats (0-255, alpha 0 or 1), the floor on the last line"""
        W, H = w * sub, h * sub
        X = (np.arange(W) + .5) / sub / scale - w / 2 / scale
        Y = (H - np.arange(H) - .5) / sub / scale
        X, Y = np.meshgrid(X, Y)
        Z = np.full((H, W), -1e9)
        N = np.zeros((H, W, 3))
        M = np.full((H, W), -1)
        G = np.full((H, W), -1)
        for k, (kind, d, mat, grp) in enumerate(self.parts):
            if kind == 'ball':
                c, r, a, p = d
                dx, dy = X - c[0], Y - c[1]
                u, v = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
                q = np.abs(u / r[0]) ** p + np.abs(v / r[1]) ** p
                in_ = q < 1
                t = np.where(in_, 1 - q, 0) ** (1 / p)
                z = c[2] + r[2] * t
                nu = np.sign(u) * np.abs(u / r[0]) ** (p - 1) / r[0]
                nv = np.sign(v) * np.abs(v / r[1]) ** (p - 1) / r[1]
                nz = t ** (p - 1) / r[2]
                n = np.stack([nu * np.cos(a) - nv * np.sin(a), nu * np.sin(a) + nv * np.cos(a), nz], -1)
                hit = in_ & (z > Z)
                Z[hit], M[hit], G[hit] = z[hit], k, grp
                N[hit] = n[hit]
            elif kind == 'limb':
                for x, y, z0, r in d:
                    r = max(r, .05)
                    y0 = int((h - (y + r) * scale) * sub) - 1
                    y1 = int((h - (y - r) * scale) * sub) + 2
                    x0 = int((w / 2 + (x - r) * scale) * sub) - 1
                    x1 = int((w / 2 + (x + r) * scale) * sub) + 2
                    s = np.s_[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]
                    dx, dy = X[s] - x, Y[s] - y
                    q = r * r - dx * dx - dy * dy
                    z = z0 + np.sqrt(np.maximum(q, 0))
                    hit = (q > 0) & (z > Z[s])
                    if hit.any():
                        Z[s][hit], M[s][hit], G[s][hit] = z[hit], k, grp
                        N[s][hit] = np.stack([dx, dy, z - z0], -1)[hit]
            else:
                pts, bulge = d
                in_ = np.zeros((H, W), bool)
                near = np.full((H, W), 1e9)
                nx = np.zeros((H, W))
                ny = np.zeros((H, W))
                for (xa, ya, _), (xb, yb, _) in zip(pts, np.roll(pts, -1, 0)):
                    if ya != yb:
                        cross = ((ya > Y) != (yb > Y)) & (X < (xb - xa) * (Y - ya) / (yb - ya) + xa)
                        in_ ^= cross
                    if bulge:
                        ex, ey = xb - xa, yb - ya
                        e2 = max(ex * ex + ey * ey, 1e-9)
                        t = np.clip(((X - xa) * ex + (Y - ya) * ey) / e2, 0, 1)
                        ox, oy = X - xa - t * ex, Y - ya - t * ey
                        o = np.hypot(ox, oy)
                        c = o < near
                        near[c] = o[c]
                        nx[c], ny[c] = -ox[c], -oy[c]
                m = pts.mean(0)
                u, sv, vt = np.linalg.svd(pts - m)
                n = vt[2] if vt[2][2] >= 0 else -vt[2]
                if n[2] < .15:
                    n = np.array((n[0], n[1], .15))
                z = m[2] - ((X - m[0]) * n[0] + (Y - m[1]) * n[1]) / n[2]
                nn = np.zeros((H, W, 3)) + n / np.linalg.norm(n)
                if bulge:
                    f = np.where(near < bulge, 1 - near / bulge, 0) / np.maximum(near, 1e-6)
                    nn[..., 0] += nx * f
                    nn[..., 1] += ny * f
                hit = in_ & (z > Z)
                Z[hit], M[hit], G[hit] = z[hit], k, grp
                N[hit] = nn[hit]
        full = M >= 0
        N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
        # hollows: behind the average of what is around
        zz = np.where(full, Z, np.nan)
        occ = np.zeros((H, W))
        k = max(1, int(1.6 * sub * scale))
        for dy, dx in ((-k, 0), (k, 0), (0, -k), (0, k), (-k, -k), (-k, k), (k, -k), (k, k),
                       (2 * k, 0), (-2 * k, 0), (0, 2 * k), (0, -2 * k)):
            o = np.roll(zz, (dy, dx), (0, 1)) - Z
            occ += np.clip(np.nan_to_num(o, nan=0.0), 0, 7) / 7
        occ = np.clip(1 - occ / 12 * 1.5, .3, 1)
        # edges between parts
        line = np.zeros((H, W), bool)
        k = max(1, int(round(.8 * sub * min(1, scale + .25))))
        for dy, dx in ((k, 0), (-k, 0), (0, k), (0, -k)):
            zo, go = np.roll(Z, (dy, dx), (0, 1)), np.roll(G, (dy, dx), (0, 1))
            line |= full & (go >= 0) & (go != G) & (zo > Z + .6)
            line |= full & (go >= 0) & (zo > Z + 5)
        img = np.zeros((H, W, 3))
        diff = np.clip((N @ LIGHT) * .86 + .14, 0, 1)
        hs = np.clip(N @ HALFV, 0, 1)
        for k, (_, _, mat, _) in enumerate(self.parts):
            s = M == k
            if not s.any():
                continue
            x, y, z = X[s], Y[s], Z[s]
            col = np.tile(mat.rgb, (len(x), 1))
            if mat.fn:
                f = np.asarray(mat.fn(x, y, z), float)
                col = col * f[:, None] if f.ndim == 1 else f
            if mat.rough:
                col = col * (1 + mat.rough * (noise3(x / mat.grain, y / mat.grain, z / mat.grain, 1)
                                              + .6 * noise3(x / mat.grain * 2.3, y / mat.grain * 2.3, z / mat.grain, 2)))[:, None]
            lit = (.20 + 1.0 * diff[s]) * occ[s]
            c = col * lit[:, None]
            c += np.array((6, 4, 14)) * (1 - diff[s])[:, None]       # cool shadows
            c += mat.spec * 255 * (hs[s] ** mat.gloss)[:, None] * occ[s][:, None]
            c = c * (1 - mat.glow) + col * mat.glow
            if mat.line:
                c = np.where(line[s][:, None], c * .35, c)
            img[s] = c
        img = np.clip(img * bright, 0, 255)
        # down to the picture's own pixels
        cov = full.reshape(h, sub, w, sub).mean((1, 3))
        rgb = (img * full[..., None]).reshape(h, sub, w, sub, 3).sum((1, 3)) / np.maximum(
            full.reshape(h, sub, w, sub).sum((1, 3)), 1)[..., None]
        a = cov >= thin
        # its outline: the outermost pixels are darker (glowing parts are not)
        glow = np.zeros((H, W))
        for k, (_, _, mat, _) in enumerate(self.parts):
            glow[M == k] = mat.glow
        glow = glow.reshape(h, sub, w, sub).mean((1, 3))
        pad = np.pad(a, 1)
        pad[-1] = pad[-2]                       # standing on the floor is no edge
        inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
        out = a & ~inner
        rgb = np.where((out & (glow < .5))[..., None], rgb * edge, rgb)
        return np.concatenate([rgb, a[..., None].astype(float)], 2)
