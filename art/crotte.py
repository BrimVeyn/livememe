# Petite crotte. Run with art/build.sh crotte, or render individual frames as in pigeon.py.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

SKIN = material("skin", "F5B789")
EAR = material("ears", "EB9069")
HAIR = material("hair", "281B1B", 0.48, 0)
LOCK = material("locks", "392522")
FRAME = material("tortoiseshell", "5C3931", 0.24, 0)
WHITE = material("white", "FFFFF9")
INK = material("ink", "151227", 0.3, 0)
IRIS = material("iris", "37515A")
MOUTH = material("mouth", "581C29")
FLEECE = material("hoodie", "17171F", 0.74, 0)
RIB = material("ribbing", "272733", 0.76, 0)
CORD = material("drawstring", "D6D1C8")
PANTS = material("jeans", "394875")
RED = material("sneakers", "DE3542")
bread = Nodes("bagel", "FFBE62", 0.4)
bread.paint(bread.smooth(bread.axis(2), -0.07, 0.075), "CF5D13")
bread.paint(bread.smooth(bread.noise(13), 0.32, 0.7), "FFB141", 0.46)
CRUST = bread.done()
SEED = material("sesame", "FFF1AD")
TONGUE = material("tongue", "F26B77")
FLUSH = material("flush", "FA5145")


def complexion(blush):
    f = Nodes("face", "F5B789")
    low = f.math("SUBTRACT", 1, f.smooth(f.axis(2), -0.34, -0.15))
    f.paint(low, "794332", 0.62)
    f.paint(f.math("MULTIPLY", low, f.smooth(f.noise(58), 0.54, 0.64)), "391F19", 0.76)
    for side in (-1, 1):
        if blush:
            f.paint(f.spot((0.335, side * 0.288, -0.117), (0.32, 0.27, 0.193)), "F51B31", 0.96)
        else:
            f.paint(f.spot((0.39, side * 0.26, -0.09), (0.17, 0.14, 0.105)), "F47660", 0.62)
    return f.done()


FACE, BLUSH = complexion(False), complexion(True)


def bagel(B):
    # Toasted ring with sesame seeds scattered over the crust.
    bpy.ops.mesh.primitive_torus_add(major_radius=0.207, minor_radius=0.105, major_segments=48, minor_segments=24)
    ring = bpy.context.object
    ring.matrix_world = B
    ring.data.materials.append(CRUST)
    for face in ring.data.polygons:
        face.use_smooth = True
    made.append(ring)
    for i in range(24):
        a, b = 2.4 * i, 0.95 * sin(i * 7.2)
        r = 0.207 + 0.105 * sin(b)
        surface = M((r * cos(a), r * sin(a), 0.105 * cos(b)), (0, b * 180 / pi, a * 180 / pi))
        ball(SEED, B @ surface @ M(rot=(0, 0, i * 31), scale=(0.024, 0.012, 0.009)))


