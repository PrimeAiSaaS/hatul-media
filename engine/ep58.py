#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 58: הדרכון פג — Series 2 "שוקו והג׳ינג׳י", season 3 (VOICED, built 20.12 in the project chat; Gabi
approved 56–58 in advance, 20.12 16:38). Bible Ep 58 block + §X. No music.
Voices = voice bank 2026-12-07 lines 5800–5807 (Benji = the ginger, Knox = Shoko, Delia = Sharit), voice/ep58_prep.py.
Set: a generic משרד הפנים lobby by day: the ticket screen, service window 3, a row of plastic chairs. The ginger with a
suitcase and a boarding pass; Shoko on the next chair, relaxed, his own ID card in his shirt pocket (THE PLANT: frame 0,
and again mid-climb when he pats it).
Want: renew the passport today, the flight is tomorrow at 06:00. Clock 'הטיסה / בעוד' (hours, real seconds).
Climb: טופס ✓ → תמונה ✓ → מספר 30 ✓ gold; twist: Sharit in window 3: "תעודה מזהה, מותק."; peak: he slides the passport
across, "הנה. הדרכון שלי.", heartbeat; break (catch-22): the stamp "פג תוקף" — the only ID he brought is the one he came
to renew (mute frame: the expired passport on the counter next to the boarding pass). Red stamp over the gold chips;
≤ 0.5 s later the tag: Shoko slides his own ID onto the counter: "קח את שלי, אחי." Follow line in the last 1.2 s.
Hook: experiment arm B (F14): "מי שחידש דרכון ברגע האחרון:".
  python3 voice/ep58_prep.py ; python3 ep58.py times | test t1 t2 ... | render   -> out/ep58_darkon.mp4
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
VDIR = os.path.join(HERE, 'voice', 'ep58', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52); BLUE = (30, 90, 170)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '429'))
EP_LABEL = 'פרק 58'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep58_darkon')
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
COLD_END = round(D[0] + 0.30, 2)            # cold open = 5800 "דרכון! דרכון! הטיסה מחר בשש!" (tight, passport to the lens)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # wide: "משרד הפנים. הדרכון פג היום. רק להחליף."
L[2] = L[1] + D[1] + 0.06                   # Shoko: "אני רק מחדש תעודה." — he pats his pocket (the plant again)
CHK1 = L[2] + 0.25                          # טופס ✓
PAT = (L[2] + 0.55, L[2] + 1.25)
PHOTO = L[2] + D[2] + 0.05                  # insert: the photo booth flash
CHK2 = PHOTO + 0.35                         # תמונה ✓
L[3] = PHOTO + 0.85                         # the ticket screen flips to 30: "מספר שלושים! זה אני!"
FLIP = L[3] + 0.05
CHK3 = FLIP + 0.05; GOLDT = CHK3 + 0.04     # מספר 30 ✓ gold
L[4] = L[3] + D[3] + 0.06                   # twist: Sharit in window 3: "תעודה מזהה, מותק."
L[5] = L[4] + D[4] + 0.06                   # peak (counter close): "הנה. הדרכון שלי."
HOLD = (L[5] + D[5] + 0.02, L[5] + D[5] + 0.50)
BREAK = HOLD[1]                             # the stamp: "פג תוקף"
L[6] = BREAK + 0.30                         # Sharit: "פג תוקף, חמוד. צריך תעודה בתוקף."
BWIDE = BREAK + 0.9                         # wide: his frozen face at the window
TAG = L[6] + D[6] + 0.05                    # Shoko's paw slides his own ID onto the counter
STAMP = TAG - 0.45
L[7] = TAG + 0.10                           # "קח את שלי, אחי."
FOLLOW = L[7] + D[7] - 0.25
DUR = round(L[7] + D[7] + 1.15, 2)
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(k, (0.0 if k == 0 else L[k])) for k in range(8)]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 5: 'cat', 2: 'shoko', 7: 'shoko', 4: 'sh', 6: 'sh'}

