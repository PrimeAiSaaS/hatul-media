#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 49: חשבון המים קפץ — Series 2 "שוקו והג׳ינג׳י", season 2 ep1 (VOICED, built 10.12 in the project chat,
Gabi "תבנה כן"). Built under the bible's Ep 49 block + §X (the ep47 recipe). No music.
Voices = voice bank 2026-12-07 lines 4900–4909 (Benji = the ginger, Knox = Shoko, Delia = Sharit), voice/ep49_prep.py.
Set: the stairwell of the ginger's building at night: the open water-meter cabinet (left), his door (right), the flight
up (top left) where Shoko lounges with sunflower seeds.
§X: frame 0 = a tight high-angle close-up of the ginger yelling at the frozen dial, the PLANT (a yellow rubber duck on the
towel over his shoulder) in the same frame; hook A = number + hope ("חשבון מים 1,200 ₪? / הפעם מבטלים אותו"), and the first
spoken line ("אפס! המונה עומד!") says something else; real-seconds clock "קריאת מונה / בעוד"; 3 chips מונה ✓ טופס ✓
טכנאית ✓ → gold on the tablet's "ביטול חיוב"; break (his_own_hand) readable without sound: the dial spins, a red stamp
"צריכה חריגה" lands over the three gold chips; the tag starts ≤ 0.5 s after the stamp; a follow line in the last 1.2 s.
  python3 voice/ep49_prep.py
  python3 ep49.py times | test t1 t2 ... | render   -> out/ep49_mayim.mp4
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
import hud as HUD
import clock_overlay as C
from make_video import (W, H, K, FPS, S, iw, E, poly, line, capsule, lerp, clamp, epoly, xform,
                        ease_io, ease_out, ease_in, font, WHITE, INK)

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = m.OUTDIR
VDIR = os.path.join(HERE, 'voice', 'ep49', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '434'))
EP_LABEL = 'פרק 49'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep49_mayim')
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
COLD_END = round(D[0] + 0.30, 2)            # cold open = 4900 "אפס! המונה עומד! אין נזילה!" (high close-up, the duck on the towel)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # the want, wide: "אלף מאתיים שקל מים. על חתול אחד?!" (the bill in his paw)
L[2] = L[1] + D[1] + 0.06                   # insert, the dial: "סגרתי הכול. המונה לא זז."
CHK1 = L[2] + ss(2, 1) + 0.10               # מונה ✓
L[3] = L[2] + D[2] + 0.06                   # wide: Shoko from the stairs; the ginger photographs the meter (form)
DOOR = (L[3] + 0.35, L[3] + 0.95)           # THE PLANT, mid-climb: his door swings open on a tub full of bubbles, never pointed at
FLASH = L[3] + ss(3, 1) - 0.15
CHK2 = FLASH + 0.35                         # טופס ✓
TECH = L[3] + D[3] + 0.04                   # Sharit comes up the stairs in a utility vest (twist)
L[4] = TECH + 0.30                          # "שרית?! גם בתאגיד המים?!"
CHK3 = L[4] + ss(4, 1) + 0.05               # טכנאית ✓
L[5] = L[4] + D[4] + 0.06                   # two-shot: "בדקתי, מותק. אין נזילה."
TAB = L[5] + D[5] + 0.04                    # insert, the tablet
L[6] = TAB + 0.10                           # "מבטלת לך את החיוב, חמוד."
GOLDT = L[6] + ss(6, 1) - 0.05              # "בוטל ✓" — all three chips gold
PEAK = L[6] + D[6] + 0.06                   # close: he leans on the wall, eyes closed
L[7] = PEAK + 0.08                          # "סוף סוף... מגיע לי אמבטיה."
TAP = L[7] + D[7] - 0.35                    # on the last word he reaches through his door and opens the bath tap
HOLD = (L[7] + D[7] + 0.02, L[7] + D[7] + 0.42)
BREAK = HOLD[1]                             # 00:00 — the dial spins like a fan (mute frame: wide, tap open + dial spinning)
ZERO = BREAK
BWIDE = BREAK + 0.85                        # then the dial insert, spinning
L[8] = BREAK + 0.30                         # Sharit: "רגע, מותק... זה מסתובב."
TAG = L[8] + D[8] + 0.05                    # Shoko on the stairs, the rubber duck in his paw: "...בריכה, אחי."
STAMP = TAG - 0.45                          # the red stamp lands ≤ 0.5 s before the tag (§X 9)
L[9] = TAG + 0.10
FOLLOW = L[9] + D[9] - 0.25                 # the follow line (§X 10), over the moving tag
DUR = round(L[9] + D[9] + 0.95, 2)
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(0, 0.0)] + [(k, L[k]) for k in range(1, 10)]
SPEAKER = {0: 'cat', 1: 'cat', 2: 'cat', 4: 'cat', 7: 'cat', 3: 'shoko', 9: 'shoko', 5: 'sh', 6: 'sh', 8: 'sh'}

SUBS = {
    0: [['אפס! המונה עומד!'], ['אין נזילה!']],
    1: [['אלף מאתיים שקל מים.'], ['על חתול אחד?!']],
    2: [['סגרתי הכול.'], ['המונה לא זז.']],
    3: [['אצלי שלושים שקל.'], ['אני מתקלח אצל השכנים.']],
    4: [['שרית?!'], ['גם בתאגיד המים?!']],
    5: [['בדקתי, מותק.'], ['אין נזילה.']],
    6: [['מבטלת לך את החיוב,'], ['חמוד.']],
    7: [['סוף סוף...'], ['מגיע לי אמבטיה.']],
    8: [['רגע, מותק...'], ['זה מסתובב.']],
    9: [['...בריכה, אחי.']],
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
        if li == 7: b = min(b, HOLD[0] + 0.05)
        if li == 9: b = min(b, FOLLOW - 0.02)
        SUB_TIMES.append((a, b, c, li))

SHOTS = [('close', 0.0, COLD_END), ('rewind', COLD_END, T0), ('wide', T0, L[2]), ('meter', L[2], L[3]),
         ('wide', L[3], TECH), ('wide', TECH, L[5]), ('two', L[5], TAB), ('tablet', TAB, PEAK), ('close', PEAK, BREAK),
         ('wide', BREAK, BWIDE), ('meter', BWIDE, TAG), ('shoko', TAG, DUR + 1)]
HOOK = ['חשבון מים 1,200 שקל?', 'הפעם מבטלים אותו']     # §X 2: a number + the hope, never the outcome
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]                # §X 8: gone before the want line (which says the number)
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['מחר: הרכבת לתל אביב', 'הוא יספיק?']

