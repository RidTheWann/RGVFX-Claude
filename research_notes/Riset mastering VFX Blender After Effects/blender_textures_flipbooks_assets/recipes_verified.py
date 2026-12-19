"""Research artifact (not production code): new RGVFX texture recipes, verified against bpy 5.3.1
(pip module, Cycles CPU, headless). Same intensity-function signature as rgvfx_bl.ELEMENTS.
Run:  RGVFX_TEST_OUT=/some/dir python blender_textures_flipbooks_recipes_verified.py [recipe ...]
"""
import math, os, sys, time
sys.path.insert(0, "/home/user/RGVFX-Claude/plugins/rgvfx/skills/vfx-build/recipes/blender")
import bpy
import numpy as np
import rgvfx_bl as B

TWO_PI = 2 * math.pi
OUT = os.environ.get("RGVFX_TEST_OUT", "/tmp/rgvfx_recipe_test")


class G(B._Graph):
    def new(self, idname):
        return self.tree.nodes.new(idname)

    def vec(self, x=0.0, y=0.0, z=0.0):
        n = self.new("ShaderNodeCombineXYZ")
        for s, v in zip(n.inputs, (x, y, z)):
            self._feed(s, v)
        return n.outputs[0]

    def noise(self, vec, scale=1.0, detail=2.0, rough=0.5, w=None, lac=2.0,
              distortion=0.0, color=False):
        n = self.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D" if w is not None else "3D"
        n.noise_type = "FBM"
        n.normalize = True
        self.tree.links.new(vec, n.inputs["Vector"])
        if w is not None:
            self._feed(n.inputs["W"], w)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Lacunarity"].default_value = lac
        n.inputs["Distortion"].default_value = distortion
        return n.outputs["Color"] if color else n.outputs["Factor"]

    def voronoi(self, vec, scale=1.0, feature="F1", w=None, randomness=1.0, smoothness=1.0):
        n = self.new("ShaderNodeTexVoronoi")
        n.voronoi_dimensions = "4D" if w is not None else "3D"
        n.feature = feature
        n.distance = "EUCLIDEAN"
        self.tree.links.new(vec, n.inputs["Vector"])
        if w is not None:
            self._feed(n.inputs["W"], w)
        n.inputs["Scale"].default_value = scale
        n.inputs["Randomness"].default_value = randomness
        if feature == "SMOOTH_F1":
            n.inputs["Smoothness"].default_value = smoothness
        return n.outputs["Distance"]

    def white(self, a, b=0.0):
        """Uniform random 0..1 from two scalars (2D white noise)."""
        n = self.new("ShaderNodeTexWhiteNoise")
        n.noise_dimensions = "2D"
        self.tree.links.new(self.vec(a, b, 0.0), n.inputs["Vector"])
        return n.outputs["Value"]

    def floor(self, a): return self.math("FLOOR", a)
    def fract(self, a): return self.math("FRACT", a)
    def step(self, edge, x): return self.math("GREATER_THAN", x, edge)   # 1 if x > edge
    def lerp(self, a, b, k): return self.add(a, self.mul(self.sub(b, a), k))
    def wrap(self, a, lo, hi): return self.math("WRAP", a, hi, lo)        # WRAP(value, max, min)

    def vadd(self, a, b):
        n = self.new("ShaderNodeVectorMath"); n.operation = "ADD"
        self.tree.links.new(a, n.inputs[0]); self.tree.links.new(b, n.inputs[1])
        return n.outputs[0]

    def vscale(self, a, k):
        n = self.new("ShaderNodeVectorMath"); n.operation = "SCALE"
        self.tree.links.new(a, n.inputs[0]); self._feed(n.inputs["Scale"], k)
        return n.outputs[0]

    def vsub_const(self, a, c):
        n = self.new("ShaderNodeVectorMath"); n.operation = "SUBTRACT"
        self.tree.links.new(a, n.inputs[0]); n.inputs[1].default_value = (c, c, c)
        return n.outputs[0]

    # piecewise-linear value noise: true zig-zag (straight segments between random knots)
    def jag(self, xs, seed, period=None):
        i = self.floor(xs)
        fr = self.sub(xs, i)
        i1 = self.add(i, 1.0)
        if period:                      # tile: knot K == knot 0
            i = self.math("FLOORED_MODULO", i, float(period))
            i1 = self.math("FLOORED_MODULO", i1, float(period))
        return self.lerp(self.white(i, seed), self.white(i1, seed), fr)

    def cyl(self, u, features, z, x_off=0.0):
        """u in 0..1 wrapped on a circle whose circumference = `features` noise units."""
        rad = features / TWO_PI
        a = self.mul(u, TWO_PI)
        return self.vec(self.add(self.mul(self.cos(a), rad), x_off), self.mul(self.sin(a), rad), z)

    def levels(self, d, edges, values, soft=0.02):
        """Posterise: sum of hard steps -> flat cel bands."""
        out, prev = 0.0, 0.0
        for e, val in zip(edges, values):
            out = self.add(out, self.mul(self.smooth(e, e + soft, d), val - prev))
            prev = val
        return out


