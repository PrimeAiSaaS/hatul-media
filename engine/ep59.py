#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 59: כרטיס מתנה — Series 2 "שוקו והג׳ינג׳י", season 3 (VOICED, built 20.12 in the project chat; Gabi asked
to see it BEFORE it is scheduled for 24.12). Bible Ep 59 block + §X. No music.
Voices = voice bank 2026-12-07 lines 5900–5907 (Benji = the ginger, Knox = Shoko, Delia = Sharit), voice/ep59_prep.py.
Set: a generic home-goods store ("החנות") at night, the checkout; a big shiny toaster; Shoko behind him in line with cash.
Frame 0: the ginger holds the work gift card up to the lens like a trophy, the toaster box under his arm.
THE PLANT: the small print on the card "בסניפים המשתתפים" (frame 0) and the sign by the till, half hidden by a plant.
Want: spend the 300 ₪ work gift card before it expires tonight. Clock 'הכרטיס פג / בעוד' (real seconds).
Climb: מוצר ✓ → תור ✓ → twist: the cashier is Sharit ("שרית?! גם בחנות?!") → סריקה ✓ gold; peak "טוסטר... משלי... סוף סוף.",
heartbeat; break (wrong_one_wins): the till beeps red, "לא מכבדים פה, חמוד."; frozen face, the sign revealed behind the plant.
Tag ≤ 0.5 s after the red stamp: Shoko puts cash on the counter and takes the same toaster: "טוסטר אחד. במזומן."
Hook: experiment arm B (F14): "מי שקיבל כרטיס מתנה מהעבודה:".
  python3 voice/ep59_prep.py ; python3 ep59.py times | test t1 t2 ... | render   -> out/ep59_matana.mp4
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

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = m.OUTDIR
VDIR = os.path.join(HERE, 'voice', 'ep59', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
TRIM = {7: 1.55}                            # the tag keeps only "במזומן." so the break sits in the last 2.5 s (story_timing)
for _k, _v in TRIM.items():
    META[_k]['env'] = META[_k]['env'][int(_v * FPS):]; META[_k]['dur'] = META[_k]['dur'] - _v
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52); BLUE = (30, 90, 170); PURPLE = (120, 60, 170)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '429'))
EP_LABEL = 'פרק 59'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep59_matana')
LIMIT = float(os.environ.get('LIMIT', '0'))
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
def ss(i, k):
    s = SEG[i]
    return s[k][0] if k < len(s) else D[i] * (k / max(1, len(s)))

# ------------------------------------------------------------------ timeline
COLD_END = round(D[0] + 0.30, 2)            # cold open = 5900 "שלוש מאות שקל! מתנה מהעבודה!" (the card to the lens)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # wide (the line at the till): "כרטיס המתנה פג הלילה. אני לוקח טוסטר."
PUNCH = L[1] + 0.95                         # cut: punch-in on the ginger and the card
CHK1 = L[1] + ss(1, 1) + 0.05               # מוצר ✓ (he lifts the toaster box on "אני לוקח טוסטר")
L[2] = L[1] + D[1] + 0.06                   # Shoko behind him, cash in paw: "אני משלם במזומן."
RECEIPT = L[2] + 1.15                       # cut: the till prints, the customer ahead takes his bag
CHK2 = RECEIPT + 1.20                       # תור ✓ ("הבא בתור", he steps up)
STEP = (CHK2 - 0.15, CHK2 + 0.35)
L[3] = CHK2 + 0.60                          # twist (till shot): "שרית?! גם בחנות?!"
L[4] = L[3] + D[3] + 0.06                   # Sharit: "כרטיס מתנה מהעבודה? איזה יופי, מותק."
CHK3 = L[4] + D[4] - 0.55; GOLDT = CHK3 + 0.04   # סריקה ✓ gold (she scans the toaster: beep)
CARD = L[4] + D[4] + 0.06                   # counter close: his card slides onto the reader
L[5] = CARD + 1.00                          # peak: "טוסטר... משלי... סוף סוף."
HOLD = (L[5] + D[5] + 0.02, L[5] + D[5] + 0.95)
BREAK = HOLD[1]                             # the card on the reader: the till beeps red
L[6] = BREAK + 0.15                         # Sharit: "לא מכבדים פה, חמוד."
BWIDE = BREAK + 0.70                        # till shot: his frozen face, the sign behind the plant revealed
TAG = BREAK + 1.38                          # Shoko's cash on the counter, he takes the toaster
STAMP = TAG - 0.45
L[7] = TAG + 0.10                           # "במזומן." (5907 trimmed to its last word)
DUR = round(L[7] + D[7] + 0.12, 2)
FOLLOW = DUR - 1.2
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(k, (0.0 if k == 0 else L[k])) for k in range(8)]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 5: 'cat', 2: 'shoko', 7: 'shoko', 4: 'sh', 6: 'sh'}