def shot(t):
    for name, a, b in SHOTS:
        if a <= t < b: return name, a, b
    return SHOTS[-1]

def story_t(t):
    """the cold open replays the dial-check moment (the clock shows that story time)"""
    return L[2] + 0.2 + t if t < COLD_END else t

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
    rot = 0.0
    if t < COLD_END:                                          # yelling at the frozen dial
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-22, sweat=0.6, look=(-34, -10))
        rot = 5 * math.sin(t * 9)
    elif t < L[3]:                                            # the want: the bill
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-16, sweat=0.8, look=(-20, 24))
    elif t < TECH:                                            # Shoko talks; he photographs the meter
        st.update(lid=0.25, pupil='normal', brow='annoyed', mouth='flat', ear_dy=-8, sweat=0.4, look=(-30, -6))
    elif t < L[5]:                                            # "שרית?!"
        st.update(lid=0.0, pupil='tiny', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-26, sweat=0.6, look=(34, 0))
    elif t < PEAK:                                            # hope
        st.update(lid=0.1, pupil='big', brow='up', mouth='smile_small', ear_dy=-14, look=(30, 10), blush=0.4)
    elif t < BREAK:                                           # the peak: eyes closed, bliss
        st.update(lid=0.97, pupil='normal', brow='none', mouth=mouth_of(t, 'cat', 'smile', 'smile'), ear_dy=-6, look=(0, 0), blush=0.8)
        rot = -6
    else:                                                     # frozen face
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='none' if u < 0.9 else 'sad', mouth='flat', ear_droop=clamp((u - 0.4) / 0.8) * 0.7,
                  look=(-30, 10), twitch=(u > 0.9 and int(t * 12) % 2 == 0), sweat=1.0)
    return st, rot

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.55, brow='annoyed', mouth='munch' if int(t * 5) % 2 else 'smile_small', look=(14, 16), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    if BREAK <= t < TAG: st.update(lid=0.4, look=(10, 30), mouth='goofy')
    if t >= TAG: st.update(lid=0.5, look=(-10, 6))
    return st

def sharit_state(t, tablet=True):
    st = SH.base(); st.update(snack=False, mouth='lazy', lid=0.55, look=(-16, 4), hand_l=(170, 760), hand_r=(520, 640), rot=0.0)
    if voice_v(t, 'sh') > 0.12: st['mouth'] = 'talk'
    if GOLDT <= t < BREAK: st.update(mouth='grin' if voice_v(t, 'sh') <= 0.12 else 'talk', lid=0.45)
    if t >= BREAK: st.update(lid=0.12, look=(-30, 10), rot=-4)
    return st

# ------------------------------------------------------------------ props
def duck(d, c, sc=1.0, ang=0.0):
    """the yellow rubber duck (THE PLANT)"""
    x, y = c
    E(d, x, y + 6 * sc, 44 * sc, 30 * sc, fill=(255, 214, 40), outline=(120, 84, 0), width=4 * sc)
    E(d, x + 26 * sc, y - 26 * sc, 24 * sc, 22 * sc, fill=(255, 214, 40), outline=(120, 84, 0), width=4 * sc)
    poly(d, [(x + 46 * sc, y - 28 * sc), (x + 66 * sc, y - 22 * sc), (x + 46 * sc, y - 16 * sc)], fill=(255, 130, 30), outline=(120, 64, 0), width=3 * sc)
    E(d, x + 32 * sc, y - 32 * sc, 4 * sc, 4 * sc, fill=(20, 20, 20))
    line(d, [(x - 14 * sc, y + 2 * sc), (x + 10 * sc, y + 10 * sc)], (220, 170, 20), 4 * sc)

def towel(d, x, y, sc=1.0, with_duck=True):
    """a towel over the ginger's shoulder (image right), the duck sitting on it"""
    poly(d, [(x - 60 * sc, y - 40 * sc), (x + 70 * sc, y - 60 * sc), (x + 90 * sc, y + 160 * sc), (x - 20 * sc, y + 170 * sc)],
         fill=(120, 190, 230), outline=(30, 70, 110), width=5 * sc)
    for k in range(3): line(d, [(x - 10 * sc + k * 4, y + (110 + k * 16) * sc), (x + 84 * sc, y + (104 + k * 16) * sc)], (250, 250, 250), 5 * sc)
    if with_duck: duck(d, (x + 4 * sc, y - 70 * sc), 0.95 * sc)

