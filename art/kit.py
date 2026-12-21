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


def blob(mat, matrices, voxel=0.028, smooth=14, at=None):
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
    if at:
        o.matrix_world = at
    made.append(o)
    return o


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