SUBS = {
    0: [['דרכון! דרכון!'], ['הטיסה מחר בשש!']],
    1: [['משרד הפנים.'], ['הדרכון פג היום. רק להחליף.']],
    2: [['אני רק מחדש תעודה.']],
    3: [['מספר שלושים!'], ['זה אני!']],
    4: [['תעודה מזהה, מותק.']],
    5: [['הנה.'], ['הדרכון שלי.']],
    6: [['פג תוקף, חמוד.'], ['צריך תעודה בתוקף.']],
    7: [['קח את שלי, אחי.']],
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
        if li == 7: b = min(b, FOLLOW - 0.02)
        SUB_TIMES.append((a, b, c, li))

SHOTS = [('close', 0.0, COLD_END), ('rewind', COLD_END, T0), ('wide', T0, PHOTO), ('photo', PHOTO, L[3]), ('screen', L[3], L[4]),
         ('window', L[4], L[5]), ('counter', L[5], BWIDE), ('window', BWIDE, TAG), ('counter', TAG, DUR + 1)]
HOOK = ['מי שחידש דרכון ברגע האחרון:']
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['הפרק הבא: כרטיס המתנה']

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
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile_small', 'w'), ear_dy=-22, sweat=0.7, look=(0, 10))
    elif t < L[2]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-16, sweat=0.6, look=(20, 0))
    elif t < L[3]:
        st.update(lid=0.3, pupil='normal', brow='annoyed', mouth='flat', ear_dy=-8, sweat=0.4, look=(-30, 10))
    elif t < L[4]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile', 'w'), ear_dy=-26, look=(20, -24), blush=0.5)
    elif t < BREAK:
        st.update(lid=0.1, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile', 'smile'), ear_dy=-14, look=(30, 0), blush=0.6)
    else:
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='none' if u < 1.0 else 'sad', mouth='flat', ear_droop=clamp((u - 0.3) / 0.8) * 0.7,
                  look=(30, 10), twitch=(u > 1.0 and int(t * 12) % 2 == 0), sweat=1.0)
    return st

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.6, brow='annoyed', mouth='smile_small', look=(14, 6), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    if t >= BREAK and t < TAG: st.update(lid=0.45, look=(20, 0))
    return st

def sharit_st(t):
    st = SH.base(); st.update(mouth='talk' if voice_v(t, 'sh') > 0.12 else 'lazy', lid=0.55, look=(-12, 8), snack=False, finger=True)
    if t >= BREAK: st.update(lid=0.72, look=(0, 16))
    return st