def dial(img, c, r, t, spin=0.0, reading='01284'):
    """the water meter: a brass ring, a white face, the odometer window and the red star wheel"""
    d = ImageDraw.Draw(img)
    x, y = c
    E(d, x, y, r * 1.12, r * 1.12, fill=(176, 140, 60), outline=(70, 50, 14), width=max(3, r * 0.05))
    E(d, x, y, r, r, fill=(244, 244, 238), outline=(60, 60, 64), width=max(2, r * 0.025))
    for k in range(10):
        a = math.radians(k * 36 - 90)
        line(d, [(x + r * 0.82 * math.cos(a), y + r * 0.82 * math.sin(a)), (x + r * 0.92 * math.cos(a), y + r * 0.92 * math.sin(a))], (40, 40, 46), max(2, r * 0.03))
    ow, oh = r * 1.05, r * 0.28
    d.rounded_rectangle([S(x - ow / 2), S(y - r * 0.48), S(x + ow / 2), S(y - r * 0.48 + oh)], radius=S(oh * 0.2), fill=(20, 20, 24))
    n = len(reading)
    for k, ch in enumerate(reading):
        cx = x - ow / 2 + ow * (k + 0.5) / n
        if spin > 0 and k >= n - 2:
            r_ = random.Random(int(t * 40) + k); ch = str(r_.randint(0, 9))
        d.text((S(cx), S(y - r * 0.48 + oh / 2)), ch, font=font(S(oh * 0.8), 900), fill=WHITE if k < n - 1 else (255, 90, 80), anchor='mm')
    # the star wheel (turns when water runs)
    sc_ = (x, y + r * 0.35); sr = r * 0.30
    ang = spin * t * 2200
    if spin > 0:
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        E(od, sc_[0], sc_[1], sr, sr, fill=(230, 40, 40, 120)); img.alpha_composite(ov); d = ImageDraw.Draw(img)
    for k in range(6):
        a = math.radians(ang + k * 60)
        poly(d, [sc_, (sc_[0] + sr * math.cos(a - 0.25), sc_[1] + sr * math.sin(a - 0.25)), (sc_[0] + sr * math.cos(a + 0.25), sc_[1] + sr * math.sin(a + 0.25))],
             fill=(220, 40, 40) if spin == 0 else (220, 40, 40, 160))
    E(d, sc_[0], sc_[1], sr * 0.18, sr * 0.18, fill=(40, 40, 44))
    # the needle
    na = math.radians(-90 + (spin * t * 1500 if spin else 12))
    line(d, [(x, y), (x + r * 0.7 * math.cos(na), y + r * 0.7 * math.sin(na))], (200, 30, 30), max(3, r * 0.04))
    E(d, x, y, r * 0.06, r * 0.06, fill=(40, 40, 44))
    if spin > 0:                                         # motion lines
        for k in range(3):
            a0 = (t * 900 + k * 120) % 360
            d.arc([S(x - r * 1.28), S(y - r * 1.28), S(x + r * 1.28), S(y + r * 1.28)], a0, a0 + 50, fill=(255, 90, 80), width=iw(max(3, r * 0.04)))

def bill(d, c, sc=1.0, ang=-8):
    x, y = c
    pts = xform([(-110 * sc, -150 * sc), (110 * sc, -150 * sc), (110 * sc, 150 * sc), (-110 * sc, 150 * sc)], x, y, ang)
    poly(d, pts, fill=(250, 250, 246), outline=(40, 40, 46), width=5 * sc)
    d.text((S(x + 6 * sc), S(y - 100 * sc)), 'חשבון מים', font=font(S(30 * sc), 900), fill=(30, 90, 170), anchor='mm')
    for k in range(3): line(d, [(x - 80 * sc, y + (-50 + k * 26) * sc), (x + 80 * sc, y + (-56 + k * 26) * sc)], (190, 190, 196), 4 * sc)
    d.text((S(x + 10 * sc), S(y + 80 * sc)), '1,200 ₪', font=font(S(54 * sc), 900), fill=RED, anchor='mm')

def phone(d, c, sc=1.0):
    x, y = c
    d.rounded_rectangle([S(x - 40 * sc), S(y - 70 * sc), S(x + 40 * sc), S(y + 70 * sc)], radius=S(12 * sc), fill=(24, 24, 30), outline=(6, 6, 8), width=iw(4))
    d.rounded_rectangle([S(x - 32 * sc), S(y - 60 * sc), S(x + 32 * sc), S(y + 58 * sc)], radius=S(8 * sc), fill=(70, 120, 200))

# ------------------------------------------------------------------ bodies
def stand(img, x, yf, pal, st, i, f=0.62, rot=0.0, lean=0.0, shades='none', pick=False, wob=0.0, arm=None):
    """a standing cat (feet at yf), body scaled to the head size f"""
    s = f / 0.62
    d = ImageDraw.Draw(img)
    bx, by = x + lean * 30 * s, yf - 230 * s
    for sx in (-1, 1): capsule(d, (bx + sx * 50 * s, by + 120 * s), (x + sx * 60 * s, yf - 10 * s), 54 * s, pal['FUR'], pal['OUT'], 4)
    E(d, bx, by, 150 * s, 200 * s, fill=pal['FUR'], outline=pal['OUT'], width=6)
    E(d, bx, by + 30 * s, 72 * s, 130 * s, fill=pal['CREAM'])
    if arm: arm(d, (bx, by), s)
    head(img, st, i, bx + lean * 20 * s, by - 250 * s, f, rot, pal, shades=shades, pick=pick, wob=wob)
    return (bx, by, s)

def sit(img, x, y, pal, st, i, f=0.5, shades='up', pick=True, wob=0.0, arm=None):
    """Shoko sitting on a step: body at (x, y), feet two steps lower"""
    s = f / 0.62
    d = ImageDraw.Draw(img)
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    E(od, x + 10 * s, y + 140 * s, 190 * s, 40 * s, fill=(40, 36, 30, 90)); img.alpha_composite(ov); d = ImageDraw.Draw(img)
    for sx in (-1, 1): capsule(d, (x + sx * 50 * s, y + 120 * s), (x + sx * 80 * s + 60 * s, y + 260 * s), 52 * s, pal['FUR'], pal['OUT'], 4)
    E(d, x, y, 140 * s, 170 * s, fill=pal['FUR'], outline=pal['OUT'], width=6)
    E(d, x, y + 20 * s, 66 * s, 110 * s, fill=pal['CREAM'])
    if arm: arm(d, (x, y), s)
    head(img, st, i, x, y - 230 * s, f, 0.0, pal, shades=shades, pick=pick, wob=wob)