def head(H, bite, panic, dead, grin, blush):
    blob(BLUSH if blush else FACE, [M((0, 0, 0.1), scale=(0.49, 0.51, 0.51)),
                M((0.04, 0, -0.095), scale=(0.45, 0.475, 0.403)),
                M((0.18, 0, -0.285 - 0.04 * bite), scale=(0.38, 0.392, 0.25)),
                M((0.407, 0, -0.344 - 0.073 * bite), scale=(0.237, 0.278, 0.176))], 0.021, 9, at=H)
    ball(FLUSH if blush else SKIN, H @ M((0.495, 0, -0.045), scale=(0.106, 0.086, 0.09)))
    if panic or bite > 0.1:
        ball(MOUTH, H @ M((0.539, 0, -0.222), (0, -29, 0), (0.055, 0.14, 0.114 if panic else bite * 0.125)))
    else:
        # Lift the corners of his smile and show two little front teeth.
        edge = 0.14 + 0.086 * grin
        tube(MOUTH, [H @ Vector(p) for p in ((0.504 - 0.047 * grin, -edge, -0.194 + 0.055 * grin),
            (0.592 + 0.018 * grin, -0.068, -0.242 - 0.065 * grin), (0.592 + 0.018 * grin, 0.062, -0.238 - 0.065 * grin),
            (0.492 - 0.038 * grin, edge, -0.174 + 0.045 * grin))], 0.018)
        if grin > 0.05:
            mouth = H @ M((0.579, 0, -0.251), (0, -27, 0))
            ball(MOUTH, mouth @ M(scale=(0.045, 0.163, 0.087 * grin)))
            ball(TONGUE, mouth @ M((0.035, 0, -0.046 * grin), scale=(0.011, 0.071, 0.024 * grin)))
            for side in (-1, 1):
                ball(WHITE, mouth @ M((0.044, side * 0.039, 0.049 * grin), scale=(0.016, 0.037, 0.036 * grin)))

    hair = [M((-0.15, 0, 0.31), scale=(0.455, 0.535, 0.407)), M((-0.31, 0, 0.08), scale=(0.26, 0.47, 0.42))]
    for s in (-1, 1):
        ball(FLUSH if blush else EAR, H @ M((0.015, s * 0.482, -0.065), scale=(0.116, 0.089, 0.149)))
        hair.append(M((0.045, 0.455 * s, 0.22), scale=(0.212, 0.105, 0.265)))
        if not panic:
            limb(LOCK, [(0.498, 0.008 * s, -0.137), (0.484, 0.077 * s, -0.143), (0.459, 0.136 * s, -0.17)],
                 [0.012, 0.017, 0.003], at=H, side=Vector((1, 0, 0)))
        # Glasses, bridge and temples.
        E = H @ M((0.433, 0.205 * s, 0.058), (0, 0, 16 * s))
        tube(FRAME, [E @ Vector((0.135, 0.195 * cos(i * pi / 16), 0.19 * sin(i * pi / 16))) for i in range(33)], 0.016)
        tube(FRAME, [E @ Vector((0.13, s * 0.192, 0.04)), H @ Vector((0.25, s * 0.5, 0.09)),
                     H @ Vector((-0.01, s * 0.511, 0.04))], 0.019)
        brow = 0.276 + (0.058 if panic else 0.018 * s + 0.016 * grin)
        limb(HAIR, [(0.452, s * 0.075, brow), (0.42, s * 0.2, brow + 0.037), (0.343, s * 0.33, brow)],
             [0.026, 0.041, 0.016], at=H, side=Vector((1, 0, 0)))
        if bite > 0.7:
            tube(INK, [E @ Vector((0.042, y, z)) for y, z in ((-0.09, -0.01), (0, 0.04), (0.09, -0.01))], 0.023)
        else:
            ball(WHITE, E @ M(scale=(0.089, 0.132, 0.137 if panic else 0.115 - 0.022 * grin)))
            if dead:
                for a in (-45, 45):
                    ball(INK, E @ M((0.09, 0, 0), (a, 0, 0), (0.022, 0.023, 0.096)))
            else:
                gaze = -(0.019 + 0.025 * grin) * s
                ball(IRIS, E @ M((0.08, gaze, -0.01), scale=(0.023, 0.064, 0.072)))
                ball(INK, E @ M((0.097, gaze, -0.01), scale=(0.015, 0.041, 0.049)))
                ball(WHITE, E @ M((0.11, gaze - 0.017, 0.018), scale=0.014))
    tube(FRAME, [H @ Vector(p) for p in ((0.51, -0.062, 0.095), (0.56, 0, 0.129), (0.51, 0.062, 0.095))], 0.016)
    blob(HAIR, hair, 0.025, 9, at=H)
    # Parted, tousled fringe.
    for s in (-1, 1):
        for i in range(4):
            y = s * (0.105 + 0.084 * i)
            ball(HAIR if i % 2 else LOCK, H @ M((0.335 - 0.062 * i, y, 0.525 - 0.029 * i + 0.015 * s),
                 (s * (37 + i * 5), 27, -s * 10), (0.177, 0.185, 0.31)))
        ball(HAIR, H @ M((0.03, s * 0.15, 0.661), (s * 61, 58, 0), (0.1, 0.13, 0.33)))