# ------------------------------------------------------------------ props
def passport(d, c, sc=1.0, ang=0.0, open_=True, stamped=0.0):
    """an Israeli-style passport, generic: blue cover; open = the photo page with 'בתוקף עד: היום'"""
    x, y = c
    if not open_:
        poly(d, xform([(-80, -110), (80, -110), (80, 110), (-80, 110)], x, y, ang, sc), fill=(26, 48, 110), outline=(10, 20, 50), width=iw(4))
        d.text((S(x), S(y - 40 * sc)), 'דרכון', font=font(S(34 * sc), 900), fill=(226, 196, 90), anchor='mm')
        E(d, x, y + 20 * sc, 26 * sc, 26 * sc, outline=(226, 196, 90), width=iw(3))
        return
    poly(d, xform([(-170, -115), (170, -115), (170, 115), (-170, 115)], x, y, ang, sc), fill=(26, 48, 110), outline=(10, 20, 50), width=iw(4))
    poly(d, xform([(-160, -105), (160, -105), (160, 105), (-160, 105)], x, y, ang, sc), fill=(244, 238, 222))
    poly(d, xform([(40, -80), (140, -80), (140, 40), (40, 40)], x, y, ang, sc), fill=(250, 200, 140), outline=(120, 90, 60), width=iw(2))  # the photo
    cx, cy = xform([(90, -30)], x, y, ang, sc)[0]
    E(d, cx, cy, 26 * sc, 28 * sc, fill=GINGER['FUR'])
    for k in range(3):
        a, b = xform([(-140, -70 + k * 28), (10, -70 + k * 28)], x, y, ang, sc)
        line(d, [a, b], (170, 160, 140), 4)
    tx, ty = xform([(-60, 70)], x, y, ang, sc)[0]
    d.text((S(tx), S(ty)), 'בתוקף עד: היום', font=font(S(28 * sc), 900), fill=RED, anchor='mm')
    if stamped > 0:
        s_ = 1.0 + 0.9 * math.exp(-stamped * 14)
        lay = Image.new('RGBA', (int(S(300 * sc)), int(S(110 * sc))), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.rounded_rectangle([6, 6, lay.width - 6, lay.height - 6], radius=S(10), outline=(214, 30, 40, 230), width=iw(8))
        ld.text((lay.width / 2, lay.height / 2), 'פג תוקף', font=font(int(S(64 * sc)), 900), fill=(214, 30, 40, 230), anchor='mm')
        lay = lay.rotate(-14 + ang * 0, expand=True, resample=Image.BICUBIC)
        lay = lay.resize((int(lay.width * s_), int(lay.height * s_)), Image.LANCZOS)
        return lay, (int(S(x) - lay.width / 2), int(S(y) - lay.height / 2))

def boarding(d, c, sc=1.0, ang=0.0):
    x, y = c
    poly(d, xform([(-150, -70), (150, -70), (150, 70), (-150, 70)], x, y, ang, sc), fill=(250, 250, 252), outline=(60, 60, 70), width=iw(4))
    poly(d, xform([(-150, -70), (150, -70), (150, -36), (-150, -36)], x, y, ang, sc), fill=(40, 120, 200))
    tx, ty = xform([(0, -53)], x, y, ang, sc)[0]
    d.text((S(tx), S(ty)), 'כרטיס עלייה למטוס', font=font(S(22 * sc), 900), fill=WHITE, anchor='mm')
    tx, ty = xform([(20, 12)], x, y, ang, sc)[0]
    d.text((S(tx), S(ty)), 'מחר 06:00', font=font(S(50 * sc), 900), fill=INK, anchor='mm')
    for k in range(6):
        a, b = xform([(-130 + k * 10, 30), (-130 + k * 10, 60)], x, y, ang, sc)
        line(d, [a, b], (40, 40, 46), 3 if k % 2 else 5)

def id_card(d, c, sc=1.0, ang=0.0):
    """Shoko's ID card (THE PLANT): blue, his grey face on it"""
    x, y = c
    poly(d, xform([(-80, -50), (80, -50), (80, 50), (-80, 50)], x, y, ang, sc), fill=(120, 170, 230), outline=(30, 60, 110), width=iw(4))
    px, py = xform([(45, -5)], x, y, ang, sc)[0]
    E(d, px, py, 24 * sc, 28 * sc, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=2)
    for k in range(3):
        a, b = xform([(-65, -25 + k * 22), (10, -25 + k * 22)], x, y, ang, sc)
        line(d, [a, b], (250, 250, 252), 4)

def suitcase(d, x, y, sc=1.0):
    d.rounded_rectangle([S(x - 110 * sc), S(y - 300 * sc), S(x + 110 * sc), S(y)], radius=S(26 * sc), fill=(200, 60, 70), outline=(90, 20, 26), width=iw(5))
    for k in (-50, 50): line(d, [(x + k * sc, y - 290 * sc), (x + k * sc, y - 10 * sc)], (160, 40, 50), 6)
    line(d, [(x - 40 * sc, y - 300 * sc), (x - 40 * sc, y - 420 * sc), (x + 40 * sc, y - 420 * sc), (x + 40 * sc, y - 300 * sc)], (60, 60, 66), 10)
    for k in (-80, 80): E(d, x + k * sc, y + 8 * sc, 16 * sc, 16 * sc, fill=(30, 30, 34))

def plastic_chair(d, x, y):
    d.rounded_rectangle([S(x - 150), S(y - 40), S(x + 150), S(y + 20)], radius=S(24), fill=(70, 130, 190), outline=(30, 60, 100), width=iw(5))
    d.rounded_rectangle([S(x - 140), S(y - 360), S(x + 140), S(y - 60)], radius=S(40), fill=(80, 140, 200), outline=(30, 60, 100), width=iw(5))
    for sx in (-100, 100): d.rectangle([S(x + sx - 10), S(y + 20), S(x + sx + 10), S(y + 260)], fill=(150, 154, 166))

def shoko_chair(img, x, y, st, i, f=0.66, t=0.0, pat=False, wob=0.0):
    """Shoko on the plastic chair, a shirt with a pocket, the ID card peeking out (the plant)"""
    s = f / 0.62
    d = ImageDraw.Draw(img)
    plastic_chair(d, x, y + 170 * s)
    for sx in (-1, 1):
        capsule(d, (x + sx * 50 * s, y + 130 * s), (x + sx * 100 * s + 40 * s, y + 250 * s), 52 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
    E(d, x, y, 140 * s, 170 * s, fill=(240, 180, 60), outline=(120, 80, 10), width=6)         # a yellow shirt
    for k in range(5): E(d, x - 80 * s + k * 40 * s, y - 60 * s + (k % 2) * 80 * s, 14 * s, 14 * s, fill=(230, 90, 60))
    d.rounded_rectangle([S(x + 20 * s), S(y - 70 * s), S(x + 110 * s), S(y + 10 * s)], radius=S(8), fill=(250, 200, 90), outline=(120, 80, 10), width=iw(4))
    id_card(d, (x + 65 * s, y - 75 * s), 0.55 * s, -8)
    d.rounded_rectangle([S(x + 20 * s), S(y - 50 * s), S(x + 110 * s), S(y + 10 * s)], radius=S(8), fill=(250, 200, 90), outline=(120, 80, 10), width=iw(4))
    capsule(d, (x - 100 * s, y - 60 * s), (x - 130 * s, y + 80 * s), 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4); paw(d, (x - 130 * s, y + 80 * s), SHOKO, 0, 0.6 * s)
    hp = (x + 70 * s, y - 40 * s) if pat else (x + 120 * s, y + 90 * s)
    capsule(d, (x + 100 * s, y - 60 * s), hp, 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4); paw(d, hp, SHOKO, 0, 0.6 * s)
    head(img, st, i, x, y - 255 * s, f, 0.0, SHOKO, shades='up', pick=True, wob=wob)

# ------------------------------------------------------------------ the lobby
WIN = (640, 560, 1040, 1100)              # service window 3
SCREEN = (120, 250, 560, 520)             # the ticket screen
GX, GFOOT = 470, 1800
SHX, SHY = 170, 1320

def build_lobby():
    img = Image.new('RGBA', (W * K, H * K), (232, 226, 208, 255)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, S(W), S(160)], fill=(214, 208, 190))
    d.rectangle([0, S(1460), S(W), S(H)], fill=(196, 190, 176))
    for k in range(-3, 12): line(d, [(k * 150, 1460), (k * 150 - 200, 1920)], (178, 172, 158), 4)
    for yy in (1560, 1700, 1860): line(d, [(0, yy), (W, yy)], (178, 172, 158), 4)
    d.rectangle([0, S(1440), S(W), S(1466)], fill=(150, 144, 130))
    # the sign
    d.rounded_rectangle([S(600), S(380), S(1060), S(470)], radius=S(12), fill=BLUE, outline=(20, 50, 100), width=iw(5))
    d.text((S(830), S(425)), 'משרד הפנים · חלון 3', font=font(S(42), 900), fill=WHITE, anchor='mm')
    # the window frame + counter
    x0, y0, x1, y1 = WIN
    d.rectangle([S(x0 - 20), S(y0 - 20), S(x1 + 20), S(y1 + 20)], fill=(160, 150, 130))
    d.rectangle([S(x0 - 40), S(y1), S(x1 + 40), S(y1 + 70)], fill=(150, 104, 62), outline=(80, 54, 30), width=iw(5))
    d.rectangle([S(x0 - 40), S(y1 + 70), S(x1 + 40), S(1440)], fill=(170, 160, 140))
    # a poster
    d.rounded_rectangle([S(80), S(640), S(420), S(940)], radius=S(10), fill=(250, 250, 246), outline=(120, 120, 130), width=iw(4))
    d.text((S(250), S(690)), 'זכרו לבדוק', font=font(S(36), 900), fill=BLUE, anchor='mm')
    d.text((S(250), S(740)), 'את תוקף הדרכון', font=font(S(36), 900), fill=BLUE, anchor='mm')
    for k in range(4): line(d, [(120, 800 + k * 34), (380, 800 + k * 34)], (190, 190, 196), 5)
    return img

def ticket_screen(d, t, x0=None, sc=1.0):
    bx0, by0, bx1, by1 = SCREEN if x0 is None else x0
    d.rounded_rectangle([S(bx0), S(by0), S(bx1), S(by1)], radius=S(16 * sc), fill=(18, 20, 26), outline=(70, 72, 80), width=iw(6 * sc))
    num = 28 if t < L[2] else (29 if t < FLIP else 30)
    cx = (bx0 + bx1) / 2
    d.text((S(bx1 - 30 * sc), S(by0 + 60 * sc)), 'מספר', font=font(S(46 * sc), 900), fill=(236, 236, 240), anchor='rm')
    d.text((S(bx0 + 30 * sc), S(by0 + 60 * sc)), 'חלון 3', font=font(S(46 * sc), 900), fill=(236, 236, 240), anchor='lm')
    col = (60, 230, 110) if num == 30 else (255, 70, 60)
    if num == 30 and int(t * 6) % 2 and t < L[4]: col = (200, 255, 210)
    d.text((S(cx), S((by0 + by1) / 2 + 40 * sc)), str(num), font=font(S(170 * sc), 900), fill=col, anchor='mm')

def window_inside(img, t, i, wbox=WIN, sc_lay=1.0):
    x0, y0, x1, y1 = wbox
    d = ImageDraw.Draw(img)
    d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(236, 224, 190), outline=(120, 122, 134), width=iw(10))
    lay = SH.draw(sharit_st(t), i).crop((S(110), S(90), S(590), S(560)))
    bw = int(S(x1 - x0 - 20)); bh = int(S(y1 - y0 - 20))
    sc = bw / lay.width
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    bg = Image.new('RGBA', (bw, bh), (236, 224, 190, 255)); bg.alpha_composite(lay, (0, int(S(40))))
    img.alpha_composite(bg, (int(S(x0 + 10)), int(S(y0 + 10))))
    d = ImageDraw.Draw(img)
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    poly(od, [(x0 + 30, y0 + 20), (x0 + 120, y0 + 20), (x0 + 40, y1 - 20), (x0 + 10, y1 - 20)], fill=(255, 255, 255, 50))
    img.alpha_composite(ov)