def vest(lay):
    """Sharit's utility vest (hi-vis), drawn onto her layer"""
    d = ImageDraw.Draw(lay)
    OR = (255, 128, 24); ORD = (150, 60, 0); SIL = (220, 224, 230)
    for side in (-1, 1):
        cx = 350
        pts = [(cx + side * 220, 560), (cx + side * 120, 494), (cx + side * 62, 520), (cx + side * 70, 900), (cx + side * 240, 900)]
        poly(d, pts, fill=OR, outline=ORD, width=6)
        for yy in (700, 790):
            poly(d, [(cx + side * 66, yy), (cx + side * 236, yy), (cx + side * 238, yy + 26), (cx + side * 67, yy + 26)], fill=SIL)
    d.rounded_rectangle([S(150), S(600), S(270), S(650)], radius=S(6), fill=(250, 250, 248), outline=(60, 60, 70), width=iw(3))
    d.text((S(210), S(625)), 'מים', font=font(S(30), 900), fill=(30, 90, 170), anchor='mm')

def sharit_layer(t, i, sc=0.75):
    lay = SH.draw(sharit_state(t), i)
    vest(lay)
    return lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.BICUBIC)

def tablet_small(d, c, sc, t):
    x, y = c
    d.rounded_rectangle([S(x - 90 * sc), S(y - 62 * sc), S(x + 90 * sc), S(y + 62 * sc)], radius=S(12 * sc), fill=(24, 24, 30), outline=(6, 6, 8), width=iw(4))
    if t >= BREAK: col, txt = (230, 40, 40), 'צריכה חריגה'
    elif t >= GOLDT: col, txt = (40, 170, 80), 'בוטל ✓'
    else: col, txt = (240, 240, 244), 'ביטול חיוב'
    d.rounded_rectangle([S(x - 78 * sc), S(y - 50 * sc), S(x + 78 * sc), S(y + 50 * sc)], radius=S(8 * sc), fill=col)
    d.text((S(x), S(y)), txt, font=font(S(24 * sc), 900), fill=INK if t < GOLDT else WHITE, anchor='mm')

# ------------------------------------------------------------------ the stairwell (wide, high angle)
METER = (175, 975, 92)                     # dial centre + radius in the wide shot
DOOR_X = (600, 870); DOOR_Y = (600, 1440)
GX, GFOOT = 400, 1760                      # the ginger on the landing
SHX, SHY = 250, 560                        # Shoko sitting on the flight above
SHR_X = 840                                # Sharit, right edge of the landing

def build_stair_bg():
    img = Image.new('RGBA', (W * K, H * K), (190, 196, 172, 255)); d = ImageDraw.Draw(img)
    d.rectangle([0, S(1440), W * K, H * K], fill=(150, 142, 124))                    # the landing (high angle: lots of floor)
    for k in range(-4, 12):
        line(d, [(k * 140, 1440), (k * 140 - 220, 1920)], (128, 120, 104), 4)
    for yy in (1560, 1720, 1880): line(d, [(0, yy), (W, yy)], (128, 120, 104), 4)
    d.rectangle([0, S(1420), W * K, S(1446)], fill=(110, 104, 92))                     # skirting
    # the flight up (top left): steps + rail
    for k in range(9):
        x0 = -40 + k * 70; y0 = 760 - k * 62
        poly(d, [(x0 - 400, y0), (x0 + 70, y0), (x0 + 70, y0 + 62), (x0 - 400, y0 + 62)], fill=(166, 158, 140), outline=(110, 104, 92), width=4)
        d.rectangle([S(x0 - 400), S(y0), S(x0 + 70), S(y0 + 12)], fill=(188, 180, 162))
    line(d, [(-20, 640), (640, 70)], (60, 60, 66), 14)
    for k in range(8): line(d, [(40 + k * 80, 588 - k * 69), (40 + k * 80, 690 - k * 69)], (60, 60, 66), 8)
    # the meter cabinet (open), pipes
    d.rectangle([S(40), S(800), S(320), S(1160)], fill=(70, 74, 80), outline=(30, 30, 34), width=iw(6))
    poly(d, [(320, 800), (400, 830), (400, 1190), (320, 1160)], fill=(120, 124, 132), outline=(30, 30, 34), width=5)
    for py in (1090, 1120):
        line(d, [(40, py), (320, py)], (90, 140, 200), 16)
    # the door (closed), number plate
    d.rectangle([S(DOOR_X[0] - 20), S(DOOR_Y[0] - 20), S(DOOR_X[1] + 20), S(DOOR_Y[1])], fill=(230, 226, 210))
    d.rectangle([S(DOOR_X[0]), S(DOOR_Y[0]), S(DOOR_X[1]), S(DOOR_Y[1])], fill=(150, 98, 60), outline=(80, 50, 24), width=iw(6))
    d.rounded_rectangle([S(700), S(700), S(770), S(760)], radius=S(8), fill=(240, 220, 150), outline=(80, 50, 24), width=iw(3))
    d.text((S(735), S(730)), '7', font=font(S(40), 900), fill=INK, anchor='mm')
    E(d, 630, 1030, 14, 14, fill=(230, 200, 90), outline=(80, 60, 20), width=3)
    # the stair light
    d.rounded_rectangle([S(420), S(180), S(640), S(220)], radius=S(16), fill=(250, 250, 236), outline=(120, 120, 110), width=iw(3))
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    poly(od, [(420, 220), (640, 220), (900, 1440), (160, 1440)], fill=(255, 252, 220, 34))
    img.alpha_composite(ov)
    return img