SUBS = {
    0: [['שלוש מאות שקל!'], ['מתנה מהעבודה!']],
    1: [['כרטיס המתנה פג הלילה.'], ['אני לוקח טוסטר.']],
    2: [['אני משלם במזומן.']],
    3: [['שרית?!'], ['גם בחנות?!']],
    4: [['כרטיס מתנה מהעבודה?'], ['איזה יופי, מותק.']],
    5: [['טוסטר... משלי...'], ['סוף סוף.']],
    6: [['לא מכבדים פה, חמוד.']],
    7: [['במזומן.']],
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
        if li == 5: b = min(b, HOLD[0] + 0.05)
        SUB_TIMES.append((a, b, c, li))

SHOTS = [('close', 0.0, COLD_END), ('rewind', COLD_END, T0), ('wide', T0, RECEIPT), ('tillc', RECEIPT, CHK2), ('wide', CHK2, L[3]),
         ('till', L[3], CARD), ('counter', CARD, BWIDE), ('till', BWIDE, TAG), ('counter', TAG, DUR + 1)]
HOOK = ['מי שקיבל כרטיס מתנה', 'מהעבודה:']
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['הפרק הבא: נמסרה לשכן']

def shot(t):
    for name, a, b in SHOTS:
        if a <= t < b: return name, a, b
    return SHOTS[-1]

def story_t(t):
    return L[1] - 0.2 - COLD_END + t if t < COLD_END else t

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
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile', 'w'), ear_dy=-24, look=(0, 10), blush=0.5)
    elif t < L[3]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile_small', 'w'), ear_dy=-16, look=(24, 0), blush=0.3)
    elif t < L[4]:
        st.update(lid=0.0, pupil='tiny', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-30, look=(30, -10), sweat=0.6)
    elif t < BREAK:
        st.update(lid=0.1, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile', 'smile'), ear_dy=-14, look=(30, 0), blush=0.7)
    else:
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='none' if u < 1.0 else 'sad', mouth='flat', ear_droop=clamp((u - 0.3) / 0.8) * 0.7,
                  look=(30, 10), twitch=(u > 1.0 and int(t * 12) % 2 == 0), sweat=1.0)
    return st

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.6, brow='annoyed', mouth='smile_small', look=(-14, 6), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    return st

def sharit_st(t):
    st = SH.base(); st.update(mouth='talk' if voice_v(t, 'sh') > 0.12 else 'lazy', lid=0.55, look=(-12, 8), snack=False, finger=True)
    if t >= BREAK: st.update(lid=0.72, look=(0, 16))
    return st

# ------------------------------------------------------------------ props
def gift_card(d, c, sc=1.0, ang=0.0):
    """the work gift card: purple, '300 ₪', and THE PLANT in small print: 'בסניפים המשתתפים'"""
    x, y = c
    poly(d, xform([(-170, -105), (170, -105), (170, 105), (-170, 105)], x, y, ang, sc), fill=PURPLE, outline=(50, 20, 80), width=iw(5))
    poly(d, xform([(-170, 30), (170, 30), (170, 105), (-170, 105)], x, y, ang, sc), fill=(250, 246, 236))
    tx, ty = xform([(40, -70)], x, y, ang, sc)[0]
    d.text((S(tx), S(ty)), 'כרטיס מתנה', font=font(S(34 * sc), 900), fill=(255, 220, 120), anchor='mm')
    tx, ty = xform([(-10, -18)], x, y, ang, sc)[0]
    d.text((S(tx), S(ty)), '300 ₪', font=font(S(72 * sc), 900), fill=WHITE, anchor='mm')
    E(d, *xform([(-128, -66)], x, y, ang, sc)[0], 22 * sc, 22 * sc, fill=(255, 210, 60), outline=(150, 100, 10), width=3)
    tx, ty = xform([(0, 54)], x, y, ang, sc)[0]
    d.text((S(tx), S(ty)), 'מתנה מהעבודה · בתוקף עד הלילה', font=font(S(20 * sc), 800), fill=INK, anchor='mm')
    tx, ty = xform([(0, 84)], x, y, ang, sc)[0]
    d.text((S(tx), S(ty)), '* בסניפים המשתתפים', font=font(S(22 * sc), 900), fill=RED, anchor='mm')

def toaster(d, x, y, sc=1.0):
    d.rounded_rectangle([S(x - 120 * sc), S(y - 130 * sc), S(x + 120 * sc), S(y)], radius=S(40 * sc), fill=(206, 212, 222), outline=(90, 96, 110), width=iw(5))
    d.rounded_rectangle([S(x - 100 * sc), S(y - 110 * sc), S(x - 40 * sc), S(y - 20 * sc)], radius=S(20 * sc), fill=(246, 250, 255))
    for sx in (-50, 30): d.rounded_rectangle([S(x + sx * sc), S(y - 140 * sc), S(x + (sx + 40) * sc), S(y - 124 * sc)], radius=S(6), fill=(40, 40, 46))
    d.rounded_rectangle([S(x + 100 * sc), S(y - 90 * sc), S(x + 130 * sc), S(y - 60 * sc)], radius=S(6), fill=(40, 40, 46))

def toaster_box(d, x, y, sc=1.0, ang=0.0):
    """the toaster's box (center x, y)"""
    poly(d, xform([(-150, -120), (150, -120), (150, 120), (-150, 120)], x, y, ang, sc), fill=(250, 140, 40), outline=(120, 60, 10), width=iw(5))
    poly(d, xform([(-130, -100), (130, -100), (130, 50), (-130, 50)], x, y, ang, sc), fill=(255, 246, 230))
    cx, cy = xform([(0, 30)], x, y, ang, sc)[0]
    toaster(d, cx, cy, 0.8 * sc)
    tx, ty = xform([(0, 86)], x, y, ang, sc)[0]
    d.text((S(tx), S(ty)), 'טוסטר', font=font(S(46 * sc), 900), fill=WHITE, anchor='mm')

def cash(d, c, sc=1.0, ang=0.0, n=3):
    x, y = c
    for k in range(n):
        off = (k - n / 2) * 14
        poly(d, xform([(-110 + off, -55 + off * 0.4), (110 + off, -55 + off * 0.4), (110 + off, 55 + off * 0.4), (-110 + off, 55 + off * 0.4)], x, y, ang + k * 4, sc),
             fill=(150, 200, 120), outline=(50, 90, 40), width=iw(4))
    cx, cy = xform([(0, 0)], x, y, ang + (n - 1) * 4, sc)[0]
    E(d, cx, cy, 30 * sc, 30 * sc, outline=(50, 90, 40), width=iw(4))
    d.text((S(cx), S(cy)), '100', font=font(S(26 * sc), 900), fill=(40, 80, 30), anchor='mm')

def till(d, x, y, sc=1.0, state='idle', t=0.0):
    """the register on the counter (base center x, y); its screen faces the camera"""
    d.rounded_rectangle([S(x - 130 * sc), S(y - 90 * sc), S(x + 130 * sc), S(y)], radius=S(14 * sc), fill=(60, 62, 72), outline=(20, 20, 24), width=iw(5))
    d.rectangle([S(x - 16 * sc), S(y - 190 * sc), S(x + 16 * sc), S(y - 90 * sc)], fill=(90, 92, 102))
    bg = {'idle': (30, 40, 60), 'ok': (30, 130, 70), 'wait': (30, 40, 60), 'red': (200, 30, 40)}[state]
    if state == 'red' and int(t * 8) % 2: bg = (110, 16, 22)
    d.rounded_rectangle([S(x - 150 * sc), S(y - 330 * sc), S(x + 150 * sc), S(y - 180 * sc)], radius=S(14 * sc), fill=bg, outline=(20, 20, 24), width=iw(6))
    txt = {'idle': 'הבא בתור', 'ok': '300 ₪ אושר', 'wait': 'מעבד...', 'red': 'לא מכבדים'}[state]
    d.text((S(x), S(y - 255 * sc)), txt, font=font(S(50 * sc), 900), fill=WHITE, anchor='mm')
    for k in range(4): d.rounded_rectangle([S(x - 100 * sc + k * 52 * sc), S(y - 66 * sc), S(x - 64 * sc + k * 52 * sc), S(y - 30 * sc)], radius=S(5), fill=(170, 174, 186))

def plant(d, x, y, sc=1.0, open_=0.0):
    """a potted plant (pot base center x, y); open_ = 1 pushes the leaves aside (the reveal)"""
    d.rounded_rectangle([S(x - 70 * sc), S(y - 120 * sc), S(x + 70 * sc), S(y)], radius=S(14 * sc), fill=(190, 100, 60), outline=(100, 50, 20), width=iw(5))
    for k, a in enumerate((-60, -30, 0, 25, 55, 80, -85)):
        aa = math.radians(a * (1 + 0.5 * open_) - 90)
        ln = (230 + 30 * (k % 3)) * sc
        tip = (x + math.cos(aa) * ln, y - 110 * sc + math.sin(aa) * ln)
        mid = (x + math.cos(aa) * ln * 0.5 - 20 * sc, y - 110 * sc + math.sin(aa) * ln * 0.5)
        capsule(d, (x, y - 110 * sc), tip, 52 * sc, (60, 150, 70), (20, 80, 30), 4)
        E(d, mid[0] + 20 * sc, mid[1], 6 * sc, 6 * sc, fill=(30, 100, 40))

def sign(d, x, y, sc=1.0):
    """the sign by the till: 'כרטיסי מתנה מכבדים רק בסניפים המשתתפים · סניף זה אינו משתתף'"""
    d.rounded_rectangle([S(x - 170 * sc), S(y - 200 * sc), S(x + 170 * sc), S(y)], radius=S(12 * sc), fill=(255, 250, 236), outline=(140, 30, 30), width=iw(6))
    for k, (tx, sz, col) in enumerate((('כרטיסי מתנה', 38, RED), ('רק בסניפים', 34, INK), ('המשתתפים', 34, INK), ('הסניף הזה לא משתתף', 26, RED))):
        d.text((S(x), S(y - 165 * sc + k * 44 * sc)), tx, font=font(S(sz * sc), 900), fill=col, anchor='mm')
    d.rectangle([S(x - 8 * sc), S(y), S(x + 8 * sc), S(y + 60 * sc)], fill=(120, 120, 130))

# ------------------------------------------------------------------ the store
GX0, GX1, GFOOT = 560, 700, 1830
SKX, SKFOOT = 210, 1800
COUNTER_Y = 1290

def build_store():
    img = Image.new('RGBA', (W * K, H * K), (226, 228, 236, 255)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, S(W), S(520)], fill=(20, 30, 60))                      # the night windows
    for k in range(4): d.rectangle([S(20 + k * 270), S(110), S(250 + k * 270), S(500)], fill=(28, 44, 90), outline=(160, 166, 180), width=iw(8))
    for k in range(9): E(d, 90 + k * 120, 200 + (k * 53) % 200, 3, 3, fill=(255, 240, 180))
    d.rectangle([0, S(0), S(W), S(70)], fill=(200, 204, 214))
    for k in range(3): d.rounded_rectangle([S(80 + k * 340), S(18), S(330 + k * 340), S(44)], radius=S(10), fill=(250, 252, 255))   # the tubes
    d.rounded_rectangle([S(330), S(560), S(750), S(650)], radius=S(12), fill=(250, 140, 40), outline=(120, 60, 10), width=iw(5))
    d.text((S(540), S(605)), 'החנות · קופות', font=font(S(46), 900), fill=WHITE, anchor='mm')
    for row, yy in enumerate((760, 960, 1160)):                               # the shelves
        d.rectangle([0, S(yy + 150), S(W), S(yy + 170)], fill=(150, 154, 166))
        for k in range(9):
            col = [(240, 120, 60), (90, 150, 210), (230, 210, 90), (160, 110, 200), (90, 180, 120)][(k + row) % 5]
            d.rounded_rectangle([S(10 + k * 120), S(yy + 30 + (k % 2) * 20), S(110 + k * 120), S(yy + 150)], radius=S(6), fill=col, outline=(60, 60, 70), width=iw(3))
    d.rectangle([0, S(1380), S(W), S(H)], fill=(206, 208, 216))
    for k in range(-3, 12): line(d, [(k * 150, 1380), (k * 150 - 200, 1920)], (186, 188, 198), 4)
    for yy in (1500, 1660, 1840): line(d, [(0, yy), (W, yy)], (186, 188, 198), 4)
    return img