def scene_wide(t, i, cam_t=None):
    img = LOBBY.copy(); d = ImageDraw.Draw(img)
    ticket_screen(d, t)
    window_inside(img, t, i)
    d = ImageDraw.Draw(img)
    pat = PAT[0] <= t < PAT[1]
    shoko_chair(img, SHX, SHY, shoko_state(t), i, 0.62, t, pat=pat, wob=3 * math.sin(t * 2.5))
    d = ImageDraw.Draw(img)
    suitcase(d, 690, 1820, 0.9)
    gst = ginger_state(t)
    def g_arm(d_, c, s):
        if t < L[2]:                                            # the passport, held up
            p = (c[0] - 120 * s, c[1] - 170 * s)
            capsule(d_, (c[0] - 90 * s, c[1] - 60 * s), p, 54 * s, GINGER['FUR'], GINGER['OUT'], 4)
            passport(d_, (p[0], p[1] - 80), 0.55 * s, 0, open_=False); paw(d_, p, GINGER, 0, 0.7 * s)
        else:                                                   # the filled form
            p = (c[0] - 120 * s, c[1] - 120 * s)
            capsule(d_, (c[0] - 90 * s, c[1] - 60 * s), p, 54 * s, GINGER['FUR'], GINGER['OUT'], 4)
            poly(d_, xform([(-70, -95), (70, -95), (70, 95), (-70, 95)], p[0] - 20, p[1] - 80, -6), fill=(250, 248, 236), outline=(90, 90, 100), width=iw(4))
            for k in range(4): line(d_, xform([(-48, -50 + k * 26), (48, -50 + k * 26)], p[0] - 20, p[1] - 80, -6), (150, 150, 160), 4)
            if t >= CHK1: d_.text((S(p[0] - 20), S(p[1] - 10)), '✓', font=font(S(70), 900), fill=GREEN, anchor='mm')
            paw(d_, p, GINGER, 0, 0.7 * s)
    Q.stand(img, GX, GFOOT, GINGER, gst, i, 0.80, 0.0, arm=g_arm)
    d = ImageDraw.Draw(img)
    boarding(d, (GX + 150, 1420), 0.55, 18)                     # sticking out of his "pocket"
    return img

