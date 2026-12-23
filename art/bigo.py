# Bigo, thin as a rail and never without his joint, and the woman who walks him. Same usage as pigeon.py.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from bpy_extras.object_utils import world_to_camera_view

cam.data.ortho_scale = 3.95
cam.location.z += 0.11

SKIN_HEX = "F0BC9C"
SKIN = material("skin", SKIN_HEX, 0.55, 0.15)
EAR = material("ear", "EE9880", 0.55, 0.15)
HAIR = material("hair", "5A4030", 0.65, 0)
BEARD = material("beard", "9A5B30", 0.65, 0)
NAVY = material("navy", "17152B", 0.25, 0)
IRIS = material("iris", "7E8F78", 0.25, 0)
RIM = material("rim", "D8544E", 0.45)
LIPS = material("lips", "D9807C", 0.4)
PANTS = material("pants", "3E7C6B", 0.4, 0)
WHITE = material("white", "FFFFFF", 0.4, 0)
SOLE = material("sole", "AEB2BC", 0.6, 0)
NEON = material("neon", "FF6A2B", 0.4, 0)
PAPER = material("paper", "FFFFFF", 0.6, 0)
CARD = material("card", "D9A566", 0.7, 0)
EMBER = bpy.data.materials.new("ember"); EMBER.use_nodes = True
EMBER.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = srgb("FF5A1F")
EMBER.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.9
EMBER.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("C8320C")
ASH = material("ash", "6F6A70", 0.9, 0)
RED = material("red", "D9202B", 0.3, 0)
GOLD = material("gold", "F2B632", 0.25, 0)

# Face: shaved sides growing into the hair, tired eyes, hollow cheeks.
f = Nodes("face", SKIN_HEX, rest=True)
back = f.math("SUBTRACT", 1.0, f.smooth(f.math("ADD", f.axis(0), f.math("MULTIPLY", f.axis(2), 0.12)), 0.05, 0.20))
f.paint(f.math("MULTIPLY", back, f.smooth(f.axis(2), -0.02, 0.34)), "5A4030", 0.9)
for y in (-1, 1):
    f.paint(f.spot((0.36, y * 0.155, 0.0), (0.2, 0.12, 0.085), 0.3), "C4707A", 0.75)
    f.paint(f.spot((0.26, y * 0.30, -0.10), (0.16, 0.12, 0.12), 0.2), "C98A70", 0.6)
FACE = f.done()

# Bloodshot: pale in the middle, red towards the lids (unit sphere, looking along +X).
e = Nodes("eye", "FFDAD6", 0.25)
e.paint(e.math("SUBTRACT", 1.0, e.spot((1, 0, 0), (0.95, 0.95, 0.95), 0.25)), "E8463F", 0.9)
EYE = e.done()

# Black sweatshirt, retro mountain print on the chest.
s = Nodes("sweat", "252633", 0.7, rest=True)
print_ = s.spot((0.20, 0, 1.50), (0.30, 0.165, 0.19), 0.96)
slope = s.math("ADD", s.axis(2), s.math("MULTIPLY", s.axis(1), 0.25))
def band(lo, hi, color):
    s.paint(s.math("MULTIPLY", print_, s.math("MULTIPLY", s.smooth(slope, lo - 0.004, lo + 0.004), s.math("SUBTRACT", 1.0, s.smooth(slope, hi - 0.004, hi + 0.004)))), color)
for i in range(5): band(1.555 + 0.033 * i, 1.578 + 0.033 * i, "F4F6FA")
band(1.475, 1.545, "3E7480"); band(1.41, 1.467, "F2704A"); band(1.30, 1.402, "E3B93C")
SWEAT = s.done()

# Worn-out trainers.
t_ = Nodes("shoe", "E6E9F0", 0.6)
t_.paint(t_.smooth(t_.noise(3.2), 0.46, 0.58), "7D6A5A", 0.75)
SHOE = t_.done()

# Her.
W_HEX = "F6C6A8"
W_SKIN = material("w skin", W_HEX, 0.55, 0.15)
W_HAIR = material("w hair", "2A1B22", 0.4, 0)
W_LIPS = material("w lips", "D92B5E", 0.3)
W_STRAP = material("w strap", "FFC21F", 0.5, 0)
W_SHOE = material("w shoe", "FF5B8A", 0.35, 0)
w_ = Nodes("w face", W_HEX, rest=True)
for y in (-1, 1): w_.paint(w_.spot((0.38, y * 0.34, -0.10), (0.24, 0.16, 0.13), 0.3), "FF7F78", 0.6)
W_FACE = w_.done()
d_ = Nodes("w dress", "FFC21F", 0.5, rest=True)
v_ = d_.nt.nodes.new("ShaderNodeTexVoronoi"); v_.inputs["Scale"].default_value = 5.2; v_.inputs["Randomness"].default_value = 0.35
d_.nt.links.new(d_.object, v_.inputs["Vector"])
d_.paint(d_.math("SUBTRACT", 1.0, d_.smooth(v_.outputs["Distance"], 0.27, 0.30)), "FFFFFF")
W_DRESS = d_.done()