def counter_front(d, x0=760, x1=1120, top=1330):
    d.rectangle([S(x0), S(top), S(x1), S(top + 40)], fill=(70, 72, 84))
    d.rectangle([S(x0), S(top + 40), S(x1), S(1700)], fill=(110, 114, 128), outline=(50, 52, 60), width=iw(5))
    d.rectangle([S(x0 + 30), S(top + 90), S(x1 - 30), S(top + 130)], fill=(250, 140, 40))

def scene_wide(t, i):
    """the line at the till, from the side: the customer ahead leaving, the ginger with the box, Shoko behind with cash"""
    img = STORE.copy(); d = ImageDraw.Draw(img)
    counter_front(d)
    till(d, 950, 1330, 0.7, 'idle' if t >= CHK2 - 0.2 else 'wait', t)
    gst = ginger_state(t)
    u = ease_io(clamp((t - STEP[0]) / (STEP[1] - STEP[0])))
    gx = lerp(GX0, GX1, u)
    lift = ease_out(clamp((t - (CHK1 - 0.3)) / 0.3)) * (1 - 0.6 * ease_io(clamp((t - CHK1 - 0.6) / 0.4)))
    def g_arm(d_, c, s):
        p = (c[0] + 30 * s, c[1] - 40 * s - 160 * s * lift)
        toaster_box(d_, p[0], p[1] - 40 * s, 0.55 * s, -6)
        capsule(d_, (c[0] + 80 * s, c[1] - 60 * s), (p[0] + 60 * s, p[1]), 54 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d_, (p[0] + 60 * s, p[1]), GINGER, 0, 0.7 * s)
        q = (c[0] - 120 * s, c[1] - 100 * s)
        capsule(d_, (c[0] - 80 * s, c[1] - 60 * s), q, 54 * s, GINGER['FUR'], GINGER['OUT'], 4)
        gift_card(d_, (q[0] - 10, q[1] - 70 * s), 0.38 * s, 8); paw(d_, q, GINGER, 0, 0.7 * s)
    def s_arm(d_, c, s):
        p = (c[0] + 120 * s, c[1] - 120 * s - (40 * s if voice_v(t, 'shoko') > 0.1 else 0))
        capsule(d_, (c[0] + 80 * s, c[1] - 60 * s), p, 54 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        cash(d_, (p[0] + 10, p[1] - 50 * s), 0.55 * s, -10); paw(d_, p, SHOKO, 0, 0.7 * s)
    Q.stand(img, SKX, SKFOOT, SHOKO, shoko_state(t), i, 0.66, 0.0, shades='up', pick=True, wob=3 * math.sin(t * 2.5), arm=s_arm)
    Q.stand(img, gx, GFOOT, GINGER, gst, i, 0.78, 0.0, arm=g_arm)
    return img

def scene_close(t, i):
    """frame 0: tight on the ginger, the gift card up to the lens (small print readable), the toaster box under his arm;
    Shoko's cash at the right edge"""
    img = STORE_BLUR.copy(); d = ImageDraw.Draw(img)
    gst = ginger_state(t)
    Q.stand(img, 520, 2150, GINGER, gst, i, 1.25, -3 + 3 * math.sin(t * 8))
    d = ImageDraw.Draw(img)
    toaster_box(d, 820, 1760, 1.0, 8)
    capsule(d, (680, 1700), (760, 1660), 70, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (790, 1650), GINGER, 0, 1.0)
    capsule(d, (380, 1760), (175, 1530), 70, GINGER['FUR'], GINGER['OUT'], 5)
    gift_card(d, (440, 1450), 1.45, -7 + 2 * math.sin(t * 6))
    paw(d, (150, 1500), GINGER, 0, 1.0)
    cash(d, (1030, 1200), 0.9, -20)
    capsule(d, (1150, 1300), (1060, 1220), 70, SHOKO['FUR'], SHOKO['OUT'], 5); paw(d, (1060, 1220), SHOKO, 0, 0.9)
    return img

def sharit_layer(t, i, width):
    lay = SH.draw(sharit_st(t), i).crop((S(60), S(60), S(640), S(640)))
    sc = S(width) / lay.width
    return lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)

