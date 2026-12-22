# Warrox, on his supermarket scooter with his jar of spread. Same usage as pigeon.py.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

# Bigger than Brigitte: a wider view, feet at the same height in the cell.
cam.data.ortho_scale = 3.95
cam.location.z += 0.11

SKIN_HEX = "F2B594"
SKIN = material("skin", SKIN_HEX, 0.55, 0.15)
EAR = material("ear", "F0987E", 0.55, 0.15)
BROW = material("brow", "6B4A2E", 0.6, 0)
WHITE = material("white", "FFFFFF", 0.35, 0)
NAVY = material("navy", "17152B", 0.25, 0)
CHOCO = material("choco", "4A210F", 0.16, 0.05)
PANTS = material("pants", "2A2B38", 0.6, 0)
BLUE = material("blue", "0A6FD6", 0.25, 0)
YELLOW = material("yellow", "FFC220", 0.3, 0)
SEAT = material("seat", "2B2D3A", 0.45, 0)
TIRE = material("tire", "20212B", 0.6, 0)
WIRE = material("wire", "AEB6C6", 0.3, 0)
RED = material("red", "E3131F", 0.35, 0)
GOLD = material("gold", "F0B93A", 0.25, 0)
BREAD = material("bread", "DE9443", 0.6, 0.1)
CRUST = material("crust", "F7CF8B", 0.7, 0.1)
MOUTH = material("mouth", "6B1A22", 0.4, 0)

# Face, in head space: blond stubble, cheeks, and spread all around the mouth.
f = Nodes("face", SKIN_HEX, rest=True)
low = f.math("SUBTRACT", 1.0, f.smooth(f.axis(2), -0.32, -0.08))
f.paint(low, "9C7458", 0.7)
for y in (-1, 1):
    f.paint(f.spot((0.40, y * 0.33, -0.08), (0.22, 0.15, 0.12), 0.3), "FF7A6E", 0.4)
smear = f.math("ADD", f.spot((0.46, -0.03, -0.25), (0.3, 0.30, 0.17), 0.3), f.math("MULTIPLY", f.math("SUBTRACT", f.noise(9), 0.5), 1.3))
f.paint(f.math("MULTIPLY", f.smooth(smear, 0.30, 0.38), f.math("SUBTRACT", 1.0, f.smooth(f.axis(2), -0.10, -0.06))), "4A210F")
f.paint(f.math("MULTIPLY", low, f.smooth(f.noise(85), 0.56, 0.62)), "4F3827", 0.8)
FACE = f.done()

# Bleached a while ago: the roots show at the temples and the neck.
h = Nodes("hair", "EFCB63", 0.6)
h.paint(h.math("SUBTRACT", 1.0, h.smooth(h.math("ADD", h.axis(2), h.math("MULTIPLY", h.noise(6), 0.25)), 0.24, 0.50)), "75552F", 0.95)
HAIR = h.done()

# Lilac T-shirt, wiped on more than once.
s = Nodes("shirt", "CDB9E8", 0.6, rest=True)
wobble = s.math("MULTIPLY", s.math("SUBTRACT", s.noise(8), 0.5), 1.5)
for c, r in (((0.22, -0.26, 1.62), (0.30, 0.24, 0.17)), ((0.46, -0.42, 1.36), (0.30, 0.26, 0.15)), ((0.60, 0.0, 1.40), (0.3, 0.22, 0.2)), ((-0.16, -0.72, 1.45), (0.2, 0.25, 0.13))):
    s.paint(s.smooth(s.math("ADD", s.spot(c, r, 0.2), wobble), 0.30, 0.37), "4A210F")
SHIRT = s.done()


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


def label_mesh():
    """The name, wrapped around a cylinder of radius 1 facing -Y."""
    cu = bpy.data.curves.new("name", "FONT")
    cu.body, cu.align_x, cu.align_y, cu.offset, cu.extrude = "nutella", "CENTER", "CENTER", 0.022, 0.01
    o = bpy.data.objects.new("name", cu); scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    left = min(v.co.x for v in me.vertices)
    me.materials.clear(); me.materials.append(RED); me.materials.append(NAVY)
    for p in me.polygons: p.material_index = int(p.center.x < left + 0.50)
    for v in me.vertices:
        a, r = v.co.x * 0.62, 1.02 + v.co.z
        v.co = (r * sin(a), -r * cos(a), v.co.y * 0.75)
    return me