def scene_close(t, i):
    """frame 0: tight on the ginger, the open passport + boarding pass up to the lens; Shoko's pocket + ID at the right edge"""
    img = LOBBY_BLUR.copy(); d = ImageDraw.Draw(img)
    shoko_chair(img, 930, 1380, shoko_state(t), i, 0.9, t, pat=False)
    gst = ginger_state(t)
    Q.stand(img, 470, 2120, GINGER, gst, i, 1.25, -4 + 3 * math.sin(t * 8))
    d = ImageDraw.Draw(img)
    for sx, p in ((-1, (290, 1600)), (1, (700, 1650))):
        capsule(d, (470 + sx * 150, 1760), p, 70, GINGER['FUR'], GINGER['OUT'], 5)
    passport(d, (330, 1530), 1.2, -8 + 2 * math.sin(t * 6), open_=True)
    boarding(d, (730, 1640), 1.0, 10)
    paw(d, (290, 1620), GINGER, 0, 1.0); paw(d, (700, 1670), GINGER, 0, 1.0)
    return img

def scene_photo(t, i):
    img = Image.new('RGBA', (W * K, H * K), (40, 40, 48, 255)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([S(160), S(300), S(920), S(1500)], radius=S(40), fill=(60, 64, 76), outline=(20, 20, 24), width=iw(8))
    E(d, 540, 520, 80, 80, fill=(20, 20, 24), outline=(120, 124, 136), width=6); E(d, 540, 520, 34, 34, fill=(80, 140, 220))
    st = E3.base_state(); st.update(lid=0.0, pupil='normal', brow='annoyed', mouth='flat', ear_dy=-4, red=0.0, blush=0.0, look=(0, -20))
    if t >= CHK2: st.update(lid=0.6)
    head(img, st, i, 540, 1060, 1.0, 0.0, GINGER, shades='none', pick=False)
    if CHK2 - 0.1 <= t < CHK2 + 0.25:
        k = 1 - (t - (CHK2 - 0.1)) / 0.35
        img.alpha_composite(Image.new('RGBA', img.size, (255, 255, 255, int(235 * k))))
    if t >= CHK2 + 0.05:                                         # the strip drops out
        u = ease_out(clamp((t - CHK2 - 0.05) / 0.3))
        d = ImageDraw.Draw(img)
        y = lerp(1500, 1640, u)
        d.rounded_rectangle([S(760), S(y), S(940), S(y + 320)], radius=S(8), fill=(250, 250, 246), outline=(90, 90, 100), width=iw(4))
        for k in range(3): E(d, 850, y + 60 + k * 100, 34, 38, fill=GINGER['FUR'])
    return img

def scene_screen(t, i):
    img = LOBBY.copy(); d = ImageDraw.Draw(img)
    ticket_screen(d, t)
    st = ginger_state(t)
    head(img, st, i, 760, 1250, 1.0, 6, GINGER, shades='none', pick=False)
    d = ImageDraw.Draw(img)
    capsule(d, (900, 1650), (960, 1180), 60, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (960, 1150), GINGER, 0, 0.9)
    return img

def scene_window(t, i):
    img = scene_wide(t, i)
    return img

def build_counter_bg():
    img = Image.new('RGBA', (W * K, H * K), (236, 224, 190, 255)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, S(W), S(80)], fill=(160, 150, 130))
    d.rectangle([0, S(1060), S(W), S(H)], fill=(150, 104, 62))
    d.rectangle([0, S(1060), S(W), S(1090)], fill=(116, 78, 44))
    for k in range(6): line(d, [(0, 1180 + k * 120), (W, 1170 + k * 120)], (138, 96, 56), 4)
    return img