def scene_till(t, i):
    """across the counter: Sharit at the till (her vest), the sign + plant on the counter's left; the ginger's head in the
    foreground right"""
    img = STORE_BLUR.copy()
    lay = sharit_layer(t, i, 760)
    img.alpha_composite(lay, (int(S(260)), int(S(COUNTER_Y) - lay.height)))
    d = ImageDraw.Draw(img)
    d.rectangle([0, S(COUNTER_Y), S(W), S(COUNTER_Y + 40)], fill=(70, 72, 84))
    d.rectangle([0, S(COUNTER_Y + 40), S(W), S(H)], fill=(110, 114, 128))
    d.rectangle([0, S(COUNTER_Y + 90), S(W), S(COUNTER_Y + 130)], fill=(250, 140, 40))
    st_ = 'idle'
    if t >= CHK3: st_ = 'ok'
    if t >= BREAK: st_ = 'red'
    till(d, 830, COUNTER_Y, 0.95, st_, t)
    if L[4] + 0.6 <= t < CHK3 + 0.3:                                       # she scans the toaster
        v = ease_io(clamp((t - L[4] - 0.6) / (CHK3 - L[4] - 0.6)))
        toaster_box(d, lerp(560, 640, v), COUNTER_Y - 110, 0.7, 4)
        line(d, [(700, COUNTER_Y - 40), (600, COUNTER_Y - 110)], (255, 40, 40), 4)
    elif t < L[4] + 0.6:
        toaster_box(d, 520, COUNTER_Y - 110, 0.7, -4)
    else:
        toaster_box(d, 640, COUNTER_Y - 110, 0.7, 4)
    rv = ease_out(clamp((t - BWIDE - 0.15) / 0.4)) if t >= BWIDE else 0.0
    sign(d, 170, COUNTER_Y - 60, 0.9)
    plant(d, 250 + 230 * rv, COUNTER_Y + 10, 0.8, rv)
    st = ginger_state(t)
    head(img, st, i, 800, 1560, 1.0, -6, GINGER, shades='none', pick=False)
    return img

