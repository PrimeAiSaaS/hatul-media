#!/usr/bin/env python3
"""
ep44_v5 (1.12, Gabi's Telegram note 30.11 18:04 on v4): "עשית עוד פעם שזה עוצר לפני הירוק, זה צריך להמשיך; תשאיר את
אותה זווית צילום ואל תעבור למצלמת רחפן. שיהיה אצלו ירוק וישר הוא יפנה שמאלה בלי עצירות. והאופנוען נוסע קדימה, ותעשה
כאילו יש מישהו מאחוריו שיושב, ואחרי שהם עוקפים אותנו הוא ממש מסתובב ומוחא כפיים."
Wrapper over v4 (itself over v3/v2): voices 4400–4408, timeline, clock, chips, nav, music arm, story and break unchanged.
  1. One angle all the way: the 0.9 s top-down ("drone") insert is gone; the swerve stays inside the car.
  2. No stop: the left light flips red → amber → GREEN before the wheel spin; they swerve in on the green and keep
     rolling through the line (13 → 8 m/s, then pulling away), never standing. The left queue waits further back.
  3. The bike rides, it doesn't stand: it comes up from behind on the left with a PASSENGER on the back, overtakes, and
     once ahead the passenger twists round to face us and claps (on the claps), the rider keeps facing the road.

  python3 ep44_v5.py times | test t1 t2 ... | render   -> out/ep44_smola_v5.mp4
"""
import math, os, sys
os.environ['OUTNAME'] = os.environ.get('OUTNAME', 'ep44_smola_v5')
import numpy as np
from PIL import Image, ImageDraw
import make_video as m
import ep44_v4 as V4
import ep44_v3 as V3
import ep44_v2 as B
from make_video import (S, iw, E, poly, line, lerp, clamp, ease_io, ease_out, font)

V3.OUTNAME = os.environ['OUTNAME']
L, D = V3.L, V3.D
SWERVE, INS1, BREAK, FREEZE, DUR, PEAK = V3.SWERVE, V3.INS1, V3.BREAK, V3.FREEZE, V3.DUR, V3.PEAK
COLD_END, INT3 = V3.COLD_END, V3.INT3
LANE_W = V3.LANE_W
AMB = V4.AMB                                     # 17.92: red → amber (he clocks it, the push-in)
GRN = SWERVE[0] - 0.30                           # 18.57: amber → green, before the wheel spin
Z_S0 = 18.0                                      # metres to the stop line when the wheel spins
V_IN, V_LAND, A_OUT, V_MAX = 13.0, 8.0, 3.0, 12.0
QUEUE_BACK = 5.5                                 # the left queue waits further back (first car 14 m behind the line)
TURN_AT = BREAK - 0.30                           # the passenger twists round
PASS0, PASS1 = INS1 + 0.15, BREAK - 0.40         # the bike comes up from behind → settles ahead-left
BIKE_X = -5.35

# ------------------------------------------------------------------ one angle: no top-down insert
V3.SHOTS[:] = [('pov', 0.0, COLD_END), ('rewind', COLD_END, V3.T0), ('pov', V3.T0, V3.ROAD2), ('window', V3.ROAD2, INT3),
               ('pov', INT3, FREEZE), ('frozen', FREEZE, DUR + 1)]
V3.INS0 = INS1                                   # camera roll branch ends at INS1 (u clamped → 0 after the spin); no extra cut flash

# ------------------------------------------------------------------ motion: never stops
SW_T = INS1 - SWERVE[0]
def zst(t):
    if t < SWERVE[0]: return Z_S0 + 16.0 * (SWERVE[0] - t)
    if t < INS1:
        dt = t - SWERVE[0]
        return Z_S0 - (V_IN * dt - (V_IN - V_LAND) / (2 * SW_T) * dt * dt)
    z1 = Z_S0 - (V_IN + V_LAND) / 2 * SW_T
    dt = t - INS1; t1 = (V_MAX - V_LAND) / A_OUT
    s = V_LAND * dt + 0.5 * A_OUT * dt * dt if dt < t1 else V_LAND * t1 + 0.5 * A_OUT * t1 * t1 + V_MAX * (dt - t1)
    return z1 - s
V3.zst = zst; V4.zst = zst