def scene_counter(t, i):
    """counter close: Sharit's upper body behind the glass (top), the passport and boarding pass on the counter"""
    img = COUNTER_BG.copy()
    lay = SH.draw(sharit_st(t), i).crop((S(60), S(60), S(640), S(640)))
    sc = S(W) / lay.width * 0.95
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    img.alpha_composite(lay, (int(S(30)), int(S(1080) - lay.height)))
    d = ImageDraw.Draw(img)
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rectangle([0, 0, S(W), S(1060)], fill=(200, 220, 236, 46))
    poly(od, [(80, 0), (220, 0), (100, 1060), (0, 1060)], fill=(255, 255, 255, 40))
    img.alpha_composite(ov); d = ImageDraw.Draw(img)
    # the passport slides in (peak), then sits there
    u = ease_out(clamp((t - L[5]) / 0.5))
    px = lerp(-200, 470, u)
    boarding(d, (830, 1520), 1.1, 6)
    res = passport(d, (px, 1380), 1.45, -4, open_=True, stamped=(t - BREAK) if t >= BREAK else 0.0)
    if t < BREAK and t < L[5] + 0.6:
        capsule(d, (-120, 1600), (px - 160, 1440), 80, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (px - 160, 1440), GINGER, 0, 1.1)
    # her stamp, raised over the passport during the hold, down on the break
    if t >= L[5] + 0.6:
        if t < BREAK: sy = lerp(1300, 1170, ease_out(clamp((t - L[5] - 0.6) / 0.4)))
        else: sy = lerp(1170, 1400, ease_in(clamp((t - BREAK) / 0.08))) if t < BREAK + 0.3 else lerp(1400, 1180, ease_out(clamp((t - BREAK - 0.3) / 0.4)))
        d.rounded_rectangle([S(430), S(sy - 160), S(510), S(sy - 40)], radius=S(20), fill=(60, 40, 30), outline=(20, 10, 6), width=iw(4))
        d.rounded_rectangle([S(380), S(sy - 40), S(560), S(sy + 10)], radius=S(8), fill=(214, 40, 50), outline=(90, 20, 20), width=iw(4))
        E(d, 470, sy - 170, 60, 40, fill=SH.SKIN, outline=SH.SKIN_O, width=4)
    if res and t >= BREAK + 0.05: img.alpha_composite(res[0], res[1])
    d = ImageDraw.Draw(img)
    # the tag: Shoko's paw slides his own ID onto the counter
    if t >= TAG:
        v = ease_out(clamp((t - TAG) / 0.4))
        ix = lerp(1250, 700, v)
        capsule(d, (1300, 1900), (ix + 120, 1720), 70, SHOKO['FUR'], SHOKO['OUT'], 5)
        id_card(d, (ix, 1690), 1.6, 8)
        paw(d, (ix + 120, 1720), SHOKO, 0, 1.0)
    return img