def door_open(img, d, t, k=1.0, gush=0.0):
    """the doorway open: his bathroom, a tub full of bubbles (and the tap gushing after the peak)"""
    x0, x1 = DOOR_X; y0, y1 = DOOR_Y
    w = x1 - x0
    d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(214, 232, 236))
    for yy in range(int(y0), int(y1), 70): line(d, [(x0, yy), (x1, yy)], (180, 204, 210), 3)
    # the tub
    d.rounded_rectangle([S(x0 + 20), S(1120), S(x1 - 10), S(1330)], radius=S(40), fill=(250, 250, 252), outline=(100, 110, 120), width=iw(6))
    for k_ in range(9):
        r_ = random.Random(k_)
        E(d, x0 + 50 + k_ * (w - 80) / 8, 1120 + 10 * math.sin(t * 3 + k_), 34 + r_.uniform(0, 18), 30, fill=(255, 255, 255), outline=(190, 210, 230), width=3)
    # the tap
    line(d, [(x1 - 40, 1010), (x1 - 40, 1070), (x1 - 90, 1070)], (180, 186, 196), 16)
    E(d, x1 - 40, 1000, 18, 12, fill=(200, 40, 40) if gush else (60, 120, 220))
    if gush > 0:
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for j in range(6):
            yy = 1080 + ((t * 900 + j * 30) % 60)
            capsule(od, (x1 - 92, 1072), (x1 - 96 + 6 * math.sin(t * 40 + j), 1180), 26, (120, 190, 255, 200))
        img.alpha_composite(ov)
    # the door leaf, swung inwards (a strip on the left)
    poly(d, [(x0, y0), (x0 + w * 0.18 * (1 - k) + 26, y0 + 30), (x0 + w * 0.18 * (1 - k) + 26, y1 - 30), (x0, y1)], fill=(130, 84, 50), outline=(80, 50, 24), width=5)

def scene_wide(t, i):
    img = STAIR_BG.copy(); d = ImageDraw.Draw(img)
    spin = 1.0 if t >= BREAK else 0.0
    # the door: open for the plant (0.6 s) and from the peak on
    if DOOR[0] <= t < DOOR[1] or t >= TAP:
        door_open(img, d, t, 1.0, gush=1.0 if t >= TAP else 0.0); d = ImageDraw.Draw(img)
    dial(img, METER[:2], METER[2], t, spin)
    d = ImageDraw.Draw(img)
    # water on the landing after the break
    if t >= BREAK:
        u = clamp((t - BREAK) / 0.8)
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        E(od, 740, 1560, 220 * u + 10, 60 * u + 4, fill=(120, 190, 255, 120)); img.alpha_composite(ov); d = ImageDraw.Draw(img)
    # Shoko on the flight above, munching seeds
    def shoko_arm(d_, c, s):
        p = (c[0] + 90 * s, c[1] - 120 * s - 20 * abs(math.sin(t * 5)))
        capsule(d_, (c[0] + 60 * s, c[1] - 40 * s), p, 46 * s, SHOKO['FUR'], SHOKO['OUT'], 4); paw(d_, p, SHOKO, 0, 0.55 * s)
    sit(img, SHX, SHY, SHOKO, shoko_state(t), i, 0.46, shades='up', pick=False, wob=0, arm=shoko_arm)
    d = ImageDraw.Draw(img)
    for k in range(5):                                         # seed shells on the steps
        r_ = random.Random(k); E(d, 120 + r_.uniform(0, 300), 760 - r_.uniform(0, 60), 7, 4, fill=(40, 40, 44))
    # Sharit: from TECH, walks in from the right
    if t >= TECH:
        u = ease_out(clamp((t - TECH) / 0.45))
        lay = sharit_layer(t, i, 0.78)
        sx = lerp(1260, SHR_X, u)
        img.alpha_composite(lay, (int(S(sx) - lay.width / 2), int(S(1760) - lay.height)))
        d = ImageDraw.Draw(img)
        tablet_small(d, (sx - 130, 1500), 0.9, t)
    # the ginger
    gst, grot = ginger_state(t)
    def g_arm(d_, c, s):
        if t < L[3]:                                           # the bill
            p = (c[0] - 120 * s, c[1] - 160 * s)
            capsule(d_, (c[0] - 90 * s, c[1] - 60 * s), p, 54 * s, GINGER['FUR'], GINGER['OUT'], 4)
            bill(d_, (p[0] - 10, p[1] - 70), 0.85 * s); paw(d_, (p[0], p[1] + 30), GINGER, 0, 0.7 * s)
        elif t < TECH:                                         # the phone, aimed at the meter
            p = (c[0] - 170 * s, c[1] - 140 * s)
            capsule(d_, (c[0] - 90 * s, c[1] - 60 * s), p, 54 * s, GINGER['FUR'], GINGER['OUT'], 4)
            phone(d_, p, 0.9 * s); paw(d_, (p[0] + 10, p[1] + 40), GINGER, 0, 0.7 * s)
        elif t >= TAP:                                         # his own hand: through the door, on the tap
            p = (DOOR_X[1] - 60, 1010)
            capsule(d_, (c[0] + 90 * s, c[1] - 70 * s), p, 54 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d_, p, GINGER, -30, 0.75 * s)
    stand(img, GX if t < PEAK else GX + 80, GFOOT, GINGER, gst, i, 0.80, grot, lean=(0.6 if t >= PEAK else 0.0), arm=g_arm)
    d = ImageDraw.Draw(img)
    if t >= L[1] - 0.3 and t < BREAK:                           # the towel + duck stay on his shoulder (the plant)
        towel(d, GX + 110 + (80 if t >= PEAK else 0), 1250, 0.8, with_duck=True)
    if FLASH <= t < FLASH + 0.25:                               # the camera flash
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        E(od, 220, 1000, 300, 300, fill=(255, 255, 255, int(200 * (1 - (t - FLASH) / 0.25)))); img.alpha_composite(ov)
    return img