Y = Vector((0, 1, 0))


def slice_ball(o, z, keep):
    """Keeps the part of a ball above (1) or below (-1) a height, in its own unit space."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, -keep), clear_outer=True)
    bm.to_mesh(o.data); bm.free()


def lids(mat, E, size, cut):
    o = ball(mat, E @ M(scale=size))
    slice_ball(o, cut, 1)
    m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = 0.05; m.offset = 1


def arm(shoulder, side, elbow, hand, radii):
    """Centres and radii of one soft curve, from inside the chest to the wrist."""
    P = [Vector(shoulder), Vector(shoulder) + Vector((-0.01, side * 0.16, -0.05)), Vector(elbow), Vector(hand)]
    out = []
    for q in range(35):
        t = q / 34
        b = [(1 - t) ** 3, 3 * t * (1 - t) ** 2 * 0.62, 3 * t * t * (1 - t) * 1.45, t ** 3]
        out.append((sum((v * c for v, c in zip(P, b)), Vector()) / sum(b), sum(v * c for v, c in zip(radii, b)) / sum(b)))
    return out


def fist(at, elbow, hand, side, k):
    d = (Vector(hand) - Vector(elbow)).normalized()
    palm = Vector(hand) + d * 0.05 * k
    across = d.cross(Vector((1, 0.1, 0.2))).normalized()
    return [at @ M(palm, scale=0.115 * k)] + [at @ M(palm + d * 0.13 * k * t + across * o * k, scale=0.052 * k) for o in (-0.078, 0, 0.078) for t in (0.4, 0.7, 1)] \
        + [at @ M(palm + d * 0.05 * t - across * side * 0.14 * k * t, scale=0.05 * k) for t in (0.5, 1)]


def joint(at):
    """Card tip at the origin, pointing along +X, fatter at the lit end."""
    limb(CARD, [at @ Vector(p) for p in ((0, 0, 0), (0.04, 0, 0), (0.08, 0, 0))], [0.021, 0.022, 0.024])
    limb(PAPER, [at @ Vector(p) for p in ((0.08, 0, 0), (0.2, 0, 0), (0.34, 0, 0))], [0.024, 0.032, 0.043])
    limb(EMBER, [at @ Vector(p) for p in ((0.33, 0, 0), (0.35, 0, 0), (0.37, 0, 0))], [0.044, 0.044, 0.041])
    ball(ASH, at @ M((0.37, 0, 0), scale=(0.030, 0.040, 0.040)))
    ball(CARD, at @ M(scale=(0.006, 0.021, 0.021)))


def aim(p, d):
    return Matrix.Translation(p) @ Vector(d).normalized().to_track_quat("X", "Z").to_matrix().to_4x4()


def trainer(F, side):
    """Standing on the origin of F: grey, one stripe hanging on, never laced."""
    blob(SOLE, [F @ M((u, 0, 0.045), scale=(0.12, 0.115 + 0.02 * (u > 0.1), 0.045)) for u in (-0.08, 0.0, 0.08, 0.16, 0.24)], 0.014, 5)
    blob(SHOE, [F @ M((-0.03, 0, 0.13), scale=(0.135, 0.11, 0.10)), F @ M((0.10, 0, 0.115), scale=(0.15, 0.115, 0.085)), F @ M((0.23, 0, 0.095), scale=(0.12, 0.12, 0.06))], 0.014, 5)
    tube(NEON, [F @ Vector(p) for p in ((-0.09, side * 0.096, 0.15), (0.01, side * 0.108, 0.105), (0.13, side * 0.103, 0.14))], 0.014)
    for u in (0.09, 0.15): tube(WHITE, [F @ Vector(p) for p in ((u, -0.06, 0.195 - u * 0.25), (u + 0.02, 0, 0.225 - u * 0.25), (u, 0.06, 0.195 - u * 0.25))], 0.011)
    tube(WHITE, [F @ Vector(p) for p in ((0.10, -0.05, 0.18), (0.12, -0.13, 0.13), (0.15, -0.17, 0.02), (0.24, -0.20, 0.015))], 0.010)  # undone


def bigo(base, pose):
    g = pose.get
    # Legs like two sticks in a tracksuit, knees giving in, ankles bunched up on dead trainers.
    hips = base @ M((g("hx", 0), g("lat", 0), g("hz", 0)))
    blob(PANTS, [hips @ M((0, y, 1.08), scale=0.112) for y in (-0.10, 0.10)] + [hips @ M((0, 0, 1.12), scale=(0.145, 0.185, 0.12)), hips @ M((0, 0, 1.20), scale=(0.145, 0.175, 0.10))], 0.016, 8)
    for i, side in enumerate((-1, 1)):
        x, z, pitch = g("feet", ((0.10, 0, 0), (-0.08, 0, 0)))[i]
        fy = side * g("fy", 0.17)
        hip, ankle = Vector((g("hx", 0), g("lat", 0) + side * 0.10, 1.08 + g("hz", 0))), Vector((x, fy, 0.20 + z))
        knee = (hip + ankle) / 2 + Vector((max(0.03, max(0, 0.46 ** 2 - (hip - ankle).length_squared / 4) ** 0.5), side * -0.03, 0.02))
        limb(PANTS, [base @ hip, base @ hip.lerp(knee, 0.5), base @ knee, base @ knee.lerp(ankle, 0.6), base @ ankle], [0.108, 0.092, 0.078, 0.088, 0.104])
        blob(PANTS, [base @ M(ankle + Vector((0, 0, h)), scale=(r, r, 0.045)) for h, r in ((0.08, 0.112), (0.02, 0.120))], 0.012, 4)
        limb(WHITE, [base @ (p + Vector((0, side * r, 0))) for p, r in ((hip, 0.104), (hip.lerp(knee, 0.5), 0.089), (knee, 0.075), (knee.lerp(ankle, 0.6), 0.085), (ankle + Vector((0, 0, 0.10)), 0.100))], [0.016] * 5)
        F = base @ M(ankle, (0, pitch, side * 9)) @ M((0, 0, -0.20))
        trainer(F, side)

    # Slouched: chest hollow, shoulders rolled forward, neck sticking out.
    root = hips @ M((0, 0, 1.15), (g("roll", 0), g("lean", 5), g("twist", 0))) @ M((0, 0, -1.15))
    shoulder = lambda side: (0.0, side * 0.12, 1.665)
    hands, elbows = g("hands"), g("elbows")
    body = [M((-0.02, 0, 1.24), scale=(0.155, 0.19, 0.12)), M((-0.03, 0, 1.40), scale=(0.155, 0.19, 0.20)), M((-0.02, 0, 1.58), scale=(0.17, 0.23, 0.16)), M((-0.02, 0, 1.70), scale=(0.12, 0.185, 0.09))]
    still = [m.copy() for m in body]
    flesh = []
    for i, side in enumerate((-1, 1)):
        path = arm(shoulder(side), side, elbows[i], hands[i], (0.105, 0.100, 0.076, 0.062))
        rest = arm(shoulder(side), side, (-0.06, side * 0.36, 1.32), (0.10, side * 0.36, 1.05), (0.105, 0.100, 0.076, 0.062))
        for q in range(33):
            turn = (rest[q + 1][0] - rest[q][0]).rotation_difference(path[q + 1][0] - path[q][0])
            body.append(Matrix.LocRotScale(path[q][0], turn, Vector((1, 1, 1)) * path[q][1]))
            still.append(M(rest[q][0], scale=rest[q][1]))
        flesh += fist(root, elbows[i], hands[i], side, 0.80)
    blob(SWEAT, body, 0.015, 7, at=root, rest=still)
    neck = Vector((0.0, 0, 1.70))
    top = Vector(g("head", (0.13, 0, 2.33)))
    flesh += [root @ M(neck.lerp(top - Vector((0.05, 0, 0.12)), q / 8), scale=0.105) for q in range(9)]
    blob(SKIN, flesh, 0.013, 6)
    lathe(SWEAT, [(0.110, -0.03), (0.140, -0.02), (0.145, 0.01), (0.130, 0.03), (0.105, 0.025)], root @ M((0.015, 0, 1.765), (0, 12, 0)))

    # Head: long and narrow, cropped brown hair, ginger beard, eyelids at half mast.
    H = root @ M(top, g("tilt", (4, -3, -9)))
    skull = [M((-0.02, 0, 0.17), scale=(0.41, 0.365, 0.45)), M((0.05, 0, -0.13), scale=(0.375, 0.325, 0.36)), M((0.15, 0, -0.37), scale=(0.235, 0.205, 0.14))]
    blob(FACE, skull, 0.02, 11, at=H, rest=skull)
    blob(BEARD, [H @ M((0.085, 0, -0.29), scale=(0.335, 0.318, 0.215)), H @ M((0.175, 0, -0.38), scale=(0.235, 0.205, 0.135))]
         + [H @ M((0.06 - 0.040 * q, s_ * (0.300 + 0.012 * q), -0.17 + 0.07 * q), scale=(0.115 - 0.016 * q, 0.036, 0.10)) for s_ in (-1, 1) for q in range(4)]
         + [H @ M((0.432 - 0.10 * q * q, s_ * 0.165 * q, -0.185 - 0.080 * q ** 2.0), scale=(0.038, 0.040, 0.044 - 0.013 * q)) for s_ in (-1, 1) for q in (0, 0.2, 0.4, 0.6, 0.8, 1, 1.15)], 0.012, 5)
    for s_ in (-1, 1):
        ball(EAR, H @ M((-0.06, s_ * 0.375, 0.01), (0, 0, s_ * 20), (0.115, 0.06, 0.155)))
        E = H @ M((0.350, s_ * 0.150, 0.095), (0, 0, s_ * 14))
        ball(EYE, E @ M(scale=(0.085, 0.108, 0.098)))
        if g("dead"):
            for a in (45, -45): ball(NAVY, E @ M((0.078, 0, 0), (a, 0, 0), (0.020, 0.017, 0.070)))
        else:
            edge = 0.108 * g("lid", 0.08)  # the lid hides whatever part of the iris is above it
            for mat, x, size in ((IRIS, 0.070, (0.024, 0.046, 0.048)), (NAVY, 0.083, (0.016, 0.026, 0.028))):
                cut = (edge + 0.020) / size[2]
                if cut > -1: slice_ball(ball(mat, E @ M((x, s_ * -0.01, -0.020), scale=size)), cut, -1)
            lids(SKIN, E, (0.094, 0.118, 0.108), g("lid", 0.08))
        limb(RIM, [E @ Vector(p) for p in ((0.035, -0.100, -0.045), (0.080, -0.055, -0.078), (0.090, 0, -0.088), (0.080, 0.055, -0.078), (0.035, 0.100, -0.045))], [0.008, 0.012, 0.013, 0.012, 0.008])
        # Brows up in the middle: permanently worried.
        limb(HAIR, [H @ Vector(p) for p in ((0.395, s_ * 0.060, 0.285), (0.375, s_ * 0.155, 0.270), (0.300, s_ * 0.270, 0.205))], [0.021, 0.026, 0.013])
        ball(HAIR, H @ M((0.395, s_ * 0.060, 0.285), scale=0.021))
    blob(SKIN, [H @ M((0.385 + 0.125 * q / 8, 0, 0.14 - 0.195 * q / 8), scale=0.036 + 0.020 * q / 8) for q in range(9)] + [H @ M((0.450, y, -0.068), scale=0.037) for y in (-0.046, 0.046)], 0.011, 5)
    if g("o", 0) > 0.5:
        ball(LIPS, H @ M((0.432, 0, -0.255), scale=(0.040, 0.062, 0.058)))
        ball(NAVY, H @ M((0.462, 0, -0.255), scale=(0.018, 0.036, 0.034)))
    else:
        limb(LIPS, [H @ Vector(p) for p in ((0.405, -0.105, -0.252), (0.434, -0.055, -0.250), (0.444, 0, -0.250), (0.434, 0.055, -0.246), (0.405, 0.105, -0.236))], [0.010, 0.022, 0.025, 0.022, 0.010])
    # Longer on top, brushed forward; the sides are painted on the skin.
    blob(HAIR, [H @ M((-0.05, 0, 0.44), scale=(0.37, 0.325, 0.185)), H @ M((-0.20, 0, 0.33), scale=(0.25, 0.32, 0.22)), H @ M((0.13, 0, 0.53), (0, -8, 0), (0.24, 0.27, 0.105))]
         + [H @ M(p, (rx, ry, 0), (0.042, 0.10, 0.13)) for p, rx, ry in (((0.28, -0.16, 0.515), 15, 74), ((0.31, -0.01, 0.535), -8, 72), ((0.28, 0.14, 0.52), -18, 74), ((0.10, -0.17, 0.580), 20, 72), ((0.08, 0.07, 0.605), -8, 74), ((-0.12, -0.08, 0.590), 12, 82))], 0.014, 7)

    if g("joint"):  # between the far hand's fingers; `raised` brings it to the lips, where it can also stay alone
        up = g("raised", 0)
        d = (Vector(hands[1]) - Vector(elbows[1])).normalized()
        held = root @ (Vector(hands[1]) + d * 0.15 + Vector((-0.01, -0.03, 0.0)))
        start = held.lerp(H @ Vector((0.43, -0.02, -0.25)), ease((up - 0.55) / 0.45))
        way = (root.to_3x3() @ Vector((0.62, 0.42, 0.52))).lerp(H.to_3x3() @ Vector((0.88, -0.30, -0.10)), up)
        joint(aim(start, way) @ M(scale=1.3 - 0.15 * up))
    if not g("collar"): return None
    # A dog collar with its tag; returns where the lead clips on.
    C = root @ M(neck.lerp(top, 0.20) + Vector((0.0, 0, 0)), (0, 14, 0))
    lathe(RED, [(0.12, -0.05), (0.168, -0.045), (0.174, 0), (0.168, 0.045), (0.12, 0.05)], C)
    ball(GOLD, C @ M((0.185, -0.03, -0.085), scale=(0.02, 0.058, 0.058)))
    return C @ Vector((0.175, 0, -0.01))


def woman(base, pose):
    """As round as he is not: a big yellow summer dress and all the energy."""
    g = pose.get
    for i, side in enumerate((-1, 1)):
        x, z, pitch = g("feet")[i]
        ankle = Vector((x, side * 0.22, 0.20 + z))
        limb(W_SKIN, [base @ p for p in (Vector((0, side * 0.27, 0.85 + g("hz", 0))), Vector((x * 0.55 + 0.05, side * 0.25, 0.52 + z * 0.5)), ankle)], [0.27, 0.215, 0.125])
        ball(W_SKIN, base @ M(ankle, scale=0.125))
        F = base @ M(ankle, (0, pitch, side * 6)) @ M((0, 0, -0.20))
        blob(W_SHOE, [F @ M((0.0, 0, 0.115), scale=(0.155, 0.135, 0.105)), F @ M((0.15, 0, 0.09), scale=(0.18, 0.14, 0.085))], 0.016, 6)
        blob(WHITE, [F @ M((u, 0, 0.035), scale=(0.13, 0.135, 0.038)) for u in (-0.04, 0.05, 0.14, 0.21)], 0.014, 4)
    root = base @ M((0, g("lat", 0), 0.9 + g("hz", 0)), (g("roll", 0), g("lean", 4), g("twist", 0))) @ M((0, 0, -0.9))
    hands = [root.inverted() @ base @ Vector(g("hands")[0]), Vector(g("hands")[1])]  # the one with the lead holds still
    dress = [M((0.02, 0, 1.12), scale=(0.62, 0.66, 0.40)), M((-0.08, 0, 0.95), scale=(0.60, 0.67, 0.30)), M((0.0, 0, 1.46), scale=(0.44, 0.52, 0.28)), M((0.20, -0.21, 1.47), scale=(0.29, 0.27, 0.23)), M((0.20, 0.21, 1.47), scale=(0.29, 0.27, 0.23))]
    dress += [M((r * cos(a) * 0.94 - 0.03, r * sin(a), z), scale=0.085) for r, z in ((0.60, 0.88), (0.65, 0.78), (0.70, 0.68)) for a in [2 * pi * j / 44 for j in range(44)]]
    blob(W_DRESS, dress, 0.026, 9, at=root, rest=dress)
    flesh = [root @ M((-0.02, 0, 1.66), scale=(0.33, 0.44, 0.17)), root @ M((0.02, 0, 1.82), scale=(0.20, 0.21, 0.17))]
    for i, side in enumerate((-1, 1)):
        e_, h_ = g("elbows")[i], hands[i]
        flesh += [root @ M(p, scale=r) for p, r in arm((0, side * 0.34, 1.62 + 0.09 * g("shrug", 0)), side, e_, h_, (0.20, 0.20, 0.165, 0.095))]
        flesh += fist(root, e_, h_, side, 0.95)
    blob(W_SKIN, flesh, 0.018, 9)
    for side in (-1, 1):
        tube(W_STRAP, [root @ Vector(p) for p in ((0.36, side * 0.24, 1.62), (0.18, side * 0.30, 1.79), (-0.10, side * 0.30, 1.79), (-0.34, side * 0.26, 1.58))], 0.04)

    sh = 0.09 * g("shrug", 0)
    H = root @ M((0.05, 0, 2.17 - 0.3 * sh), (-0.7 * g("roll", 0) + 9 * g("shrug", 0), -4 + g("nod", 0), -8 - g("twist", 0)))
    skull = [M((0, 0, 0.10), scale=(0.44, 0.47, 0.44)), M((0.03, 0, -0.14), scale=(0.45, 0.50, 0.33)), M((0.08, 0, -0.32), scale=(0.33, 0.38, 0.15))]
    blob(W_FACE, skull, 0.024, 12, at=H, rest=skull)
    ball(W_SKIN, H @ M((0.47, 0, -0.03), scale=(0.075, 0.075, 0.065)))
    for s_ in (-1, 1):
        ball(W_SKIN, H @ M((-0.02, s_ * 0.485, 0.0), (0, 0, s_ * 14), (0.09, 0.055, 0.125)))
        ring = [H @ Vector((0.0 + 0.10 * cos(2 * pi * j / 24), s_ * 0.525, -0.22 + 0.10 * sin(2 * pi * j / 24))) for j in range(25)]
        tube(GOLD, ring, 0.015)
        E = H @ M((0.375, s_ * 0.170, 0.115), (0, 0, s_ * 14))
        ball(WHITE, E @ M(scale=(0.095, 0.120, 0.125)))
        ball(NAVY, E @ M((0.086, s_ * -0.015, 0), scale=(0.020, 0.052, 0.058)))
        ball(WHITE, E @ M((0.103, s_ * -0.015 - 0.016, 0.022), scale=(0.007, 0.014, 0.014)))
        lids(W_SKIN, E, (0.105, 0.131, 0.136), 0.50)
        for y, up in ((0.055, 0.05), (0.095, 0.035)):
            tube(NAVY, [E @ Vector(p) for p in ((0.070, s_ * y, 0.075), (0.095, s_ * (y + 0.035), 0.10), (0.10, s_ * (y + 0.055), 0.10 + up))], 0.010)
        limb(W_HAIR, [H @ Vector(p) for p in ((0.430, s_ * 0.085, 0.325), (0.395, s_ * 0.18, 0.355), (0.310, s_ * 0.30, 0.300))], [0.016, 0.022, 0.010])
    limb(W_LIPS, [H @ Vector(p) for p in ((0.415, -0.170, -0.170), (0.468, -0.090, -0.225), (0.482, 0, -0.240), (0.468, 0.090, -0.225), (0.415, 0.170, -0.170))], [0.012, 0.034, 0.040, 0.034, 0.012])
    blob(W_HAIR, [H @ M((-0.10, 0, 0.29), scale=(0.44, 0.49, 0.30)), H @ M((-0.20, 0, 0.06), scale=(0.34, 0.485, 0.40)), H @ M((0.14, 0.05, 0.44), (0, 18, 12), (0.30, 0.38, 0.12)),
                  H @ M((-0.14, 0, 0.70), scale=(0.25, 0.25, 0.22)), H @ M((-0.12, 0, 0.55), scale=(0.17, 0.17, 0.12))], 0.02, 9)
    return root


STAND = dict(yaw=-22, hx=0, hz=-0.03, lat=0, fy=0.17, roll=0, lean=5, twist=0, head=(0.13, 0, 2.33), tilt=(4, -3, -9), lid=0.08, o=0, raised=0,
             flat=0, feet=((0.10, 0, 0), (-0.08, 0, 0)), hands=((0.10, -0.36, 1.08), (0.42, 0.42, 1.60)), elbows=((-0.12, -0.40, 1.34), (0.14, 0.46, 1.30)))
LIPS_HAND = ((0.62, 0.20, 1.93), (0.34, 0.50, 1.50))  # far hand and elbow with the joint at his lips
STOP = 0.30  # where in the walk cycle the feet pass each other
GRIP = Vector((-0.60, -0.62, 1.30))  # her hand on the lead


def mix(a, b, t):
    if isinstance(a, (tuple, list)): return tuple(mix(p, q, t) for p, q in zip(a, b))
    return a + (b - a) * t


def pose(clip, k):
    """Plain numbers only, so that two poses can be mixed."""
    p = dict(STAND)
    w = lambda n, at=0.0: cos(2 * pi * n * (k - at))
    bump = lambda at, r: ease(1 - abs((k - at + 0.5) % 1 - 0.5) / r)
    if clip == "walk":  # loose all over: hips swing, one knee gives way, the head follows late
        buckle = bump(0.72, 0.16)
        p.update(yaw=-9, fy=0.11, feet=tuple(step(k + i * 0.5, 0.32, 0.62, 10, 40, 0.05) for i in (0, 1)),
                 hz=-0.045 + 0.02 * w(2, 0.31) - 0.055 * buckle, lat=-0.075 * w(1, 0.31), roll=8 * w(1, 0.36), lean=7 + 3 * w(2, 0.42) + 5 * buckle, twist=-9 * w(1, 0.03),
                 head=(0.15 + 0.025 * w(2, 0.55), 0.045 * w(1, 0.50), 2.33), tilt=(4 + 10 * w(1, 0.52), -1 + 5 * w(2, 0.60) + 6 * bump(0.80, 0.16), -12 + 6 * w(1, 0.22)),
                 hands=((0.08 - 0.20 * w(1, 0.10), -0.38 - 0.04 * w(1, 0.35), 1.08), (0.36 + 0.08 * w(1, 0.12), 0.44, 1.38 + 0.04 * w(2, 0.2))),
                 elbows=((-0.12 - 0.08 * w(1, 0.06), -0.42, 1.34), (0.04 + 0.05 * w(1, 0.08), 0.48, 1.22)))
    elif clip == "stop":
        p = {n: mix(v, pose("smoke", 0)[n], ease((k * 8 + 1) / 9)) for n, v in pose("walk", STOP).items()}
    elif clip == "smoke":  # up, one very long drag, down, and out it goes
        up = ease((k - 0.06) / 0.20) - ease((k - 0.50) / 0.14)
        drag = ease((k - 0.27) / 0.10) - ease((k - 0.50) / 0.10)
        out = ease((k - 0.60) / 0.06) - ease((k - 0.88) / 0.08)
        s = sin(2 * pi * k)
        p.update(raised=up, o=out, lid=0.08 - 0.62 * drag - 0.30 * out, hands=(STAND["hands"][0], mix(STAND["hands"][1], LIPS_HAND[0], up)), elbows=(STAND["elbows"][0], mix(STAND["elbows"][1], LIPS_HAND[1], up)),
                 lat=0.02 * s, roll=2.5 * s, hz=-0.03 + 0.012 * drag, tilt=(4 - 4 * s, -3 + 5 * drag - 13 * out, -9 + 5 * out), lean=5 - 3 * out)
    elif clip == "dazed":  # what was that?
        s, c = sin(2 * pi * k), cos(2 * pi * k)
        p.update(yaw=-16, lid=0.62, roll=5 * s, lat=0.04 * s, tilt=(-6 * s, -5, -10 + 22 * c), hands=((0.22, -0.46, 1.22 + 0.03 * c), (0.28, 0.48, 1.24 - 0.03 * c)), elbows=((-0.10, -0.46, 1.36), (-0.06, 0.48, 1.36)))
    elif clip == "light":  # another one out of the pocket
        a, b = pose("dazed", 0), pose("smoke", 0.28)
        down, up = ease(k / 0.32), ease((k - 0.42) / 0.40)
        p = {n: mix(v, b[n], ease(k / 0.9)) for n, v in a.items()}
        pocket, bent = (0.06, 0.27, 1.10), (-0.16, 0.44, 1.32)
        p.update(raised=up, hands=(p["hands"][0], mix(mix(a["hands"][1], pocket, down), b["hands"][1], up)), elbows=(p["elbows"][0], mix(mix(a["elbows"][1], bent, down), b["elbows"][1], up)))
    elif clip == "drag":  # heels dug in, leaning back, neck first
        s, c = sin(2 * pi * k), cos(2 * pi * k)
        p.update(yaw=-10, raised=1, hx=-0.16 + 0.012 * c, hz=-0.02, lean=-17 + 1.5 * c, roll=4 * s, lid=0.30, head=(0.30, 0, 2.24), tilt=(6 - 5 * s, 20, -9), fy=0.16,
                 feet=((0.34 + 0.05 * s, 0.03 + 0.03 * max(0, c), -20 + 6 * s), (0.14 - 0.05 * s, 0.03 + 0.03 * max(0, -c), -18 - 6 * s)),
                 hands=((0.02 + 0.05 * c, -0.50 - 0.04 * s, 1.16), (-0.04 - 0.05 * c, 0.52 - 0.04 * s, 1.18)), elbows=((-0.14, -0.36, 1.38), (-0.16, 0.38, 1.38)))
    elif clip == "belly":  # has given up walking altogether
        s, c = sin(2 * pi * k), cos(2 * pi * k)
        p.update(yaw=-10, raised=1, flat=1, hz=0, lean=-13 + 1.5 * c, roll=3 * s, lid=-0.05, fy=0.13, head=(-0.02, 0.01 * s, 2.24), tilt=(3 * s, -58 + 2.5 * c, -9),
                 feet=((0.03 + 0.03 * max(0, s), 0, 58), (0.03 + 0.03 * max(0, -s), 0, 58)), hands=((0.08, -0.40 - 0.03 * c, 0.98), (0.08, 0.42 - 0.03 * c, 0.98)), elbows=((-0.02, -0.40, 1.34), (-0.02, 0.42, 1.34)))
    elif clip == "fall":  # drag -> belly; pest.ts plays it backwards to get up
        p = {n: mix(v, pose("belly", 0)[n], ease((k * 10 + 1) / 11)) for n, v in pose("drag", 0).items()}
    elif clip == "dead":
        p.update(yaw=-14, lean=-6, feet=((0.24, 0.06, -20), (-0.20, 0.10, 34)), hands=((0.26, -0.72, 1.98), (0.12, 0.70, 2.02)), elbows=((0.02, -0.56, 1.62), (-0.04, 0.54, 1.62)), o=1)
    return p


def lady(clip, k):
    w = lambda n, at=0.0: cos(2 * pi * n * (k - at))
    if clip == "shrug":  # looks at the end of the lead, nobody there, oh well
        look = ease(k / 0.15) - ease((k - 0.30) / 0.14)
        up = ease((k - 0.32) / 0.13) - ease((k - 0.74) / 0.20)
        return dict(feet=((0.06, 0, 0), (-0.06, 0, 0)), hz=-0.015 * look + 0.02 * up, lat=0, roll=3 * up, lean=4 - 5 * up, twist=0, shrug=up, nod=20 * look - 7 * up,
                    hands=(mix((-0.10, -0.86, 1.18), (0.22, -0.98, 1.52), up), mix((0.10, 0.84, 1.18), (0.26, 0.96, 1.52), up)), elbows=((-0.06, -0.80, 1.24), (-0.06, 0.82, 1.24)))
    return dict(feet=tuple(step(k + i * 0.5, 0.42, 0.60, 14, 40, 0.09) for i in (0, 1)), hz=0.035 * w(2, 0.31), lat=-0.05 * w(1, 0.31), roll=-4.5 * w(1, 0.27), lean=6, twist=6 * w(1, 0.02),
                hands=(tuple(GRIP), (0.20 + 0.34 * w(1, 0.03), 0.70, 1.30 + 0.10 * w(1, 0.03))), elbows=((-0.24, -0.74, 1.34), (-0.02 + 0.12 * w(1, 0.03), 0.80, 1.20)))


def where(name, p):
    c = world_to_camera_view(scene, scene.camera, p)
    print(name, round(c.x, 3), round(1 - c.y, 3))


def build(clip, k):
    bpy.context.view_layer.update()
    if clip in ("lady", "shrug"):
        base = M(rot=(0, 0, -12))
        p = lady(clip, k)
        woman(base, p)
        grip = Vector(p["hands"][0])
        loop = base @ M(grip + Vector((-0.02, -0.01, -0.05)))
        tube(RED, [loop @ Vector((0.075 * cos(2 * pi * j / 16), 0, 0.10 * sin(2 * pi * j / 16))) for j in range(17)], 0.020)
        if clip == "shrug" or k == 0: where(f"GRIP {clip} {k:.3f}", base @ (grip + Vector((-0.06, 0, 0.02))))
        return
    if clip in ("joint", "shoe"):  # thrown when he is hit: built life-size, then enlarged as a whole
        if clip == "joint": joint(M((-0.18, 0, 0), scale=1.5))
        else: trainer(M((-0.06, 0, -0.10)), -1)
        big = M((-0.08, 0, 1.38), (0, -24, 24), 5.0 if clip == "joint" else 6.0)
        for o in made: o.matrix_world = big @ o.matrix_world
        return
    p = pose(clip, k)
    base = M(rot=(0, 0, p["yaw"])) @ M((-1.20 * p["flat"], 0, 0.27 * p["flat"]), (0, 84 * p["flat"], 0))
    clipped = bigo(base, dict(p, joint=clip in ("walk", "stop", "smoke", "drag", "belly", "fall") or clip == "light" and k > 0.36, collar=clip in ("drag", "belly", "fall"), dead=clip == "dead"))
    if clip in ("drag", "belly") and k in (0, 0.5): where(f"COLLAR {clip}", clipped)


render({"walk": 24, "stop": 8, "smoke": 48, "dazed": 16, "drag": 16, "light": 20, "lady": 24, "dead": 1, "joint": 1, "shoe": 1, "belly": 16, "fall": 10, "shrug": 24}, build)