def build_counter_bg():
    img = STORE_BLUR.copy(); d = ImageDraw.Draw(img)
    d.rectangle([0, S(1060), S(W), S(H)], fill=(110, 114, 128))
    d.rectangle([0, S(1060), S(W), S(1100)], fill=(70, 72, 84))
    d.rectangle([0, S(1880), S(W), S(H)], fill=(250, 140, 40))
    return img

def scene_counter(t, i):
    """counter close: Sharit behind (top), the till screen, the card reader; the card slides in (peak), the toaster box;
    the tag: Shoko's cash and his paw taking the box"""
    img = COUNTER_BG.copy()
    lay = sharit_layer(t, i, 1000)
    img.alpha_composite(lay, (int(S(40)), int(S(1080) - lay.height)))
    d = ImageDraw.Draw(img)
    st_ = 'wait' if t < BREAK else 'red'
    till(d, 330, 1500, 1.05, st_, t)
    d.rounded_rectangle([S(500), S(1360), S(700), S(1500)], radius=S(16), fill=(40, 42, 50), outline=(10, 10, 12), width=iw(5))   # the card reader
    E(d, 600, 1390, 10, 10, fill=(255, 40, 40) if t >= BREAK and int(t * 8) % 2 == 0 else (60, 220, 100))
    bx = 850
    if t >= TAG + 0.22: bx = lerp(850, 1350, ease_in(clamp((t - TAG - 0.22) / 0.4)))
    toaster_box(d, bx, 1560, 1.0, 6)
    u = ease_out(clamp((t - CARD) / 0.5))
    cx_ = lerp(-150, 600, u)
    gift_card(d, (cx_, 1440), 0.9, -4)
    if t < CARD + 0.7:
        capsule(d, (-120, 1700), (cx_ - 120, 1500), 80, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (cx_ - 120, 1500), GINGER, 0, 1.1)
    if t < TAG:                                                              # his face: the peak, then frozen
        head(img, ginger_state(t), i, 190, 1710, 0.72, 8, GINGER, shades='none', pick=False)
        d = ImageDraw.Draw(img)
    if t >= TAG:                                                             # the tag: cash down, the same toaster taken
        v = ease_out(clamp((t - TAG) / 0.3))
        cash(d, (lerp(1250, 760, v), 1760), 1.2, 6)
        px = lerp(1250, 780, v) if t < TAG + 0.22 else bx - 60
        capsule(d, (1320, 1950), (px + 120, 1700), 70, SHOKO['FUR'], SHOKO['OUT'], 5); paw(d, (px + 120, 1700), SHOKO, 0, 1.0)
    return img