def scene_close(t, i):
    """the same set, the camera tight on the ginger + the dial (frame 0, and the peak)"""
    img = STAIR_BG.copy(); d = ImageDraw.Draw(img)
    if t >= TAP: door_open(img, d, t, 1.0, gush=1.0); d = ImageDraw.Draw(img)
    dial(img, (210, 1010), 150, t, 0.0)
    d = ImageDraw.Draw(img)
    gst, grot = ginger_state(t)
    def g_arm(d_, c, s):
        if t < COLD_END:                                       # pointing at the dial
            p = (c[0] - 240 * s, c[1] - 220 * s)
            capsule(d_, (c[0] - 90 * s, c[1] - 60 * s), p, 54 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d_, p, GINGER, -60, 0.75 * s)
        elif t >= TAP:
            p = (DOOR_X[1] - 60, 1010)
            capsule(d_, (c[0] + 90 * s, c[1] - 70 * s), p, 54 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d_, p, GINGER, -30, 0.75 * s)
    x = 470 if t < COLD_END else 520
    stand(img, x, 1900, GINGER, gst, i, 0.95, grot, lean=(0.8 if t >= PEAK else 0.0), arm=g_arm)
    d = ImageDraw.Draw(img)
    towel(d, x + 150, 1330, 1.0, with_duck=True)
    return img

def scene_meter(t, i):
    """insert: the dial filling the frame, the ginger's face peeking in (bottom right)"""
    img = METER_BG.copy()
    spin = 1.0 if t >= BREAK else 0.0
    dial(img, (540, 860), 360, t, spin)
    st = E3.base_state()
    if t < BREAK:
        st.update(lid=0.1, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-14, look=(-30, -30), red=0.0, blush=0.0, sweat=0.4)
    else:
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='sad' if u > 1.2 else 'none', mouth='flat', ear_droop=0.6, look=(-30, -30), red=0.0, blush=0.0, sweat=1.0,
                  twitch=(int(t * 12) % 2 == 0 and u > 1.2))
    head(img, st, i, 860, 1560 + 4 * math.sin(t * 20 * spin), 0.95, -8, GINGER, shades='none', pick=False)
    if t >= BREAK:                                              # water spraying from the pipe joint
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for j in range(8):
            a = -1.2 + j * 0.3; rr = 120 + 60 * ((t * 5 + j * 0.3) % 1)
            E(od, 540 + rr * math.cos(a) * 2.6, 1320 + rr * math.sin(a), 16, 16, fill=(120, 190, 255, 200))
        img.alpha_composite(ov)
    return img

def build_meter_bg():
    img = Image.new('RGBA', (W * K, H * K), (60, 64, 70, 255)); d = ImageDraw.Draw(img)
    for yy in range(0, 1920, 160): line(d, [(0, yy), (W, yy + 30)], (52, 56, 62), 6)
    for py in (1290, 1400):
        line(d, [(-20, py), (1100, py)], (90, 140, 200), 60); line(d, [(-20, py - 18), (1100, py - 18)], (150, 190, 230), 10)
    E(d, 540, 1345, 70, 120, fill=(170, 130, 50), outline=(70, 50, 14), width=6)
    return img

def scene_two(t, i):
    """two-shot: Sharit (right) checking with her tablet, the ginger hopeful (left)"""
    img = STAIR_BG.copy(); d = ImageDraw.Draw(img)
    dial(img, METER[:2], METER[2], t, 0.0)
    gst, grot = ginger_state(t)
    stand(img, 330, 1900, GINGER, gst, i, 0.92, grot)
    d = ImageDraw.Draw(img); towel(d, 330 + 140, 1360, 0.95, with_duck=True)
    lay = sharit_layer(t, i, 1.0)
    img.alpha_composite(lay, (int(S(800) - lay.width / 2), int(S(1940) - lay.height)))
    d = ImageDraw.Draw(img)
    tablet_small(d, (640, 1400), 1.3, t)
    return img

def scene_tablet(t, i):
    """insert: the tablet, Sharit's red-nailed finger over the button"""
    img = TAB_BG.copy(); d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 120, 520, 960, 1480
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(50), fill=(24, 24, 30), outline=(6, 6, 8), width=iw(10))
    d.rounded_rectangle([S(x0 + 40), S(y0 + 40), S(x1 - 40), S(y1 - 40)], radius=S(26), fill=(246, 248, 252))
    d.rectangle([S(x0 + 40), S(y0 + 40), S(x1 - 40), S(y0 + 150)], fill=(30, 90, 170))
    d.text((S(540), S(y0 + 95)), 'תאגיד המים · ביטול חיוב', font=font(S(46), 900), fill=WHITE, anchor='mm')
    d.text((S(540), S(800)), 'חיוב: 1,200 ₪', font=font(S(78), 900), fill=INK, anchor='mm')
    d.text((S(540), S(900)), 'סיבה: אין נזילה', font=font(S(50), 800), fill=(90, 90, 100), anchor='mm')
    gold = t >= GOLDT
    if gold:
        k = clamp((t - GOLDT) / 0.15)
        line(d, [(300, 800), (300 + 480 * k, 800)], RED, 12)
    bc = (540, 1180); sc = 1.0 + (0.12 * math.exp(-(t - GOLDT) * 10) if gold else 0.0)
    d.rounded_rectangle([S(bc[0] - 260 * sc), S(bc[1] - 90 * sc), S(bc[0] + 260 * sc), S(bc[1] + 90 * sc)], radius=S(90 * sc),
                        fill=GREEN if gold else (230, 60, 60), outline=(10, 10, 12), width=iw(6))
    d.text((S(bc[0]), S(bc[1])), 'בוטל ✓' if gold else 'בטל חיוב', font=font(S(int(72 * sc)), 900), fill=WHITE, anchor='mm')
    # her finger (red nail) comes down onto the button
    u = clamp((t - L[6]) / max(0.1, GOLDT - L[6]))
    fy = lerp(1700, 1230, ease_in(u)) if t < GOLDT else 1230 + 20 * math.exp(-(t - GOLDT) * 8)
    capsule(d, (700, 1950), (560, fy), 110, SH.SKIN, SH.SKIN_O, 5)
    E(d, 560, fy - 30, 40, 52, fill=SH.NAIL, outline=SH.SKIN_O, width=4)
    return img

