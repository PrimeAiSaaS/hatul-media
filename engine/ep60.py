#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 60: נמסרה לשכן — Series 2 "שוקו והג׳ינג׳י", season 3 (VOICED). Bible Ep 60 block + §X. No music.
Voices = voice bank 2026-12-07 lines 6000–6007 (Benji = the ginger, Knox = Shoko, Delia = Sharit), voice/ep60_prep.py.
Set: a small post-office branch at closing time, the counter with a pull-down shutter; Shoko in line behind him.
Frame 0: the phone pushed to the lens: "החבילה שלך ממתינה בסניף · תוחזר לשולח מחר".
THE PLANT: the big parcel under Shoko's arm, label turned away (frame 0, again mid-climb) — it is the ginger's.
Climb: ברקוד ✓ תעודה ✓ אשנב ✓ (gold) → twist: Sharit: "החבילה לא פה" → peak: tracking "נמסרה" → break: "נמסרה לשכן",
the shutter comes down → tag: Shoko turns the parcel around: the ginger's name and face. Hook arm A (F16).
  python3 voice/ep60_prep.py ; python3 ep60.py times | beats | test t1 t2 ... | render   -> out/ep60_lashachen.mp4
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
import ep48 as R
import ep49 as Q
import hud as HUD
import clock_overlay as C
from make_video import (W, H, K, FPS, S, iw, E, poly, line, capsule, lerp, clamp,
                        ease_io, ease_out, ease_in, font, WHITE, INK)

def xform(pts, cx, cy, ang, sc=1.0):
    return m.xform([(a * sc, b * sc) for a, b in pts], cx, cy, ang)

def txt(d, xy, s, size, fill, weight=900):
    d.text((S(xy[0]), S(xy[1])), s, font=font(S(size), weight), fill=fill, anchor='mm')

def box(d, x0, y0, x1, y1, fill, outline=None, r=0, w=5):
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(r), fill=fill, outline=outline, width=iw(w) if outline else 0)

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = m.OUTDIR
VDIR = os.path.join(HERE, 'voice', 'ep60', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
TRIM = {7: 0.85}                            # the tag keeps "זאת שלך, אחי?" so the break sits in the last 2.5 s (story_timing)
for _k, _v in TRIM.items():
    META[_k]['env'] = META[_k]['env'][int(_v * FPS):]; META[_k]['dur'] = META[_k]['dur'] - _v
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52)
POST_RED = (178, 40, 44); PARCEL = (196, 148, 92); PARCEL_D = (120, 84, 44); TAPE = (232, 204, 140)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '418'))
OUTNAME = os.environ.get('OUTNAME', 'ep60_lashachen')
GINGER, SHOKO = B.GINGER, B.SHOKO
paw = B.paw
head = R.head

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

# ------------------------------------------------------------------ timeline
COLD_END = round(D[0] + 0.55, 2)            # "החבילה! החבילה שלי הגיעה!" (the phone to the lens)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # "הדואר נסגר בעוד עשר דקות..." the shutter drops a notch
NOTCH = L[1] + 0.7
CHK1 = L[1] + 1.9                           # ברקוד ✓ (beep, the barcode on the screen)
NOTCH2 = L[1] + 2.77                        # the shutter drops another notch
L[2] = L[1] + D[1] + 0.06                   # Shoko: "אני רק שולח מכתב." (the parcel: plant again)
L[3] = L[2] + D[2] + 0.06                   # "ברקוד! תעודה! הכל מוכן!"
SLIP = L[2] + 1.2                           # the parcel slips from under Shoko's arm, he hitches it back up
CHK2 = L[3] + 0.75                          # תעודה ✓
STEP = (L[3] + D[3] - 0.1, L[3] + D[3] + 0.55)
CHK3 = STEP[1] + 0.05; GOLDT = CHK3 + 0.04  # אשנב ✓ gold
SHOW = CHK3 + 0.30                          # insert: barcode + ID up to the window
L[4] = CHK3 + 1.20                          # twist: Sharit: "החבילה לא פה, מותק."
TRACK = L[4] + D[4] + 0.10                  # he refreshes the tracking screen
L[5] = L[4] + D[4] + 0.85                   # peak: "אבל כתוב... נמסרה." (tracking screen)
HOLD = (L[5] + D[5] + 0.02, L[5] + D[5] + 1.15)
L[6] = HOLD[1]                              # "נמסרה לשכן, חמוד."
BREAK = L[6] + 0.60                         # the word "לשכן" lands: the shutter slams
L[7] = L[6] + D[6] - 0.02                   # Shoko: "זאת שלך, אחי?" (5007 trimmed; the parcel turns around)
TAG = L[7] - 0.12
STAMP = TAG - 0.45
FLIP = L[7] + 0.10
DUR = round(L[7] + D[7] + 0.22, 2)
FOLLOW = DUR - 1.2
NF = int(round(DUR * FPS))
OCC = [(k, (0.0 if k == 0 else L[k])) for k in range(8)]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 5: 'cat', 2: 'shoko', 7: 'shoko', 4: 'sh', 6: 'sh'}