# ------------------------------------------------------------------ the left light: green before the turn
def left_state(t):
    st = V3.story_t(t)
    if st >= GRN: return 'green'
    if st >= AMB: return 'amber'
    return 'red'
V4.left_state = left_state

# the left queue stands further back, so the swerve lands in front of it without braking
_car3 = V3.car_rear
def car_rear(d, P, x, z, col, k):
    if abs(x + LANE_W) < 1e-6:
        z -= QUEUE_BACK
        if not (1.2 < P.zr(x, z) < 160): return
    return _car3(d, P, x, z, col, k)
V3.car_rear = car_rear

# ------------------------------------------------------------------ the bike: rider + passenger, overtaking
def bike_rel(t):
    """(x, z ahead of the camera) or None while it is still behind us"""
    if t < PASS0: return None
    u = ease_io(clamp((t - PASS0) / (PASS1 - PASS0)))
    z = lerp(-4.0, 4.4, u) + (0.2 * math.sin((t - PASS1) * 2.2) if t > PASS1 else 0.0)
    x = lerp(BIKE_X - 0.25, BIKE_X + 1.05, ease_io(clamp((u - 0.35) / 0.65)))
    return x, z

def clap_v(t):
    if t < BREAK + 0.2: return 1.0
    return min(1.0, min(1 - math.exp(-((t - c) / 0.09) ** 2) for c in V4.CLAPS))

def back_rider(d, P, x, z, y0, k, jacket):
    """seen from behind: torso + the back of the helmet"""
    poly(d, [P.p(x - 0.24, z, y0), P.p(x + 0.24, z, y0), P.p(x + 0.22, z, y0 + 0.58), P.p(x - 0.22, z, y0 + 0.58)], fill=jacket, outline=(10, 10, 14), width=3)
    line(d, [P.p(x, z, y0 + 0.03), P.p(x, z, y0 + 0.56)], (220, 60, 50), max(2, 0.05 * k))
    h = P.p(x, z, y0 + 0.78); E(d, h[0], h[1], 0.16 * k, 0.17 * k, fill=(240, 240, 244), outline=(20, 20, 24), width=3)

def bike(img, P, x, z, t):
    if P.zr(x, z) < 0.9: return
    d = ImageDraw.Draw(img)
    k = V3.FOC / P.zr(x, z)
    g = P.p(x, z, 0.0)
    E(d, g[0], g[1] - 0.30 * k, 0.09 * k, 0.30 * k, fill=(18, 18, 22))                                   # rear wheel
    poly(d, [P.p(x - 0.13, z, 0.42), P.p(x + 0.13, z, 0.42), P.p(x + 0.17, z, 0.78), P.p(x - 0.17, z, 0.78)], fill=(214, 52, 44), outline=(40, 10, 10), width=3)
    E(d, *P.p(x, z, 0.70), 0.07 * k, 0.035 * k, fill=(255, 70, 60))                                       # tail light
    poly(d, [P.p(x - 0.26, z, 0.62), P.p(x + 0.26, z, 0.62), P.p(x + 0.22, z, 0.92), P.p(x - 0.22, z, 0.92)], fill=(36, 38, 46), outline=(10, 10, 12), width=3)
    bl, br = P.p(x - 0.42, z + 0.8, 1.10), P.p(x + 0.42, z + 0.8, 1.10)
    line(d, [bl, br], (30, 30, 34), max(3, 0.04 * k))
    for p_ in (bl, br): E(d, p_[0], p_[1] - 0.10 * k, 0.07 * k, 0.05 * k, fill=(60, 64, 74), outline=(10, 10, 12), width=2)
    # the rider (front seat): always facing the road; his arms to the bars
    zf = z + 0.45
    back_rider(d, P, x + 0.08, zf, 1.12, V3.FOC / max(0.9, P.zr(x, zf)), (44, 78, 140))
    for sx in (-1, 1): line(d, [P.p(x + 0.08 + sx * 0.22, zf, 1.56), P.p(x + sx * 0.40, z + 0.8, 1.12)], (44, 78, 140), max(3, 0.09 * k))
    # the passenger (back seat): back view while overtaking, then twisted round to us, clapping
    if t < TURN_AT:
        back_rider(d, P, x, z, 1.00, k, (30, 32, 40))
        for sx in (-1, 1): line(d, [P.p(x + sx * 0.22, z, 1.40), P.p(x + sx * 0.18, zf, 1.30)], (30, 32, 40), max(3, 0.08 * k))   # holding on
        return
    tw = ease_out(clamp((t - TURN_AT) / 0.22))
    seat = P.p(x, z, 0.98)
    lay = B.RIDERS[(int(round(tw * 4)), int(round(clap_v(t) * 4)))]
    sc = (1.20 * k) / 520.0
    B.shadow_paste(img, lay, (seat[0] - 0.16 * k * tw, seat[1] - 0.58 * k), -8 * (1 - tw) + 6 * tw, sc * 0.92, 70)
    d = ImageDraw.Draw(img)
    if t >= BREAK + 0.2 and clap_v(t) < 0.45:                                                          # clap lines
        cx_, cy_ = seat[0], seat[1] - 0.16 * k
        for j in range(3):
            a_ = math.radians(-150 + j * 60)
            line(d, [(cx_ + 0.30 * k * math.cos(a_), cy_ + 0.30 * k * math.sin(a_)), (cx_ + 0.55 * k * math.cos(a_), cy_ + 0.55 * k * math.sin(a_))], (255, 230, 60), max(4, 0.05 * k))

