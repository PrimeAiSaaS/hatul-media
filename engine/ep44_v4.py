#!/usr/bin/env python3
"""
ep44_v4 (30.11, Gabi's Telegram note 30.11 15:03 on v3: "השתפרנו... הזווית צריכה להישאר כזאת"):
same interior angle, voices, timeline, clock, chips and music arm as v3 (imported as V3). What changes:
  1. The last second is readable: the LEFT-turn light is on a near pole at the stop line (big, left of the windshield).
     It is red all along; one beat before "מחזיק." it goes red+amber (the Israeli pre-green) with a glow ring, the camera
     pushes in on it, Shoko's head turns to it, the ginger points at it. He spins the wheel; they land as it turns green.
  2. They are first off the line: after the landing the car pulls away on the green while the left queue still stands.
  3. The rider: a motorbike stands FIRST at the left-turn line (under the near light, visible in the push-in). As they
     land beside him he turns his head, visor up — he saw it. They pull away; he overtakes them on the left, then rides
     just ahead, twisted back toward them, clapping (claps on the audio clap hits). Shoko turns: "תודה, תודה." (4408).
  The side-mirror rider of v2/v3 is gone (one rider, the one at the light).

  python3 ep44_v4.py times | test t1 t2 ... | render   -> out/ep44_smola_v4.mp4
"""
import math, os, sys, random
os.environ.setdefault('OUTNAME', 'ep44_smola_v4')
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import make_video as m
import ep44_v3 as V3
import ep44_v2 as B
import clock_overlay as C
from make_video import (W, H, K, FPS, S, iw, E, poly, line, capsule, lerp, clamp, ease_io, ease_out, ease_in, font, WHITE)

L, D = V3.L, V3.D
SWERVE, INS0, INS1, CHK3, GOLDT = V3.SWERVE, V3.INS0, V3.INS1, V3.CHK3, V3.GOLDT
PEAK, HOLD, BREAK, FREEZE, DUR = V3.PEAK, V3.HOLD, V3.BREAK, V3.FREEZE, V3.DUR
ROAD4, COLD_END, T0 = V3.ROAD4, V3.COLD_END, V3.T0
LANE_W = V3.LANE_W
AMB = L[6] - 0.12                       # the left light: red → red+amber (one beat before "מחזיק.")
LOOK0 = AMB - 0.30                      # the push-in on the near left light starts
CLAPS = sorted([BREAK + 0.5 + k * 0.98 for k in range(3)] + [BREAK + 0.99, BREAK + 1.94])   # v2's slow claps + two more in between
MOTO_X0 = -4.95                         # the bike at the head of the left-turn lane, left edge, at the stop line
NEARL = (-5.75, 1.0)                    # the near left-turn light: x, metres past the stop line

# ------------------------------------------------------------------ motion: pull away first on the green
_z3 = V3.zst
def zst(t):
    if t < INS1: return _z3(t)
    dt = t - INS1; a, vm = 5.0, 9.0; t1 = vm / a
    s = 0.5 * a * dt * dt if dt < t1 else 0.5 * a * t1 * t1 + vm * (dt - t1)
    return 4.0 - s
_cp3 = V3.cam_pose
def cam_pose(t):
    if t < INS1: return _cp3(t)
    return -0.4 - LANE_W, math.radians(3) * (1 - ease_io(clamp((t - INS1) / 1.0)))

def ours(t):
    """metres our camera has travelled past the landing point (0 before INS1)"""
    return 4.0 - zst(t) if t >= INS1 else 0.0

# the bike: absolute position along the road (m from the stop line, + = past it), lateral x
TM0 = PEAK + 0.30
def moto_abs(t):
    if t < TM0: return -0.6
    dt = t - TM0; a, vm = 14.0, 18.0; t1 = vm / a
    return -0.6 + (0.5 * a * dt * dt if dt < t1 else 0.5 * a * t1 * t1 + vm * (dt - t1))