SUBS = {
    0: [['החבילה!'], ['החבילה שלי הגיעה!']],
    1: [['הדואר נסגר בעוד עשר דקות.'], ['מחר היא חוזרת לשולח.']],
    2: [['אני רק שולח מכתב.']],
    3: [['ברקוד! תעודה!'], ['הכל מוכן!']],
    4: [['החבילה לא פה, מותק.']],
    5: [['אבל כתוב... נמסרה.']],
    6: [['נמסרה לשכן, חמוד.']],
    7: [['זאת שלך, אחי?']],
}
SUB_TIMES = []
for k_, (li, s0) in enumerate(OCC):
    nxt = OCC[k_ + 1][1] if k_ + 1 < len(OCC) else DUR
    ch = SUBS[li]
    if len(ch) > 1 and len(SEG[li]) < len(ch): ch = [[' '.join(sum(ch, []))]]
    segs = SEG[li]; n = len(ch)
    idx = [round(k * len(segs) / n) for k in range(n)]
    starts = [0.0] + [segs[idx[k]][0] for k in range(1, n)]
    for k, c in enumerate(ch):
        a = s0 + max(0.0, starts[k] - 0.05); b = s0 + (starts[k + 1] - 0.05 if k + 1 < n else D[li] + 0.2)
        b = min(b, nxt - 0.03)
        if s0 == 0.0: b = min(b, COLD_END)
        SUB_TIMES.append((a, b, c, li))

SHOTS = [('close', 0.0, COLD_END), ('rewind', COLD_END, T0), ('wide', T0, L[2]), ('shoko', L[2], L[3]),
         ('hands', L[3], STEP[0]), ('wide', STEP[0], SHOW), ('hands', SHOW, L[4]), ('till', L[4], TRACK), ('screen', TRACK, L[6]),
         ('till', L[6], TAG), ('tag', TAG, DUR + 1)]
HOOK = ['החבילה הגיעה?', '10 דקות עד שהדואר נסגר']
FOLLOW_TXT = ['הפרק הבא: תמונה לרישיון']
HOOK_END = COLD_END + 0.28

def shot(t):
    for name, a, b in SHOTS:
        if a <= t < b: return name, a, b
    return SHOTS[-1]

def story_t(t):
    return L[1] - 0.2 - COLD_END + t if t < COLD_END else t

def voice_v(t, who='cat'):
    for li, s0 in OCC:
        if s0 <= t < s0 + D[li]:
            if SPEAKER[li] != who: return 0.0
            env = META[li]['env']; k = int((t - s0) * FPS)
            return env[k] if k < len(env) else 0.0
    return 0.0

def mouth_of(t, who, rest='flat', loud='w'):
    v = voice_v(t, who)
    if v > 0.32: return loud
    if v > 0.12: return 'smile_small'
    return rest

def ginger_state(t):
    st = E3.base_state(); st.update(red=0.0, blush=0.0, mouth='flat')
    if t < COLD_END:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile', 'w'), ear_dy=-24, look=(0, 16), blush=0.5)
    elif t < L[2]:
        st.update(lid=0.0, pupil='tiny', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-18, look=(22, -12), sweat=0.6)
    elif t < L[4]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile', 'w'), ear_dy=-20, look=(20, 6), blush=0.4)
    elif t < L[5]:
        st.update(lid=0.0, pupil='tiny', brow='up', mouth='flat', ear_dy=-30, look=(20, -14), sweat=0.8)
    elif t < BREAK:
        st.update(lid=0.1, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-8, look=(0, 18), sweat=0.6)
    else:
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='none' if u < 1.0 else 'sad', mouth='flat', ear_droop=clamp((u - 0.3) / 0.8) * 0.7,
                  look=(30, 8) if t >= TAG else (8, -8), twitch=(u > 1.0 and int(t * 12) % 2 == 0), sweat=1.0)
    return st

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.6, brow='annoyed', mouth='smile_small', look=(-14, 6), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    if t >= L[7]: st.update(lid=0.35, brow='none', look=(-20, 2))
    return st

def sharit_st(t):
    st = SH.base(); st.update(mouth='talk' if voice_v(t, 'sh') > 0.12 else 'lazy', lid=0.55, look=(-12, 8), snack=False, finger=True)
    if t >= BREAK: st.update(lid=0.72, look=(0, 16))
    return st

# ------------------------------------------------------------------ props
def mini_ginger(d, x, y, r):
    """the ginger's face as a sticker on the label (readable without words)"""
    fur, out = GINGER['FUR'], GINGER['OUT']
    for sx in (-1, 1):
        poly(d, [(x + sx * r * 0.95, y - r * 0.2), (x + sx * r * 0.75, y - r * 1.25), (x + sx * r * 0.2, y - r * 0.8)], fill=fur, outline=out, width=5)
    E(d, x, y, r, r * 0.86, fill=fur, outline=out, width=5)
    E(d, x, y + r * 0.34, r * 0.55, r * 0.34, fill=GINGER['CREAM'])
    for sx in (-1, 1):
        E(d, x + sx * r * 0.38, y - r * 0.12, r * 0.2, r * 0.25, fill=WHITE, outline=out, width=3)
        E(d, x + sx * r * 0.38, y - r * 0.08, r * 0.09, r * 0.14, fill=(20, 20, 24))
    E(d, x, y + r * 0.2, r * 0.12, r * 0.08, fill=GINGER['PINK'])

def parcel(d, x, y, sc=1.0, ang=0.0, face=False, sx=1.0):
    """the big parcel (center x, y). face=False: the back (tape only, the label turned away). face=True: the label."""
    def P(pts): return xform([(a * sx, b) for a, b in pts], x, y, ang, sc)
    poly(d, P([(-190, -140), (190, -140), (190, 140), (-190, 140)]), fill=PARCEL, outline=PARCEL_D, width=iw(7))
    if not face:
        poly(d, P([(-30, -140), (30, -140), (30, 140), (-30, 140)]), fill=TAPE, outline=PARCEL_D, width=iw(3))
        poly(d, P([(-190, -22), (190, -22), (190, 22), (-190, 22)]), fill=TAPE, outline=PARCEL_D, width=iw(3))
    else:
        poly(d, P([(-165, -115), (165, -115), (165, 115), (-165, 115)]), fill=(252, 250, 244), outline=INK, width=iw(4))
        if abs(sx) > 0.7:
            c = P([(72, 18)])[0]
            mini_ginger(d, c[0], c[1], 62 * sc)
            t1 = P([(0, -80)])[0]; txt(d, t1, 'לכבוד:', 40 * sc, INK)
            t2 = P([(-72, -6)])[0]; txt(d, t2, 'הג׳ינג׳י', 46 * sc, RED)
            for k in range(14):
                a = P([(-140 + k * 9, 46), (-140 + k * 9, 96)])
                line(d, a, INK, 6 if k % 3 == 0 else 3)

