#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 57: המוקד בגשם — Series 2 "שוקו והג׳ינג׳י", season 3 ep4 (VOICED, built 19.12 by the
production agent). Bible Ep 57 block + §X (the ep47 recipe). No music. Hook arm B (pair 57B/49A in exp-20261207-hook).
Voices = voice bank 2026-12-07 lines 5700-5708 (voice/ep57_prep.py).
Want: get the city to open the blocked drain before the water reaches his door. Plant: a city truck with orange lights
parked at the end of the street (frame 0 and mid-climb, small).
Clock: clock_overlay 'המים בדלת' / 'בעוד', real seconds, 00:00 when the wave hits.
Climb: queue 31 -> 12 -> 3 ✓ -> 1 ✓ (chips) -> twist: Sharit answers -> "פתחתי קריאה" ✓ gold.
Peak: the truck's lights start moving toward him: "הנה הם... באים בשבילי."
Break (plant_payoff): the truck speeds through the flooded street, wall of water, drives off; Sharit from its loudspeaker: "סליחה, מותק!"
Tag (wrong_one_wins): Shoko floats by, dry under an umbrella: "רטוב, אחי."
  python3 voice/ep57_prep.py ; python3 ep57.py times | test t1 t2 ... | render   -> out/ep57_moked.mp4