def scene(t, i):
    name = shot(t)[0]
    if name == 'close': img = scene_close(t, i)
    elif name == 'photo': img = scene_photo(t, i)
    elif name == 'screen': img = scene_screen(t, i)
    elif name == 'counter': img = scene_counter(t, i)
    else: img = scene_wide(t, i)
    for c_ in (CHK1, CHK2, CHK3):
        if c_ <= t < c_ + 0.5: E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != CHK3 else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < BREAK: E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('טופס', 820, CHK1), ('תמונה', 540, CHK2), ('מספר 30', 260, CHK3)]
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
    d.text((380, 100), 'פג תוקף', font=font(120, 900), fill=(220, 30, 40, 235), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 290)

FLIGHT0 = 15 * 3600 + 59 * 60 + 52          # time to the flight at story time T0
def flight_clock(frame, t):
    """'הטיסה / בעוד' in the red LED box, hours:minutes:seconds, one displayed second = one real second"""
    d = ImageDraw.Draw(frame)
    x0, y0, x1, y1 = C.BOX
    sh = Image.new('RGBA', frame.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 4, y0 + 8, x1 + 4, y1 + 8], radius=18, fill=(0, 0, 0, 110)); frame.alpha_composite(sh)
    d.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(22, 10, 12, 245), outline=(90, 90, 98), width=5)
    for k, ln in enumerate(['הטיסה', 'בעוד']):
        d.text((x1 - 22, (y0 + y1) / 2 + (k - 0.5) * 34), ln, font=font(28, 800), fill=(236, 236, 240), anchor='rm')
    if shot(t)[0] == 'rewind':
        r_ = random.Random(int(t * 60)); s = FLIGHT0 + r_.randint(0, 40)
    else:
        s = max(0, FLIGHT0 - int(math.floor(story_t(t) - T0)))
    txt = f'{s // 3600:02d}:{(s // 60) % 60:02d}:{s % 60:02d}'
    col = (255, 58, 48)
    if t >= BREAK: col = (255, 58, 48) if int(t * 6) % 2 == 0 else (120, 24, 20)
    d.text((x0 + 20 + 120, (y0 + y1) / 2 + 3), txt, font=font(58, 900), fill=col, anchor='mm')

