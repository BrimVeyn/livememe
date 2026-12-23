# Shared by every pest: clay materials, shapes, the icon's lighting, and the frame loop.
import bpy, sys, os
from math import sin, cos, pi, radians
from mathutils import Matrix, Vector, Euler

args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]
ONLY = args[1] if len(args) > 1 else ""
SIZE = int(args[2]) if len(args) > 2 else 384

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


def material(name, color, rough=0.55, sss=0.12):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Radius"].default_value = (0.2, 0.15, 0.15)
    return m


def sphere_mesh(name):
    me = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me)
    bm.free()
    return me


BALL = sphere_mesh("ball")


def M(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    if isinstance(scale, (int, float)):
        scale = (scale,) * 3
    return Matrix.LocRotScale(Vector(loc), Euler([radians(a) for a in rot]), Vector(scale))


made = []


def ball(mat, matrix):
    me = BALL.copy()
    me.materials.append(mat)
    o = bpy.data.objects.new("part", me)
    o.matrix_world = matrix
    scene.collection.objects.link(o)
    made.append(o)
    return o


def tube(mat, points, radius):
    cu = bpy.data.curves.new("tube", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = radius, 8, True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1)
    sp.use_endpoint_u, sp.order_u, sp.resolution_u = True, 3, 12
    cu.materials.append(mat)
    o = bpy.data.objects.new("tube", cu)
    scene.collection.objects.link(o)
    made.append(o)
    for p in (points[0], points[-1]):
        ball(mat, M(p, scale=radius))


def blob(mat, matrices, voxel=0.028, smooth=14, at=None, rest=None):
    """Spheres fused into one soft clay volume. `at` keeps object-space shading attached to that frame."""
    verts, faces = [], []
    for mx in matrices:
        n = len(verts)
        verts += [mx @ v.co for v in BALL.vertices]
        faces += [[i + n for i in p.vertices] for p in BALL.polygons]
    me = bpy.data.meshes.new("blob")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    o = bpy.data.objects.new("blob", me)
    scene.collection.objects.link(o)
    r = o.modifiers.new("r", "REMESH"); r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", voxel, True
    s = o.modifiers.new("s", "SMOOTH"); s.factor, s.iterations = 0.5, smooth
    if rest: stick(o, matrices, rest)
    if at:
        o.matrix_world = at
    made.append(o)
    return o


def stick(o, now, rest):
    """Freezes a blob and gives it a "rest" position: each point follows its nearest spheres back to where
    they sit in the rest pose, so patterns painted there stay on the clay however it moves."""
    import numpy as np
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear(); o.data = me
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v)
    v = np.c_[v.reshape(-1, 3), np.ones(len(v) // 3)]
    total, out = 0, 0
    for a, b in zip(now, rest):
        local = v @ np.array(a.inverted()).T
        w = np.exp(-9 * np.linalg.norm(local[:, :3], axis=1))[:, None]
        out, total = out + w * (local @ np.array(b).T)[:, :3], total + w
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", (out / total).ravel())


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
        self.nt.links.new(self.object if out == "Object" else self.coord.outputs[out], n.inputs[0])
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


def keep_rest(me, points):
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [c for p in points for c in p])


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


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def lathe(mat, profile, at, n=48, rib=0, crease=50):
    """Revolves (radius, z) points around Z."""
    rows = [[r - (rib if j % 2 and 0 < i < len(profile) - 3 else 0) for j in range(n)] for i, (r, _) in enumerate(profile)]
    verts = [(rows[i][j] * cos(2 * pi * j / n), rows[i][j] * sin(2 * pi * j / n), z) for i, (_, z) in enumerate(profile) for j in range(n)]
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(profile) - 1) for j in range(n)]
    me = bpy.data.meshes.new("lathe"); me.from_pydata(verts, [], faces)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new("lathe", me); o.matrix_world = at
    scene.collection.objects.link(o); made.append(o)
    m = o.modifiers.new("e", "EDGE_SPLIT"); m.split_angle = radians(crease)
    return o


def box(mat, lo, hi, r, at):
    """A soft clay slab."""
    n = [max(2, int((h - l) / (r * 0.8)) + 1) for l, h in zip(lo, hi)]
    grid = lambda i: [lo[i] + r + (hi[i] - lo[i] - 2 * r) * j / (n[i] - 1) for j in range(n[i])] if hi[i] - lo[i] > 2 * r else [(lo[i] + hi[i]) / 2]
    blob(mat, [at @ M((x, y, z), scale=r) for x in grid(0) for y in grid(1) for z in grid(2)], 0.022, 6)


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


def light(kind, loc, energy, size, color):
    d = bpy.data.lights.new("l", kind); d.energy, d.color = energy, color
    d.size = size
    o = bpy.data.objects.new("l", d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)


# Soft key from the upper left, mint bounce behind: the icon's light.
light("AREA", (-1.5, -5.5, 6), 430, 3.5, (1, 0.97, 0.94))
light("AREA", (6, -4, 2.5), 170, 5, (0.9, 0.95, 1))
light("AREA", (-3, 5, 4), 260, 3, (0.55, 1, 0.9))
world = bpy.data.worlds.new("w"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.82, 1, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.42

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type = "ORTHO"; cam.data.ortho_scale = 3.65
target = Vector((-0.08, 0, 1.28))
cam.location = target + Vector((5.2, -8.5, 1.9))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(cam); scene.camera = cam

scene.render.engine = "CYCLES"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "METAL"; pr.get_devices()
    for d in pr.devices: d.use = True
    scene.cycles.device = "GPU"
except Exception as e:
    print("CPU render:", e)
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"

def render(clips, build):
    """ONLY is empty (everything) or a list like walk:3,smoke:0,dead."""
    wanted = [w.partition(":") for w in ONLY.split(",") if w]
    for clip, n in clips.items():
        for f in range(n):
            if wanted and not any(c == clip and (not i or int(i) == f) for c, _, i in wanted):
                continue
            for o in made:
                bpy.data.objects.remove(o)
            made.clear()
            build(clip, f / n)
            scene.render.filepath = os.path.join(OUT, f"{clip}_{f:02d}.png")
            bpy.ops.render.render(write_still=True)