def envelope(d, x, y, sc=1.0, ang=0.0):
    poly(d, xform([(-90, -58), (90, -58), (90, 58), (-90, 58)], x, y, ang, sc), fill=(250, 248, 240), outline=(110, 100, 80), width=iw(5))
    line(d, xform([(-90, -58), (0, 8), (90, -58)], x, y, ang, sc), (110, 100, 80), 5)

def barcode(d, x0, y0, w, h):
    rng = random.Random(6); x = x0
    while x < x0 + w:
        bw = rng.choice((5, 8, 13)); box(d, x, y0, x + bw, y0 + h, INK); x += bw + rng.choice((6, 9))

def phone(d, x, y, sc=1.0, ang=0.0, mode='sms'):
    """a phone (center x, y). mode: sms | barcode | track"""
    lay_w, lay_h = 560, 440
    lay = Image.new('RGBA', (S(lay_w + 40), S(lay_h + 40)), (0, 0, 0, 0)); g = ImageDraw.Draw(lay)
    box(g, 20, 20, 20 + lay_w, 20 + lay_h, (20, 20, 26), (90, 90, 100), 56, 6)
    box(g, 40, 40, lay_w, lay_h, (244, 246, 250), None, 40)
    cx = 20 + lay_w / 2
    if mode == 'sms':
        box(g, 40, 40, lay_w, 128, POST_RED, None, 40); txt(g, (cx, 86), 'הדואר', 46, WHITE)
        txt(g, (cx, 182), 'החבילה שלך', 58, INK); txt(g, (cx, 254), 'ממתינה בסניף', 58, INK)
        box(g, 62, 308, lay_w - 22, 412, (255, 228, 224), RED, 24, 5)
        txt(g, (cx, 360), 'תוחזר לשולח מחר', 46, RED)
    elif mode == 'barcode':
        box(g, 40, 40, lay_w, 128, POST_RED, None, 40); txt(g, (cx, 86), 'איסוף חבילה', 46, WHITE)
        barcode(g, 90, 170, 420, 190); txt(g, (cx, 406), 'RR 0642 IL', 40, INK)
    else:
        box(g, 40, 40, lay_w, 128, (44, 52, 70), None, 40); txt(g, (cx, 86), 'מעקב משלוח', 46, WHITE)
        E(g, cx, 210, 58, 58, fill=GREEN); line(g, [(cx - 28, 210), (cx - 8, 232), (cx + 32, 186)], WHITE, 14)
        txt(g, (cx, 342), 'נמסרה', 110, GREEN)
    nw, nh = int(lay.width * sc), int(lay.height * sc)
    lay = lay.resize((nw, nh), Image.LANCZOS)
    if ang: lay = lay.rotate(ang, resample=Image.BICUBIC, expand=True)
    return lay

def put_phone(img, x, y, sc=1.0, ang=0.0, mode='sms'):
    lay = phone(None, x, y, sc, ang, mode)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    layer.paste(lay, (int(S(x) - lay.width / 2), int(S(y) - lay.height / 2)), lay)
    img.alpha_composite(layer)

def id_card(d, x, y, sc=1.0, ang=0.0):
    poly(d, xform([(-150, -95), (150, -95), (150, 95), (-150, 95)], x, y, ang, sc), fill=(196, 222, 246), outline=(40, 70, 130), width=iw(5))
    c = xform([(-82, 14)], x, y, ang, sc)[0]; mini_ginger(d, c[0], c[1], 40 * sc)
    t = xform([(30, -60)], x, y, ang, sc)[0]; txt(d, t, 'תעודת זהות', 34 * sc, (30, 50, 110))
    for k in range(3): line(d, xform([(-10, -10 + k * 34), (125, -10 + k * 34)], x, y, ang, sc), (90, 120, 170), 8)

def shutter(d, y1, x0=360, x1=1100, top=470):
    """the pull-down shutter over the counter window, its bottom edge at y1"""
    if y1 <= top + 4: return
    box(d, x0, top, x1, y1, (150, 154, 164))
    y = top + 18
    while y < y1 - 12:
        line(d, [(x0, y), (x1, y)], (108, 112, 124), 6); y += 36
    box(d, x0, y1 - 24, x1, y1, (84, 88, 100), (40, 42, 50), 0, 4)
    box(d, (x0 + x1) / 2 - 50, y1 - 16, (x0 + x1) / 2 + 50, y1 - 2, (210, 214, 222))

def shutter_y(t):
    if t < NOTCH: return 520
    return lerp(520, 620, ease_out(clamp((t - NOTCH) / 0.18))) + 80 * ease_out(clamp((t - NOTCH2) / 0.18))