def scene_tillc(t, i):
    """insert: the till from the customer's side; the receipt prints, the customer ahead's bag leaves, 'הבא בתור'"""
    img = STORE_BLUR.copy(); d = ImageDraw.Draw(img)
    d.rectangle([0, S(1250), S(W), S(1290)], fill=(70, 72, 84)); d.rectangle([0, S(1290), S(W), S(H)], fill=(110, 114, 128))
    d.rectangle([0, S(1340), S(W), S(1380)], fill=(250, 140, 40))
    till(d, 540, 1250, 1.6, 'idle' if t >= CHK2 - 0.45 else 'wait', t)
    r = ease_out(clamp((t - RECEIPT) / 0.6))
    d.rectangle([S(760), S(1100 - 260 * r), S(860), S(1100)], fill=(250, 250, 246), outline=(150, 150, 160), width=iw(3))
    for k in range(int(6 * r)): line(d, [(775, 1090 - k * 40), (845, 1090 - k * 40)], (170, 170, 180), 4)
    b = ease_in(clamp((t - RECEIPT - 0.45) / 0.6))
    bx = lerp(250, -260, b)
    d.rounded_rectangle([S(bx - 150), S(1000), S(bx + 150), S(1260)], radius=S(10), fill=(250, 140, 40), outline=(120, 60, 10), width=iw(5))
    d.text((S(bx), S(1130)), 'החנות', font=font(S(54), 900), fill=WHITE, anchor='mm')
    return img

def scene(t, i):
    name = shot(t)[0]
    if name == 'close': img = scene_close(t, i)
    elif name == 'tillc': img = scene_tillc(t, i)
    elif name == 'till': img = scene_till(t, i)
    elif name == 'counter': img = scene_counter(t, i)
    else: img = scene_wide(t, i)
    for c_ in (CHK1, CHK2, CHK3):
        if c_ <= t < c_ + 0.5: E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != CHK3 else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < BREAK: E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('מוצר', 820, CHK1), ('תור', 540, CHK2), ('סריקה', 260, CHK3)]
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
        w, h = 240 * sc, 62 * sc
        d.rounded_rectangle([cx - w / 2, y - h / 2, cx + w / 2, y + h / 2], radius=h / 2, fill=fill, outline=(10, 10, 12), width=5)
        d.text((cx + 22 * sc, y), lab, font=font(int(34 * sc), 900), fill=ink, anchor='mm')
        bx = cx - w / 2 + 30 * sc
        if ok:
            d.ellipse([bx - 18 * sc, y - 18 * sc, bx + 18 * sc, y + 18 * sc], fill=GREEN if not gold else (30, 130, 60))
            d.line([(bx - 9 * sc, y), (bx - 3 * sc, y + 8 * sc), (bx + 10 * sc, y - 8 * sc)], fill=WHITE, width=int(6 * sc), joint='curve')
        else:
            d.ellipse([bx - 16 * sc, y - 16 * sc, bx + 16 * sc, y + 16 * sc], outline=ink, width=4)

def stamp(frame, t):
    if not (STAMP <= t < TAG): return
    u = t - STAMP
    sc = 1.0 + 1.4 * math.exp(-u * 16)
    lay = Image.new('RGBA', (760, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, 750, 190], radius=26, outline=(220, 30, 40, 235), width=14)
    d.text((380, 100), 'לא מכבדים', font=font(116, 900), fill=(220, 30, 40, 235), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 290)