def moto_rel(t):
    """(x, z) relative to the camera; once ahead it settles ~4.5 m in front-left and rides along"""
    Z = zst(t) if t >= INS1 else V3.zst(t)
    z = Z + moto_abs(t)
    zt = 4.6 + 0.25 * math.sin(t * 2.0)
    if t >= TM0 and z > zt: z = zt
    u = clamp((z - 1.0) / 3.0) if t >= TM0 else 0.0
    x = lerp(MOTO_X0 - 0.55, -5.15, ease_io(u)) if t >= TM0 else MOTO_X0
    return x, z

def turned(t): return t >= INS1 + 0.08
def visor(t): return ease_out(clamp((t - (INS1 + 0.30)) / 0.25))
def clap_v(t):
    if t < BREAK + 0.2: return 1.0
    return min(1.0, min(1 - math.exp(-((t - c) / 0.09) ** 2) for c in CLAPS) + 0.0)

# ------------------------------------------------------------------ lights
def left_state(t):
    st = V3.story_t(t)
    if st >= CHK3: return 'green'
    if st >= AMB: return 'amber'
    return 'red'
def light_state(t):
    straight, _ = V3.__dict__['_ls3'](t)
    return straight, left_state(t)
V3._ls3 = V3.light_state

_sig3 = V3.signal
def signal(d, P, x, z, kind, state):
    if kind != 'left' and kind != 'nearleft':
        return _sig3(d, P, x, z, kind, state)
    near = kind == 'nearleft'
    if P.zr(x, z) < 1.0: return
    yb, yt = (1.0, 3.1) if near else (3.0, 5.4)
    hw = 0.75 if near else 0.55
    a = P.p(x - hw, z, yt); b = P.p(x + hw, z, yb)
    d.rounded_rectangle([S(a[0]), S(a[1]), S(b[0]), S(b[1])], radius=S(max(2, (b[0] - a[0]) * 0.18)), fill=(26, 26, 30), outline=(8, 8, 10), width=iw(3))
    r = (b[0] - a[0]) * 0.36; cx = (a[0] + b[0]) / 2
    ys = [lerp(a[1], b[1], f) for f in (0.2, 0.5, 0.8)]
    red_on = state in ('red', 'amber'); amb_on = state == 'amber'; grn = state == 'green'
    E(d, cx, ys[0], r, r, fill=(255, 60, 50) if red_on else (70, 20, 20))
    E(d, cx, ys[1], r, r, fill=(255, 176, 30) if amb_on else (70, 50, 14))
    E(d, cx, ys[2], r, r, fill=(16, 40, 20))
    ink = (60, 230, 90) if grn else (40, 90, 50)
    s_ = r / 30; cy = ys[2]
    poly(d, [(cx + 18 * s_, cy + 16 * s_), (cx + 4 * s_, cy + 16 * s_), (cx + 4 * s_, cy + 2 * s_), (cx - 6 * s_, cy + 2 * s_),
             (cx - 6 * s_, cy + 14 * s_), (cx - 26 * s_, cy - 6 * s_), (cx - 6 * s_, cy - 26 * s_), (cx - 6 * s_, cy - 14 * s_),
             (cx + 18 * s_, cy - 14 * s_)], fill=ink)
    lit = [(ys[1], (255, 176, 30))] if amb_on else ([(ys[2], ink)] if grn else [(ys[0], (255, 60, 50))])
    for yy, col in lit: E(d, cx, yy, r * 1.9, r * 1.9, outline=col, width=max(2, int(r * 0.25)))
    return (cx, ys[1], r)