def uv(g, x, y):
    return g.mul(g.add(x, 1.0), 0.5), g.mul(g.add(y, 1.0), 0.5)


def polar(g, x, y):
    th = g.math("ARCTAN2", y, x)
    return th, g.add(g.div(th, TWO_PI), 0.5)          # theta, a in 0..1


def on_twos(g, f, hold=2):
    return g.floor(g.div(g.sub(f, 1.0), float(hold)))  # 0,0,1,1,2,2...


# ---------------- tiling scroll textures (tile along U, engine scrolls them) -------------
def tile_streaks(g, c, x, y, r, t, tl, f):
    u, v = uv(g, x, y)
    n = g.noise(g.cyl(u, 3.0, g.mul(v, 14.0), c.get("seed", 0.0)), detail=3.0, rough=0.55)
    prof = g.pow(g.sin(g.mul(v, math.pi)), 0.8)
    return g.mul(g.add(g.mul(g.smooth(0.52, 0.62, n), 0.5), g.mul(g.smooth(0.62, 0.70, n), 0.5)), prof)


def tile_bands(g, c, x, y, r, t, tl, f):
    u, v = uv(g, x, y)
    n = g.noise(g.cyl(u, 2.0, g.mul(v, 3.0)), detail=4.0, rough=0.6)
    return g.mul(g.levels(n, (0.42, 0.52, 0.62), (0.35, 0.7, 1.0)), g.smooth(0.0, 0.2, g.sin(g.mul(v, math.pi))))


def tile_caustic(g, c, x, y, r, t, tl, f):
    u, v = uv(g, x, y)
    p = g.cyl(u, 4.0, g.mul(v, 4.0))
    warp = g.vscale(g.vsub_const(g.noise(p, scale=1.2, detail=1.0, color=True), 0.5), 0.7)
    p = g.vadd(p, warp)
    line = g.pow(g.inv(g.smooth(0.0, 0.22, g.voronoi(p, 1.0, "DISTANCE_TO_EDGE"))), 3.0)   # thin bright web
    fill = g.mul(g.pow(g.voronoi(p, 1.0, "F1"), 3.0), 0.5)                                   # faint glow toward cell borders
    return g.clamp01(g.add(line, fill))


def trail_fire(g, c, x, y, r, t, tl, f):      # head at u=1, tail erodes toward u=0 (Trail/Stretch)
    u, v = uv(g, x, y)
    p = g.vec(g.mul(u, 3.0), g.mul(v, 7.0), c.get("seed", 0.0))
    n = g.noise(p, detail=3.0, rough=0.6, distortion=0.6)
    half = g.add(g.mul(g.pow(u, 0.6), 0.42), 0.03)
    prof = g.clamp01(g.inv(g.div(g.abs(g.sub(v, 0.5)), half)))
    dens = g.mul(prof, g.add(0.15, g.mul(n, 1.5)))
    thr = g.mul(g.pow(g.inv(u), 1.5), 0.75)
    body = g.smooth(thr, g.add(thr, 0.05), dens)
    core = g.smooth(g.add(thr, 0.28), g.add(thr, 0.33), dens)
    return g.mul(g.add(g.mul(body, 0.55), g.mul(core, 0.45)), g.smooth(1.0, 0.97, u))


