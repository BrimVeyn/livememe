# Brigitte, the walking and smoking pest of /nuisible. Same usage as pigeon.py.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from bpy_extras.object_utils import world_to_camera_view

HAIR = material("hair", "3A2A20", 0.6, 0)
WHITE = material("white", "FFFFFF", 0.35, 0)
NAVY = material("navy", "17152B", 0.25, 0)
SHADOW = material("eyeshadow", "6C74D6", 0.45)
LIPS = material("lips", "E0315A", 0.3)
SHOE = material("shoe", "D9202B", 0.2, 0)
BAG = material("bag", "7A1B22", 0.35, 0)
GOLD = material("gold", "F2B632", 0.25, 0)
PAPER = material("paper", "FFFFFF", 0.6, 0)
FILTER = material("filter", "F08A3C", 0.6, 0)
SKIN = material("skin", "F2B98C", 0.55, 0.15)
SKIN_HEX = "F2B98C"


class Nodes:
    """Tiny helper to mix painted zones into a material's colour."""

    def __init__(self, name, base, rough=0.55, rest=False):
        self.m = material(name, base, rough, 0.12)
        self.nt = self.m.node_tree
        self.bsdf = self.nt.nodes["Principled BSDF"]
        self.coord = self.nt.nodes.new("ShaderNodeTexCoord")
        self.object = self.coord.outputs["Object"]
        if rest:  # meshes that bend carry their unbent positions, so the pattern sticks to them
            n = self.nt.nodes.new("ShaderNodeAttribute"); n.attribute_name = "rest"
            self.object = n.outputs["Vector"]
        rgb = self.nt.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value = srgb(base)
        self.color = rgb.outputs[0]

    def math(self, op, a, b=0.0, c=None):
        n = self.nt.nodes.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: self.nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    def smooth(self, v, lo, hi):
        n = self.nt.nodes.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"
        self.nt.links.new(v, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        return n.outputs[0]

    def noise(self, scale, detail=0.0):
        n = self.nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        self.nt.links.new(self.object, n.inputs["Vector"])
        return n.outputs[0]

    def axis(self, i, out="Object"):
        n = self.nt.nodes.new("ShaderNodeSeparateXYZ")
        self.nt.links.new(self.coord.outputs[out], n.inputs[0])
        return n.outputs[i]

    def spot(self, center, size, edge=0.5):
        """1 inside an ellipsoid zone, fading to 0 at its border."""
        d = None
        for i in range(3):
            t = self.math("DIVIDE", self.math("SUBTRACT", self.axis(i), center[i]), size[i])
            t = self.math("MULTIPLY", t, t)
            d = t if d is None else self.math("ADD", d, t)
        return self.math("SUBTRACT", 1.0, self.smooth(self.math("SQRT", d), edge, 1.0))

    def paint(self, mask, color, strength=1.0):
        n = self.nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
        self.nt.links.new(self.math("MULTIPLY", mask, strength), n.inputs["Factor"])
        self.nt.links.new(self.color, n.inputs[6])
        n.inputs[7].default_value = srgb(color)
        self.color = n.outputs[2]
        return self

    def done(self):
        self.nt.links.new(self.color, self.bsdf.inputs["Base Color"])
        return self.m


# Face, painted in head space: stubble, blush, smeared lipstick, eyeshadow.
f = Nodes("face", SKIN_HEX)
low = f.math("SUBTRACT", 1.0, f.smooth(f.axis(2), -0.34, -0.12))
f.paint(low, "A87A5A", 0.75)
f.paint(f.math("MULTIPLY", low, f.smooth(f.noise(48), 0.56, 0.62)), "4A3427", 0.8)
for y in (-1, 1):
    f.paint(f.spot((0.40, y * 0.35, -0.13), (0.22, 0.14, 0.12), 0.35), "FF5F6E", 0.8)
    f.paint(f.spot((0.42, y * 0.22, 0.20), (0.3, 0.27, 0.22), 0.6), "6C74D6", 0.85)
f.paint(f.spot((0.5, 0.03, -0.245), (0.3, 0.25, 0.085), 0.6), "E0233C", 0.85)
FACE = f.done()

# Red dress with sequins.
def sequins(name, rest):
    d = Nodes(name, "D3202E", 0.35, rest)
    v = d.nt.nodes.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 17
    d.nt.links.new(d.object, v.inputs["Vector"])
    dots = d.math("SUBTRACT", 1.0, d.smooth(v.outputs["Distance"], 0.16, 0.24))
    d.paint(d.math("MULTIPLY", dots, d.smooth(d.noise(9), 0.48, 0.55)), "FFB3BC", 0.9)
    return d.done()


DRESS, SKIRT = sequins("dress", False), sequins("skirt", True)


def keep_rest(me, points):
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [c for p in points for c in p])