# ------------------------------------------------------------------ the bike (rear view, in perspective)
def moto(img, P, x, z, t):
    if P.zr(x, z) < 0.9: return
    d = ImageDraw.Draw(img)
    zr = P.zr(x, z); k = V3.FOC / zr
    g = P.p(x, z, 0.0)
    # rear wheel + fender + tail light, the body, the bars + mirrors
    E(d, g[0], g[1] - 0.30 * k, 0.09 * k, 0.30 * k, fill=(18, 18, 22))
    poly(d, [P.p(x - 0.13, z, 0.42), P.p(x + 0.13, z, 0.42), P.p(x + 0.17, z, 0.78), P.p(x - 0.17, z, 0.78)], fill=(214, 52, 44), outline=(40, 10, 10), width=3)
    E(d, *P.p(x, z, 0.70), 0.07 * k, 0.035 * k, fill=(255, 70, 60))
    poly(d, [P.p(x - 0.26, z, 0.62), P.p(x + 0.26, z, 0.62), P.p(x + 0.22, z, 0.92), P.p(x - 0.22, z, 0.92)], fill=(36, 38, 46), outline=(10, 10, 12), width=3)
    bl, br = P.p(x - 0.42, z + 0.6, 1.08), P.p(x + 0.42, z + 0.6, 1.08)
    line(d, [bl, br], (30, 30, 34), max(3, 0.04 * k))
    for p_ in (bl, br): E(d, p_[0], p_[1] - 0.10 * k, 0.07 * k, 0.05 * k, fill=(60, 64, 74), outline=(10, 10, 12), width=2)
    seat = P.p(x, z, 0.92)
    if not turned(t):                                             # facing the light: jacket + the back of the helmet
        poly(d, [P.p(x - 0.24, z, 0.92), P.p(x + 0.24, z, 0.92), P.p(x + 0.22, z, 1.50), P.p(x - 0.22, z, 1.50)], fill=(30, 32, 40), outline=(10, 10, 14), width=3)
        line(d, [P.p(x, z, 0.95), P.p(x, z, 1.48)], (220, 60, 50), max(2, 0.05 * k))
        for sx in (-1, 1): line(d, [P.p(x + sx * 0.22, z, 1.42), P.p(x + sx * 0.40, z + 0.6, 1.10)], (30, 32, 40), max(3, 0.09 * k))
        h = P.p(x, z, 1.70); E(d, h[0], h[1], 0.16 * k, 0.17 * k, fill=(240, 240, 244), outline=(20, 20, 24), width=3)
        return
    lay = B.RIDERS[(int(round(visor(t) * 4)), int(round(clap_v(t) * 4)))]
    sc = (1.25 * k) / 520.0
    B.shadow_paste(img, lay, (seat[0], seat[1] - 0.66 * k), 0, sc, 70)
    d = ImageDraw.Draw(img)
    cv = clap_v(t)
    if t >= BREAK + 0.2 and cv < 0.45:                            # clap lines
        cx_, cy_ = seat[0], seat[1] - 0.18 * k
        for j in range(3):
            a_ = math.radians(-150 + j * 60)
            line(d, [(cx_ + 0.30 * k * math.cos(a_), cy_ + 0.30 * k * math.sin(a_)), (cx_ + 0.55 * k * math.cos(a_), cy_ + 0.55 * k * math.sin(a_))], (255, 230, 60), max(4, 0.05 * k))
    if INS1 + 0.30 <= t < INS1 + 0.9:                             # "!" — he saw it
        hp = P.p(x, z, 2.05); f_ = font(int(max(30, 0.38 * k)), 900)
        d.text((S(hp[0]), S(hp[1])), '!', font=m.font(S(max(30, 0.38 * k)), 900), fill=(255, 230, 60), anchor='mm', stroke_width=iw(5), stroke_fill=(20, 20, 24))

NEAR_INFO = {}
_world3 = V3.world
def world(img, t):
    P = _world3(img, t)
    tt = V3.story_t(t) if t < COLD_END else t
    Z = zst(tt)
    d = ImageDraw.Draw(img)
    # the bike first at the left-turn line (drawn before the near pole so the pole stands in front)
    mx, mz = moto_rel(tt) if tt >= INS1 else (MOTO_X0, Z - 0.6)
    if t >= TM0: mx, mz = moto_rel(t)
    moto(img, P, mx, mz, t)
    d = ImageDraw.Draw(img)
    # the near left-turn light at the stop line (left side of the left lane)
    xz = (NEARL[0], Z + NEARL[1])
    if P.zr(*xz) > 1.5:
        a = P.p(xz[0], xz[1], 0); b = P.p(xz[0], xz[1], 1.0)
        line(d, [a, b], (60, 62, 70), max(3, 0.16 * V3.FOC / max(1, P.zr(*xz))))
        info = signal(d, P, xz[0], xz[1], 'nearleft', left_state(t))
        NEAR_INFO['c'] = info
        if info and left_state(t) == 'amber':                      # the switch: a ring that pops on the amber
            u = clamp((V3.story_t(t) - AMB) / 0.45)
            cx, cy, r = info
            rr = r * (2.2 + 4.0 * u)
            d.ellipse([S(cx - rr), S(cy - rr), S(cx + rr), S(cy + rr)], outline=(255, 210, 60), width=iw(max(2, 9 * (1 - u) + 2)))
    return P