# ---------------- toon fire loop (exact loop: integer number of scroll periods) -----------
def toon_fire(g, c, x, y, r, t, tl, f):
    step_tl = tl
    if c.get("hold", 1) > 1:                       # animate on 2s / 3s
        n_fr = float(c["frames"])
        step_tl = g.div(g.mul(on_twos(g, f, c["hold"]), float(c["hold"])), n_fr)

    def layer(sx, fy, periods, xoff):
        ph = g.mul(g.sub(g.div(y, 2.0), g.mul(step_tl, float(periods))), TWO_PI)
        rad = fy / TWO_PI
        return g.noise(g.vec(g.add(g.mul(x, sx), xoff), g.mul(g.cos(ph), rad), g.mul(g.sin(ph), rad)),
                       detail=2.0, rough=0.5)
    na, nb = layer(1.6, 3.0, 1, 0.0), layer(3.2, 5.0, 2, 7.3)
    n = g.add(g.mul(na, 0.6), g.mul(nb, 0.4))
    h = g.clamp01(g.div(g.add(y, 0.8), 1.6))                       # 0 base .. 1 tip
    xs = g.add(x, g.mul(g.mul(g.sub(nb, 0.5), 0.35), h))           # sideways wobble grows with height
    wdt = g.add(g.mul(g.pow(g.inv(h), 0.7), 0.42), 0.02)
    body = g.clamp01(g.inv(g.pow(g.div(g.abs(xs), wdt), 2.0)))
    dens = g.add(g.mul(body, g.inv(g.mul(h, 0.55))), g.mul(g.sub(n, 0.5), g.add(0.5, g.mul(h, 1.3))))
    dens = g.mul(dens, g.mul(g.smooth(0.0, 0.1, h), body))
    return g.levels(dens, (0.16, 0.36, 0.56), (0.4, 0.7, 1.0), soft=0.015)


# ---------------- toon smoke puff one-shot, two-tone via offset-mask ----------------------
def toon_smoke(g, c, x, y, r, t, tl, f):
    coords = g.tree.nodes.get("rgvfx_coords").outputs["Object"]
    seed = float(c.get("seed", 0.0))

    def dens(dx, dy):
        m = g.new("ShaderNodeMapping")
        m.inputs["Location"].default_value = (dx, dy, 0.0)
        g.tree.links.new(coords, m.inputs["Vector"])
        m.inputs["Location"].default_value = (dx, dy, 0.0)
        zt = g.new("ShaderNodeVectorMath"); zt.operation = "ADD"
        g.tree.links.new(m.outputs[0], zt.inputs[0]); g.tree.links.new(g.vec(0.0, 0.0, g.add(g.mul(t, 0.35), seed)), zt.inputs[1])
        blobs = g.inv(g.voronoi(zt.outputs[0], 2.3, "SMOOTH_F1", smoothness=0.5))
        sp = g.new("ShaderNodeSeparateXYZ"); g.tree.links.new(m.outputs[0], sp.inputs[0])
        rr = g.sqrt(g.add(g.mul(sp.outputs[0], sp.outputs[0]), g.mul(sp.outputs[1], sp.outputs[1])))
        grow = g.add(0.55, g.mul(g.inv(g.pow(g.inv(t), 3.0)), 0.3))
        base = g.inv(g.smooth(0.2, 1.0, g.div(rr, grow)))
        return g.mul(base, g.add(0.35, g.mul(blobs, 1.0)))
    thr = g.add(0.22, g.mul(g.pow(t, 1.6), 0.6))
    mask = g.smooth(thr, g.add(thr, 0.02), dens(0.0, 0.0))
    lit = g.smooth(thr, g.add(thr, 0.02), dens(0.09, -0.09))       # sample shifted away from light
    return g.mul(mask, g.add(0.55, g.mul(lit, 0.45)))


# ---------------- lightning ----------------------------------------------------------------
def _bolt(g, d, w, glow):
    core = g.inv(g.smooth(g.mul(w, 0.5), w, d))
    halo = g.mul(g.pow(g.div(glow, g.add(d, glow)), 3.0), 0.4)
    return g.max(core, g.mul(halo, g.smooth(0.0, 0.004, w)))


