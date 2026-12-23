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
SHIRT = material("tee", "20202B")
PANTS = material("jeans", "394875")
RED = material("sneakers", "DE3542")
BUN = material("brioche", "F19A37")
SEED = material("sesame", "FFF1AD")
MEAT = material("smashed beef", "632717")
CHEESE = material("cheddar", "FFBE0A")
GREEN = material("pickles", "84C737")
POO = material("poo", "94451F", 0.38, 0.04)

f = Nodes("face", "F5B789")
low = f.math("SUBTRACT", 1, f.smooth(f.axis(2), -0.34, -0.15))
f.paint(low, "794332", 0.62)
f.paint(f.math("MULTIPLY", low, f.smooth(f.noise(58), 0.54, 0.64)), "391F19", 0.76)
for side in (-1, 1):
    f.paint(f.spot((0.39, side * 0.26, -0.09), (0.17, 0.14, 0.105)), "F47660", 0.62)
FACE = f.done()


def burger(B):
    ball(BUN, B @ M((0, 0, -0.12), scale=(0.24, 0.24, 0.065)))
    ball(MEAT, B @ M((0, 0, -0.056), scale=(0.258, 0.255, 0.063)))
    ball(CHEESE, B @ M(scale=(0.26, 0.25, 0.035)))
    for i in range(4):
        corner = B @ M(rot=(0, 0, 90 * i + 25))
        ball(CHEESE, corner @ M((0.228, 0, -0.032), (0, 40, 0), (0.07, 0.08, 0.023)))
        ball(GREEN, corner @ M((0.16, 0, 0.034), (0, 0, 18), (0.108, 0.102, 0.03)))
    ball(BUN, B @ M((0, 0, 0.083), scale=(0.248, 0.248, 0.115)))
    for i in range(12):
        r, a = 0.075 + (i % 3) * 0.057, i * 2.4
        ball(SEED, B @ M((r * cos(a), r * sin(a), 0.083 + 0.114 * (1 - (r / 0.25)**2)**0.5),
                         (0, 16, i * 137), (0.023, 0.011, 0.01)))


def pile():
    # A continuous coil ending in a little flick.
    points, radii = [], []
    for i in range(57):
        t = i / 56
        a, r = 5.65 * pi * t, 0.94 * (1 - t)**0.8
        points.append((r * cos(a), r * sin(a), 0.51 + 1.63 * t))
        radii.append(0.405 - 0.204 * t)
    points.extend([(-0.12, -0.035, 2.32), (-0.13, 0, 2.51), (0.09, 0, 2.68)])
    limb(POO, points, radii + [0.2, 0.13, 0.006], side=Vector((0, 0, 1)))
    ball(POO, M(points[0], scale=radii[0]))
    ball(POO, M((0, 0, 0.47), scale=(1.34, 1.32, 0.4)))