NAME = label_mesh()


def jar(at, lid=False):
    """0.44 tall, standing on the origin, label towards -Y."""
    lathe(CHOCO, [(0, 0), (0.13, 0), (0.165, 0.02), (0.18, 0.07), (0.18, 0.24), (0.165, 0.30), (0.145, 0.33), (0.145, 0.375), (0.12, 0.375), (0.115, 0.345), (0, 0.345)], at)
    lathe(WHITE, [(0.182, 0.065), (0.187, 0.07), (0.187, 0.235), (0.182, 0.24)], at)
    o = bpy.data.objects.new("name", NAME); o.matrix_world = at @ M((0, 0, 0.165), scale=(0.187, 0.187, 0.16))
    scene.collection.objects.link(o); made.append(o)
    if lid: cap(at @ M((0, 0, 0.325)))
    else:
        for a, z in ((-100, 0.30), (-60, 0.33), (40, 0.31)):
            ball(CHOCO, at @ M((0.155 * cos(radians(a)), 0.155 * sin(radians(a)), z), scale=(0.035, 0.035, 0.06)))


def cap(at):
    lathe(WHITE, [(0.150, 0), (0.166, 0), (0.168, 0.012), (0.168, 0.085), (0.160, 0.10), (0.135, 0.10), (0.130, 0.092), (0, 0.092)], at, rib=0.007, crease=25)


def wheel(at, r, spin):
    W = at @ M(rot=(90, 0, 0)) @ M(rot=(0, 0, -spin))
    lathe(TIRE, [(0, -0.07), (r * 0.8, -0.07), (r * 0.95, -0.05), (r, 0), (r * 0.95, 0.05), (r * 0.8, 0.07), (0, 0.07)], W)
    for z in (-0.072, 0.072):
        ball(WIRE, W @ M((0, 0, z), scale=(r * 0.62, r * 0.62, 0.02)))
        for j in range(5):
            a = 2 * pi * j / 5
            ball(TIRE, W @ M((r * 0.38 * cos(a), r * 0.38 * sin(a), z * 1.2), scale=(r * 0.13, r * 0.13, 0.015)))


def box(mat, lo, hi, r, at):
    """A soft clay slab."""
    n = [max(2, int((h - l) / (r * 0.8)) + 1) for l, h in zip(lo, hi)]
    grid = lambda i: [lo[i] + r + (hi[i] - lo[i] - 2 * r) * j / (n[i] - 1) for j in range(n[i])] if hi[i] - lo[i] > 2 * r else [(lo[i] + hi[i]) / 2]
    blob(mat, [at @ M((x, y, z), scale=r) for x in grid(0) for y in grid(1) for z in grid(2)], 0.022, 6)