def lightning(g, c, x, y, r, t, tl, f):
    seed = g.add(on_twos(g, f, c.get("hold", 2)), float(c.get("seed", 0.0)) * 13.0)
    u = g.div(g.add(x, 0.82), 1.64)
    inside = g.mul(g.step(0.0, u), g.step(u, 1.0))
    env = g.mul(g.smooth(0.0, 0.18, u), g.smooth(0.0, 0.18, g.inv(u)))
    disp = g.mul(env, g.add(g.add(
        g.mul(g.sub(g.jag(g.mul(u, 6.0), seed), 0.5), 0.55),
        g.mul(g.sub(g.jag(g.mul(u, 17.0), g.add(seed, 31.0)), 0.5), 0.16)),
        g.mul(g.sub(g.jag(g.mul(u, 43.0), g.add(seed, 57.0)), 0.5), 0.05)))
    flick = g.add(0.45, g.mul(g.white(seed, 3.0), 0.55))
    amp = g.mul(g.pow(g.inv(t), 0.8), flick)
    w = g.mul(amp, 0.035)
    main = g.mul(_bolt(g, g.abs(g.sub(y, disp)), w, 0.025), g.smooth(0.0, 0.06, g.mul(u, g.inv(u))))

    def branch(u0, u1, k):
        ub = g.div(g.sub(u, u0), u1 - u0)
        m = g.mul(g.step(0.0, ub), g.step(ub, 1.0))
        sgn = g.sub(g.mul(g.step(0.5, g.white(seed, 11.0 + k)), 2.0), 1.0)
        db = g.add(disp, g.add(g.mul(g.mul(ub, 0.38), sgn),
                               g.mul(g.mul(g.smooth(0.0, 0.3, ub), 0.22),
                                     g.sub(g.jag(g.mul(ub, 5.0), g.add(seed, 77.0 + k)), 0.5))))
        wb = g.mul(g.mul(w, 0.6), g.inv(g.clamp01(ub)))
        return g.mul(_bolt(g, g.abs(g.sub(y, db)), wb, 0.02), m)
    out = g.max(main, g.max(branch(0.30, 0.72, 0.0), branch(0.52, 0.95, 5.0)))
    return g.mul(g.mul(out, inside), g.smooth(0.0, 0.02, amp))


def lightning_tile(g, c, x, y, r, t, tl, f):   # tiles in U for Beam TextureMode=Wrap
    seed = g.add(on_twos(g, f, 1), float(c.get("seed", 0.0)) * 13.0)
    u, v = uv(g, x, y)
    disp = g.add(g.mul(g.sub(g.jag(g.mul(u, 6.0), seed, period=6), 0.5), 0.5),
                 g.mul(g.sub(g.jag(g.mul(u, 18.0), g.add(seed, 31.0), period=18), 0.5), 0.14))
    return _bolt(g, g.abs(g.sub(y, disp)), 0.035, 0.035)


# ---------------- anime focus / speed lines --------------------------------------------------
def speed_lines(g, c, x, y, r, t, tl, f):
    n_w = float(c.get("lines", 56))
    seed = on_twos(g, f, c.get("hold", 2))
    th, a = polar(g, x, y)
    idx = g.math("FLOORED_MODULO", g.floor(g.mul(a, n_w)), n_w)
    fr = g.fract(g.mul(a, n_w))
    present = g.step(0.4, g.white(idx, seed))
    r0 = g.add(0.30, g.mul(g.white(idx, g.add(seed, 11.0)), 0.45))
    hw = g.mul(g.mul(g.add(0.15, g.mul(g.white(idx, g.add(seed, 23.0)), 0.33)), g.smooth(0.0, 1.0, g.div(g.sub(r, r0), 0.9))), 1.0)
    edge = g.sub(hw, g.abs(g.sub(fr, 0.5)))
    aa = g.div(0.006, g.mul(g.max(r, 0.05), TWO_PI / n_w))  # ~constant-pixel AA in wedge units
    return g.mul(g.mul(g.smooth(0.0, aa, edge), present), g.step(r0, r))