CARD0 = 7 * 60 + 52                         # time left on the card at story time T0 (23:52 at night)
def card_clock(frame, t):
    """'הכרטיס פג / בעוד' in the red LED box, HH:MM:SS, one displayed second = one real second"""
    d = ImageDraw.Draw(frame)
    x0, y0, x1, y1 = C.BOX
    sh = Image.new('RGBA', frame.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 4, y0 + 8, x1 + 4, y1 + 8], radius=18, fill=(0, 0, 0, 110)); frame.alpha_composite(sh)
    d.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(22, 10, 12, 245), outline=(90, 90, 98), width=5)
    for k, ln in enumerate(['הכרטיס פג', 'בעוד']):
        d.text((x1 - 18, (y0 + y1) / 2 + (k - 0.5) * 34), ln, font=font(26, 800), fill=(236, 236, 240), anchor='rm')
    if shot(t)[0] == 'rewind':
        r_ = random.Random(int(t * 60)); s = CARD0 + r_.randint(0, 40)
    else:
        s = max(0, CARD0 - int(math.floor(story_t(t) - T0)))
    txt = f'{s // 3600:02d}:{(s // 60) % 60:02d}:{s % 60:02d}'
    col = (255, 58, 48)
    if t >= BREAK: col = (255, 58, 48) if int(t * 6) % 2 == 0 else (120, 24, 20)
    d.text((x0 + 20 + 112, (y0 + y1) / 2 + 3), txt, font=font(54, 900), fill=col, anchor='mm')