# ------------------------------------------------------------------ the post office
def build_office():
    img = Image.new('RGBA', (W * K, H * K), (232, 222, 204, 255)); d = ImageDraw.Draw(img)
    box(d, 0, 0, W, 90, (206, 196, 180))
    for k in range(3): box(d, 80 + k * 340, 26, 330 + k * 340, 56, (255, 250, 236), None, 10)
    box(d, 30, 190, 300, 620, (38, 44, 80), (110, 90, 70), 6, 10)                   # evening window
    line(d, [(165, 190), (165, 620)], (110, 90, 70), 10); E(d, 90, 270, 30, 30, fill=(255, 236, 170))
    box(d, 370, 330, 1050, 450, POST_RED, (100, 20, 24), 16, 6); txt(d, (710, 390), 'הדואר · אשנב 2', 58, WHITE)
    box(d, 360, 470, 1100, 1200, (96, 106, 128), (60, 66, 84), 0, 6)                # behind the window
    for r in range(3):
        for k in range(5):
            box(d, 390 + k * 140, 640 + r * 170, 500 + k * 140, 750 + r * 170, (176, 134, 86) if (k + r) % 3 else (150, 112, 70), (90, 60, 30), 6, 4)
    for k in range(3): box(d, 40, 720 + k * 190, 300, 860 + k * 190, (188, 80, 74) if k % 2 else (206, 98, 90), (110, 40, 36), 8, 5)   # po boxes
    box(d, 0, 1380, W, H, (188, 172, 150))
    for k in range(-3, 12): line(d, [(k * 150, 1380), (k * 150 - 200, 1920)], (168, 152, 132), 4)
    for yy in (1520, 1700): line(d, [(0, yy), (W, yy)], (168, 152, 132), 4)
    return img

def counter(d, x0=640, x1=1100, top=1210):
    box(d, x0, top, x1, top + 46, (122, 84, 52))
    box(d, x0, top + 46, x1, 1640, (164, 118, 76), (90, 60, 34), 0, 5)
    box(d, x0 + 40, top + 100, x1 - 40, top + 150, POST_RED)

GX0, GX1, GFOOT = 560, 720, 1830
SKX, SKFOOT = 230, 1800

def parcel_arm(c, s):
    return (c[0] + 135 * s, c[1] + 10 * s)