"""
import json, math, os, sys, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from multiprocessing import Pool
import make_video as m
import sharit as SH
import ep3 as E3
import ep18 as E18
import ep44 as B
import hud as HUD
import clock_overlay as C
from make_video import (W, H, K, FPS, S, iw, E, poly, line, capsule, lerp, lerpc, clamp, epoly, xform,
                        ease_io, ease_out, ease_in, font, WHITE, INK)

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = m.OUTDIR
VDIR = os.path.join(HERE, 'voice', 'ep57', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52); BLUE = (40, 110, 220)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '429'))
EP_LABEL = 'פרק 57'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep57_moked')
LIMIT = float(os.environ.get('LIMIT', '0'))
GINGER, SHOKO = B.GINGER, B.SHOKO
paw = B.paw

def head(img, st, i, hx, hy, f, rot=0.0, pal=GINGER):
    B.palette(pal)
    Lh, _ = m.draw_head(st, i)
    B.palette(GINGER)
    if abs(rot) > 1e-3: Lh = Lh.rotate(rot, resample=Image.BICUBIC, center=(260 * K, 245 * K))
    sz = int(520 * K * f)
    Lh = Lh.resize((sz, sz), Image.BICUBIC)
    img.alpha_composite(Lh, dest=(int(S(hx) - 260 * K * f), int(S(hy) - 245 * K * f)))

def segments(i, gap_frames=4, thr=0.08):
    env = META[i]['env']; segs = []; start = None; quiet = 0
    for k, v in enumerate(env):
        if v >= thr:
            if start is None: start = k
            quiet = 0
        elif start is not None:
            quiet += 1
            if quiet >= gap_frames: segs.append((start / FPS, (k - quiet + 1) / FPS)); start = None; quiet = 0
    if start is not None: segs.append((start / FPS, len(env) / FPS))
    return [s_ for s_ in segs if s_[1] - s_[0] >= 0.10]
SEG = {i: segments(i) for i in META}
def ss(i, k):
    s = SEG[i]
    return s[k][0] if k < len(s) else D[i] * (k / max(1, len(s)))

# ------------------------------------------------------------------ timeline
COLD_END = round(D[0] + 0.30, 2)            # cold open = 5700 "מקום שלישי! המים עולים!" (the queue shows 3, the water rising)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # the want: "הכביש הוצף. מוקד העירייה. מקום שלושים ואחת."
L[2] = L[1] + D[1] + 0.25                   # Shoko floats by: "אני בסדר."
L['0b'] = L[2] + D[2] + 0.28                # the cold open in context: "מקום שלישי! המים עולים!"
CHK1 = L['0b'] + 0.10                       # מקום 3 ✓
L[3] = L["0b"] + D[0] + 0.40                # "מקום אחד! עונים! עונים!"
CHK2 = L[3] + 0.95                          # תור ✓ (the queue reaches 1)
L[4] = L[3] + D[3] + 0.35                   # Sharit: "מוקד העירייה, שלום, מותק."
L[5] = L[4] + D[4] + 0.10                   # Sharit: "פתחתי קריאה. הצוות בדרך."
GOLDT = L[5] + D[5] - 0.35                  # קריאה ✓ gold
L[6] = L[5] + D[5] + 0.30                   # the peak: "הנה הם... באים בשבילי." — the truck's lights start moving
HOLD = (L[6] + D[6] + 0.02, L[6] + D[6] + 0.34)
BREAK = HOLD[1] + 0.12                      # the truck hits: 00:00
ZERO = BREAK
WAVE = BREAK + 0.10
L[7] = BREAK + 0.30                         # Sharit from the loudspeaker: "סליחה, מותק!"
L[8] = BREAK + 1.28                         # Shoko: "רטוב, אחי."
TAG = L[8]
FOLLOW = L[8] + D[8] - 0.30
DUR = round(L[8] + D[8] + 0.0, 2)
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(0, 0.0), (1, L[1]), (2, L[2]), (0, L['0b']), (3, L[3]), (4, L[4]), (5, L[5]), (6, L[6]), (7, L[7]), (8, L[8])]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 6: 'cat', 2: 'shoko', 8: 'shoko', 4: 'sh', 5: 'sh', 7: 'sh'}

SUBS = {
    0: [['מקום שלישי!'], ['המים עולים!']],
    1: [['הכביש הוצף. מוקד העירייה.'], ['מקום שלושים ואחת.']],
    2: [['אני בסדר.']],
    3: [['מקום אחד!'], ['עונים! עונים!']],
    4: [['מוקד העירייה, שלום, מותק.']],
    5: [['פתחתי קריאה.'], ['הצוות בדרך.']],
    6: [['הנה הם...'], ['באים בשבילי.']],
    7: [['סליחה, מותק!']],
    8: [['רטוב, אחי.']],
}
SUB_TIMES = []
for k_, (li, s0) in enumerate(OCC):
    nxt = OCC[k_ + 1][1] if k_ + 1 < len(OCC) else DUR
    ch = SUBS[li]
    if len(ch) > 1 and len(SEG[li]) < len(ch): ch = [[' '.join(sum(ch, []))]]
    segs = SEG[li]; n = len(ch)
    idx = [round(k * len(segs) / n) for k in range(n)]
    starts = [0.0] + [ss(li, idx[k]) for k in range(1, n)]
    for k, c in enumerate(ch):
        a = s0 + max(0.0, starts[k] - 0.05); b = s0 + (starts[k + 1] - 0.05 if k + 1 < n else D[li] + 0.2)
        b = min(b, nxt - 0.03)
        if s0 == 0.0: b = min(b, COLD_END)
        if li == 6: b = min(b, HOLD[0] + 0.05)
        if li == 8: b = min(b, FOLLOW - 0.02)
        SUB_TIMES.append((a, b, c, li))

SHOTS = [('cold', 0.0, COLD_END), ('rewind', COLD_END, T0), ('want', T0, L[2]), ('shoko', L[2], L['0b']),
         ('climb', L['0b'], L[4]), ('sharit', L[4], GOLDT), ('screen', GOLDT, L[6]),
         ('peak', L[6], BREAK), ('break', BREAK, TAG), ('tag', TAG, DUR + 1)]
HOOK = ['מי שהתקשר', 'למוקד בגשם:']                      # arm B (F14: "מי ש<חווה את הכאב>:", up to 6 words)
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['מחר: הדרכון', 'פג']

def shot(t):
    for name, a, b in SHOTS:
        if a <= t < b: return name, a, b
    return SHOTS[-1]

def story_t(t):
    return L['0b'] + t if t < COLD_END else t

def speaking(t):
    for li, s0 in OCC:
        if s0 <= t < s0 + D[li]: return li, s0
    return None

def voice_v(t, who='cat'):
    sp = speaking(t)
    if not sp or SPEAKER[sp[0]] != who: return 0.0
    li, s0 = sp; env = META[li]['env']; k = int((t - s0) * FPS)
    return env[k] if k < len(env) else 0.0

def mouth_of(t, who, rest='flat', loud='w'):
    v = voice_v(t, who)
    if v > 0.32: return loud
    if v > 0.12: return 'smile_small'
    return rest

# ------------------------------------------------------------------ states
def ginger_state(t):
    st = E3.base_state(); st.update(red=0.0, blush=0.0, mouth='flat')
    if t < COLD_END:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'w', 'w'), ear_dy=-26, sweat=0.9, look=(10, 12), blush=0.3)
    elif t < L[3]:
        st.update(lid=0.0, pupil='normal', brow='annoyed', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-14, sweat=0.5, look=(14, 8))
    elif t < L[4]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-22, sweat=0.7, look=(14, 6))
    elif t < L[6]:                                            # Sharit answered: relief
        st.update(lid=0.2, pupil='normal', brow='normal', mouth=mouth_of(t, 'cat', 'smile_small', 'w'), ear_dy=-6, look=(12, 6), sweat=0.2, blush=0.5)
    elif t < BREAK:                                           # the peak: hope, then the held breath
        relax = t < HOLD[0]
        st.update(lid=0.1 if relax else 0.0, pupil='normal' if relax else 'tiny', brow='normal' if relax else 'up',
                  mouth=mouth_of(t, 'cat', 'smile_small', 'w'), ear_dy=-6 if relax else -22, look=(16, 4), sweat=0.2 if relax else 1.0, blush=0.5)
    else:
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='up' if u < 1.0 else 'sad', mouth='flat', ear_droop=clamp((u - 0.5) / 0.6) * 0.7,
                  look=(16, 10), twitch=(u > 1.0 and int(t * 12) % 2 == 0), sweat=1.0)
    return st

def shoko_state(t, dry=False):
    st = E3.base_state(); st.update(lid=0.45, brow='annoyed', mouth='smile_small', look=(-6, 4), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    if dry: st.update(lid=0.2, brow='normal', look=(-10, -2), mouth='goofy' if v < 0.12 else 'w')
    return st

# ------------------------------------------------------------------ the street in the rain
GX, GY, GF = 620, 1100, 0.80
GS = GF / 0.62
PH = (835, 1150)                         # the phone in his right paw
VP = (720, 1000)                         # vanishing point of the street
TRUCK0 = (905, 968, 0.34)               # the PLANT: parked city truck, orange lights (cx, base y, scale)
def wl(t):                               # water level (world y): rises toward the door
    return lerp(1345, 1225, clamp(t / BREAK))

def build_street():
    img = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 255)); d = ImageDraw.Draw(img)
    for yy in range(0, 1100, 6):
        a = yy / 1100
        d.rectangle([0, S(yy), S(W), S(yy + 6)], fill=(int(lerp(118, 176, a)), int(lerp(130, 188, a)), int(lerp(150, 204, a))))
    rng = random.Random(57)
    for k_ in range(12):                                          # far buildings
        bx = 330 + k_ * 62; bh = rng.randint(220, 520); bc = rng.randint(120, 156)
        d.rectangle([S(bx), S(1010 - bh), S(bx + 58), S(1010)], fill=(bc - 30, bc - 24, bc))
        for wy in range(0, bh - 40, 44):
            if rng.random() < 0.5: d.rectangle([S(bx + 10), S(1010 - bh + 16 + wy), S(bx + 24), S(1010 - bh + 36 + wy)], fill=(236, 216, 150))
    # the road
    for yy in range(1000, H, 6):
        a = (yy - 1000) / (H - 1000)
        d.rectangle([0, S(yy), S(W), S(yy + 6)], fill=(int(lerp(88, 56, a)), int(lerp(96, 62, a)), int(lerp(108, 74, a))))
    poly(d, [(0, 1060), (340, 1000), (420, 1000), (0, 1200)], fill=(150, 150, 156), outline=(90, 90, 98), width=iw(4))          # pavement left
    for k_ in range(6):                                           # lane marks converging to the vanishing point
        y0 = 1060 + k_ * k_ * 24 + k_ * 40; y1 = y0 + 14 + k_ * 12
        xa = lerp(VP[0], 640, (y0 - 1000) / 920); xb = lerp(VP[0], 640, (y1 - 1000) / 920)
        w0 = 6 + k_ * 5
        poly(d, [(xa - w0 / 2, y0), (xa + w0 / 2, y0), (xb + w0 / 2 + 2, y1), (xb - w0 / 2 - 2, y1)], fill=(206, 206, 196))
    # the ginger's building (left): wall, windows, the door
    d.rectangle([S(-20), S(380), S(360), S(1500)], fill=(178, 148, 124), outline=(96, 74, 58), width=iw(8))
    for r_ in range(4):
        for c_ in range(2):
            wx = 30 + c_ * 150; wy = 440 + r_ * 130
            d.rectangle([S(wx), S(wy), S(wx + 100), S(wy + 90)], fill=(80, 100, 130), outline=(96, 74, 58), width=iw(5))
            d.line([S(wx + 50), S(wy), S(wx + 50), S(wy + 90)], fill=(96, 74, 58), width=iw(3))
    d.rectangle([S(110), S(990), S(270), S(1420)], fill=(52, 96, 104), outline=(30, 52, 58), width=iw(8))      # the door
    d.rectangle([S(124), S(1010), S(256), S(1180)], fill=(70, 120, 128))
    E(d, 244, 1230, 9, 9, fill=(236, 210, 90))
    d.rectangle([S(96), S(1420), S(284), S(1448)], fill=(140, 138, 134), outline=(70, 68, 66), width=iw(4))   # the doorstep
    # a street lamp (right)
    d.rectangle([S(1010), S(560), S(1022), S(1500)], fill=(60, 64, 76)); d.rectangle([S(960), S(552), S(1022), S(566)], fill=(60, 64, 76))
    E(d, 965, 570, 24, 12, fill=(255, 240, 190))
    return img

def truck(img, cx, by, s, view='front', t=0.0, beacon=True, lights=0.0):
    """city service truck, front or rear view (bottom-centre cx,by; s = scale). The orange beacon is the plant."""
    d = ImageDraw.Draw(img)
    def X(v): return S(cx + v * s)
    def Y(v): return S(by + v * s)
    if lights > 0 and view == 'front':                                  # headlight beams on the wet road
        glow = Image.new('RGBA', img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        for sx in (-1, 1): gd.polygon([(X(sx * 150), Y(-110)), (X(sx * 250), Y(-110)), (X(sx * 520), Y(60)), (X(sx * 60), Y(60))], fill=(255, 240, 170, int(120 * lights)))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(S(14 * s + 2))))
        d = ImageDraw.Draw(img)
    for sx in (-1, 1):                                                  # wheels
        d.rounded_rectangle([X(sx * 190 - 34), Y(-86), X(sx * 190 + 34), Y(0)], radius=S(14 * s), fill=(24, 24, 30), outline=(8, 8, 10), width=max(2, iw(3 * s)))
    d.rounded_rectangle([X(-215), Y(-310), X(215), Y(-40)], radius=S(26 * s), fill=(238, 240, 246), outline=(40, 44, 56), width=max(2, iw(7 * s)))
    d.rectangle([X(-212), Y(-118), X(212), Y(-66)], fill=(255, 140, 30))                            # orange band
    pts = [(X(-212 + k * 53), Y(-176 + (10 if k % 2 else -10))) for k in range(9)]                  # the city stripe (blue wave)
    d.line(pts, fill=(30, 100, 200), width=max(2, iw(18 * s)), joint='curve')
    if view == 'front':
        d.rounded_rectangle([X(-160), Y(-296), X(160), Y(-206)], radius=S(16 * s), fill=(40, 62, 96), outline=(20, 30, 50), width=max(2, iw(5 * s)))
        d.polygon([(X(-120), Y(-292)), (X(-40), Y(-292)), (X(-90), Y(-210)), (X(-150), Y(-210))], fill=(110, 140, 180))
        for sx in (-1, 1):
            E(d, cx + sx * 150 * s, by - 94 * s, 25 * s, 25 * s, fill=(255, 244, 190) if lights > 0 else (214, 210, 180), outline=(60, 56, 40), width=max(2, int(3 * s)))
        d.rectangle([X(-70), Y(-100), X(70), Y(-72)], fill=(60, 64, 76))
        for k_ in range(4): d.line([X(-60 + k_ * 40), Y(-98), X(-60 + k_ * 40), Y(-74)], fill=(150, 154, 166), width=max(1, iw(2 * s)))
    else:                                                               # rear: doors, red tail lights, a small window
        d.line([X(0), Y(-300), X(0), Y(-120)], fill=(40, 44, 56), width=max(2, iw(5 * s)))
        for sx in (-1, 1): d.rounded_rectangle([X(sx * 190 - 24), Y(-250), X(sx * 190 + 24), Y(-190)], radius=S(8 * s), fill=(214, 40, 48), outline=(90, 12, 16), width=max(2, iw(4 * s)))
        d.rounded_rectangle([X(-60), Y(-290), X(60), Y(-224)], radius=S(12 * s), fill=(70, 90, 120), outline=(30, 40, 60), width=max(2, iw(4 * s)))
    f_ = font(max(12, S(34 * s)), 900)
    d.text((X(0), Y(-92)), 'העירייה · שירות', font=f_, fill=(255, 255, 255), anchor='mm')
    d.rectangle([X(100), Y(-348), X(150), Y(-314)], fill=(80, 86, 100), outline=(30, 34, 44), width=max(1, iw(3 * s)))     # loudspeaker
    poly(d, [(cx + 150 * s, by - 350 * s), (cx + 200 * s, by - 372 * s), (cx + 200 * s, by - 330 * s)], fill=(120, 126, 140), outline=(30, 34, 44), width=max(1, int(3 * s)))
    if beacon:                                                          # the orange beacon (blinks)
        on = int(t * 4.5) % 2 == 0
        glow = Image.new('RGBA', img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        E(gd, cx, by - 330 * s, (80 if on else 40) * s, (50 if on else 26) * s, fill=(255, 150, 20, 190 if on else 90))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(S(10 * s + 1))))
        d = ImageDraw.Draw(img)
        d.pieslice([X(-40), Y(-352), X(40), Y(-300)], 180, 360, fill=(255, 168, 30) if on else (176, 108, 24), outline=(110, 60, 8), width=max(1, iw(3 * s)))
        d.rectangle([X(-46), Y(-322), X(46), Y(-308)], fill=(60, 64, 76))

def bench(img):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([S(330), S(1290), S(940), S(1336)], radius=S(10), fill=(150, 104, 66), outline=(74, 48, 28), width=iw(6))
    d.rounded_rectangle([S(330), S(1180), S(940), S(1222)], radius=S(10), fill=(150, 104, 66), outline=(74, 48, 28), width=iw(6))
    for bx in (370, 880): d.rectangle([S(bx), S(1330), S(bx + 26), S(1480)], fill=(96, 66, 40), outline=(54, 36, 22), width=iw(4))

def water(img, t):
    y0 = wl(t)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    top = [(x, y0 + 7 * math.sin(x * 0.018 + t * 3.2) + 4 * math.sin(x * 0.05 - t * 5)) for x in range(0, W + 41, 40)]
    poly(d, top + [(W, H), (0, H)], fill=(66, 112, 156, 212))
    for k_ in range(9):                                                 # ripple lines + glints
        yy = y0 + 30 + k_ * 46; xo = (t * (40 + 14 * k_) + k_ * 130) % 520
        for xx in range(-1, 3): line(d, [(xx * 520 + xo, yy), (xx * 520 + xo + 150, yy + 3)], (200, 226, 244, 120), 4)
    img.alpha_composite(lay)
    ImageDraw.Draw(img).line([(S(x), S(y)) for x, y in top], fill=(214, 236, 250, 255), width=iw(5))

def ring(img, x, y):
    d = ImageDraw.Draw(img)
    E(d, x, y, 118, 34, fill=(255, 150, 50), outline=(130, 60, 10), width=iw(6))
    E(d, x, y, 66, 17, fill=(84, 130, 170), outline=(130, 60, 10), width=iw(3))
    for k_ in range(6):
        a = k_ * math.pi / 3 + 0.3
        E(d, x + 92 * math.cos(a), y + 24 * math.sin(a), 22, 9, fill=(255, 236, 200))

def shoko_float(img, x, y, st, i, dry=False, umbrella=False, t=0.0):
    f = 0.56
    d = ImageDraw.Draw(img)
    s = f / 0.62
    E(d, x, y - 110, 100 * s, 120 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=5)
    E(d, x, y - 100, 48 * s, 80 * s, fill=SHOKO['CREAM'])
    head(img, st, i, x, y - 270, f, 0.0, SHOKO)
    ring(img, x, y)
    if umbrella:
        d = ImageDraw.Draw(img)
        line(d, [(x - 10, y - 120), (x - 10, y - 440)], (70, 70, 80), 7)
        poly(d, [(x - 190, y - 440), (x + 170, y - 440), (x + 140, y - 520), (x + 60, y - 568), (x - 40, y - 570), (x - 120, y - 530)],
             fill=(220, 50, 60), outline=(100, 14, 20), width=iw(6))
        for k_ in range(1, 4): line(d, [(x - 10 + (k_ - 2) * 5, y - 568), (x - 190 + k_ * 90, y - 440)], (140, 24, 32), 4)

def shoko_x(t):
    if L[2] - 0.9 <= t < L[2] + D[2] + 1.2:
        u = ease_io(clamp((t - (L[2] - 0.9)) / (D[2] + 2.1)))
        return lerp(1230, 180, u)
    if t >= TAG - 0.8:
        u = ease_io(clamp((t - (TAG - 0.8)) / (DUR - TAG + 0.8 + 0.2)))
        return lerp(1250, 420, u)
    return None

def phone_state(t):
    st = story_t(t)
    q = 31
    if st >= L[1] + D[1] * 0.5: q = int(round(lerp(31, 12, clamp((st - (L[1] + D[1] * 0.5)) / (L[2] + D[2] - (L[1] + D[1] * 0.5))))))
    if st >= L[2] + D[2] + 0.1: q = int(round(lerp(12, 3, clamp((st - (L[2] + D[2] + 0.1)) / (L['0b'] - 0.05 - (L[2] + D[2] + 0.1))))))
    if st >= L[3] + 0.2: q = 2
    if st >= L[3] + 0.95: q = 1
    mode = 'queue'
    if t >= L[4] - 0.05: mode = 'call'
    if t >= BREAK + 0.4: mode = 'dead'
    return dict(q=q, mode=mode, talk=(voice_v(t, 'sh') > 0.1), t=t)

def draw_phone(img, ps, frame):
    d = ImageDraw.Draw(img)
    lay = Image.new('RGBA', (S(190), S(330)), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([S(6), S(6), S(184), S(324)], radius=S(26), fill=(24, 26, 32), outline=(120, 124, 140), width=iw(5))
    ld.rounded_rectangle([S(18), S(30), S(172), S(300)], radius=S(14), fill=(244, 247, 252))
    ld.rectangle([S(18), S(30), S(172), S(66)], fill=BLUE)
    ld.text((S(95), S(48)), 'מוקד העירייה', font=font(S(22), 900), fill=WHITE, anchor='mm')
    if ps['mode'] == 'queue':
        ld.text((S(95), S(100)), 'מקומך בתור', font=font(S(24), 800), fill=(60, 70, 100), anchor='mm')
        ld.text((S(95), S(190)), str(ps['q']), font=font(S(120 if ps['q'] < 100 else 90), 900), fill=RED if ps['q'] > 1 else GREEN, anchor='mm')
        ld.text((S(95), S(268)), 'נא להמתין', font=font(S(24), 800), fill=(60, 70, 100), anchor='mm')
    elif ps['mode'] == 'call':
        st_ = SH.base(); st_.update(mouth='talk' if ps['talk'] else 'lazy', lid=0.55, look=(-8, 6), snack=False)
        lay2 = SH.draw(st_, frame).crop((S(110), S(90), S(590), S(560)))
        av = S(120); lay2 = lay2.resize((av, int(lay2.height * av / lay2.width)), Image.LANCZOS).crop((0, 0, av, av)).convert('RGBA')
        bgc = Image.new('RGBA', (av, av), (236, 224, 190, 255)); bgc.alpha_composite(lay2)
        m_ = Image.new('L', (av, av), 0); ImageDraw.Draw(m_).ellipse([0, 0, av - 1, av - 1], fill=255); bgc.putalpha(m_)
        lay.alpha_composite(bgc, dest=(S(95) - av // 2, S(84)))
        ld = ImageDraw.Draw(lay)
        ld.text((S(95), S(228)), 'שרית · מוקד', font=font(S(24), 800), fill=(60, 70, 100), anchor='mm')
        ld.text((S(95), S(270)), 'פתחתי קריאה ✓' if ps['t'] >= GOLDT else '...', font=font(S(22), 900), fill=(30, 130, 60), anchor='mm')
    else:
        ld.text((S(95), S(170)), 'השיחה נותקה', font=font(S(30), 900), fill=RED, anchor='mm')
    lay = lay.rotate(-10, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(lay, dest=(int(S(PH[0]) - lay.width / 2), int(S(PH[1]) - lay.height / 2)))

def ginger_body(img, x, y, st, i, f=GF):
    s = f / 0.62
    d = ImageDraw.Draw(img)
    E(d, x, y, 150 * s, 190 * s, fill=GINGER['FUR'], outline=GINGER['OUT'], width=6)
    E(d, x, y + 30 * s, 72 * s, 124 * s, fill=GINGER['CREAM'])
    head(img, st, i, x, y - 290 * s, f, 0.0)

def arms(img, pose, t):
    d = ImageDraw.Draw(img); s = GS
    sh_r = (GX + 110 * s, GY - 70 * s); sh_l = (GX - 110 * s, GY - 70 * s)
    if pose == 'frozen':
        rp = (GX + 130 * s, GY + 150 * s); lp = (GX - 130 * s, GY + 150 * s)
        capsule(d, sh_r, rp, 34 * s, GINGER['FUR'], GINGER['OUT'], 4); capsule(d, sh_l, lp, 34 * s, GINGER['FUR'], GINGER['OUT'], 4)
        paw(d, rp, GINGER, 0, 0.6 * s); paw(d, lp, GINGER, 0, 0.6 * s)
        return
    lp = (GX - 250 * s + 10 * math.sin(t * 9), GY - 140 * s + 14 * math.sin(t * 7 + 1))      # the free paw waves in the air
    capsule(d, sh_l, lp, 34 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, lp, GINGER, 0, 0.6 * s)
    rp = (PH[0] - 8, PH[1] + 70)
    capsule(d, sh_r, rp, 34 * s, GINGER['FUR'], GINGER['OUT'], 4)

STREET = None
def wet_drips(img, t):
    u = t - BREAK
    if u < 0.55: return
    d = ImageDraw.Draw(img); rng = random.Random(9)
    for k_ in range(9):
        x = GX - 150 + rng.uniform(0, 300); ph = rng.uniform(0, 1)
        y = GY - 290 * GS + 120 + ((t * 0.9 + ph) % 1.0) * 230
        capsule(d, (x, y), (x, y + 26), 7, (190, 220, 240), (120, 160, 190), 2)

def scene(t, i):
    name = shot(t)[0]
    img = STREET.copy()
    bench(img)
    gst = ginger_state(t); ps = phone_state(t)
    pose = 'frozen' if (t >= HOLD[0]) else 'phone'
    ginger_body(img, GX, GY, gst, i, GF)
    arms(img, pose, t)
    if pose != 'frozen': draw_phone(img, ps, int(t * 14))
    # the truck: parked at the end of the street (plant); lights move at the peak; speeds at the break; then drives off (rear view)
    cx, by, sc = TRUCK0
    if t < L[6]: truck(img, cx, by, sc, 'front', t)
    elif t < BREAK - 0.30:
        u = ease_in(clamp((t - L[6]) / (BREAK - 0.30 - L[6])))
        truck(img, lerp(cx, 760, u), lerp(by, 1060, u), lerp(sc, 0.95, u), 'front', t, lights=1.0)
    elif t < BREAK + 0.30:
        u = ease_in(clamp((t - (BREAK - 0.30)) / 0.40))
        truck(img, lerp(760, 640, u), lerp(1060, 1760, u), lerp(0.95, 3.3, u), 'front', t, lights=1.0)
    else:
        u = ease_out(clamp((t - (BREAK + 0.30)) / 1.6))
        truck(img, lerp(560, 890, u), lerp(1230, 1012, u), lerp(1.7, 0.38, u), 'rear', t)
    xs = shoko_x(t)
    if xs is not None:
        dry = t >= TAG - 1.0
        bob = 6 * math.sin(t * 3 + 1)
        shoko_float(img, xs, wl(t) + 6 + bob, shoko_state(t, dry), i, dry, umbrella=dry, t=t)
    if t < BREAK + 0.4 or True: pass
    water(img, t)
    wet_drips(img, t)
    for c_ in (CHK1, CHK2):
        if c_ <= t < c_ + 0.5: E18.burst(img, (PH[0], PH[1]), t - c_, (120, 255, 160), 150, 10, 0.4)
    if GOLDT <= t < GOLDT + 0.5: E18.burst(img, (PH[0], PH[1]), t - GOLDT, (255, 220, 120), 190, 12, 0.45)
    if GOLDT <= t < L[6] + 0.4: E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('מקום 3', 820, CHK1), ('תור', 540, CHK2), ('קריאה', 260, GOLDT)]
def chips(frame, t, y=CHIP_Y):
    if t < max(T0 + 0.2, HOOK_END) or t >= TAG: return
    gold = t >= GOLDT
    d = ImageDraw.Draw(frame)
    for lab, cx, tk in CHIPS:
        ok = t >= tk
        fill = GOLD if gold else ((255, 255, 255) if ok else (40, 42, 52))
        ink = INK if (ok or gold) else (190, 194, 206)
        u = t - tk
        sc = 1 + 0.35 * math.exp(-u * 10) * math.cos(u * 22) if (0 <= u < 0.5 and ok) else 1.0
        w, h = 230 * sc, 62 * sc
        d.rounded_rectangle([cx - w / 2, y - h / 2, cx + w / 2, y + h / 2], radius=h / 2, fill=fill, outline=(10, 10, 12), width=5)
        d.text((cx + 22 * sc, y), lab, font=font(int(34 * sc), 900), fill=ink, anchor='mm')
        bx = cx - w / 2 + 30 * sc
        if ok:
            d.ellipse([bx - 18 * sc, y - 18 * sc, bx + 18 * sc, y + 18 * sc], fill=GREEN if not gold else (30, 130, 60))
            d.line([(bx - 9 * sc, y), (bx - 3 * sc, y + 8 * sc), (bx + 10 * sc, y - 8 * sc)], fill=WHITE, width=int(6 * sc), joint='curve')
        else:
            d.ellipse([bx - 16 * sc, y - 16 * sc, bx + 16 * sc, y + 16 * sc], outline=ink, width=4)

RAIN = [(random.Random(k).uniform(-100, W + 100), random.Random(k + 999).uniform(0, H + 300), random.Random(k + 5).uniform(60, 130),
         random.Random(k + 7).uniform(1500, 2400)) for k in range(150)]
def rain(frame, t):
    lay = Image.new('RGBA', frame.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x, y0, ln, sp in RAIN:
        y = (y0 + sp * t) % (H + 300) - 150
        d.line([(x, y), (x - 0.22 * ln, y + ln)], fill=(214, 228, 242, 120), width=3)
    frame.alpha_composite(lay)

def wall(frame, t):
    u = t - WAVE
    if u < 0 or u > 1.2: return
    if u < 0.16: top = lerp(H + 60, -80, ease_out(u / 0.16))
    elif u < 0.5: top = -80
    else: top = lerp(-80, H + 80, ease_in(clamp((u - 0.5) / 0.7)))
    a = 235 if u < 0.5 else int(235 * (1 - clamp((u - 0.5) / 0.7)) + 20)
    lay = Image.new('RGBA', frame.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pts = [(x, top + 46 * math.sin(x * 0.02 + u * 22) + 22 * math.sin(x * 0.07 - u * 31)) for x in range(-20, W + 61, 30)]
    d.polygon(pts + [(W + 60, H + 100), (-20, H + 100)], fill=(104, 154, 198, a))
    d.line(pts, fill=(246, 252, 255, min(255, a + 10)), width=18, joint='curve')
    rng = random.Random(int(u * 40))
    for _ in range(40):
        x = rng.uniform(0, W); y = top + rng.uniform(-260, 40)
        r = rng.uniform(5, 18); d.ellipse([x - r, y - r, x + r, y + r], fill=(236, 246, 255, 220))
    frame.alpha_composite(lay)

PILL_EP = PILL_Q = PILL_SER = None
def init_all():
    global STREET, PILL_EP, PILL_Q, PILL_SER
    m.init_static(); E3.init_all()
    STREET = build_street()
    PILL_EP = HUD._pill(EP_LABEL, None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill(SERIES_LABEL, None, fill=(255, 255, 255), scale=0.8)

CLOCK_LABEL = ['המים בדלת', 'בעוד']
def clock_state(t):
    name = shot(t)[0]
    st = story_t(t)
    if name == 'rewind': return C.secs_left(st, ZERO), 'run', True
    s = C.secs_left(st, ZERO)
    return s, ('hot' if s <= 5 else 'run'), False

def camera(t):
    name, a, b = shot(t)
    z, cx, cy = 1.0, 540.0, 960.0
    pu = t - a
    if name == 'cold': z, cx, cy = 1.40 + 0.04 * pu, 600, 920          # low wide at water level; the truck's orange light small at the end of the street
    elif name == 'want': z, cx, cy = 1.30 + 0.03 * pu, 650, 1180
    elif name == 'shoko': z, cx, cy = 1.35, lerp(900, 380, ease_io(clamp(pu / (b - a)))), 1200
    elif name == 'climb': z, cx, cy = 1.55 + 0.05 * pu / max(0.5, b - a), 700, 1100          # on his face and the phone
    elif name == 'sharit': z, cx, cy = 1.80, 740, 1060
    elif name == 'screen': z, cx, cy = 1.55, 700, 1060
    elif name == 'peak': z, cx, cy = 1.25 + 0.12 * min(pu / 1.5, 1.0), 700, 1120      # wide enough to keep the truck in frame
    elif name == 'break':
        k = ease_io(clamp(pu / 0.5)); z, cx, cy = lerp(1.35, 1.9, k), 650, 1160
    elif name == 'tag':
        k = ease_io(clamp(pu / 0.75)); z, cx, cy = lerp(1.9, 1.25, k), lerp(650, 640, k), lerp(1160, 1250, k)
    elif name == 'rewind': z, cx, cy = 1.25, 660 + 30 * math.sin(t * 90), 1240
    return z, cx, cy

def draw_frame(i):
    t = i / FPS
    name, a, b = shot(t)
    if name == 'rewind':
        u = (t - a) / (b - a)
        img = scene(lerp(L['0b'] - 0.3, T0 + 0.3, ease_in(u)), i)
    else: img = scene(t, i)
    z, ccx, ccy = camera(t)
    shake = 0.0
    if t < 0.5: shake = 12 * math.exp(-t * 5)
    for s_ in (CHK2, BREAK):
        if 0 <= t - s_ < 0.35: shake = 18 * math.exp(-(t - s_) * 7)
    if L[6] <= t < BREAK: shake = max(shake, 1.5 + 4.0 * (t - L[6]) / (BREAK - L[6]))        # the rumble of the truck
    if shake:
        rng = random.Random(i); ccx += rng.uniform(-shake, shake); ccy += rng.uniform(-shake, shake); z = max(z, 1.03)
    if name == 'cold' and t < COLD_END:                       # Dutch angle on frame 0 (ep56: over the shoulder; ep55: top-down)
        img = img.rotate(-7, resample=Image.BICUBIC, center=(W * K // 2, H * K // 2)); z = max(z, 1.40)
    if z > 1.0005:
        cw, ch = W * K / z, H * K / z
        left = clamp(S(ccx) - cw / 2, 0, W * K - cw); top = clamp(S(ccy) - ch / 2, 0, H * K - ch)
        img = img.crop((int(left), int(top), int(left + cw), int(top + ch)))
    frame = img.resize((W, H), Image.LANCZOS)
    frame.alpha_composite(m.VIG)
    rain(frame, t)
    if t >= BREAK + 0.5:                                       # soaked: a cold blue tint and drops on the lens
        k = clamp((t - BREAK - 0.5) / 0.6)
        frame.alpha_composite(Image.new('RGBA', frame.size, (40, 80, 130, int(46 * k))))
    wall(frame, t)
    if HOLD[0] <= t < BREAK:
        k = clamp((t - HOLD[0]) / 0.15)
        pulse = sum(math.exp(-((t - (HOLD[0] + 0.03 + 0.2 * j)) * 14) ** 2) for j in range(2))
        frame.alpha_composite(Image.new('RGBA', frame.size, (0, 0, 0, int(40 * k + 30 * pulse))))
    if RW[0] <= t < RW[1]: B.rewind_overlay(frame, t)
    for s_ in (L[1], L[3], L[5], L[6], BREAK, TAG):
        if s_ <= t < s_ + 0.06: frame.alpha_composite(Image.new('RGBA', frame.size, (255, 255, 255, int(90 * (1 - (t - s_) / 0.06)))))
    if t >= DUR - 0.2:
        k_ = (t - (DUR - 0.2)) / 0.2
        moved = Image.new('RGBA', frame.size, (0, 0, 0, 255)); moved.paste(frame, (-int(700 * k_ * k_), 0))
        frame = moved.filter(ImageFilter.BoxBlur(int(2 + 26 * k_)))
    caps = [(t0, t1, ln) for t0, t1, ln in TOPCAPS] + [(FOLLOW, DUR, FOLLOW_TXT)]
    for t0, t1, lines in caps:
        if t0 <= t < t1:
            band = frame.crop((0, 0, W, 470)).filter(ImageFilter.GaussianBlur(14))
            mask = Image.new('L', (W, 470), 0); md = ImageDraw.Draw(mask)
            for yy in range(470): md.line([(0, yy), (W, yy)], fill=int(255 * min(1, (470 - yy) / 90)))
            frame.paste(band, (0, 0), mask)
            dk = Image.new('RGBA', (W, 470), (0, 0, 0, 0)); dd = ImageDraw.Draw(dk)
            for yy in range(470): dd.line([(0, yy), (W, yy)], fill=(8, 10, 18, int(150 * min(1, (470 - yy) / 120))))
            frame.alpha_composite(dk, (0, 0))
            col = WHITE if t0 < FOLLOW else (255, 214, 60)
            m.paste_center(frame, m.caption_layer(lines, 86 if t0 < FOLLOW else 76, col), W / 2, 300)
    chips(frame, t)
    for t0, t1, lines, li in SUB_TIMES:
        if t0 <= t < t1:
            col = {'sh': SHARIT_SUB, 'shoko': SHOKO_SUB}.get(SPEAKER[li], WHITE)
            m.paste_center(frame, B.sub_layer(lines, col), W / 2, 1700)
    if t < COLD_END or (T0 <= t < L[2]):
        frame.alpha_composite(PILL_EP, (40, 60))
        frame.alpha_composite(PILL_SER, (40, 60 + PILL_EP.height + 6))
        frame.alpha_composite(PILL_Q, (W - 40 - PILL_Q.width, 60))
    if t < BREAK + 0.5 and t < FOLLOW:
        s, state, scr = clock_state(t)
        if t >= BREAK: s, state = 0, 'zero'
        C.draw(frame, CLOCK_LABEL, s, state, t, scr)
    return frame.convert('RGB')

# ------------------------------------------------------------------ audio: voices + SFX (no music)
SR = m.SR
def build_audio(path):
    n = int(DUR * SR) + SR; voice = np.zeros(n); sfx = np.zeros(n); add = m.add
    rng = np.random.default_rng(57)
    nz = lambda d_: rng.standard_normal(int(d_ * SR))
    tt_ = lambda d_: np.arange(int(d_ * SR)) / SR
    for i0, s0 in OCC:
        y = np.load(os.path.join(VDIR, f'line{i0:03d}.npy')).astype(np.float64)
        add(voice, y, s0, 0.95)
    def whoosh(t0, g=0.06, wl_=0.16): add(sfx, m.bandpass(nz(wl_), 600, 5000) * np.sin(np.pi * tt_(wl_) / wl_) ** 2, t0 - 0.08, g)
    def thud(g=0.9):
        tt = tt_(0.45); freq = 150 * np.exp(-tt * 6) + 42
        return (np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-tt * 9) + m.lowpass(nz(0.45), 420) * np.exp(-tt * 30) * 0.8) * g
    def check(t0, g=0.18, gold=False):
        notes = (659.3, 784.0, 1046.5) + ((1318.5,) if gold else ())
        for k, f in enumerate(notes): add(sfx, m.tone(f, 0.5, harm=((1, 1), (2, 0.3)), decay=6), t0 + k * 0.06, g)
    def heartbeat(t0, g=0.7):
        for dt, gg in ((0.0, 1.0), (0.14, 0.7)):
            tt = tt_(0.18); add(sfx, np.sin(2 * np.pi * np.cumsum(60 * np.exp(-tt * 10) + 38) / SR) * np.exp(-tt * 22), t0 + dt, g * gg)
    def beep(t0, f=1500, g=0.07, d_=0.07): add(sfx, m.tone(f, d_, harm=((1, 1),), decay=20), t0, g)
    add(sfx, thud(0.45), 0.0)
    rl = RW[1] - RW[0]; tr = tt_(rl)
    fr_ = 300 + 1600 * (tr / rl) + 260 * np.sign(np.sin(2 * np.pi * 11 * tr))
    add(sfx, m.bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(fr_) / SR)) * 0.6 + 0.4 * nz(rl), 400, 6000) * np.sin(np.pi * tr / rl), RW[0], 0.16)
    add(sfx, m.bandpass(nz(DUR), 1800, 7500) * 0.5, 0.0, 0.035)                       # the rain, all the way
    add(sfx, m.lowpass(nz(DUR), 500) * 0.5, 0.0, 0.03)                               # water + street rumble
    for t_ in (L[1], L[3], L[4], L[5]): whoosh(t_ + 0.05, 0.07, 0.22)
    qt = [L[1] + D[1] * 0.5 + k * 0.30 for k in range(int((L[2] + D[2] - (L[1] + D[1] * 0.5)) / 0.30))]          # the queue ticks down
    qt += [L[2] + D[2] + 0.1 + k * 0.22 for k in range(int((L['0b'] - L[2] - D[2]) / 0.22))]
    for k, t_ in enumerate(qt): beep(t_, 900 + 20 * k, 0.045, 0.05)
    check(CHK1, 0.15); check(CHK2, 0.16)
    sl = 0.30; add(sfx, m.bandpass(nz(sl), 300, 3500) * np.sin(np.pi * tt_(sl) / sl) * 0.9, L[4] - 0.20, 0.08)     # the call connects
    for k in range(3): beep(L[4] - 0.15 + k * 0.1, 900 + 150 * k, 0.05)
    check(GOLDT, 0.2, True); add(sfx, thud(0.6), GOLDT - 0.02)
    # the truck: engine rumble growing from the peak, a horn, then the wave
    rl2 = BREAK - L[6]; tr2 = tt_(rl2)
    add(sfx, m.lowpass(nz(rl2), 220) * (tr2 / rl2) ** 1.5, L[6], 0.55)
    add(sfx, np.sin(2 * np.pi * (70 + 40 * (tr2 / rl2)) * tr2) * (tr2 / rl2) ** 2, L[6], 0.10)
    hl = BREAK - HOLD[0] + 0.1; add(sfx, np.sin(2 * np.pi * 110 * tt_(hl)) * np.minimum(1, tt_(hl) / 0.3), HOLD[0] - 0.1, 0.05)
    heartbeat(HOLD[0] + 0.02); heartbeat(HOLD[0] + 0.24, 0.5)
    for dt in (0.0, 0.22): add(sfx, m.tone(392, 0.2, harm=((1, 1), (2, 0.6), (3, 0.5)), decay=3), BREAK - 0.38 + dt, 0.13)   # the horn
    add(sfx, thud(0.6), BREAK + 0.02)
    sp = 0.9; add(sfx, m.bandpass(nz(sp), 400, 9000) * np.sin(np.pi * tt_(sp) / sp) ** 1.4, WAVE - 0.02, 0.30)                     # the wall of water
    add(sfx, m.lowpass(nz(0.6), 600) * np.exp(-tt_(0.6) * 4), WAVE + 0.10, 0.25)
    for k, f in enumerate((880, 740, 600, 440)): add(sfx, m.tone(f, 0.22, harm=((1, 1), (2, 0.3)), decay=7), BREAK + 0.34 + k * 0.12, 0.10)
    rl3 = 1.4; tr3 = tt_(rl3)
    add(sfx, m.lowpass(nz(rl3), 260) * np.exp(-tr3 * 1.5), BREAK + 0.5, 0.35)                                                   # the truck drives off
    add(sfx, m.bandpass(nz(0.5), 2500, 7000) * np.sin(np.pi * tt_(0.5) / 0.5) * 0.5, TAG - 0.3, 0.05)                           # the umbrella opens
    out = voice + sfx
    out = out[:int(DUR * SR)]
    wl_ = 0.3; add(out, m.bandpass(nz(wl_), 500, 6000) * np.sin(np.pi * tt_(wl_) / wl_) ** 2 * 0.12, DUR - 0.28)
    out /= np.max(np.abs(out)) / 0.89
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(np.repeat(pcm[:, None], 2, axis=1).tobytes())
    ticks = [BREAK - k for k in range(1, int(BREAK) + 1) if BREAK - k > 0.2]
    C.add_ticks(path, ticks, loud_from=BREAK - 5, final=BREAK)

def _init_worker(): init_all()
def _render(i): return draw_frame(i).tobytes()

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'render'
    if mode == 'times':
        print('DUR', DUR, 'NF', NF, 'COLD_END', COLD_END, 'T0', round(T0, 2))
        print('L', {k: round(v, 2) for k, v in L.items()})
        print('CHK', [round(x, 2) for x in (CHK1, CHK2, GOLDT)], 'HOLD', [round(x, 2) for x in HOLD], 'BREAK', round(BREAK, 2),
              'TAG', round(TAG, 2), 'FOLLOW', round(FOLLOW, 2), 'tail', round(DUR - BREAK, 2), 'clock@T0', C.secs_left(T0, ZERO))
        print('SHOTS', [(n, round(a, 2), round(b, 2)) for n, a, b in SHOTS])
        return
    if mode == 'test':
        init_all()
        times = [float(x) for x in sys.argv[2:]]
        frames = [draw_frame(min(NF - 1, int(round(tm * FPS)))) for tm in times]
        tw, th = W // 3, H // 3; cols = min(6, len(frames)); rows = math.ceil(len(frames) / cols)
        sheet = Image.new('RGB', (tw * cols, th * rows))
        for k, f in enumerate(frames): sheet.paste(f.resize((tw, th), Image.LANCZOS), ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep57_contact.png'))); print('ok'); return
    wav = os.path.join(OUTDIR, f'{OUTNAME}_audio.wav'); build_audio(wav); print('audio ok')
    if mode == 'audio': return
    mp4 = os.path.join(OUTDIR, f'{OUTNAME}.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nfr = int(LIMIT * FPS) if LIMIT else NF
    with Pool(os.cpu_count() or 2, initializer=_init_worker) as pool:
        for k, b in enumerate(pool.imap(_render, range(nfr), chunksize=4)):
            proc.stdin.write(b)
            if k % 150 == 0: print('frame', k, '/', nfr, flush=True)
    proc.stdin.close(); proc.wait(); print('done', mp4, DUR)

if __name__ == '__main__':
    main()