LOBBY = LOBBY_BLUR = COUNTER_BG = PILL_EP = PILL_Q = PILL_SER = None
def init_all():
    global LOBBY, LOBBY_BLUR, COUNTER_BG, PILL_EP, PILL_Q, PILL_SER
    B.init_all()
    LOBBY = build_lobby()
    LOBBY_BLUR = LOBBY.filter(ImageFilter.GaussianBlur(S(10)))
    COUNTER_BG = build_counter_bg()
    PILL_EP = HUD._pill(EP_LABEL, None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill(SERIES_LABEL, None, fill=(255, 255, 255), scale=0.8)

def camera(t):
    name, a, b = shot(t)
    z, cx, cy = 1.0, 540.0, 960.0
    pu = t - a
    if name == 'close':
        z, cx, cy = 1.0 + 0.03 * t, 540, 1100
        if t < 0.3: z = 1.22 - 0.2 * ease_out(t / 0.3)
    elif name == 'wide': z, cx, cy = 1.04 + 0.02 * pu, 540, 1150
    elif name == 'photo': z, cx, cy = 1.0 + 0.04 * pu, 540, 1000
    elif name == 'screen': z, cx, cy = 1.30 + 0.05 * pu, 450, 800
    elif name == 'window': z, cx, cy = (1.55 + 0.03 * pu, 700, 1050) if a == L[4] else (1.45, 680, 1060)
    elif name == 'counter': z, cx, cy = 1.0 + 0.03 * pu, 540, 1150
    elif name == 'rewind': z, cx, cy = 1.10, 560 + 30 * math.sin(t * 90), 1100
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
    if RW[0] <= t < RW[1]: B.rewind_overlay(frame, t)
    for s_ in (PHOTO, L[3], L[4], L[5], BWIDE, TAG):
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
            m.paste_center(frame, m.caption_layer(lines, 80 if t0 < FOLLOW else 76, col), W / 2, 300)
    chips(frame, t); stamp(frame, t)
    for t0, t1, lines, li in SUB_TIMES:
        if t0 <= t < t1:
            col = {'sh': SHARIT_SUB, 'shoko': SHOKO_SUB}.get(SPEAKER[li], WHITE)
            yy = 1600 if name not in ('counter', 'photo') else 1800
            if name == 'close': yy = 1830
            m.paste_center(frame, B.sub_layer(lines, col), W / 2, yy)
    if t < COLD_END or (T0 <= t < L[2]):
        frame.alpha_composite(PILL_EP, (40, 60))
        frame.alpha_composite(PILL_SER, (40, 60 + PILL_EP.height + 6))
        frame.alpha_composite(PILL_Q, (W - 40 - PILL_Q.width, 60))
    if t < BREAK + 1.2 and t < FOLLOW: flight_clock(frame, t)
    return frame.convert('RGB')

# ------------------------------------------------------------------ audio: voices + SFX (no music)
SR = m.SR
def build_audio(path):
    n = int(DUR * SR) + SR; voice = np.zeros(n); sfx = np.zeros(n); add = m.add
    rng = np.random.default_rng(58)
    nz = lambda d_: rng.standard_normal(int(d_ * SR))
    tt_ = lambda d_: np.arange(int(d_ * SR)) / SR
    for i0, s0 in OCC:
        y = np.load(os.path.join(VDIR, f'line{i0:03d}.npy')).astype(np.float64)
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
    add(sfx, m.bandpass(nz(DUR), 200, 1500) * 0.4, 0.0, 0.015)                         # lobby room tone
    for t_ in (PHOTO, L[3], L[4], L[5], BWIDE, TAG): whoosh(t_ + 0.05, 0.07, 0.22)
    add(sfx, m.bandpass(nz(0.08), 1500, 7000) * np.exp(-tt_(0.08) * 40), CHK2 - 0.1, 0.25)          # the booth shutter
    for k, f in enumerate((880.0, 660.0)): add(sfx, m.tone(f, 0.4, harm=((1, 1),), decay=5), FLIP + k * 0.16, 0.12)   # the ticket ding-dong
    check(CHK1, 0.15); check(CHK2, 0.16); add(sfx, thud(0.3), CHK3 - 0.05); check(CHK3, 0.2, True)
    heartbeat(HOLD[0] + 0.04); heartbeat(HOLD[0] + 0.28, 0.5)
    add(sfx, thud(0.9), BREAK + 0.06)                                                    # the stamp comes down
    add(sfx, thud(0.6), STAMP)
    add(sfx, m.lowpass(nz(0.35), 900) * np.exp(-tt_(0.35) * 8), TAG, 0.12)               # the card slides on the counter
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
        print('CHK', [round(x, 2) for x in (CHK1, CHK2, CHK3)], 'PHOTO', round(PHOTO, 2), 'BREAK', round(BREAK, 2), 'STAMP', round(STAMP, 2),
              'TAG', round(TAG, 2), 'FOLLOW', round(FOLLOW, 2), 'tail', round(DUR - BREAK, 2))
        return
    if mode == 'test':
        init_all()
        times = [float(x) for x in sys.argv[2:]]
        frames = [draw_frame(min(NF - 1, int(round(tm * FPS)))) for tm in times]
        tw, th = W // 3, H // 3; cols = min(6, len(frames)); rows = math.ceil(len(frames) / cols)
        sheet = Image.new('RGB', (tw * cols, th * rows))
        for k, f in enumerate(frames): sheet.paste(f.resize((tw, th), Image.LANCZOS), ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep58_contact.png'))); print('ok'); return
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