def chassis(S):
    """Everything that never changes shape."""
    box(BLUE, (-0.92, -0.30, 0.17), (1.02, 0.30, 0.35), 0.09, S)
    box(BLUE, (-0.95, -0.27, 0.28), (-0.22, 0.27, 0.62), 0.12, S)  # motor cover
    for y in (-0.275, 0.275): ball(YELLOW, S @ M((-0.60, y, 0.46), scale=(0.075, 0.02, 0.075)))
    box(SEAT, (-0.92, -0.44, 0.58), (0.02, 0.44, 0.78), 0.10, S)
    box(SEAT, (-1.02, -0.42, 0.66), (-0.82, 0.42, 1.62), 0.10, S)
    # Tiller, then the basket on its front.
    tube(TIRE, [S @ Vector(p) for p in ((0.96, 0, 0.30), (0.90, 0, 0.7), (0.82, 0, 1.14))], 0.05)
    tube(TIRE, [S @ Vector(p) for p in ((0.80, -0.62, 1.19), (0.83, -0.3, 1.17), (0.83, 0.3, 1.17), (0.80, 0.62, 1.19))], 0.038)
    ball(RED, S @ M((0.83, 0, 1.22), scale=(0.05, 0.07, 0.03)))
    ring = lambda z, g: [(0.96 - g, -0.33 - g, z), (1.42 + g, -0.33 - g, z), (1.42 + g, 0.33 + g, z), (0.96 - g, 0.33 + g, z)]
    top, mid, bottom = ring(1.18, 0.05), ring(0.98, 0.02), ring(0.78, 0)
    for r, w in ((top, 0.026), (mid, 0.014), (bottom, 0.02)):
        for a, b in zip(r, r[1:] + r[:1]): tube(WIRE, [S @ Vector(a), S @ Vector(a).lerp(Vector(b), 0.5), S @ Vector(b)], w)
    for i in range(4):
        for j in range(5):
            a, b = (Vector(q[i]).lerp(Vector(q[(i + 1) % 4]), j / 5) for q in (bottom, top))
            tube(WIRE, [S @ a, S @ a.lerp(b, 0.5), S @ b], 0.012)
    for x, y, a in ((1.10, -0.16, 10), (1.30, 0.14, -15), (1.08, 0.18, 20)): jar(S @ M((x, y, 0.80), (0, 0, a + 15)), True)
    loaf = [Vector(p) for p in ((1.22, -0.10, 0.85), (1.27, -0.12, 1.25), (1.36, -0.15, 1.72))]
    limb(BREAD, [S @ p for p in loaf], [0.095, 0.105, 0.08])
    ball(BREAD, S @ M(loaf[2], (0, 12, 0), (0.08, 0.08, 0.11)))
    for q in (0.15, 0.45, 0.75):
        c = loaf[1].lerp(loaf[2], q) + Vector((0.035, -0.082 + 0.012 * q, 0))
        ball(CRUST, S @ M(c, (0, 50, 0), (0.075, 0.025, 0.022)))


frozen = []


def scooter(S, spin):
    for y in (-0.36, 0.36):
        wheel(S @ M((-0.62, y, 0.20)), 0.20, spin)
        wheel(S @ M((0.86, y * 0.85, 0.17)), 0.17, spin * 0.2 / 0.17)
    if not frozen:  # modelled once, then only moved: most of the render time otherwise
        n = len(made)
        chassis(M())
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        frozen.extend((bpy.data.meshes.new_from_object(o.evaluated_get(deps)), o.matrix_world.copy()) for o in made[n:])
        for o in made[n:]: bpy.data.objects.remove(o)
        del made[n:]
    for me, at in frozen:
        o = bpy.data.objects.new("chassis", me); o.matrix_world = S @ at
        scene.collection.objects.link(o); made.append(o)


def along(keys, k):
    """Eased path through (time, point) keys."""
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if k <= b: return Vector(p).lerp(Vector(q), ease((k - a) / (b - a)))
    return Vector(keys[-1][1])


# Hands and elbows, in body space. Near side is -Y.
GRIP, GRIP_E = (0.77, -0.53, 1.19), (0.16, -0.84, 1.20)
FAR, FAR_E = (0.77, 0.53, 1.19), (0.16, 0.84, 1.20)
HOLD, HOLD_E = (0.70, 0.12, 1.56), (0.26, 0.80, 1.36)
JAR = Vector((0.78, -0.10, 1.40))  # its foot when held
DIP, DIP_E = (0.76, -0.13, 2.10), (0.26, -0.86, 2.02)
DEEP = (0.77, -0.12, 1.92)
LICK, LICK_E = (0.64, -0.30, 1.84), (0.24, -0.88, 1.52)
POCKET, POCKET_E = (-0.12, -0.72, 1.02), (-0.55, -0.88, 1.30)
GIVE, GIVE_E = (0.66, -0.32, 1.54), (0.18, -0.88, 1.34)
UP, UP_E = (0.62, -0.30, 2.34), (0.16, -0.88, 1.98)
SLAP, SLAP_E = (0.70, -0.16, 1.92), (0.20, -0.86, 1.86)