# ------------------------------------------------------------------ the cabin scene (v3's, with the turn of Shoko's head to the light)
def scene_pov(t, i):
    G = V3
    img = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 255))
    wl = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 0))
    world(wl, t)
    s_t = G.story_t(t)
    if SWERVE[0] <= s_t < INS1:
        wl = wl.filter(ImageFilter.GaussianBlur(S(1 + 2.5 * math.sin(math.pi * G.swerve_u(s_t)))))
    img.paste(wl, (0, 0), G.CAB_MASK)
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for k_, xa in enumerate((260, 420, 820)):
        poly(od, [(xa, 262), (xa + 60 + 26 * k_, 262), (xa - 150 + 26 * k_, 1000), (xa - 210, 1000)], fill=(255, 255, 255, 18))
    img.alpha_composite(ov)
    img.alpha_composite(G.CAB_OV)
    G.side_mirror(img, t, rider=False)
    swing = (SWERVE[0] <= s_t < INS1)
    us = G.swerve_u(s_t) if swing else 0.0
    d = ImageDraw.Draw(img)
    E(d, G.SHX, 1720, 300, 230, fill=G.SHOKO['FUR'], outline=G.SHOKO['OUT'], width=7)
    grips = G.wheel(img, t)
    d = ImageDraw.Draw(img)
    for sx, gp in zip((-1, 1), grips):
        capsule(d, (G.SHX + sx * 190, 1640), gp, 78, G.SHOKO['FUR'], G.SHOKO['OUT'], 4)
        B.paw(d, gp, G.SHOKO, 0, 0.72)
    sv = B.voice_v(s_t, 'shoko')
    if t >= BREAK:                                                  # he turns to the rider ahead-left: the star nod
        sst, srot, sdy = B.shoko_state(t)
        sst['look'] = (-30, -6)
        nod = 10 * max(0.0, math.sin((t - L[8]) * 9)) if L[8] <= t < L[8] + D[8] else 0.0
        B.head(img, sst, i, G.SHX + 10, G.SHY - 30 + sdy + nod, G.SF * 0.95, -srot, G.SHOKO, props=True, wob=6 * math.sin(t * 3))
    else:
        look = -14 * ease_out(clamp((s_t - AMB) / 0.25)) if (AMB <= s_t < SWERVE[0]) else 0.0   # he clocks the amber
        rot = (-10 * math.sin(us * math.pi) if swing else 1.5 * math.sin(t * 2) + look)
        G.back_head(img, G.SHX - 0.8 * look, G.SHY - 10 * sv - (6 * math.sin(us * math.pi) if swing else 0), G.SF, G.SHOKO, props=True,
                    rot=rot, ear=10 * sv + (8 if look else 0), bob=8 * math.sin(t * 3))
    gst, grot, gdy = G.ginger_state(t)
    gx, gy, gf = G.GHX, G.GHY + gdy, G.GF
    d = ImageDraw.Draw(img)
    if swing:
        k = math.sin(math.pi * us); gx += 60 * k; grot += -18 * k; gy -= 20 * k
    E(d, gx, 1730, 270, 230, fill=G.GINGER['FUR'], outline=G.GINGER['OUT'], width=7)
    E(d, gx, 1780, 120, 170, fill=G.GINGER['CREAM'])
    panic = (L['0b'] <= s_t < INS1 and t < PEAK)
    if panic or swing or (L[5] + 1.0 <= s_t < L['0b']):
        hp = (990, 316)
        capsule(d, (gx + 110, 1560), hp, 76, G.GINGER['FUR'], G.GINGER['OUT'], 4); B.paw(d, hp, G.GINGER, 180, 0.8)
    B.head(img, gst, i, gx, gy, gf, grot, G.GINGER)
    d = ImageDraw.Draw(img)
    if T0 <= t < V3.ROAD1:
        sc_ = (640 + 6 * math.sin(t * 7), 1330 + 8 * math.sin(t * 9))
        capsule(d, (gx - 80, 1620), (sc_[0] + 60, sc_[1] + 70), 80, G.GINGER['FUR'], G.GINGER['OUT'], 4)
        B.shadow_paste(img, B.SLIP, sc_, -6 + 3 * math.sin(t * 5), 1.0, 80)
        d = ImageDraw.Draw(img); B.paw(d, (sc_[0] + 60, sc_[1] + 70), G.GINGER, 20, 0.8)
    elif panic and not swing:                                       # pointing LEFT — at the near left light once it goes amber
        nc = NEAR_INFO.get('c')
        tgt = (nc[0] + 150, nc[1] + 190) if (nc and s_t >= AMB) else (250, 790)
        tip = (tgt[0] + 16 * math.sin(t * 16), tgt[1] - 12 * abs(math.sin(t * 10)))
        capsule(d, (gx - 150, 1330), tip, 74, G.GINGER['FUR'], G.GINGER['OUT'], 4); B.paw(d, tip, G.GINGER, 60, 0.85)
        line(d, [(tip[0] - 70, tip[1] - 40), (tip[0] - 130, tip[1] - 60)], (255, 255, 255), 8)
        line(d, [(tip[0] - 70, tip[1]), (tip[0] - 140, tip[1])], (255, 255, 255), 8)
    elif PEAK <= t < BREAK:
        for px in (720, 1010):
            capsule(d, (gx + (px - 890) * 0.5, 1650), (px, 1600), 80, G.GINGER['FUR'], G.GINGER['OUT'], 4); B.paw(d, (px, 1600), G.GINGER, 0, 0.85)
    B.shadow_paste(img, G.nav_at(t), G.NAV_C, 0, 1.0, 90)
    d = ImageDraw.Draw(img)
    if GOLDT <= t < GOLDT + 0.6 or (INS1 <= t < INS1 + 0.5):
        u = clamp((t - max(GOLDT, INS1)) / 0.5)
        r = 140 + 200 * u
        d.ellipse([S(G.NAV_C[0] - r), S(G.NAV_C[1] - r * 0.8), S(G.NAV_C[0] + r), S(G.NAV_C[1] + r * 0.8)], outline=(255, 230, 90), width=iw(10 * (1 - u) + 1))
    return img