def scene_wide(t, i):
    img = OFFICE.copy(); d = ImageDraw.Draw(img)
    shutter(d, shutter_y(t)); counter(d)
    u = ease_io(clamp((t - STEP[0]) / (STEP[1] - STEP[0])))
    gx = lerp(GX0, GX1, u)
    def g_arm(d_, c, s):
        p = (c[0] + 120 * s, c[1] - 130 * s)
        capsule(d_, (c[0] + 80 * s, c[1] - 60 * s), p, 54 * s, GINGER['FUR'], GINGER['OUT'], 4)
        box(d_, p[0] - 56 * s, p[1] - 130 * s, p[0] + 56 * s, p[1] + 20 * s, (244, 246, 250), (20, 20, 26), 20 * s, 8)
        barcode(d_, p[0] - 40 * s, p[1] - 90 * s, 80 * s, 60 * s); paw(d_, p, GINGER, 0, 0.7 * s)
    def s_arm(d_, c, s):
        q = parcel_arm(c, s)
        parcel(d_, q[0], q[1], 0.66 * s, -8)
        capsule(d_, (c[0] + 60 * s, c[1] - 70 * s), (q[0] + 30 * s, q[1] + 50 * s), 56 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        paw(d_, (q[0] + 30 * s, q[1] + 60 * s), SHOKO, 0, 0.75 * s)
        e = (c[0] - 115 * s, c[1] - 40 * s)
        capsule(d_, (c[0] - 80 * s, c[1] - 60 * s), e, 54 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        envelope(d_, e[0], e[1] - 40 * s, 0.7 * s, 12); paw(d_, e, SHOKO, 0, 0.7 * s)
    Q.stand(img, SKX, SKFOOT, SHOKO, shoko_state(t), i, 0.64, 0.0, shades='up', pick=True, wob=3 * math.sin(t * 2.5), arm=s_arm)
    bounce = 18 * abs(math.sin(t * 9)) if (STEP[0] <= t < STEP[1]) else 0
    Q.stand(img, gx, GFOOT - bounce, GINGER, ginger_state(t), i, 0.76, -3 * math.sin(t * 7), arm=g_arm)
    return img

def scene_close(t, i):
    """frame 0: the ginger's face, the phone with the SMS to the lens; Shoko behind with the parcel (label turned away)"""
    img = OFFICE_BLUR.copy(); d = ImageDraw.Draw(img)
    def s_arm(d_, c, s):
        parcel(d_, c[0] - 10 * s, c[1] - 20 * s, 0.78 * s, 7)
        capsule(d_, (c[0] + 110 * s, c[1] - 90 * s), (c[0] + 90 * s, c[1] + 60 * s), 58 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        paw(d_, (c[0] + 70 * s, c[1] + 70 * s), SHOKO, 0, 0.75 * s)
    Q.stand(img, 865, 1600, SHOKO, shoko_state(t), i, 0.56, 4.0, shades='up', pick=True, arm=s_arm)
    Q.stand(img, 390, 2070, GINGER, ginger_state(t), i, 1.12, -8 + 2.5 * math.sin(t * 9))
    push = 1.0 + 0.10 * (1 - ease_out(clamp(t / 0.35))) + 0.015 * math.sin(t * 11)
    put_phone(img, 500, 1555, 1.02 * push, 6 + 1.5 * math.sin(t * 7), 'sms')
    d = ImageDraw.Draw(img)
    for x_, y_ in ((225, 1690), (785, 1650)):
        capsule(d, (x_ + (-90 if x_ < 500 else 90), 1960), (x_, y_), 72, GINGER['FUR'], GINGER['OUT'], 5)
        paw(d, (x_, y_), GINGER, 0, 1.0)
    return img

def scene_shoko(t, i):
    """Shoko close: the envelope up, the big parcel under his arm with the label turned away; the ginger's ear at the edge"""
    img = OFFICE_BLUR.copy()
    def arm(d_, c, s):
        u_ = t - SLIP
        drop = 130 * math.sin(math.pi * u_ / 0.45) if 0 <= u_ < 0.45 else 0
        parcel(d_, c[0] + 150 * s, c[1] - 30 * s + drop * s, 0.82 * s, -10 + 2 * math.sin(t * 4) + drop * 0.14)
        capsule(d_, (c[0] + 70 * s, c[1] - 110 * s), (c[0] + 180 * s, c[1] + 80 * s), 60 * s, SHOKO['FUR'], SHOKO['OUT'], 5)
        paw(d_, (c[0] + 165 * s, c[1] + 95 * s), SHOKO, 0, 0.8 * s)
        lift = 40 * s if voice_v(t, 'shoko') > 0.1 else 0
        e = (c[0] - 150 * s, c[1] - 30 * s - lift)
        capsule(d_, (c[0] - 80 * s, c[1] - 60 * s), e, 58 * s, SHOKO['FUR'], SHOKO['OUT'], 5)
        envelope(d_, e[0], e[1] - 55 * s, 0.9 * s, 10); paw(d_, e, SHOKO, 0, 0.8 * s)
    Q.stand(img, 420, 1960, SHOKO, shoko_state(t), i, 1.0, 2 * math.sin(t * 2), shades='up', pick=True, wob=4 * math.sin(t * 3), arm=arm)
    st = ginger_state(t); st.update(look=(-26, 4), brow='annoyed', sweat=0.8)
    head(img, st, i, 955, 1590, 0.66, -10, GINGER, shades='none', pick=False)
    return img

def scene_hands(t, i):
    """the ginger's two proofs to the lens: the barcode, then the ID card slaps next to it"""
    img = OFFICE_BLUR.copy()
    head(img, ginger_state(t), i, 540, 760, 1.05, 4 * math.sin(t * 6), GINGER, shades='none', pick=False)
    a = ease_out(clamp((t - L[3]) / 0.22))
    put_phone(img, lerp(-250, 320, a), 1330, 0.86, 8, 'barcode')
    d = ImageDraw.Draw(img)
    b = ease_out(clamp((t - CHK2 + 0.18) / 0.18))
    cx_ = lerp(1350, 775, b)
    id_card(d, cx_, 1360, 1.35, -9)
    capsule(d, (60, 1880), (230, 1540), 80, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (230, 1530), GINGER, 0, 1.1)
    capsule(d, (1040, 1880), (cx_ + 70, 1530), 80, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (cx_ + 70, 1515), GINGER, 0, 1.1)
    return img

def sharit_layer(t, i, width):
    lay = SH.draw(sharit_st(t), i).crop((S(60), S(60), S(640), S(640)))
    sc = S(width) / lay.width
    return lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)

def scene_till(t, i):
    """Sharit in the window; after the break the shutter slams half down over her; the ginger's head in the foreground"""
    img = OFFICE.copy()
    lay = sharit_layer(t, i, 700)
    img.alpha_composite(lay, (int(S(370)), int(S(1210) - lay.height)))
    d = ImageDraw.Draw(img)
    if t >= BREAK:
        u = t - BREAK
        y1 = lerp(560, 640, clamp(u / 0.15))
        if t >= STAMP - 0.05: y1 = lerp(640, 790, ease_in(clamp((t - STAMP + 0.05) / 0.16)))
    else:
        y1 = 560
    shutter(d, y1)
    counter(d, 300, 1100, 1210)
    st = ginger_state(t)
    zz = 1.0 + (0.12 * ease_out(clamp((t - BREAK) / 0.5)) if t >= BREAK else 0)
    head(img, st, i, 300, 1470, 0.98 * zz, -6, GINGER, shades='none', pick=False)
    d = ImageDraw.Draw(img)
    if t < BREAK:
        put_phone(img, 850, 1500, 0.5, -8, 'barcode')
    else:
        parcel(d, 910, 1600, 0.62, 10)                                           # Shoko's parcel waits at the edge
        capsule(d, (1150, 1900), (1010, 1690), 70, SHOKO['FUR'], SHOKO['OUT'], 5); paw(d, (1005, 1680), SHOKO, 0, 0.9)
    return img

def scene_screen(t, i):
    """the peak: the tracking screen 'נמסרה' under the ginger's eyes"""
    img = OFFICE_BLUR.copy()
    st = ginger_state(t)
    head(img, st, i, 540, 700, 1.2 + 0.05 * (t - L[5]), 0, GINGER, shades='none', pick=False)
    put_phone(img, 540, 1350, 1.35 + 0.04 * (t - L[5]), 0, 'track')
    d = ImageDraw.Draw(img)
    for x_ in (170, 910):
        capsule(d, (x_, 1960), (x_, 1540), 84, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (x_, 1530), GINGER, 0, 1.15)
    return img

def scene_tag(t, i):
    """the tag: Shoko turns the parcel around: the label, the ginger's name and face. The ginger stares from the side."""
    img = OFFICE_BLUR.copy()
    d = ImageDraw.Draw(img); shutter(d, 700, 420, 1100)
    Q.stand(img, 660, 1680, SHOKO, shoko_state(t), i, 0.92, -3, shades='up', pick=True, wob=4 * math.sin(t * 3))
    head(img, ginger_state(t), i, 190, 700 + 40, 0.66, 10, GINGER, shades='none', pick=False)
    d = ImageDraw.Draw(img)
    u = clamp((t - FLIP) / 0.3)
    face = u >= 0.5
    sx = max(0.06, abs(math.cos(math.pi * u)))
    pop = 1.0 + 0.07 * math.exp(-(t - FLIP - 0.3) * 8) * math.cos((t - FLIP - 0.3) * 24) if u >= 1 else 1.0
    for x_, sg in ((200, -1), (880, 1)):                                        # arms behind the box, paws under its corners
        capsule(d, (660 + sg * 120, 1380), (x_, 1640), 76, SHOKO['FUR'], SHOKO['OUT'], 5)
    parcel(d, 540, 1370, 1.75 * pop, -3, face=face, sx=sx)
    for x_ in (200, 880): paw(d, (x_, 1630), SHOKO, 0, 1.15)
    return img

def scene(t, i):
    name = shot(t)[0]
    fn = {'close': scene_close, 'wide': scene_wide, 'shoko': scene_shoko, 'hands': scene_hands,
          'till': scene_till, 'screen': scene_screen, 'tag': scene_tag}[name]
    img = fn(t, i)
    for c_ in (CHK1, CHK2, CHK3):
        if c_ <= t < c_ + 0.5: E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != CHK3 else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < L[4]: E18.confetti(img, t - GOLDT + 0.3)
    if CHK1 - 0.1 <= t < CHK1 + 0.75 and name == 'wide':                       # the barcode beeps, big on screen
        put_phone(img, 800, 900, 0.62 * (0.8 + 0.2 * ease_out(clamp((t - CHK1 + 0.1) / 0.2))), -6, 'barcode')
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('ברקוד', 820, CHK1), ('תעודה', 540, CHK2), ('אשנב', 260, CHK3)]
def chips(frame, t, y=CHIP_Y):
    if t < max(T0 + 0.2, HOOK_END) or t >= STAMP: return
    gold = GOLDT <= t < BREAK
    d = ImageDraw.Draw(frame)
    for lab, cx, tk in CHIPS:
        ok = t >= tk
        fill = GOLD if gold else ((255, 255, 255) if ok else (40, 42, 52))
        ink = INK if (ok or gold) else (190, 194, 206)
        u = t - tk
        sc = 1 + 0.35 * math.exp(-u * 10) * math.cos(u * 22) if (0 <= u < 0.5 and ok) else 1.0
        w, h = 240 * sc, 62 * sc
        d.rounded_rectangle([cx - w / 2, y - h / 2, cx + w / 2, y + h / 2], radius=h / 2, fill=fill, outline=(10, 10, 12), width=5)
        d.text((cx + 22 * sc, y), lab, font=font(int(34 * sc), 900), fill=ink, anchor='mm')
        bx = cx - w / 2 + 30 * sc
        if ok:
            d.ellipse([bx - 18 * sc, y - 18 * sc, bx + 18 * sc, y + 18 * sc], fill=GREEN)
            d.line([(bx - 9 * sc, y), (bx - 3 * sc, y + 8 * sc), (bx + 10 * sc, y - 8 * sc)], fill=WHITE, width=int(6 * sc), joint='curve')
        else:
            d.ellipse([bx - 16 * sc, y - 16 * sc, bx + 16 * sc, y + 16 * sc], outline=ink, width=4)

def stamp(frame, t):
    if not (STAMP <= t < TAG): return
    u = t - STAMP
    sc = 1.0 + 1.4 * math.exp(-u * 16)
    lay = Image.new('RGBA', (760, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, 750, 190], radius=26, fill=(255, 255, 255, 225), outline=(220, 30, 40, 245), width=14)
    d.text((380, 100), 'נמסרה לשכן', font=font(112, 900), fill=(220, 30, 40, 255), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 330)

CLOCK0 = 10 * 60 - 4                       # time left until closing at story time T0
def clock(frame, t):
    s = max(0, CLOCK0 - int(math.floor(story_t(t) - T0)))
    C.draw(frame, ['הסניף נסגר', 'בעוד'], s, 'run', t, scramble=shot(t)[0] == 'rewind')

OFFICE = OFFICE_BLUR = PILL_EP = PILL_Q = PILL_SER = None
def init_all():
    global OFFICE, OFFICE_BLUR, PILL_EP, PILL_Q, PILL_SER
    B.init_all()
    OFFICE = build_office()
    OFFICE_BLUR = OFFICE.filter(ImageFilter.GaussianBlur(S(9)))
    PILL_EP = HUD._pill('פרק 60', None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill('שוקו והג׳ינג׳י', None, fill=(255, 255, 255), scale=0.8)

def camera(t):
    name, a, b = shot(t)
    pu = t - a
    z, cx, cy = 1.0, 540.0, 960.0
    if name == 'close':
        z, cx, cy = 1.0 + 0.025 * t, 540, 1100
        if t < 0.3: z = 1.18 - 0.17 * ease_out(t / 0.3)
    elif name == 'wide': z, cx, cy = 1.05 + 0.025 * pu, 560, 1200
    elif name == 'shoko': z, cx, cy = 1.0 + 0.03 * pu, 540, 1150
    elif name == 'hands': z, cx, cy = 1.02 + 0.035 * pu, 540, 1100
    elif name == 'till': z, cx, cy = (1.02 + 0.03 * pu, 560, 1080) if a < BREAK else (1.0 + 0.06 * ease_out(clamp(pu / 1.2)), 480, 1100)
    elif name == 'screen': z, cx, cy = 1.0 + 0.04 * pu, 540, 1100
    elif name == 'tag': z, cx, cy = 1.0 + 0.025 * pu, 540, 1150
    elif name == 'rewind': z, cx, cy = 1.10, 560 + 30 * math.sin(t * 90), 1150
    return z, cx, cy

def draw_frame(i):
    t = i / FPS
    name, a, b = shot(t)
    if name == 'rewind':
        u = (t - a) / (b - a)
        img = scene_wide(lerp(L[2] - 0.1, T0 + 0.1, ease_in(u)), i)
    else: img = scene(t, i)
    z, ccx, ccy = camera(t)
    shake = 0.0
    if t < 0.5: shake = 12 * math.exp(-t * 5)
    for s_ in (NOTCH, NOTCH2, SLIP + 0.3, GOLDT, BREAK, STAMP, FLIP + 0.28):
        if 0 <= t - s_ < 0.35: shake = 16 * math.exp(-(t - s_) * 7)
    if shake:
        rng = random.Random(i); ccx += rng.uniform(-shake, shake); ccy += rng.uniform(-shake, shake); z = max(z, 1.03)
    if z > 1.0005:
        cw, ch = W * K / z, H * K / z
        left = clamp(S(ccx) - cw / 2, 0, W * K - cw); top = clamp(S(ccy) - ch / 2, 0, H * K - ch)
        img = img.crop((int(left), int(top), int(left + cw), int(top + ch)))
    frame = img.resize((W, H), Image.LANCZOS)
    frame.alpha_composite(m.VIG)
    if HOLD[0] <= t < BREAK:
        k = clamp((t - HOLD[0]) / 0.15)
        pulse = sum(math.exp(-((t - (HOLD[0] + 0.05 + 0.24 * j)) * 14) ** 2) for j in range(2))
        frame.alpha_composite(Image.new('RGBA', frame.size, (0, 0, 0, int(50 * k + 30 * pulse))))
    if BREAK <= t < BREAK + 0.5 and int(t * 10) % 2 == 0:
        frame.alpha_composite(Image.new('RGBA', frame.size, (200, 0, 0, 40)))
    if RW[0] <= t < RW[1]: B.rewind_overlay(frame, t)
    for s_ in (L[2], L[3], SHOW, L[4], TRACK, L[6], TAG):
        if s_ <= t < s_ + 0.06: frame.alpha_composite(Image.new('RGBA', frame.size, (255, 255, 255, int(90 * (1 - (t - s_) / 0.06)))))
    if t >= DUR - 0.25:
        k_ = (t - (DUR - 0.25)) / 0.25
        moved = Image.new('RGBA', frame.size, (0, 0, 0, 255)); moved.paste(frame, (-int(700 * k_ * k_), 0))
        frame = moved.filter(ImageFilter.BoxBlur(int(2 + 26 * k_)))
    for t0, t1, lines in ((0.0, HOOK_END, HOOK), (FOLLOW, DUR, FOLLOW_TXT)):
        if t0 <= t < t1:
            band = frame.crop((0, 0, W, 470)).filter(ImageFilter.GaussianBlur(14))
            mask = Image.new('L', (W, 470), 0); md = ImageDraw.Draw(mask)
            for yy in range(470): md.line([(0, yy), (W, yy)], fill=int(255 * min(1, (470 - yy) / 90)))
            frame.paste(band, (0, 0), mask)
            dk = Image.new('RGBA', (W, 470), (0, 0, 0, 0)); dd = ImageDraw.Draw(dk)
            for yy in range(470): dd.line([(0, yy), (W, yy)], fill=(8, 10, 18, int(150 * min(1, (470 - yy) / 120))))
            frame.alpha_composite(dk, (0, 0))
            col = WHITE if t0 < FOLLOW else (255, 214, 60)
            m.paste_center(frame, m.caption_layer(lines, 74 if t0 < FOLLOW else 72, col), W / 2, 300)
    chips(frame, t); stamp(frame, t)
    for t0, t1, lines, li in SUB_TIMES:
        if t0 <= t < t1:
            col = {'sh': SHARIT_SUB, 'shoko': SHOKO_SUB}.get(SPEAKER[li], WHITE)
            yy = {'close': 1850, 'wide': 1650, 'shoko': 1830, 'hands': 1790, 'till': 1810, 'screen': 1800, 'tag': 1790}.get(name, 1650)
            m.paste_center(frame, B.sub_layer(lines, col), W / 2, yy)
    if t < COLD_END or (T0 <= t < L[2]):
        frame.alpha_composite(PILL_EP, (40, 60))
        frame.alpha_composite(PILL_SER, (40, 60 + PILL_EP.height + 6))
        frame.alpha_composite(PILL_Q, (W - 40 - PILL_Q.width, 60))
    if t < BREAK + 1.2 and t < FOLLOW: clock(frame, t)
    return frame.convert('RGB')

# ------------------------------------------------------------------ audio: voices + SFX (no music)
SR = m.SR
def build_audio(path):
    n = int(DUR * SR) + SR; voice = np.zeros(n); sfx = np.zeros(n); add = m.add
    rng = np.random.default_rng(60)
    nz = lambda d_: rng.standard_normal(int(d_ * SR))
    tt_ = lambda d_: np.arange(int(d_ * SR)) / SR
    for i0, s0 in OCC:
        y = np.load(os.path.join(VDIR, f'line{i0:03d}.npy')).astype(np.float64)
        if i0 in TRIM: y = y[int(TRIM[i0] * SR):]
        add(voice, y, s0, 0.95)
    def whoosh(t0, g=0.06, wl=0.16): add(sfx, m.bandpass(nz(wl), 600, 5000) * np.sin(np.pi * tt_(wl) / wl) ** 2, t0 - 0.08, g)
    def thud(g=0.9):
        tt = tt_(0.45); freq = 150 * np.exp(-tt * 6) + 42
        return (np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-tt * 9) + m.lowpass(nz(0.45), 420) * np.exp(-tt * 30) * 0.8) * g
    def check(t0, g=0.18, gold=False):
        notes = (659.3, 784.0, 1046.5) + ((1318.5,) if gold else ())
        for k, f in enumerate(notes): add(sfx, m.tone(f, 0.5, harm=((1, 1), (2, 0.3)), decay=6), t0 + k * 0.06, g)
    def heartbeat(t0, g=0.7):
        for dt, gg in ((0.0, 1.0), (0.14, 0.7)):
            tt = tt_(0.18); add(sfx, np.sin(2 * np.pi * np.cumsum(60 * np.exp(-tt * 10) + 38) / SR) * np.exp(-tt * 22), t0 + dt, g * gg)
    def rattle(t0, dur, g=0.2):
        tt = tt_(dur); am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 34 * tt))
        add(sfx, m.bandpass(nz(dur), 700, 3800) * am * np.exp(-tt * 2.0 / dur), t0, g)
    add(sfx, thud(0.45), 0.0)
    for k, f in enumerate((1318.5, 1760.0)): add(sfx, m.tone(f, 0.25, harm=((1, 1),), decay=8), 0.02 + k * 0.1, 0.13)   # the SMS ping
    rl = RW[1] - RW[0]; tr = tt_(rl)
    fr_ = 300 + 1600 * (tr / rl) + 260 * np.sign(np.sin(2 * np.pi * 11 * tr))
    add(sfx, m.bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(fr_) / SR)) * 0.6 + 0.4 * nz(rl), 400, 6000) * np.sin(np.pi * tr / rl), RW[0], 0.16)
    add(sfx, m.bandpass(nz(DUR), 200, 1500) * 0.4, 0.0, 0.015)
    for t_ in (L[2], L[3], SHOW, L[4], TRACK, L[6], TAG): whoosh(t_ + 0.05, 0.07, 0.22)
    rattle(NOTCH, 0.3, 0.22); add(sfx, thud(0.45), NOTCH + 0.16)
    rattle(NOTCH2, 0.3, 0.2); add(sfx, thud(0.4), NOTCH2 + 0.16)
    whoosh(SLIP + 0.1, 0.08, 0.2); add(sfx, thud(0.35), SLIP + 0.36)
    add(sfx, m.tone(1760.0, 0.12, harm=((1, 1),), decay=3), CHK1 - 0.06, 0.17)        # barcode beep
    add(sfx, thud(0.35), CHK2 - 0.04)                                                  # the ID card slaps
    for k in range(3): add(sfx, thud(0.18), STEP[0] + 0.05 + k * 0.2)                   # steps to the counter
    check(CHK1, 0.15); check(CHK2, 0.16); check(CHK3, 0.2, True)
    heartbeat(HOLD[0] + 0.04); heartbeat(HOLD[0] + 0.28, 0.5)
    rattle(BREAK, 0.18, 0.25); add(sfx, thud(0.6), BREAK + 0.02)
    rattle(STAMP - 0.05, 0.2, 0.3); add(sfx, thud(0.8), STAMP + 0.08)
    whoosh(FLIP + 0.1, 0.1, 0.3); add(sfx, thud(0.55), FLIP + 0.28)
    add(sfx, m.tone(82.4, 1.0, harm=((1, 1), (2, 0.6), (3, 0.4), (4, 0.2)), decay=2.2), FLIP + 0.3, 0.08)
    out = voice + sfx
    out = out[:int(DUR * SR)]
    wl_ = 0.3; add(out, m.bandpass(nz(wl_), 500, 6000) * np.sin(np.pi * tt_(wl_) / wl_) ** 2 * 0.12, DUR - 0.28)
    out /= np.max(np.abs(out)) / 0.89
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(np.repeat(pcm[:, None], 2, axis=1).tobytes())
    ticks = [tq for tq in np.arange(math.ceil(T0), BREAK, 1.0)] + [tq for tq in np.arange(0.5, COLD_END, 1.0)]
    C.add_ticks(path, sorted(ticks), loud_from=BREAK - 4.0, final=BREAK + 0.06)