def arm(hand, elbow, side):
    """One soft curve: (centre, radius) from inside the chest to the wrist."""
    P = [Vector((-0.14, side * 0.40, 1.60)), Vector((-0.12, side * 0.64, 1.52)), Vector(elbow), Vector(hand)]
    out = []
    for q in range(35):
        t = q / 34
        b = [(1 - t) ** 3, 3 * t * (1 - t) ** 2 * 0.62, 3 * t * t * (1 - t) * 1.45, t ** 3]
        out.append((sum((v * c for v, c in zip(P, b)), Vector()) / sum(b), sum(v * c for v, c in zip((0.22, 0.21, 0.165, 0.10), b)) / sum(b)))
    return out


def shirt_body(j):
    return [M((0.13, 0, 1.33 + j * 0.8), scale=(0.57, 0.63, 0.32)), M((-0.18, 0, 1.40), scale=(0.52, 0.64, 0.40)), M((-0.14, 0, 1.66), scale=(0.38, 0.54, 0.24))]


def skull(chew):
    return [M((0, 0, 0.14), scale=(0.45, 0.46, 0.46)), M((0.03, 0, -0.14), scale=(0.44, 0.46, 0.36)), M((0.10, 0, -0.36 + chew), scale=(0.34, 0.35, 0.15)), M((-0.02, 0, -0.42), scale=(0.36, 0.42, 0.14))]