def build(clip, k):
    if clip == "bagel":
        return bagel(M((-0.08, 0, 1.28), (55, 0, 43), 4.7))
    run, dead, eat = clip in ("run", "blush"), clip == "dead", clip == "eat"
    panic = run or dead
    motion = 1 - ease((k * 8 + 1) / 9) if clip == "stop" else int(run or clip == "walk")
    phase = k if run or clip == "walk" else 0
    swing = sin(2 * pi * phase) * motion
    bob = (0.065 if run else 0.04) * cos(4 * pi * phase) * motion
    # Look at the viewer for 16 frames before the three bites (frames 25, 43, 61).
    frame = round(k * 70) if eat else 0
    grin = ease(frame / 5) - ease((frame - 13) / 5)
    meal = max(0, frame - 16) / 18
    n, t = int(meal), meal % 1
    lift = ease((t - 0.12) / 0.32) - ease((t - 0.56) / 0.38)
    bite = ease((t - 0.32) / 0.14) - ease((t - 0.52) / 0.11)
    chew = 0.024 * sin(10 * pi * t) if t > 0.55 else 0
    base = M((-0.17, 0, 0), (0, 0, -11))
    body = base @ M((0, -0.048 * motion * cos(2 * pi * phase), 0.85 + bob + chew),
                    (3 * swing, 8 if run else 2 * lift, -4 * swing)) @ M((0, 0, -0.85))

    ball(PANTS, body @ M((0, 0, 0.75), scale=(0.41, 0.49, 0.29)))
    for s in (-1, 1):
        # Planted for half a cycle, then swing back through with a bent knee.
        u = (phase + (0.25 if s < 0 else 0.75)) % 1
        reach = 0.48 if run else 0.32
        x = reach * (1 - 4 * u if u < 0.5 else 2 * ease(2 * u - 1) - 1) * motion
        up = (0.27 if run else 0.155) * max(0, -sin(2 * pi * u)) * motion
        ankle = Vector((x, s * 0.235, 0.15 + up + 0.15 * x))
        knee = Vector((0.085 + x * 0.5 + up, s * 0.255, 0.42 + up * 0.56))
        limb(PANTS, [(-0.04, s * 0.21, 0.75 + bob), knee, ankle], [0.235, 0.19, 0.146], at=base)
        shoe = base @ M(ankle, (0, 80 * up, s * 8))
        ball(WHITE, shoe @ M((0.076, 0, -0.092), scale=(0.296, 0.175, 0.061)))
        ball(RED, shoe @ M((0.065, 0, -0.019), scale=(0.278, 0.17, 0.124)))
        for j in range(2):
            ball(WHITE, shoe @ M((0.155 + 0.055 * j, 0, 0.077 - 0.015 * j), scale=(0.02, 0.095, 0.017)))

    # Oversized hoodie with a folded hood, dropped shoulders and a ribbed hem.
    hoodie = [M((0.055, 0, 1.035), scale=(0.582, 0.646, 0.491)),
              M((-0.035, 0, 1.383), scale=(0.511, 0.608, 0.407)),
              M((0.025, 0, 0.823), scale=(0.587, 0.663, 0.22))]
    ball(RIB, body @ M((0.025, 0, 0.684), scale=(0.546, 0.616, 0.125)))
    blob(FLEECE, [M((-0.414, 0, 1.6), scale=(0.34, 0.588, 0.318)),
                  M((-0.562, 0, 1.409), (0, 21, 0), (0.19, 0.46, 0.33))], at=body)
    for s in (-1, 1):
        jig = motion * (0.068 if run else 0.046) * cos(4 * pi * (phase - 0.12) + 0.3 * s)
        hoodie += [M((0.34, s * 0.266, 1.48), scale=(0.277, 0.302, 0.266)),
                   M((0.516, s * 0.286, 1.407 + jig), (0, -16, 0), (0.288, 0.31, 0.276))]
        limb(RIB, [(-0.65, 0, 1.67), (-0.416, 0.46 * s, 1.771), (-0.09, 0.492 * s, 1.734),
                   (0.345, 0.255 * s, 1.704)], [0.118, 0.137, 0.114, 0.063], at=body, side=Vector((0, 0, 1)))
        cord = [(0.357, 0.238 * s, 1.735), (0.607, 0.21 * s, 1.719 + jig),
                (0.806, 0.19 * s, 1.583 + jig), (0.837, 0.176 * s + 0.036 * swing, 1.35 + jig + s * 0.046)]
        tube(CORD, [body @ Vector(p) for p in cord], 0.017)
        ball(RIB, body @ M(cord[-1], scale=(0.026, 0.026, 0.052)))
    blob(FLEECE, hoodie, 0.023, 13, at=body)
    ball(RIB, body @ M((0.536, 0, 0.927), scale=(0.122, 0.403, 0.184)))
    for s in (-1, 1):
        tube(FLEECE, [body @ Vector(p) for p in ((0.598, s * 0.181, 1.059),
                      (0.64, s * 0.269, 0.936), (0.567, s * 0.366, 0.852))], 0.019)
    ball(SKIN, body @ M((0.02, 0, 1.79), scale=(0.26, 0.28, 0.208)))
    H = body @ M((0.05, 0, 2.206 + 0.016 * cos(2 * pi * meal)),
                 (3 * swing + 8 * grin, 9 * bite - 4 * grin, -13 + 8 * lift - 27 * grin))
    head(H, bite, panic, dead, grin, clip == "blush" or dead)

    tray = Vector((1.012, 0.655, 1.18 + 0.035 * swing))
    near = Vector((0.37 - 0.215 * swing, -0.808, 1.076 + 0.09 * swing))
    far = tray - Vector((0.06, 0, 0.102))
    if panic:
        near, far = [Vector((-0.17 + s * 0.48 * swing, s * 0.87, (2.12 if dead else 1.64) + s * 0.23 * swing)) for s in (-1, 1)]
    else:
        ball(RED, body @ M(tray, scale=(0.366, 0.366, 0.065)))
        # Pop the next order onto the tray as he sets off.
        refill = n == 2 and t >= 0.65
        for i in range(3 if refill else 3 - n):
            # Balance the third bagel upright on the two lying flat.
            tilt = 67 if i == 2 else 0
            pos = tray + Vector((0, 0, (0.153, 0.345, 0.711)[i]))
            scale = 0.935
            if refill:
                grow = ease((t - 0.65 - i * 0.083) / 0.16)
                pos.z -= 0.15 * (1 - grow)
                scale *= grow
            elif eat and i == 2 - n:
                pos = pos.lerp(Vector((0.746, -0.179, 1.967)), lift)
                pos.x += 0.19 * sin(lift * pi)
                tilt += (63 - tilt) * lift
                scale *= 1 - ease((t - 0.42) / 0.16)
                grip = pos + Vector((0, -0.19, -0.035))
                reach = ease(t / 0.17) - ease((t - 0.61) / 0.32)
                near = near.lerp(grip, reach)
                near.x += 0.37 * sin(reach * pi)
            if scale > 0.01:
                bagel(body @ M(pos, (tilt, 0, 47), scale))
    for s, hand in ((-1, near), (1, far)):
        shoulder = Vector((-0.035, s * 0.475, 1.52))
        elbow = Vector((hand.x * 0.44 - (0.193 if s < 0 and not panic else 0.06), s * 0.814, hand.z * 0.57 + 0.355))
        if eat and s < 0:
            elbow.x += 0.438 * lift
            elbow.z += 0.15 * lift
        wrist = hand - (hand - elbow).normalized() * 0.154
        ball(FLEECE, body @ M(shoulder, scale=0.234))
        limb(FLEECE, [shoulder, shoulder.lerp(elbow, 0.54), elbow, elbow.lerp(wrist, 0.57), wrist],
             [0.234, 0.247, 0.212, 0.206, 0.143], at=body)
        ball(RIB, body @ M(wrist, scale=0.156))
        ball(SKIN, body @ M(hand, scale=(0.152, 0.123, 0.135)))
        ball(SKIN, body @ M(hand + Vector((0.05, -s * 0.076, 0.082)), scale=0.074))


render({"walk": 24, "stop": 8, "run": 16, "blush": 16, "eat": 70, "dead": 1, "bagel": 1}, build)