def beats():
    r = lambda x: round(float(x), 2)
    return dict(dur=DUR, want_on_screen=0.0, wins=[r(CHK1), r(CHK2), r(CHK3)],
                beats=[0.0, 0.3, r(COLD_END), r(L[1]), r(NOTCH), r(CHK1), r(NOTCH2), r(SLIP), r(L[2]), r(L[3]), r(CHK2), r(STEP[0]), r(CHK3),
                       r(SHOW), r(L[4]), r(TRACK), r(L[5]), r(HOLD[0]), r(BREAK), r(STAMP), r(TAG), r(FLIP), r(FOLLOW)],
                plant=[0.0, r(L[2])], peak=r(L[5]), **{'break': r(BREAK)})

def _init_worker(): init_all()
def _render(i): return draw_frame(i).tobytes()

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'render'
    if mode == 'times':
        print('DUR', DUR, 'NF', NF, 'COLD_END', COLD_END, 'T0', round(T0, 2))
        print('L', {k: round(v, 2) for k, v in L.items()})
        print('NOTCH', round(NOTCH, 2), 'CHK', [round(x, 2) for x in (CHK1, CHK2, CHK3)], 'BREAK', round(BREAK, 2), 'STAMP', round(STAMP, 2),
              'TAG', round(TAG, 2), 'FLIP', round(FLIP, 2), 'FOLLOW', round(FOLLOW, 2))
        return
    if mode == 'beats':
        json.dump(beats(), sys.stdout); return
    if mode == 'test':
        init_all()
        times = [float(x) for x in sys.argv[2:]]
        frames = [draw_frame(min(NF - 1, int(round(tm * FPS)))) for tm in times]
        tw, th = W // 3, H // 3; cols = min(5, len(frames)); rows = math.ceil(len(frames) / cols)
        sheet = Image.new('RGB', (tw * cols, th * rows))
        for k, f in enumerate(frames): sheet.paste(f.resize((tw, th), Image.LANCZOS), ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep60_contact.png'))); print('ok'); return
    wav = os.path.join(OUTDIR, f'{OUTNAME}_audio.wav'); build_audio(wav); print('audio ok')
    if mode == 'audio': return
    mp4 = os.path.join(OUTDIR, f'{OUTNAME}.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(os.cpu_count() or 2, initializer=_init_worker) as pool:
        for k, b in enumerate(pool.imap(_render, range(NF), chunksize=4)):
            proc.stdin.write(b)
            if k % 150 == 0: print('frame', k, '/', NF, flush=True)
    proc.stdin.close(); proc.wait(); print('done', mp4, DUR)

if __name__ == '__main__':
    main()