def build(clip, k):
    if clip in ("jar", "splat", "lid", "foil"):
        C = Matrix.Translation((-0.08, 0, 1.38)) @ M(rot=(0, 0, 31))
        if clip == "jar": jar(C @ M(rot=(18, -24, 0), scale=5.2) @ M((0, 0, -0.2)))
        elif clip == "lid": cap(C @ M(rot=(28, 16, 0), scale=7) @ M((0, 0, -0.05)))
        elif clip == "foil":  # the gold seal, torn off and curled
            n, F = 60, C @ M(rot=(52, -14, 0), scale=1.25)
            wave = lambda r, a: (r * cos(a) * (1 + 0.03 * sin(7 * a)), r * sin(a), 0.30 * (r * cos(a)) ** 2 + 0.05 * r * sin(5 * a) + 0.02 * r * sin(11 * a))
            me = bpy.data.meshes.new("foil")
            me.from_pydata([wave(i / 12, 2 * pi * q / n) for i in range(13) for q in range(n)], [], [(i * n + q, (i + 1) * n + q, (i + 1) * n + (q + 1) % n, i * n + (q + 1) % n) for i in range(12) for q in range(n)])
            me.materials.append(GOLD)
            o = bpy.data.objects.new("foil", me); o.matrix_world = F
            scene.collection.objects.link(o); made.append(o)
            m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = 0.03
            blob(CHOCO, [F @ M((0.35, -0.2, 0.08), scale=(0.3, 0.22, 0.06)), F @ M((0.1, -0.35, 0.05), scale=(0.2, 0.16, 0.06))], 0.02, 4)
        else:  # flat splash with long uneven drops
            arms = ((0.3, 1.15), (0.95, 0.8), (1.5, 1.2), (2.3, 0.85), (2.9, 1.25), (3.7, 0.9), (4.4, 1.2), (5.0, 0.8), (5.6, 1.1))
            blob(CHOCO, [C @ M(scale=(0.60, 0.22, 0.56))] + [C @ M((d * q * cos(a), 0, d * q * sin(a)), scale=(s * d, 0.12, s * d))
                         for a, d in arms for q, s in ((0.45, 0.24), (0.55, 0.19), (0.65, 0.14), (0.75, 0.11), (0.85, 0.12), (0.95, 0.14))], 0.03, 5)
        return
    dead, flee = clip == "dead", clip == "flee"
    w = lambda n, at=0: cos(2 * pi * n * (k - at))
    near, near_e, far, far_e = GRIP, GRIP_E, HOLD, HOLD_E
    down = lick = 0.0  # where the fingers point: into the jar, at the mouth, or straight on
    held, lid, foot = True, False, JAR.copy()
    lean = shake = bite = 0.0
    spin = eyes = 0.0
    if clip == "drive":
        spin, shake = 4 * 72 * k, 0.012 * w(3)
    elif flee:
        spin, shake, lean, held, eyes = 3 * 72 * k, 0.03 * w(2), 7, False, 1
        far, far_e = FAR, FAR_E
    elif clip == "eat":  # two fingers in, up to the mouth, twice
        near = along([(0, GRIP), (0.12, DIP), (0.18, DEEP), (0.24, DIP), (0.34, LICK), (0.46, LICK), (0.56, DIP), (0.61, DEEP), (0.66, DIP), (0.75, LICK), (0.87, LICK), (1, GRIP)], k)
        near_e = along([(0, GRIP_E), (0.12, DIP_E), (0.24, DIP_E), (0.34, LICK_E), (0.46, LICK_E), (0.56, DIP_E), (0.66, DIP_E), (0.75, LICK_E), (0.87, LICK_E), (1, GRIP_E)], k)
        lick = ease((k - 0.26) / 0.06) - ease((k - 0.47) / 0.06) + ease((k - 0.68) / 0.06) - ease((k - 0.88) / 0.06)
        down = ease((k - 0.05) / 0.06) - ease((k - 0.24) / 0.06) + ease((k - 0.49) / 0.06) - ease((k - 0.66) / 0.06)
        bite = ease((k - 0.30) / 0.05) - ease((k - 0.44) / 0.05) + ease((k - 0.71) / 0.05) - ease((k - 0.85) / 0.05)
    elif clip == "open":  # one from the pocket, a slap of the palm, and the lid is gone (pest.ts throws it at 0.62)
        near = along([(0, GRIP), (0.20, POCKET), (0.26, POCKET), (0.35, (0.36, -0.90, 1.32)), (0.44, GIVE), (0.48, GIVE), (0.57, UP), (0.62, SLAP), (0.70, DIP), (0.80, DIP), (1, GRIP)], k)
        near_e = along([(0, GRIP_E), (0.20, POCKET_E), (0.26, POCKET_E), (0.44, GIVE_E), (0.48, GIVE_E), (0.57, UP_E), (0.62, SLAP_E), (0.80, SLAP_E), (1, GRIP_E)], k)
        far = along([(0, FAR), (0.15, FAR), (0.42, HOLD)], k)
        far_e = along([(0, FAR_E), (0.15, FAR_E), (0.42, HOLD_E)], k)
        held, lid = k > 0.23, k < 0.62
        foot = Vector(near) + along([(0, (0.10, 0.20, -0.14)), (0.26, (0.10, 0.20, -0.14)), (0.33, (0.15, 0.02, -0.14)), (0.44, (0.12, 0.22, -0.14))], k) if k < 0.44 else JAR.copy()
        hit = max(0, 1 - abs(k - 0.635) / 0.05)
        foot.z -= 0.07 * hit; far = Vector(far) - Vector((0, 0, 0.07 * hit)); shake = -0.03 * hit
    elif dead:
        held, eyes, lean = False, 1, -6
        near, near_e, far, far_e = (0.30, -0.98, 2.05), (0.0, -0.86, 1.62), (0.25, 0.98, 2.10), (0.0, 0.86, 1.65)

    base = M((-0.20, 0, 0), (0, 0, -7))
    S = base @ M((0, 0, 0.010 * w(3) if clip == "drive" else 0.02 * w(2) if flee else 0))
    scooter(S if not (flee or clip == "drive") else base, spin)
    root = S @ M((-0.30, 0, 0.9), (0, lean, 0)) @ M((0, 0, -0.9))

    # Belly out of the T-shirt.
    j = shake
    flesh = [root @ M((0.20, 0, 1.08 + j), scale=(0.58, 0.63, 0.39)), root @ M((-0.15, 0, 1.00), scale=(0.50, 0.62, 0.30))]
    ball(BROW, root @ M((0.765, -0.10, 1.02 + j), scale=(0.02, 0.045, 0.035)))
    shirt, unmoved = shirt_body(j), shirt_body(0)  # where the shirt is, and where its stains were painted
    flesh.append(root @ M((-0.06, 0, 1.86), scale=(0.24, 0.26, 0.18)))

    # Arms: one soft curve each; the sleeve is the fat top part.
    hands = [Vector(near), Vector(far)]
    for i, (hand, elbow, side) in enumerate(((hands[0], Vector(near_e), -1), (hands[1], Vector(far_e), 1))):
        d = (hand - elbow).normalized()
        path, still = arm(hand, elbow, side), arm(*((GRIP, GRIP_E) if i == 0 else (HOLD, HOLD_E)), side)
        for q, (p, r) in enumerate(path):
            flesh.append(root @ M(p, scale=r))
            if q < 14:  # the sleeve turns with the arm
                turn = (still[q + 1][0] - still[q][0]).rotation_difference(path[q + 1][0] - p)
                shirt.append(Matrix.LocRotScale(p, turn, Vector((1, 1, 1)) * (r + 0.035)))
                unmoved.append(M(still[q][0], scale=r + 0.035))
        if i == 0 and down + lick > 0:
            d = (d * max(0, 1 - down - lick) + Vector((0.1, 0.05, -1)) * down + Vector((-0.42, 0.50, 0.40)) * lick).normalized()
        palm = hand + d * 0.05
        across = d.cross(Vector((1, 0.1, 0.2))).normalized()
        reach = 0.17 if dead else 0.12
        flesh.append(root @ M(palm + d * 0.02, scale=0.135))
        for o in (-0.09, 0.0, 0.09):
            for t in (0.4, 0.7, 1.0):
                flesh.append(root @ M(palm + d * (0.03 + reach * t) + across * o * (1.5 if dead else 1), scale=0.06))
        for t in (0.5, 1.0): flesh.append(root @ M(palm + d * 0.05 * t - across * side * 0.16 * t, scale=0.058))
        if i == 0:  # the fingers he eats with
            blob(CHOCO, [root @ M(palm + d * (0.03 + reach * t) + across * o, scale=0.068) for o in (-0.09, 0.0) for t in (0.85, 1.12)], 0.015, 5)
    blob(SKIN, flesh, 0.02, 10)
    blob(SHIRT, shirt, 0.022, 12, at=root, rest=unmoved)
    for y, z, r_ in ((-0.30, 1.06, 0.05), (-0.36, 0.98, 0.03), (0.02, 1.13, 0.04)):  # drips on the belly
        c = Vector((0.20 + 0.57 * max(0, 1 - (y / 0.63) ** 2 - ((z - 1.08) / 0.39) ** 2) ** 0.5, y, z + j))
        blob(CHOCO, [root @ M(c, scale=r_), root @ M(c - Vector((0, 0, r_ * 1.4)), scale=r_ * 0.7)], 0.012, 3)

    # Tracksuit legs, white stripe, socks in slides.
    for side in (-1, 1):
        hip, knee, ankle = Vector((-0.30, side * 0.30, 0.90)), Vector((0.42, side * 0.37, 0.88)), Vector((0.50, side * 0.33, 0.50))
        limb(PANTS, [S @ hip, S @ hip.lerp(knee, 0.5), S @ knee, S @ ankle], [0.27, 0.27, 0.215, 0.15])
        ball(PANTS, S @ M(hip, scale=0.27))
        limb(WHITE, [S @ (p + Vector((0, side * r, 0.03))) for p, r in ((hip, 0.265), (hip.lerp(knee, 0.5), 0.265), (knee, 0.215), (ankle, 0.15))], [0.022] * 4)
        blob(WHITE, [S @ M((0.51, side * 0.33, 0.45), scale=(0.10, 0.10, 0.09)), S @ M((0.62, side * 0.33, 0.42), scale=(0.17, 0.105, 0.075))], 0.016, 6)
        blob(BLUE, [S @ M((0.60, side * 0.33, 0.365), scale=(0.23, 0.125, 0.035)), S @ M((0.66, side * 0.33, 0.43), scale=(0.065, 0.122, 0.088))], 0.014, 5)

    # Head: round, a double chin, sleepy eyes.
    chew = 0.02 * sin(2 * pi * k * 9) * (bite if clip == "eat" else 0)
    H = root @ M((0.02, 0, 2.23 + j * 0.4), (0, 6 * bite - lean * 0.6, -13 + 4 * bite))
    blob(FACE, skull(chew), 0.024, 12, at=H, rest=skull(0))
    blob(SKIN, [H @ M((0.42 + 0.15 * q / 8, 0, 0.15 - 0.19 * q / 8), scale=0.043 + 0.030 * q / 8) for q in range(9)] + [H @ M((0.49, y, -0.055), scale=0.05) for y in (-0.065, 0.065)], 0.012, 6)
    for side in (-1, 1):
        ball(EAR, H @ M((-0.04, side * 0.475, 0.0), (0, 0, side * 14), (0.105, 0.06, 0.15)))
        E = H @ M((0.385, side * 0.175, 0.13), (0, 0, side * 14), 0.84)
        ball(WHITE, E @ M(scale=(0.12, 0.145, 0.16)))
        if dead:
            for r in (45, -45): ball(NAVY, E @ M((0.108, 0, 0), (r, 0, 0), (0.028, 0.024, 0.10)))
        else:
            ball(NAVY, E @ M((0.105, side * -0.02, -0.03 * (1 - eyes)), scale=(0.025, 0.045, 0.05)))
        if not eyes:
            o = ball(SKIN, E @ M(scale=(0.135, 0.158, 0.172)))
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0.18 - 0.45 * bite), plane_no=(0, 0, -1), clear_outer=True)
            bm.to_mesh(o.data); bm.free()
            m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = 0.05; m.offset = 1
        z = 0.30 + 0.09 * eyes
        limb(BROW, [H @ Vector(p) for p in ((0.435, side * 0.07, z), (0.405, side * 0.19, z + 0.02), (0.32, side * 0.31, z - 0.005))], [0.026, 0.028, 0.014])
    if eyes or bite > 0.3:
        ball(MOUTH, H @ M((0.465, 0, -0.24), scale=(0.055, 0.12 if eyes else 0.075, 0.10 if eyes else 0.06)))
    else:
        limb(MOUTH, [H @ Vector(p) for p in ((0.445, -0.15, -0.205), (0.482, -0.07, -0.245), (0.488, 0, -0.25), (0.482, 0.07, -0.245), (0.445, 0.15, -0.205))], [0.012, 0.024, 0.027, 0.024, 0.012])
    limb(CHOCO, [H @ Vector(p) for p in ((0.465, -0.10, -0.29), (0.455, -0.105, -0.37), (0.44, -0.11, -0.44))], [0.035, 0.024, 0.034])
    ball(CHOCO, H @ M((0.44, -0.11, -0.45), scale=0.036))

    # Bleached, uncombed hair.
    parts = [M((-0.09, 0, 0.36), scale=(0.42, 0.455, 0.27)), M((-0.19, 0, 0.12), scale=(0.32, 0.455, 0.38)), M((0.12, 0, 0.51), (0, -10, 0), (0.28, 0.36, 0.09))]
    for side in (-1, 1): parts.append(M((0.02, side * 0.425, 0.19), scale=(0.16, 0.06, 0.17)))
    for x, y, z, rx, ry in ((0.34, -0.22, 0.50, 25, 70), (0.38, -0.05, 0.53, -20, 66), (0.35, 0.12, 0.53, 15, 68), (0.28, 0.27, 0.50, -35, 60), (0.18, -0.28, 0.55, 50, 55), (0.16, 0.03, 0.60, 25, 62),
                            (-0.06, -0.20, 0.60, 45, 50), (-0.12, 0.14, 0.61, -30, -50), (-0.34, -0.08, 0.50, 10, -65), (-0.42, 0.15, 0.36, -20, -100)):
        parts.append(M((x, y, z), (rx, ry, 0), (0.055, 0.10, 0.15)))
    blob(HAIR, parts, 0.016, 6, at=H)

    if held: jar(root @ M(foot, (0, 0, 31)), lid)


render({"drive": 24, "eat": 48, "flee": 12, "open": 40, "dead": 1, "jar": 1, "splat": 1, "lid": 1, "foil": 1}, build)