def head(H, bite, panic, dead):
    blob(FACE, [M((0, 0, 0.1), scale=(0.49, 0.51, 0.51)),
                M((0.04, 0, -0.095), scale=(0.45, 0.475, 0.403)),
                M((0.115, 0, -0.265 - 0.035 * bite), scale=(0.325, 0.36, 0.26))], 0.021, 9, at=H)
    ball(SKIN, H @ M((0.495, 0, -0.045), scale=(0.106, 0.086, 0.09)))
    if panic or bite > 0.1:
        ball(MOUTH, H @ M((0.455, 0, -0.222), scale=(0.053, 0.14, 0.12 if panic else bite * 0.13)))
    else:
        tube(MOUTH, [H @ Vector(p) for p in ((0.44, -0.14, -0.18), (0.49, 0, -0.249), (0.44, 0.14, -0.16))], 0.018)

    hair = [M((-0.15, 0, 0.31), scale=(0.455, 0.535, 0.407)), M((-0.31, 0, 0.08), scale=(0.26, 0.47, 0.42))]
    for s in (-1, 1):
        ball(EAR, H @ M((0.015, s * 0.482, -0.065), scale=(0.116, 0.089, 0.149)))
        hair.append(M((0.045, 0.455 * s, 0.22), scale=(0.212, 0.105, 0.265)))
        if not panic:
            limb(LOCK, [(0.498, 0.008 * s, -0.137), (0.484, 0.077 * s, -0.143), (0.459, 0.136 * s, -0.17)],
                 [0.012, 0.017, 0.003], at=H, side=Vector((1, 0, 0)))
        # Glasses, bridge and temples.
        E = H @ M((0.433, 0.205 * s, 0.058), (0, 0, 16 * s))
        tube(FRAME, [E @ Vector((0.135, 0.195 * cos(i * pi / 16), 0.19 * sin(i * pi / 16))) for i in range(33)], 0.016)
        tube(FRAME, [E @ Vector((0.13, s * 0.192, 0.04)), H @ Vector((0.25, s * 0.5, 0.09)),
                     H @ Vector((-0.01, s * 0.511, 0.04))], 0.019)
        brow = 0.276 + (0.058 if panic else 0.018 * s)
        limb(HAIR, [(0.452, s * 0.075, brow), (0.42, s * 0.2, brow + 0.037), (0.343, s * 0.33, brow)],
             [0.026, 0.041, 0.016], at=H, side=Vector((1, 0, 0)))
        if bite > 0.7:
            tube(INK, [E @ Vector((0.042, y, z)) for y, z in ((-0.09, -0.01), (0, 0.04), (0.09, -0.01))], 0.023)
        else:
            ball(WHITE, E @ M(scale=(0.089, 0.132, 0.137 if panic else 0.115)))
            if dead:
                for a in (-45, 45):
                    ball(INK, E @ M((0.09, 0, 0), (a, 0, 0), (0.022, 0.023, 0.096)))
            else:
                ball(IRIS, E @ M((0.08, -0.019 * s, -0.01), scale=(0.023, 0.064, 0.072)))
                ball(INK, E @ M((0.097, -0.019 * s, -0.01), scale=(0.015, 0.041, 0.049)))
                ball(WHITE, E @ M((0.11, -0.019 * s - 0.017, 0.018), scale=0.014))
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
    if clip == "pile":
        return pile()
    if clip == "burger":
        return burger(M((-0.08, 0, 1.28), (0, 8, 0), 5.6))
    run, dead, eat = clip == "run", clip == "dead", clip == "eat"
    panic = run or dead
    motion = 1 - ease((k * 8 + 1) / 9) if clip == "stop" else int(run or clip == "walk")
    phase = k if run or clip == "walk" else 0
    swing = sin(2 * pi * phase) * motion
    bob = (0.065 if run else 0.04) * cos(4 * pi * phase) * motion
    # Three burgers per stop. Each bite lands on frame 9 of its 18-frame cycle.
    meal = k * 3 if eat else 0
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

    # The loose black tee follows the weight of the chest a fraction of a step late.
    shirt = [M((0.065, 0, 1.075), scale=(0.517, 0.572, 0.48)), M((-0.03, 0, 1.42), scale=(0.415, 0.54, 0.395))]
    for s in (-1, 1):
        jig = motion * (0.08 if run else 0.054) * cos(4 * pi * (phase - 0.12) + 0.3 * s)
        shirt += [M((0.357, s * 0.267, 1.43), scale=(0.242, 0.26, 0.297)),
                  M((0.49, s * 0.27, 1.27 + jig), (0, -16, 0), (0.281, 0.29, 0.303))]
    blob(SHIRT, shirt, 0.023, 13, at=body)
    ball(SKIN, body @ M((0.02, 0, 1.79), scale=(0.26, 0.28, 0.208)))
    head(body @ M((0.05, 0, 2.206 + 0.016 * cos(2 * pi * meal)), (3 * swing, 9 * bite, -20 + 15 * lift)), bite, panic, dead)

    tray = Vector((0.96, 0.6, 1.18 + 0.035 * swing))
    near = Vector((0.31 - 0.26 * swing, -0.714, 1.1 + 0.09 * swing))
    far = tray - Vector((0.06, 0, 0.102))
    if panic:
        near, far = [Vector((-0.17 + s * 0.48 * swing, s * 0.87, (2.12 if dead else 1.64) + s * 0.23 * swing)) for s in (-1, 1)]
    else:
        ball(RED, body @ M(tray, scale=(0.366, 0.366, 0.065)))
        # Pop the next order onto the tray as he sets off.
        refill = n == 2 and t >= 0.65
        for i in range(3 if refill else 3 - n):
            pos = tray + Vector((0, 0, 0.195 + 0.299 * i))
            scale = 0.83
            if refill:
                grow = ease((t - 0.65 - i * 0.083) / 0.16)
                pos.z -= 0.15 * (1 - grow)
                scale *= grow
            elif eat and i == 2 - n:
                pos = pos.lerp(Vector((0.61, -0.16, 1.965)), lift)
                pos.x += 0.19 * sin(lift * pi)
                scale *= 1 - ease((t - 0.42) / 0.16)
                grip = pos + Vector((0, -0.19, -0.035))
                reach = ease(t / 0.17) - ease((t - 0.61) / 0.32)
                near = near.lerp(grip, reach)
                near.x += 0.37 * sin(reach * pi)
            if scale > 0.01:
                burger(body @ M(pos, (0, -12 * lift if i == 2 - n else 0, i * 42), scale))
    for s, hand in ((-1, near), (1, far)):
        shoulder = Vector((-0.035, s * 0.475, 1.52))
        elbow = Vector((hand.x * 0.44 - 0.06, s * 0.767, hand.z * 0.57 + 0.355))
        if eat:
            elbow.x += 0.33 * lift
            elbow.z += 0.15 * lift
        limb(SKIN, [shoulder, elbow, hand], [0.153, 0.142, 0.094], at=body)
        blob(SHIRT, [M(shoulder.lerp(elbow, u), scale=0.21 - 0.06 * u) for u in (0, 0.15, 0.30, 0.44)], 0.019, 7, at=body)
        ball(SKIN, body @ M(hand, scale=(0.152, 0.123, 0.135)))
        ball(SKIN, body @ M(hand + Vector((0.05, -s * 0.076, 0.082)), scale=0.074))


render({"walk": 24, "stop": 8, "run": 16, "eat": 54, "dead": 1, "pile": 1, "burger": 1}, build)