# ------------------------------------------------------------------ the top-down insert: amber before green + the bike first at the line
_AUD2 = B.build_audio
_sh2 = B.signal_head
CUR = {'t': 0.0}
def signal_head(d, cx, cy, kind, green):
    _sh2(d, cx, cy, kind, green)
    if kind == 'left' and left_state(CUR['t']) == 'amber':
        E(d, cx, cy, 30, 30, fill=(255, 176, 30))                     # the amber lamp (between red and the arrow)
_sd2 = B.scene_drift
def scene_drift(t, i):
    CUR['t'] = t
    img = _sd2(t, i)
    d = ImageDraw.Draw(img)
    mx, my = B.LANE_L - 150, B.STOP_Y + 70                           # the bike, top-down, at the line
    E(d, mx, my + 40, 22, 70, fill=(214, 52, 44), outline=(30, 10, 10), width=4)
    E(d, mx, my - 30, 20, 14, fill=(18, 18, 22))
    E(d, mx, my + 105, 18, 14, fill=(18, 18, 22))
    line(d, [(mx - 52, my - 6), (mx + 52, my - 6)], (24, 24, 28), 8)
    E(d, mx, my + 34, 34, 30, fill=(30, 32, 40), outline=(10, 10, 14), width=3)
    E(d, mx + (10 if t >= INS1 - 0.2 else 0), my + 22, 24, 24, fill=(240, 240, 244), outline=(20, 20, 24), width=4)   # helmet (turns to them)
    return img