STORE = STORE_BLUR = COUNTER_BG = PILL_EP = PILL_Q = PILL_SER = None
def init_all():
    global STORE, STORE_BLUR, COUNTER_BG, PILL_EP, PILL_Q, PILL_SER
    B.init_all()
    STORE = build_store()
    STORE_BLUR = STORE.filter(ImageFilter.GaussianBlur(S(10)))
    COUNTER_BG = build_counter_bg()
    PILL_EP = HUD._pill(EP_LABEL, None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill(SERIES_LABEL, None, fill=(255, 255, 255), scale=0.8)

def camera(t):
    name, a, b = shot(t)
    z, cx, cy = 1.0, 540.0, 960.0
    pu = t - a
    if name == 'close':
        z, cx, cy = 1.0 + 0.03 * t, 540, 1120
        if t < 0.3: z = 1.22 - 0.2 * ease_out(t / 0.3)
    elif name == 'wide':
        z, cx, cy = 1.06 + 0.02 * pu, 560, 1200
        if PUNCH <= t < L[2]: z, cx, cy = 1.32 + 0.02 * (t - PUNCH), 520, 1320
    elif name == 'till': z, cx, cy = (1.0 + 0.03 * pu, 540, 1000) if a == L[3] else (1.06, 520, 1060)
    elif name == 'counter': z, cx, cy = 1.0 + 0.03 * pu, 540, 1200
    elif name == 'rewind': z, cx, cy = 1.10, 560 + 30 * math.sin(t * 90), 1150
    return z, cx, cy

def draw_frame(i):
    t = i / FPS
    name, a, b = shot(t)
    if name == 'rewind':
        u = (t - a) / (b - a)
        img = scene_wide(lerp(L[2], T0 + 0.3, ease_in(u)), i)
    else: img = scene(t, i)
    z, ccx, ccy = camera(t)
    shake = 0.0
    if t < 0.5: shake = 12 * math.exp(-t * 5)
    for s_ in (GOLDT, BREAK, STAMP):
        if 0 <= t - s_ < 0.35: shake = 18 * math.exp(-(t - s_) * 7)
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
    for s_ in (PUNCH, L[2], RECEIPT, CHK2, L[3], CARD, BWIDE, TAG):
        if s_ <= t < s_ + 0.06: frame.alpha_composite(Image.new('RGBA', frame.size, (255, 255, 255, int(90 * (1 - (t - s_) / 0.06)))))
    if t >= DUR - 0.25:
        k_ = (t - (DUR - 0.25)) / 0.25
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
            m.paste_center(frame, m.caption_layer(lines, 76 if t0 < FOLLOW else 72, col), W / 2, 300)
    chips(frame, t); stamp(frame, t)
    for t0, t1, lines, li in SUB_TIMES:
        if t0 <= t < t1:
            col = {'sh': SHARIT_SUB, 'shoko': SHOKO_SUB}.get(SPEAKER[li], WHITE)
            yy = {'close': 1830, 'counter': 1880, 'till': 1850, 'tillc': 1640, 'wide': 1640}.get(name, 1600)
            m.paste_center(frame, B.sub_layer(lines, col), W / 2, yy)
    if t < COLD_END or (T0 <= t < L[2]):
        frame.alpha_composite(PILL_EP, (40, 60))
        frame.alpha_composite(PILL_SER, (40, 60 + PILL_EP.height + 6))
        frame.alpha_composite(PILL_Q, (W - 40 - PILL_Q.width, 60))
    if t < BREAK + 1.2 and t < FOLLOW: card_clock(frame, t)
    return frame.convert('RGB')

# ------------------------------------------------------------------ audio: voices + SFX (no music)
SR = m.SR
def build_audio(path):
    n = int(DUR * SR) + SR; voice = np.zeros(n); sfx = np.zeros(n); add = m.add
    rng = np.random.default_rng(59)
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
    add(sfx, thud(0.45), 0.0)
    rl = RW[1] - RW[0]; tr = tt_(rl)
    fr_ = 300 + 1600 * (tr / rl) + 260 * np.sign(np.sin(2 * np.pi * 11 * tr))
    add(sfx, m.bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(fr_) / SR)) * 0.6 + 0.4 * nz(rl), 400, 6000) * np.sin(np.pi * tr / rl), RW[0], 0.16)
    add(sfx, m.bandpass(nz(DUR), 200, 1500) * 0.4, 0.0, 0.015)                         # store room tone
    for t_ in (PUNCH, RECEIPT, L[3], CARD, BWIDE, TAG): whoosh(t_ + 0.05, 0.07, 0.22)
    for k in range(6): add(sfx, m.bandpass(nz(0.04), 2000, 6000), RECEIPT + 0.05 + k * 0.09, 0.08)   # the receipt printer
    for k, f in enumerate((880.0, 660.0)): add(sfx, m.tone(f, 0.4, harm=((1, 1),), decay=5), CHK2 - 0.1 + k * 0.16, 0.12)  # "next in line" ding
    add(sfx, m.tone(1760.0, 0.12, harm=((1, 1),), decay=3), CHK3 - 0.06, 0.16)          # the scanner beep
    check(CHK1, 0.15); check(CHK2, 0.16); add(sfx, thud(0.3), CHK3 - 0.05); check(CHK3, 0.2, True)
    heartbeat(HOLD[0] + 0.04); heartbeat(HOLD[0] + 0.28, 0.5)
    for k in range(3): add(sfx, m.tone(330.0, 0.14, harm=((1, 1), (3, 0.5), (5, 0.3)), decay=1), BREAK + 0.02 + k * 0.17, 0.22)   # the red till buzz
    add(sfx, thud(0.6), STAMP)
    add(sfx, m.lowpass(nz(0.3), 1200) * np.exp(-tt_(0.3) * 10), TAG, 0.14)               # the cash on the counter
    add(sfx, m.lowpass(nz(0.4), 900) * np.exp(-tt_(0.4) * 8), TAG + 0.4, 0.12)           # the box slides away
    add(sfx, m.tone(82.4, 1.0, harm=((1, 1), (2, 0.6), (3, 0.4), (4, 0.2)), decay=2.2), TAG - 0.1, 0.08)
    out = voice + sfx
    out = out[:int(DUR * SR)]
    wl_ = 0.3; add(out, m.bandpass(nz(wl_), 500, 6000) * np.sin(np.pi * tt_(wl_) / wl_) ** 2 * 0.12, DUR - 0.28)
    out /= np.max(np.abs(out)) / 0.89
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(np.repeat(pcm[:, None], 2, axis=1).tobytes())
    ticks = [tq for tq in np.arange(math.ceil(T0), BREAK, 1.0)] + [tq for tq in np.arange(0.5, COLD_END, 1.0)]
    C.add_ticks(path, sorted(ticks), loud_from=BREAK - 4.0, final=BREAK + 0.06)

def _init_worker(): init_all()
def _render(i): return draw_frame(i).tobytes()

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'render'
    if mode == 'times':
        print('DUR', DUR, 'NF', NF, 'COLD_END', COLD_END, 'T0', round(T0, 2))
        print('L', {k: round(v, 2) for k, v in L.items()})
        print('CHK', [round(x, 2) for x in (CHK1, CHK2, CHK3)], 'BREAK', round(BREAK, 2), 'STAMP', round(STAMP, 2),
              'TAG', round(TAG, 2), 'FOLLOW', round(FOLLOW, 2), 'tail', round(DUR - BREAK, 2))
        return
    if mode == 'test':
        init_all()
        times = [float(x) for x in sys.argv[2:]]
        frames = [draw_frame(min(NF - 1, int(round(tm * FPS)))) for tm in times]
        tw, th = W // 3, H // 3; cols = min(6, len(frames)); rows = math.ceil(len(frames) / cols)
        sheet = Image.new('RGB', (tw * cols, th * rows))
        for k, f in enumerate(frames): sheet.paste(f.resize((tw, th), Image.LANCZOS), ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep59_contact.png'))); print('ok'); return
    wav = os.path.join(OUTDIR, f'{OUTNAME}_audio.wav'); build_audio(wav); print('audio ok')
    if mode == 'audio': return
    mp4 = os.path.join(OUTDIR, f'{OUTNAME}.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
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