# ---------------- ground crack + scorch ------------------------------------------------------
def ground_crack(g, c, x, y, r, t, tl, f):
    coords = g.tree.nodes.get("rgvfx_coords").outputs["Object"]
    seed = float(c.get("seed", 0.0))
    m = g.new("ShaderNodeMapping"); m.inputs["Location"].default_value = (seed * 3.1, seed * 1.7, 0)
    g.tree.links.new(coords, m.inputs["Vector"])
    nc = g.noise(m.outputs[0], scale=2.0, detail=2.0, color=True)
    p = g.vadd(m.outputs[0], g.vscale(g.vsub_const(nc, 0.5), 0.45))
    d = g.voronoi(p, 2.4, "DISTANCE_TO_EDGE")
    nf = g.noise(m.outputs[0], scale=3.0, detail=2.0)
    reach = g.add(g.mul(g.inv(g.pow(g.inv(t), 3.0)), 0.8), g.mul(g.sub(nf, 0.5), 0.5))
    w = g.mul(g.clamp01(g.sub(reach, r)), 0.11)                    # widest at centre, hair-thin at tips
    crack = g.mul(g.inv(g.smooth(g.mul(w, 0.5), g.add(w, 0.004), d)), g.smooth(0.0, 0.01, w))
    return crack


def scorch(g, c, x, y, r, t, tl, f):
    coords = g.tree.nodes.get("rgvfx_coords").outputs["Object"]
    n = g.noise(coords, scale=2.5, detail=4.0, rough=0.65)
    th, a = polar(g, x, y)
    rays = g.noise(g.vec(g.mul(g.cos(th), 2.5), g.mul(g.sin(th), 2.5), 0.0), detail=2.0)   # angular streak noise
    edge = g.add(r, g.add(g.mul(g.sub(n, 0.5), 0.35), g.mul(g.sub(rays, 0.5), 0.5)))
    return g.pow(g.inv(g.smooth(0.15, 0.8, edge)), 1.3)


# ---------------- rings ------------------------------------------------------------------------
def ring_toon(g, c, x, y, r, t, tl, f):
    th, a = polar(g, x, y)
    cx, sy = g.cos(th), g.sin(th)
    ease = g.inv(g.pow(g.inv(t), 3.0))
    rad = g.add(0.18, g.mul(ease, 0.66))
    thick = g.sub(0.22, g.mul(t, 0.14))
    na = g.noise(g.vec(g.mul(cx, 2.2), g.mul(sy, 2.2), g.mul(r, 1.5)), detail=2.0, w=c.get("seed", 0.0))
    streak = g.noise(g.vec(g.mul(cx, 9.0), g.mul(sy, 9.0), g.mul(r, 0.6)), detail=1.0)
    d = g.sub(r, rad)
    outer = g.inv(g.smooth(-0.008, 0.0, d))                         # crisp leading edge
    inner = g.smooth(-1.0, -0.2, g.div(d, thick))                   # inside falloff
    body = g.mul(outer, g.smooth(g.sub(0.75, g.mul(streak, 0.5)), g.sub(0.8, g.mul(streak, 0.5)), inner))
    gaps = g.smooth(g.mul(g.pow(t, 1.5), 0.75), g.add(g.mul(g.pow(t, 1.5), 0.75), 0.03), na)
    rim = g.mul(outer, g.smooth(-0.3, -0.25, g.div(d, thick)))
    return g.mul(g.add(g.mul(body, 0.6), g.mul(rim, 0.4)), gaps)


def ripple_loop(g, c, x, y, r, t, tl, f):
    k = float(c.get("rings", 3))
    s = g.sin(g.mul(g.sub(g.mul(r, k), tl), TWO_PI))
    return g.mul(g.smooth(0.55, 0.62, s), g.mul(g.smooth(0.88, 0.45, r), g.smooth(0.05, 0.25, r)))


# ---------------- glint --------------------------------------------------------------------------
def glint(g, c, x, y, r, t, tl, f):
    amp = g.sin(g.mul(g.clamp01(t), math.pi))
    s = g.add(g.mul(amp, 0.85), 0.001)

    def astroid(a, b, size):
        val = g.pow(g.add(g.sqrt(g.abs(a)), g.sqrt(g.abs(b))), 2.0)     # (|x|^.5+|y|^.5)^2 = size on the edge
        return g.inv(g.smooth(g.mul(size, 0.82), size, val))
    c45 = math.sqrt(0.5)
    xr, yr = g.mul(g.add(x, y), c45), g.mul(g.sub(y, x), c45)
    return g.max(astroid(x, y, s), g.mul(astroid(xr, yr, g.mul(s, 0.45)), 0.8))