def scene_shoko(t, i):
    """the tag: Shoko on his step, the rubber duck in his paw, water running down the stairs below him"""
    img = STAIR_BG.copy(); d = ImageDraw.Draw(img)
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for k in range(5):
        yy = 760 + k * 40 + ((t * 120) % 40)
        poly(od, [(0, yy), (560, yy - 20), (560, yy + 16), (0, yy + 30)], fill=(120, 190, 255, 110))
    img.alpha_composite(ov); d = ImageDraw.Draw(img)
    def arm(d_, c, s):
        p = (c[0] + 150 * s, c[1] - 140 * s + 8 * math.sin(t * 6))
        capsule(d_, (c[0] + 70 * s, c[1] - 40 * s), p, 46 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        duck(d_, (p[0] + 10, p[1] - 50 * s), 1.1 * s, 0); paw(d_, p, SHOKO, 0, 0.6 * s)
    st = shoko_state(t); st['mouth'] = mouth_of(t, 'shoko', 'goofy', 'w')
    sit(img, SHX, SHY, SHOKO, st, i, 0.46, shades='down', pick=True, wob=4 * math.sin(t * 3), arm=arm)
    return img

def scene(t, i):
    name = shot(t)[0]
    if name == 'close': img = scene_close(t, i)
    elif name == 'meter': img = scene_meter(t, i)
    elif name == 'two': img = scene_two(t, i)
    elif name == 'tablet': img = scene_tablet(t, i)
    elif name == 'shoko': img = scene_shoko(t, i)
    else: img = scene_wide(t, i)
    for c_ in (CHK1, CHK2, CHK3, GOLDT):
        if c_ <= t < c_ + 0.5: E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != GOLDT else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < BREAK: E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 200
CHIPS = [('מונה', 820, CHK1), ('טופס', 540, CHK2), ('טכנאית', 260, CHK3)]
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

def stamp(frame, t):
    """§X 6: the red stamp over the three gold chips (readable without sound)"""
    if not (STAMP <= t < TAG): return
    u = t - STAMP
    sc = 1.0 + 1.4 * math.exp(-u * 16)
    lay = Image.new('RGBA', (760, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, 750, 190], radius=26, outline=(220, 30, 40, 235), width=14)
    d.text((380, 100), 'צריכה חריגה', font=font(110, 900), fill=(220, 30, 40, 235), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 260)

CLOCK_LABEL = ['קריאת מונה', 'בעוד']
def clock_state(t):
    name = shot(t)[0]
    st = story_t(t)
    if name == 'rewind': return C.secs_left(st, ZERO), 'run', True
    s = C.secs_left(st, ZERO)
    return s, ('hot' if s <= 5 else 'run'), False

STAIR_BG = METER_BG = TAB_BG = PILL_EP = PILL_Q = PILL_SER = None
def init_all():
    global STAIR_BG, METER_BG, TAB_BG, PILL_EP, PILL_Q, PILL_SER
    B.init_all()
    STAIR_BG = build_stair_bg(); METER_BG = build_meter_bg()
    TAB_BG = STAIR_BG.filter(ImageFilter.GaussianBlur(S(18)))
    PILL_EP = HUD._pill(EP_LABEL, None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill(SERIES_LABEL, None, fill=(255, 255, 255), scale=0.8)

def camera(t):
    name, a, b = shot(t)
    z, cx, cy = 1.0, 540.0, 960.0
    pu = t - a
    if name == 'close':
        if a == 0.0:                                   # frame 0: tight, high, slightly Dutch (the crop does the tilt feel)
            z, cx, cy = 1.55 + 0.05 * t, 400, 1180
            if t < 0.3: z = 1.80 - 0.25 * ease_out(t / 0.3)
        else: z, cx, cy = 1.45 + 0.04 * pu, 560, 1200   # the peak
    elif name == 'wide':
        if a == T0: z, cx, cy = 1.12 + 0.02 * pu, 470, 1120
        elif a == L[3]: z, cx, cy = 1.10, 420, 1000    # Shoko + the ginger with the phone
        elif a == TECH: z, cx, cy = 1.06 + 0.01 * pu, 620, 1180
        elif a == BREAK: z, cx, cy = 1.04, 540, 1060   # the mute frame: dial spinning + his paw on the tap + Sharit
    elif name == 'meter': z, cx, cy = 1.0 + 0.03 * pu, 540, 960
    elif name == 'two': z, cx, cy = 1.08 + 0.02 * pu, 560, 1200
    elif name == 'tablet': z, cx, cy = 1.0 + 0.04 * pu, 540, 1000
    elif name == 'shoko': z, cx, cy = 1.85 + 0.05 * pu, 330, 600
    elif name == 'rewind': z, cx, cy = 1.10, 560 + 30 * math.sin(t * 90), 1100
    return z, cx, cy

def draw_frame(i):
    t = i / FPS
    name, a, b = shot(t)
    if name == 'rewind':
        u = (t - a) / (b - a)
        img = scene(lerp(L[2] + 0.3, T0 + 0.3, ease_in(u)), i)
    else: img = scene(t, i)
    z, ccx, ccy = camera(t)
    shake = 0.0
    if t < 0.5: shake = 12 * math.exp(-t * 5)
    for s_ in (GOLDT, BREAK, STAMP):
        if 0 <= t - s_ < 0.35: shake = 18 * math.exp(-(t - s_) * 7)
    if t >= BREAK and name == 'meter': shake = max(shake, 5)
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
    for s_ in (L[2], L[3], TECH, L[5], TAB, PEAK, BREAK, BWIDE, TAG):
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
            m.paste_center(frame, m.caption_layer(lines, 92 if t0 < FOLLOW else 80, col), W / 2, 290)
    chips(frame, t); stamp(frame, t)
    for t0, t1, lines, li in SUB_TIMES:
        if t0 <= t < t1:
            col = {'sh': SHARIT_SUB, 'shoko': SHOKO_SUB}.get(SPEAKER[li], WHITE)
            yy = 1560 if name not in ('tablet', 'meter') else 1730
            if name == 'shoko': yy = 1500
            m.paste_center(frame, B.sub_layer(lines, col), W / 2, yy)
    if t < COLD_END or (T0 <= t < L[2]):
        frame.alpha_composite(PILL_EP, (40, 70))
        frame.alpha_composite(PILL_SER, (40, 70 + PILL_EP.height + 6))
        frame.alpha_composite(PILL_Q, (W - 40 - PILL_Q.width, 70))
    if t < BREAK + 1.2 and t < FOLLOW:
        s, state, scr = clock_state(t)
        if t >= BREAK: s, state = 0, 'zero'
        C.draw(frame, CLOCK_LABEL, s, state, t, scr)
    return frame.convert('RGB')

# ------------------------------------------------------------------ audio: voices + SFX (no music)
SR = m.SR
def build_audio(path):
    n = int(DUR * SR) + SR; voice = np.zeros(n); sfx = np.zeros(n); add = m.add
    rng = np.random.default_rng(49)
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
    tt = tt_(DUR); add(sfx, np.sin(2 * np.pi * 100 * tt) * 0.5 + np.sin(2 * np.pi * 200 * tt) * 0.2, 0.0, 0.012)   # the stair light's hum
    for t_ in (L[2], L[3], TECH, TAB, PEAK, BWIDE, TAG): whoosh(t_ + 0.05, 0.07, 0.22)
    add(sfx, m.bandpass(nz(0.08), 1500, 7000) * np.exp(-tt_(0.08) * 40), FLASH, 0.25)          # the shutter
    for k in range(4): add(sfx, m.lowpass(nz(0.12), 400) * np.exp(-tt_(0.12) * 30), TECH + k * 0.14, 0.18)   # her footsteps
    tt = tt_(0.12); add(sfx, np.sin(2 * np.pi * 1400 * tt) * np.exp(-tt * 25), GOLDT - 0.05, 0.10)   # the tablet's beep
    check(CHK1, 0.15); check(CHK2, 0.16); check(CHK3, 0.17); add(sfx, thud(0.3), GOLDT - 0.05); check(GOLDT, 0.2, True)
    if DOOR[0] < DOOR[1]: add(sfx, m.lowpass(nz(0.3), 300) * np.sin(np.pi * tt_(0.3) / 0.3), DOOR[0], 0.05)   # the door creaks open
    heartbeat(HOLD[0] + 0.02); heartbeat(HOLD[0] + 0.26, 0.5)
    gl = DUR - TAP; add(sfx, m.bandpass(nz(gl), 300, 3000) * np.minimum(1, tt_(gl) / 0.1), TAP, 0.10)   # the tap gushing
    bl = DUR - BREAK; tb = tt_(bl)                                                         # the dial whirring like a fan
    add(sfx, (np.sin(2 * np.pi * np.cumsum(180 + 420 * np.minimum(1, tb / 0.6)) / SR) * 0.6 + m.bandpass(nz(bl), 800, 3000) * 0.4) * np.minimum(1, tb / 0.15), BREAK, 0.12)
    add(sfx, thud(0.5), BREAK); add(sfx, thud(0.6), STAMP)
    add(sfx, m.tone(82.4, 1.0, harm=((1, 1), (2, 0.6), (3, 0.4), (4, 0.2)), decay=2.2), TAG - 0.1, 0.08)
    out = voice + sfx
    out = out[:int(DUR * SR)]
    wl_ = 0.3; add(out, m.bandpass(nz(wl_), 500, 6000) * np.sin(np.pi * tt_(wl_) / wl_) ** 2 * 0.12, DUR - 0.28)
    out /= np.max(np.abs(out)) / 0.89
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(np.repeat(pcm[:, None], 2, axis=1).tobytes())
    ticks, prev = [], None
    for i in range(int(DUR * FPS)):
        tq = i / FPS; s, state, scr = clock_state(tq)
        if scr or tq >= BREAK: prev = None; continue
        if prev is not None and s != prev and s > 0: ticks.append(tq)
        prev = s
    C.add_ticks(path, ticks, loud_from=ZERO - 5.0, final=ZERO)

def _init_worker(): init_all()
def _render(i): return draw_frame(i).tobytes()

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'render'
    if mode == 'times':
        print('DUR', DUR, 'NF', NF, 'COLD_END', COLD_END, 'T0', round(T0, 2))
        print('L', {k: round(v, 2) for k, v in L.items()})
        print('CHK', [round(x, 2) for x in (CHK1, CHK2, CHK3, GOLDT)], 'DOOR', [round(x, 2) for x in DOOR], 'TECH', round(TECH, 2),
              'PEAK', round(PEAK, 2), 'TAP', round(TAP, 2), 'BREAK', round(BREAK, 2), 'STAMP', round(STAMP, 2), 'TAG', round(TAG, 2),
              'FOLLOW', round(FOLLOW, 2), 'tail', round(DUR - BREAK, 2))
        print('clock frame0', C.secs_left(story_t(0), ZERO), 'after rewind', C.secs_left(story_t(T0 + 0.01), ZERO))
        return
    if mode == 'test':
        init_all()
        times = [float(x) for x in sys.argv[2:]]
        frames = [draw_frame(min(NF - 1, int(round(tm * FPS)))) for tm in times]
        tw, th = W // 3, H // 3; cols = min(6, len(frames)); rows = math.ceil(len(frames) / cols)
        sheet = Image.new('RGB', (tw * cols, th * rows))
        for k, f in enumerate(frames): sheet.paste(f.resize((tw, th), Image.LANCZOS), ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep49_contact.png'))); print('ok'); return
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