# Fishnet stockings, with holes, from the limb's own UVs.
n = Nodes("fishnet", SKIN_HEX, rest=True)
u, w = n.axis(0, "UV"), n.axis(1, "UV")
net = None
for sign in (1, -1):
    t = n.math("FRACT", n.math("ADD", n.math("MULTIPLY", u, 9.0), n.math("MULTIPLY", w, 7.0 * sign)))
    line = n.math("SUBTRACT", 1.0, n.smooth(n.math("ABSOLUTE", n.math("SUBTRACT", t, 0.5)), 0.07, 0.11))
    net = line if net is None else n.math("MAXIMUM", net, line)
holes = n.math("SUBTRACT", 1.0, n.smooth(n.noise(5.0), 0.60, 0.62))
n.paint(n.math("MULTIPLY", net, holes), "17152B")
FISHNET = n.done()

EMBER = bpy.data.materials.new("ember"); EMBER.use_nodes = True
EMBER.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = srgb("FF5A1F")


def limb(mat, points, radii, at=None, side=Vector((0, 1, 0)), seed=0.0):
    """A soft tapered tube through the points, with UVs around and along it."""
    P = [Vector(p) for p in points]
    path = []
    for i in range(len(P) - 1):
        a, b, c, e = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for j in range(10):
            t = j / 10
            pos = 0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3)
            path.append((pos, radii[i] + (radii[i + 1] - radii[i]) * (t * t * (3 - 2 * t))))
    path.append((P[-1], radii[-1]))
    N, verts, faces, uvs = 28, [], [], []
    for i, (p, r) in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)][0] - path[max(i - 1, 0)][0]).normalized()
        x = side.cross(d).normalized(); y = d.cross(x)
        verts += [p + (x * cos(2 * pi * j / N) + y * sin(2 * pi * j / N)) * r for j in range(N)]
    L = len(path)
    for i in range(L - 1):
        for j in range(N):
            k = (j + 1) % N
            faces.append((i * N + j, i * N + k, (i + 1) * N + k, (i + 1) * N + j))
            uvs += [(j / N, i / L), ((j + 1) / N, i / L), ((j + 1) / N, (i + 1) / L), (j / N, (i + 1) / L)]
    me = bpy.data.meshes.new("limb"); me.from_pydata(verts, [], faces)
    keep_rest(me, [(0.17 * cos(2 * pi * j / N), 0.17 * sin(2 * pi * j / N), 0.75 * i / L + seed) for i in range(L) for j in range(N)])
    layer = me.uv_layers.new()
    for i, c in enumerate(uvs): layer.data[i].uv = c
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new("limb", me)
    if at: o.matrix_world = at
    scene.collection.objects.link(o); made.append(o)
    return o