# ---------------- magic circle -----------------------------------------------------------------
def magic_circle(g, c, x, y, r, t, tl, f):
    th, a = polar(g, x, y)
    aa = 0.008

    def band(center, half):
        return g.inv(g.smooth(half, half + aa, g.abs(g.sub(r, center))))

    def polygon(n, circ, rot, half):
        seg = TWO_PI / n
        loc = g.sub(g.math("FLOORED_MODULO", g.add(th, rot), seg), seg / 2.0)
        dist = g.mul(r, g.cos(loc))                                   # = apothem on the edge
        return g.inv(g.smooth(half, half + aa, g.abs(g.sub(dist, circ * math.cos(math.pi / n)))))
    out = g.max(band(0.86, 0.012), g.max(band(0.79, 0.005), band(0.58, 0.008)))
    out = g.max(out, band(0.20, 0.006))
    ticks = g.mul(g.step(g.fract(g.mul(a, 48.0)), 0.18), g.mul(g.step(0.79, r), g.step(r, 0.86)))
    out = g.max(out, ticks)
    out = g.max(out, g.max(polygon(3, 0.58, 0.0, 0.006), polygon(3, 0.58, math.pi / 3.0, 0.006)))
    out = g.max(out, polygon(4, 0.20, 0.0, 0.005))
    # pseudo-rune ring: 18 glyph cells, each a 4x5 random bit grid with a blank column
    n_g = 18.0
    cu = g.mul(g.fract(g.mul(a, n_g)), 5.0)
    cv = g.mul(g.div(g.sub(r, 0.63), 0.12), 5.0)
    bit = g.step(0.45, g.white(g.add(g.mul(g.floor(g.mul(a, n_g)), 7.0), g.floor(cu)), g.add(g.floor(cv), float(c.get("seed", 0.0)))))
    cell = g.mul(g.mul(g.step(1.0, cu), g.mul(g.step(0.0, cv), g.step(cv, 5.0))),
                 g.mul(g.step(0.12, g.fract(cu)), g.step(0.12, g.fract(cv))))
    out = g.max(out, g.mul(bit, cell))
    wipe = g.smooth(g.sub(a, 0.03), a, g.sub(g.mul(t, 1.7), 0.04))                # angular reveal, done at t=0.64
    return g.mul(out, wipe)


# ---------------- impact splat -------------------------------------------------------------------
def impact_splat(g, c, x, y, r, t, tl, f):
    n_w = float(c.get("spikes", 16))
    seed = g.add(on_twos(g, f, c.get("hold", 1)), float(c.get("seed", 0.0)) * 7.0)
    th, a = polar(g, x, y)
    wob = g.noise(g.vec(g.mul(g.cos(th), 1.5), g.mul(g.sin(th), 1.5), seed), detail=1.0)
    a2 = g.add(a, g.mul(g.sub(wob, 0.5), 0.06))
    idx = g.math("FLOORED_MODULO", g.floor(g.mul(a2, n_w)), n_w)
    tri = g.inv(g.mul(g.abs(g.sub(g.fract(g.mul(a2, n_w)), 0.5)), 2.0))
    ln = g.pow(g.white(idx, seed), 2.0)
    ease = g.inv(g.pow(g.inv(t), 2.5))
    r0 = g.add(0.22, g.mul(ease, 0.28))
    edge = g.add(r0, g.mul(g.mul(ln, g.pow(tri, 0.8)), g.add(0.25, g.mul(ease, 0.12))))
    solid = g.smooth(0.0, 0.012, g.sub(edge, r))
    hole = g.mul(r0, g.mul(g.smooth(0.1, 1.0, t), 1.2))          # hollow grows past r0 -> only spike tips survive
    hollow = g.smooth(0.0, 0.012, g.sub(r, g.mul(hole, g.add(0.8, g.mul(wob, 0.4)))))
    return g.mul(solid, hollow)


# ---------------- exact 4D loop aura noise ---------------------------------------------------------
def aura_loop(g, c, x, y, r, t, tl, f):
    rt = float(c.get("loop_radius", 0.35))
    ang = g.mul(tl, TWO_PI)
    n = g.noise(g.vec(g.mul(x, 2.2), g.mul(y, 2.2), g.mul(g.cos(ang), rt)), detail=3.0, rough=0.55,
                w=g.mul(g.sin(ang), rt))
    base = g.inv(g.smooth(0.1, 0.9, r))
    return g.levels(g.mul(base, g.add(0.4, n)), (0.3, 0.45, 0.6), (0.35, 0.7, 1.0))