_world3 = V4._world3
def world(img, t):
    P = _world3(img, t)
    tt = V3.story_t(t) if t < COLD_END else t
    Z = zst(tt)
    d = ImageDraw.Draw(img)
    xz = (V4.NEARL[0], Z + V4.NEARL[1])                                       # the near left-turn light at the line
    if P.zr(*xz) > 1.5:
        a = P.p(xz[0], xz[1], 0); b = P.p(xz[0], xz[1], 1.0)
        line(d, [a, b], (60, 62, 70), max(3, 0.16 * V3.FOC / max(1, P.zr(*xz))))
        st = left_state(t)
        info = V4.signal(d, P, xz[0], xz[1], 'nearleft', st)
        V4.NEAR_INFO['c'] = info
        if info and st in ('amber', 'green'):                                  # a ring pops on each switch
            t0 = AMB if st == 'amber' else GRN
            u = clamp((V3.story_t(t) - t0) / 0.45)
            if u < 1:
                cx, cy, r = info; rr = r * (2.2 + 4.0 * u)
                col = (255, 210, 60) if st == 'amber' else (90, 240, 120)
                d.ellipse([S(cx - rr), S(cy - rr), S(cx + rr), S(cy + rr)], outline=col, width=iw(max(2, 9 * (1 - u) + 2)))
    br = bike_rel(t) if t >= COLD_END else None
    if br: bike(img, P, br[0], br[1], t)
    return P
V4.world = world


# the plant: the bike (two helmets) rides behind us in the driver's side mirror until it pulls out to overtake
_sm3 = V3.side_mirror
def side_mirror(img, t, rider=True):
    _sm3(img, t, rider=False)
    if V3.story_t(t) < PASS0 - 0.1:
        d = ImageDraw.Draw(img); mx, my = 92, 905; bob = 2 * math.sin(t * 6)
        B.mirror_rider(d, (mx - 4, my - 22 + bob), 0.85)
        E(d, mx + 22, my - 30 + bob, 18, 18, fill=(70, 70, 80), outline=(20, 20, 24), width=3)   # the passenger's helmet behind
        B.mirror_rider(d, (mx - 4, my - 22 + bob), 0.85)
V3.side_mirror = side_mirror

# ------------------------------------------------------------------ audio: v4's, with the bike pass-by at the overtake
V4.TM0 = PASS0 - 0.2

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'render'
    if mode == 'times':
        for tm in (AMB, GRN, SWERVE[0], INS1, PASS0, PASS1, TURN_AT, BREAK, L[8], FREEZE):
            print(round(tm, 2), 'Z', round(zst(tm), 2), 'bike', bike_rel(tm), V4.left_state(tm))
        return
    if mode in ('audio', 'render'):
        wav = os.path.join(V3.OUTDIR, f'{V3.OUTNAME}_audio.wav'); V4.build_audio(wav); print('audio ok')
        if mode == 'audio': return
        V3.B.build_audio = lambda p: None
        sys.argv = [sys.argv[0], 'render']
    if mode == 'test': os.environ.setdefault('SHEET', 'ep44v5_contact.png')
    V3.main()

if __name__ == '__main__':
    main()