# ------------------------------------------------------------------ camera: push in on the near left light at the amber; frame the bike at the break
_cam3 = V3.camera
def camera(t):
    name, a, b = V3.shot(t)
    z, cx, cy, roll = _cam3(t)
    if name == 'pov' and t >= T0:
        if LOOK0 <= t < SWERVE[0]:
            nc = NEAR_INFO.get('c'); tx, ty = (nc[0], nc[1] + 140) if nc else (300, 600)
            k = ease_io(clamp((t - LOOK0) / 0.35))
            z, cx, cy = lerp(z, 1.85, k), lerp(cx, max(300, tx + 130), k), lerp(cy, ty + 90, k)
        elif t >= BREAK:
            k = ease_io(clamp((t - BREAK) / 0.4))
            z, cx, cy = lerp(1.02, 1.16, k), lerp(520, 430, k), lerp(980, 900, k)
    return z, cx, cy, roll

# ------------------------------------------------------------------ audio: v3's + the bike revving past + a blip on the amber
def build_audio(path):
    import wave
    _AUD2(path)
    with wave.open(path, 'rb') as wv:
        sr = wv.getframerate(); n = wv.getnframes(); a = np.frombuffer(wv.readframes(n), dtype=np.int16).reshape(-1, 2).astype(np.float64) / 32767
    mono = np.zeros(len(a)); rng = np.random.default_rng(404)
    def add(sig, t0, g):
        s0 = int(t0 * sr)
        if s0 < len(mono): seg = sig[:len(mono) - s0]; mono[s0:s0 + len(seg)] += seg * g
    tt = np.arange(int(0.10 * sr)) / sr
    add(np.sin(2 * np.pi * 1320 * tt) * np.exp(-tt * 25), AMB, 0.10)                 # the amber blip
    ln = 1.6; tt = np.arange(int(ln * sr)) / sr                                      # the bike: rev + pass-by
    f = 70 + 90 * np.clip(tt / 0.9, 0, 1) - 25 * np.clip((tt - 1.0) / 0.6, 0, 1)
    eng = np.sign(np.sin(2 * np.pi * np.cumsum(f) / sr)) * 0.6 + 0.4 * rng.standard_normal(len(tt)) * 0.3
    env = np.minimum(1, tt / 0.15) * np.exp(-((tt - 0.9) / 0.6) ** 2)
    add(m.lowpass(eng, 1400) * env, TM0, 0.10)
    for tc in (BREAK + 0.99, BREAK + 1.94):                                         # the extra claps
        tt = np.arange(int(0.05 * sr)) / sr
        add(m.bandpass(rng.standard_normal(len(tt)), 900, 5000) * np.exp(-tt * 70), tc, 0.30)
    a = a + mono[:, None]
    a /= max(1.0, np.max(np.abs(a)) / 0.97)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(sr); wv.writeframes((a * 32767).astype(np.int16).tobytes())

# ------------------------------------------------------------------ wire it in
V3.zst = zst; V3.cam_pose = cam_pose; V3.light_state = light_state; V3.signal = signal
V3.scene_pov = scene_pov; V3.camera = camera
B.signal_head = signal_head; B.scene_drift = scene_drift

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'render'
    if mode == 'times':
        for tm in (AMB, SWERVE[0], INS1, TM0, BREAK, L[8], FREEZE):
            print(round(tm, 2), 'Z', round(zst(tm), 2), 'moto', [round(v, 2) for v in moto_rel(tm)])
        for tm in np.arange(BREAK - 0.6, DUR, 0.2): print(round(tm, 2), [round(v, 2) for v in moto_rel(tm)], round(clap_v(tm), 2))
        return
    if mode in ('audio', 'render'):
        wav = os.path.join(V3.OUTDIR, f'{V3.OUTNAME}_audio.wav'); build_audio(wav); print('audio ok')
        if mode == 'audio': return
        V3.B.build_audio = lambda p: None                               # V3.main would rebuild it: keep ours
        sys.argv = [sys.argv[0], 'render']
    V3.main()

if __name__ == '__main__':
    main()