RECIPES = {
    "tile_streaks": (tile_streaks, dict(frames=1, nosafe=True)),
    "tile_bands": (tile_bands, dict(frames=1, nosafe=True)),
    "tile_caustic": (tile_caustic, dict(frames=1, nosafe=True)),
    "trail_fire": (trail_fire, dict(frames=1, nosafe=True)),
    "lightning_tile": (lightning_tile, dict(frames=4, nosafe=True)),
    "toon_fire": (toon_fire, dict(frames=16)),
    "toon_fire_2s": (toon_fire, dict(frames=16, hold=2)),
    "aura_loop": (aura_loop, dict(frames=16)),
    "ripple_loop": (ripple_loop, dict(frames=16)),
    "toon_smoke": (toon_smoke, dict(frames=16)),
    "lightning": (lightning, dict(frames=16)),
    "speed_lines": (speed_lines, dict(frames=8, nosafe=True)),
    "ground_crack": (ground_crack, dict(frames=16)),
    "scorch": (scorch, dict(frames=1)),
    "ring_toon": (ring_toon, dict(frames=16)),
    "glint": (glint, dict(frames=8)),
    "magic_circle": (magic_circle, dict(frames=16)),
    "impact_splat": (impact_splat, dict(frames=8)),
}


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(img)
    return px


def save(px, path):
    h, w, _ = px.shape
    img = bpy.data.images.new("o", w, h, alpha=True)
    img.pixels.foreach_set(px[::-1].ravel())
    img.filepath_raw = path; img.file_format = "PNG"; img.save()
    bpy.data.images.remove(img)


def main(names, cell=128, samples=16):
    os.makedirs(OUT, exist_ok=True)
    stats = {}
    for name in names:
        fn, cfg = RECIPES[name]
        cfg = dict(cfg)
        frames = cfg["frames"]
        eid = name
        B.ELEMENTS[name] = lambda g, c, x, y, r, t, tl, f, fn=fn: fn(G(g.tree), c, x, y, r, t, tl, f)
        B.SAFE_RADIUS = 10.0 if cfg.get("nosafe") else 0.9
        t0 = time.time()
        B.setup_scene({"effect_id": eid, "cell_px": cell, "frames": frames, "bg": "black", "samples": samples})
        cfg.update(effect_id=eid)
        B._build(name, cfg)
        d = os.path.join(OUT, name)
        paths = B.render_frames(d, eid)
        paths = paths["frames"] if isinstance(paths, dict) else paths
        fr = [load(p) for p in paths]
        nodes = len(bpy.data.objects[f"RGVFX_{eid}_{name}"].data.materials[0].node_tree.nodes)
        lum = [x[..., 0] for x in fr]
        st = {"nodes": nodes, "sec": round(time.time() - t0, 1), "max": round(float(max(l.max() for l in lum)), 3),
              "border_max": round(float(max(max(l[0].max(), l[-1].max(), l[:, 0].max(), l[:, -1].max()) for l in lum)), 3)}
        l0 = lum[0]
        st["wrapU"] = round(float(np.abs(l0[:, 0] - l0[:, -1]).mean()), 4)
        st["adjU"] = round(float(np.abs(l0[:, 0] - l0[:, 1]).mean()), 4)
        if frames > 1:
            st["loop_last_first"] = round(float(np.abs(lum[-1] - lum[0]).mean()), 4)
            st["adj_frame"] = round(float(np.mean([np.abs(lum[i + 1] - lum[i]).mean() for i in range(frames - 1)])), 4)
        stats[name] = st
        print("STAT", name, st, flush=True)
        show = fr if frames <= 8 else fr[::2]
        if frames == 1:   # show tiled twice to eyeball the seam
            show = [fr[0], fr[0]]
        save(np.concatenate(show, axis=1), os.path.join(OUT, f"{name}_strip.png"))
    return stats


if __name__ == "__main__":
    names = sys.argv[1:] or list(RECIPES)
    main(names)