def skirt(at, sway):
    rings, N = 9, 72
    verts, faces = [], []
    for i in range(rings):
        t = i / (rings - 1)
        for j in range(N):
            a = 2 * pi * j / N
            r = 0.50 + 0.25 * t ** 0.8 + 0.045 * t * t * sin(9 * a)
            verts.append(Vector((r * 0.92 * cos(a) + sway[0] * t * t, r * sin(a) + sway[1] * t * t, 1.10 - 0.31 * t)))
    for i in range(rings - 1):
        for j in range(N):
            k = (j + 1) % N
            faces.append((i * N + j, (i + 1) * N + j, (i + 1) * N + k, i * N + k))
    me = bpy.data.meshes.new("skirt"); me.from_pydata(verts, [], faces)
    keep_rest(me, [(v.x - sway[0] * (n // N / (rings - 1)) ** 2, v.y - sway[1] * (n // N / (rings - 1)) ** 2, v.z) for n, v in enumerate(verts)])
    for p in me.polygons: p.use_smooth = True
    me.materials.append(SKIRT)
    o = bpy.data.objects.new("skirt", me); o.matrix_world = at
    scene.collection.objects.link(o); made.append(o)
    m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = 0.035
    m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = 1


def cigarette(at, glow):
    """Filter at the origin, pointing along +X."""
    limb(FILTER, [(0, 0, 0), (0.05, 0, 0), (0.10, 0, 0)], [0.026] * 3, at)
    limb(PAPER, [(0.10, 0, 0), (0.2, 0, 0), (0.31, 0, 0)], [0.026] * 3, at)
    b = EMBER.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb("FF5A1F" if glow > 0.2 else "6E5A55")
    b.inputs["Emission Strength"].default_value = 0.4 + 5 * glow
    ball(EMBER, at @ M((0.315, 0, 0), scale=(0.035, 0.029, 0.029)))
    ball(FILTER, at @ M(scale=(0.008, 0.026, 0.026)))


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


YAW = -26  # standing: turned towards us
STOP = 0.30  # where in the walk cycle the feet pass each other: walks start and end there

STAND = dict(yaw=YAW, x0=0, z0=0, p0=0, x1=0, z1=0, p1=0, fy=0.20,  # feet: along, up, heel lift; spacing
             bob=0, lat=0, proll=0, pyaw=0, lean=0, croll=0, cyaw=0,  # pelvis, then chest
             hyaw=0, hroll=0, hpitch=0, jig=0, skx=0, sky=0, breath=0,
             nx=0, nz=0, fx=0, fz=0, bag=0, flail=0)


def step(ph, reach, duty, heel, push, lift):
    """One foot at phase ph (0 = heel lands in front): ankle x, extra height, pitch."""
    ph %= 1
    if ph < duty:  # planted: slides back at constant speed, exactly as fast as she moves forward
        t = ph / duty
        x = reach * (1 - 2 * t)
        pitch = -heel * (1 - ease(t / 0.16)) + push * ease((t - 0.62) / 0.38) * 0.85
        up = 0
    else:
        t = (ph - duty) / (1 - duty)
        v = -2 * reach / duty * (1 - duty)  # leaves and meets the ground at ground speed
        h = t * t * (3 - 2 * t)
        x = -reach + 2 * reach * h + v * (t * (1 - t) ** 2 - t * t * (1 - t)) * 0.6
        pitch = push * (0.85 + 0.6 * t) * (1 - ease(t / 0.6)) - heel * ease((t - 0.45) / 0.55)
        up = lift * sin(pi * t) ** 1.2
    # The shoe rolls on its heel tip, then on its ball.
    r = radians(pitch)
    px, pz = (0.20, -0.20) if pitch > 0 else (-0.08, -0.20)
    ax = px - (px * cos(r) + pz * sin(r))
    az = pz - (-px * sin(r) + pz * cos(r))
    return x + ax, az + up + 0.125 * x, pitch  # 0.125 cancels the camera's tilt: the ground stays level on screen


def pose(clip, k):
    p = dict(STAND)
    w = lambda n, at: cos(2 * pi * n * (k - at))
    if clip == "walk":  # a heavy strut in heels
        for i in (0, 1):
            p[f"x{i}"], p[f"z{i}"], p[f"p{i}"] = step(k + i * 0.5, 0.40, 0.60, 18, 46, 0.09)
        p.update(yaw=-9, fy=0.135, bob=0.032 * w(2, 0.31), lat=-0.065 * w(1, 0.30), proll=-7.5 * w(1, 0.24), pyaw=9 * w(1, 0),
                 lean=2.5, croll=5 * w(1, 0.27), cyaw=-8 * w(1, 0.03), hyaw=-15, hroll=2 * w(1, 0.40), hpitch=1.8 * w(2, 0.42),
                 jig=0.02 * w(2, 0.42), skx=0.03 * w(2, 0.15), sky=0.06 * w(1, 0.42),
                 nx=-0.07 * w(1, 0.05), nz=0.03 * w(2, 0.44), fx=0.14 * w(1, 0.04), fz=0.03 * w(2, 0.04), bag=-20 * w(1, 0.17))
    elif clip == "run":  # panic: airborne between steps, arms in the air
        for i in (0, 1):
            p[f"x{i}"], p[f"z{i}"], p[f"p{i}"] = step(k + i * 0.5, 0.42, 0.38, 8, 62, 0.20)
        p.update(yaw=-9, fy=0.15, bob=0.02 - 0.065 * w(2, 0.19), lat=-0.035 * w(1, 0.19), proll=-7 * w(1, 0.19), pyaw=12 * w(1, 0),
                 lean=11, croll=6 * w(1, 0.22), cyaw=-11 * w(1, 0.03), hyaw=-13, hroll=4 * w(1, 0.3), hpitch=-6 + 4 * w(2, 0.3),
                 jig=-0.04 * w(2, 0.29), skx=-0.07 + 0.03 * w(2, 0.3), sky=0.06 * w(1, 0.32),
                 nx=0.10 * w(1, 0.5), nz=0.10 * w(2, 0.1), fx=0.10 * w(1, 0), fz=0.10 * w(2, 0.35), bag=28 * w(1, 0.1), flail=1)
    elif clip == "stop":  # walk -> standing; pest.ts plays it backwards to set off
        a, b, t = pose("walk", STOP), pose("smoke", 0), ease((k * 8 + 1) / 9)
        p = {n: a[n] + (b[n] - a[n]) * t for n in a}
    elif clip == "smoke":  # weight on one hip, breathing in on the drag and out on the puff
        drag = ease((k - 0.16) / 0.24) - ease((k - 0.52) / 0.30)
        shift = 0.5 - 0.5 * cos(2 * pi * k)
        p.update(lat=-0.05 - 0.02 * shift, proll=-4.5 - 1.5 * shift, croll=3 + shift, bob=-0.01 + 0.014 * drag, breath=drag,
                 cyaw=-2 * shift, hroll=-2 + 3 * shift, x1=0.07, p1=0, bag=3 * sin(2 * pi * k), fx=0.012 * sin(2 * pi * k), nz=0.012 * drag)
    elif clip == "dead":
        p.update(x0=0.18, z0=0.08, p0=20, x1=-0.18, p1=48)
    return p


def build(clip, k):
    if clip == "butt":
        cigarette(M((-0.75, 0, 1.28), (0, -25, YAW), 4.2), 1.0)
        return
    dead = clip == "dead"
    p_ = pose(clip, k)
    g = lambda n: p_[n]
    lid, brow, puff, glow, raise_ = 0.26, 0.0, 0.0, 0.0, 0.0
    if clip == "smoke":
        # Hand up, long drag, hand down, slow exhale (the puffs are drawn by pest.ts).
        raise_ = ease(k / 0.18) - ease((k - 0.46) / 0.14)
        glow = ease((k - 0.2) / 0.06) - ease((k - 0.42) / 0.06)
        puff = ease((k - 0.56) / 0.05) - ease((k - 0.86) / 0.06)
        lid = 0.26 + 0.26 * glow + 0.18 * puff
        p_["hpitch"] += -9 * puff + 3 * glow
        p_["hyaw"] += 6 * puff
    elif clip == "run":
        lid, brow = 0.08, 0.05
    elif dead:
        lid, brow = 0.0, 0.06

    # Pelvis and chest turn against each other around the waist; the head stays level.
    base = M(rot=(0, 0, g("yaw")))
    waist = base @ M((0, g("lat"), g("bob")))
    hips = waist @ M((0, 0, 1.0), (g("proll"), g("lean") * 0.4, g("pyaw"))) @ M((0, 0, -1.0))
    root = waist @ M((0, 0, 1.15), (g("croll"), g("lean"), g("cyaw"))) @ M((0, 0, -1.15 + 0.02 * g("breath")))
    LEG = 0.385  # thigh = shin

    # Legs: fishnet, stiletto heels.
    for i, side in enumerate((-1, 1)):
        hip = hips @ Vector((0, side * 0.24, 0.92))
        T = base @ M((g(f"x{i}") + 0.02, side * g("fy"), 0.20 + g(f"z{i}")), (0, g(f"p{i}"), 0))
        ankle = T.translation
        shin = ankle - hip
        bend = (base.to_3x3() @ Vector((0, 1, 0))).cross(shin).normalized() * -max(0.045, max(0, LEG ** 2 - shin.length_squared / 4) ** 0.5)
        knee = (hip + ankle) / 2 + bend
        limb(FISHNET, [hip, (hip + knee) / 2 + bend * 0.35, knee, (knee + ankle) / 2 - bend * 0.1, ankle], [0.225, 0.215, 0.155, 0.150, 0.075], side=base.to_3x3() @ Vector((0, 1, 0)), seed=10 + i * 3)
        blob(SHOE, [T @ M((0.21, 0, -0.155), (0, 8, 0), (0.15, 0.095, 0.055)),
                    T @ M((0.09, 0, -0.10), (0, 34, 0), (0.15, 0.08, 0.05)),
                    T @ M((-0.03, 0, -0.03), (0, 20, 0), (0.10, 0.085, 0.075))], 0.014, 6)
        limb(SHOE, [T @ Vector((-0.07, 0, -0.03)), T @ Vector((-0.085, 0, -0.11)), T @ Vector((-0.08, 0, -0.195))], [0.05, 0.028, 0.022])

    # Flesh: torso, neck, arms and hands are one piece of clay, fused at the very end.
    flesh = [root @ M((0, 0, 1.36), scale=(0.38, 0.44, 0.27)), root @ M((0, 0, 1.50), scale=(0.28, 0.40, 0.17)),
             root @ M((0.03, 0, 1.66), scale=(0.21, 0.23, 0.16)), root @ M((0.04, 0, 1.78), scale=(0.19, 0.20, 0.16))]
    twist = root.inverted() @ hips
    jig, air = g("jig"), 1 + 0.035 * g("breath")
    blob(DRESS, [twist @ M((0.02, 0, 1.08), scale=(0.49, 0.53, 0.26)), twist @ M((0.12, 0, 1.03), scale=(0.46, 0.48, 0.22)), M((0.03, 0, 1.17 + jig * 0.4), scale=(0.47, 0.51, 0.22)), M((0.06, 0, 1.24), scale=(0.41, 0.48, 0.17)),
                 M((0.27, -0.20, 1.35 + jig), scale=(0.23 * air, 0.225, 0.20)), M((0.27, 0.20, 1.35 + jig), scale=(0.23 * air, 0.225, 0.20))],
         0.02, 16, at=root)
    skirt(hips, (g("skx"), g("sky")))
    for side in (-1, 1):
        tube(DRESS, [root @ Vector(p) for p in ((0.40, side * 0.24, 1.47), (0.29, side * 0.27, 1.62), (0.05, side * 0.28, 1.70), (-0.2, side * 0.26, 1.55))], 0.032)
    # Chest hair.
    for y, z, r in ((0, 1.60, 0), (-0.07, 1.62, 25), (0.07, 1.62, -25), (-0.03, 1.55, 12), (0.04, 1.55, -14), (0.12, 1.58, -35), (-0.12, 1.58, 35)):
        p = root @ Vector((0.30 - abs(y) * 0.25 + (1.62 - z) * 0.55, y, z))
        q = p + (root.to_3x3() @ Vector((0.03, sin(radians(-r)) * 0.045, -0.045)))
        tube(HAIR, [p, (p + q) / 2, q], 0.0075)

    # Head.
    neck = root @ Vector((0.05, 0, 2.17))
    if dead: H = root @ M((0.05, 0, 2.17))
    else: H = Matrix.Translation(neck) @ base.to_3x3().to_4x4() @ M(rot=(g("hroll"), g("hpitch"), g("hyaw")))
    blob(FACE, [M((0, 0, 0.10), scale=(0.47, 0.54, 0.46)), M((0.02, 0, -0.17), scale=(0.46, 0.48, 0.36)),
                M((0.13, 0, -0.33), scale=(0.29, 0.31, 0.17))], 0.024, 12, at=H)
    for side in (-1, 1):
        ball(SKIN, H @ M((0.0, side * 0.55, -0.02), (0, 0, side * 14), (0.10, 0.065, 0.145)))
        # Eye, tiny pupil, blue lid, lashes.
        E = H @ M((0.405, side * 0.175, 0.115), (0, 0, side * 14))
        ball(WHITE, E @ M(rot=(side * 10, 0, 0), scale=(0.13, 0.185, 0.195)))
        if dead:
            for r in (45, -45):
                ball(NAVY, E @ M((0.115, 0, 0), (r, 0, 0), (0.028, 0.026, 0.12)))
        else:
            ball(NAVY, E @ M((0.118, side * -0.055, -0.015 + 0.07 * puff), scale=(0.02, 0.036, 0.036)))
        if lid > 0:
            o = ball(SHADOW, E @ M(rot=(side * 10, 0, 0), scale=(0.145, 0.198, 0.208)))
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 1 - 2 * lid), plane_no=(0, 0, -1), clear_outer=True)
            bm.to_mesh(o.data); bm.free()
            m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = 0.05; m.offset = 1
        z = 1 - 2 * lid if lid else 0.75
        for y in (0.45, 0.68, 0.86):
            yy = side * y * (1 - z * z) ** 0.5 * 0.20
            xx = 0.15 * max(0.05, 1 - z * z - (y * (1 - z * z) ** 0.5) ** 2) ** 0.5
            p = E @ Vector((xx, yy, z * 0.205 + 0.01))
            q = E @ Vector((xx + 0.045, yy + side * 0.05, z * 0.205 + 0.055))
            r = E @ Vector((xx + 0.055, yy + side * 0.075, z * 0.205 + 0.095))
            tube(NAVY, [p, q, r], 0.012)
        limb(HAIR, [H @ Vector(p) for p in ((0.50, side * 0.07, 0.385 + brow), (0.475, side * 0.20, 0.42 + brow), (0.40, side * 0.36, 0.355 + brow))], [0.042, 0.044, 0.022])
        ball(HAIR, H @ M((0.50, side * 0.07, 0.385 + brow), scale=0.042))
        # Moustache half, drooping.
        blob(HAIR, [H @ M((0.495, side * 0.055, -0.150), (0, 0, side * 12), (0.055, 0.075, 0.042)),
                    H @ M((0.475, side * 0.145, -0.165), (side * -18, 0, side * 26), (0.05, 0.085, 0.036)),
                    H @ M((0.435, side * 0.225, -0.215), (side * -58, 0, side * 34), (0.038, 0.06, 0.026))], 0.011, 5)
    # Lips: a smirk, or an O when blowing.
    if puff > 0.5 or dead:
        ball(LIPS, H @ M((0.475, 0, -0.27), scale=(0.075, 0.075, 0.07)))
        ball(NAVY, H @ M((0.535, 0, -0.268), scale=(0.022, 0.036, 0.034)))
    else:
        limb(LIPS, [H @ Vector(p) for p in ((0.435, -0.165, -0.225), (0.475, -0.08, -0.262), (0.487, 0, -0.268), (0.475, 0.08, -0.262), (0.435, 0.165, -0.225))], [0.012, 0.038, 0.044, 0.038, 0.012])
    # Hair: a cap, sideburns and a messy quiff swept to one side.
    parts = [M((-0.12, 0, 0.36), scale=(0.47, 0.56, 0.27)), M((-0.24, 0, 0.08), scale=(0.36, 0.55, 0.46)),
             M((0.20, 0.10, 0.50), (0, -14, 10), (0.30, 0.42, 0.15)), M((0.26, -0.24, 0.46), (18, -8, -20), (0.22, 0.26, 0.13)),
             M((0.02, 0.02, 0.62), (0, 0, 12), (0.36, 0.40, 0.13))]
    for side in (-1, 1):
        parts.append(M((0.10, side * 0.505, 0.14), scale=(0.13, 0.065, 0.24)))
    for x, y, z, rx, ry in ((0.30, -0.18, 0.62, 62, 50), (0.10, -0.30, 0.68, 68, 25), (0.36, 0.12, 0.64, 60, 62), (-0.10, -0.10, 0.74, 70, 10), (-0.42, -0.10, 0.56, 20, -70), (0.22, 0.30, 0.68, 64, 40), (-0.25, 0.42, 0.55, -65, -20)):
        parts.append(M((x, y, z), (rx, ry, 0), (0.085, 0.10, 0.23)))
    blob(HAIR, parts, 0.018, 13, at=H)

    # Near arm: the cigarette. Far arm: the handbag.
    mouth = H @ Vector((0.50, -0.05, -0.27))
    if dead:
        hands = [root @ Vector((0.42, -0.98, 1.72)), root @ Vector((0.14, 0.88, 1.84))]
        elbows = [root @ Vector((0.16, -0.80, 1.42)), root @ Vector((0.04, 0.74, 1.48))]
    else:
        rest = root @ Vector((0.52 + g("nx"), -0.60, 1.38 + g("nz")))
        up = mouth + root.to_3x3() @ Vector((0.10, -0.30, -0.30))
        hands = [rest.lerp(up, raise_), root @ Vector((0.27 + g("fx"), 0.75, 1.12 + g("fz")))]
        elbows = [root @ Vector((0.16 + 0.12 * raise_ + 0.6 * g("nx"), -0.74, 1.18 + 0.10 * raise_)), root @ Vector((0.03 + 0.35 * g("fx"), 0.68, 1.27))]
        if g("flail"):
            hands = [root @ Vector((0.36 + g("nx"), -0.84, 1.72 + g("nz"))), root @ Vector((0.32 + g("fx"), 0.80, 1.68 + g("fz")))]
            elbows = [root @ Vector((0.12, -0.76, 1.38)), root @ Vector((0.10, 0.74, 1.40))]
    for i, side in enumerate((-1, 1)):
        # One soft curve from inside the chest to the palm: sloping shoulder, round elbow, no joint.
        d = (hands[i] - elbows[i]).normalized()
        palm = hands[i] + d * 0.05
        P = [root @ Vector((0.0, side * 0.20, 1.53)), root @ Vector((-0.01, side * 0.41, 1.47)), elbows[i], hands[i]]
        R = [0.185, 0.165, 0.128, 0.088]
        n = 34
        for j in range(n + 1):
            t = j / n
            w = [(1 - t) ** 3, 3 * t * (1 - t) ** 2 * 0.62, 3 * t * t * (1 - t) * 1.45, t ** 3]  # weighted Bezier, pulled to the elbow
            total = sum(w)
            p = sum((q * k_ for q, k_ in zip(P, w)), Vector()) / total
            flesh.append(M(p, scale=sum(r * k_ for r, k_ in zip(R, w)) / total))
        across = d.cross(root.to_3x3() @ Vector((1, 0, 0.2))).normalized()
        reach, fan = (0.17, 1.55) if dead else (0.10, 1.0)  # open and waving when she falls, closed around things otherwise
        flesh.append(M(palm + d * 0.02, scale=0.122))
        for o in (-0.082, 0.0, 0.082):
            for t in (0.4, 0.7, 1.0):
                flesh.append(M(palm + d * (0.03 + reach * t) + across * o * (1 + (fan - 1) * t), scale=0.056))
        for t in (0.5, 1.0):
            flesh.append(M(palm + d * 0.05 * t - across * side * 0.155 * t, scale=0.054))
    blob(SKIN, flesh, 0.017, 9)
    if not dead:
        # Between the fingers at rest, filter on the lips during the drag.
        d = (hands[0] - elbows[0]).normalized()
        out = root.to_3x3() @ Vector((0.75, -0.35, 0.55)).normalized()
        held = hands[0] + d * 0.10 + Vector((0, 0, 0.09))
        start = held.lerp(mouth, ease((raise_ - 0.6) / 0.4))
        aim = out.lerp(root.to_3x3() @ Vector((0.85, -0.75, 0.02)), raise_).normalized()
        cigarette(Matrix.Translation(start) @ aim.to_track_quat("X", "Z").to_matrix().to_4x4() @ M(scale=1.55), glow)
        B = Matrix.Translation(hands[1] + Vector((0, 0, -0.03))) @ base.to_3x3().to_4x4() @ M(rot=(0, g("bag"), 0), scale=1.15)
        tube(BAG, [B @ Vector(p) for p in ((-0.15, 0, -0.24), (-0.13, 0, -0.03), (0, 0, 0.03), (0.13, 0, -0.03), (0.15, 0, -0.24))], 0.024)
        blob(BAG, [B @ M((x * (1 - 0.18 * u), 0, -0.45 + 0.2 * u), scale=(0.10, 0.095, 0.085)) for u in (0, 0.25, 0.5, 0.75, 1) for x in [-0.17 + 0.034 * q for q in range(11)]], 0.014, 14)
        ball(GOLD, B @ M((0, -0.10, -0.33), scale=(0.06, 0.022, 0.042)))
    if clip == "smoke" and k == 0:
        bpy.context.view_layer.update()
        c = world_to_camera_view(scene, scene.camera, H @ Vector((0.6, 0, -0.27)))
        print("MOUTH", round(c.x, 3), round(1 - c.y, 3))


render({"walk": 24, "stop": 8, "run": 16, "smoke": 48, "dead": 1, "butt": 1}, build)
