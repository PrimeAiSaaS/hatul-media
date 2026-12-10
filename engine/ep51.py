#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 51: אפליקציית התשלומים: השאלון — Series 2 "שוקו והג׳ינג׳י", season 2 ep3 (VOICED, built 10.12 by the
production agent). Bible Ep 51 block + §X (the ep47 recipe). No music.
Voices = voice bank 2026-12-07 lines 5100–5107 + stock 9000 "שנייה, מותק." + 9104 "רגע... מה?!" (voice/ep51_prep.py).
Want: keep the group money for grandma's birthday gift (5,400 ₪) in the app: fill the identity questionnaire before midnight.
Plant: his ID card on the coffee table half under Shoko's snack bag, "בתוקף עד: 3.12" (frame 0, again for 0.5 s when he
holds it up to the camera). Clock: clock_overlay 'עד' / 'חצות', real seconds, 00:00 on the red screen.
Climb: פרטים ✓ → סלפי ✓ (Shoko photobombs) → (twist: the help-chat avatar is Sharit) → תעודה ✓ gold.
Break (plant_payoff): red "תעודת זהות לא בתוקף · השאלון נדחה", 00:00, "400 ₪ הועברו לבנק". Tag ≤ 0.5 s later: Shoko's envelope.
Hook: experiment arm B (meta/experiment exp-20261207-hook, F14 "מי ש...:").
  python3 voice/ep51_prep.py
  python3 ep51.py times | test t1 t2 ... | render   -> out/ep51_shealon.mp4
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
from make_video import (W, H, K, FPS, S, iw, E, poly, line, capsule, lerp, clamp, epoly, xform,
                        ease_io, ease_out, ease_in, font, WHITE, INK)

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = m.OUTDIR
VDIR = os.path.join(HERE, 'voice', 'ep51', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52); BLUE = (40, 110, 220)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '434'))
EP_LABEL = 'פרק 51'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep51_shealon')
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
COLD_END = round(D[0] + 0.30, 2)            # cold open = 5100 "סלפי! תעודה! עוד שאלה אחת!" (tight two-shot over the phone)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # the want: "חמשת אלפים וארבע מאות. המתנה של סבתא."
CHK1 = L[1] + D[1] - 1.25                   # פרטים ✓ (name + address filled)
L[2] = L[1] + D[1] + 0.06                   # the stakes: "עד חצות. או שהכסף עף לבנק."
L[3] = L[2] + D[2] + 0.06                   # Shoko: "אחי, תחייך. זה בשביל סבתא." — the selfie, he photobombs
CHK2 = L[3] + D[3] - 0.22                   # סלפי ✓ (flash)
L['0b'] = L[3] + D[3] + 0.06                # the cold open in context
L[4] = L['0b'] + D[0] + 0.06                # the twist: the help chat — Sharit
L[5] = L[4] + D[4] + 0.06                   # "שרית?! גם באפליקציה?!"
L[6] = L[5] + D[5] + 0.06                   # the ID photo: "צילמתי! שלחתי!"
CHK3 = L[6] + D[6] - 0.12; GOLDT = CHK3 + 0.04   # תעודה ✓ gold
L[90] = L[6] + D[6] + 0.34                  # the peak: "שנייה, מותק." (the spinner "מאמתים...")
HOLD = (L[90] + D[90] + 0.02, L[90] + D[90] + 0.44)
BREAK = HOLD[1]                             # 00:00: the red screen
ZERO = BREAK
L[104] = BREAK + 0.18                       # "רגע... מה?!"
TAG = L[104] + D[104] + 0.05                # Shoko's envelope
STAMP = TAG - 0.45
L[7] = TAG + 0.10                           # "אני עם מזומן."
FOLLOW = L[7] + D[7] - 0.25
DUR = round(L[7] + D[7] + 0.70, 2)
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(0, 0.0), (1, L[1]), (2, L[2]), (3, L[3]), (0, L['0b']), (4, L[4]), (5, L[5]), (6, L[6]), (90, L[90]), (104, L[104]), (7, L[7])]
SPEAKER = {0: 'cat', 1: 'cat', 2: 'cat', 5: 'cat', 6: 'cat', 104: 'cat', 3: 'shoko', 7: 'shoko', 4: 'sh', 90: 'sh'}

SUBS = {
    0: [['סלפי! תעודה!'], ['עוד שאלה אחת!']],
    1: [['חמשת אלפים וארבע מאות.'], ['המתנה של סבתא.']],
    2: [['עד חצות.'], ['או שהכסף עף לבנק.']],
    3: [['אחי, תחייך.'], ['זה בשביל סבתא.']],
    4: [['אני פה לעזור, מותק.'], ['צלם תעודה.']],
    5: [['שרית?!'], ['גם באפליקציה?!']],
    6: [['צילמתי!'], ['שלחתי!']],
    7: [['אני עם מזומן.']],
    90: [['שנייה, מותק.']],
    104: [['רגע... מה?!']],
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
        if li == 90: b = min(b, HOLD[0] + 0.05)
        if li == 7: b = min(b, FOLLOW - 0.02)
        SUB_TIMES.append((a, b, c, li))

SHOTS = [('tight', 0.0, COLD_END), ('rewind', COLD_END, T0), ('sofa', T0, CHK1 - 0.10), ('app', CHK1 - 0.10, L[2]), ('sofab', L[2], L[2] + 1.4), ('app2', L[2] + 1.4, L[3]),
         ('selfie', L[3], L['0b']), ('sofa2', L['0b'], L[4]), ('chat', L[4], L[5]), ('sofa3', L[5], L[6]),
         ('idshot', L[6], L[90]), ('peak', L[90], BREAK), ('red', BREAK, TAG), ('tag', TAG, DUR + 1)]
HOOK = ['מי שמילא שאלון זיהוי:']                       # arm B (F14), one line; the first spoken line says something else
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['מחר: רבע שעה חנייה', 'ליד הדואר']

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
    s_t = story_t(t)
    if t < COLD_END:                                          # the cold open: loud, the phone in his face
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(s_t, 'cat', 'w', 'w'), ear_dy=-24, sweat=0.9, look=(0, 20))
    elif t < CHK2:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-18, sweat=0.7, look=(0, 20))
    elif t < L[4]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile_small', 'w'), ear_dy=-20, sweat=0.8, look=(0, 20))
    elif t < L[5]:
        st.update(lid=0.0, pupil='normal', brow='up', mouth='flat', ear_dy=-24, sweat=0.6, look=(0, 22))
    elif t < L[6]:                                            # "שרית?! גם באפליקציה?!"
        st.update(lid=0.0, pupil='tiny', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-28, sweat=0.8, look=(20, 0))
    elif t < L[90]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile_small', 'w'), ear_dy=-22, sweat=0.6, look=(0, 20), blush=0.4)
    elif t < BREAK:                                           # the peak: eyes closed, paw on heart
        st.update(lid=0.97, pupil='normal', brow='none', mouth='smile_small', ear_dy=-8, look=(0, 0), blush=0.8)
    else:
        u = t - BREAK
        mo = mouth_of(t, 'cat', 'flat', 'w')
        st.update(lid=0.0, pupil='tiny', brow='up' if u < 1.0 else 'sad', mouth=mo, ear_droop=clamp((u - 0.5) / 0.8) * 0.7,
                  look=(0, 10), twitch=(u > 1.2 and int(t * 12) % 2 == 0), sweat=1.0)
    return st

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.55, brow='annoyed', mouth='munch' if int(t * 5) % 2 else 'smile_small', look=(-14, 10), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    if CHK2 - 0.8 <= t < CHK2 + 0.2: st.update(mouth='goofy', lid=0.3)
    if BREAK <= t < TAG: st.update(lid=0.45, mouth='goofy', look=(14, 6))
    if t >= TAG: st.update(lid=0.5, look=(-10, 6), mouth=mouth_of(t, 'shoko', 'smile_small', 'w'))
    return st

# ------------------------------------------------------------------ props
def id_card(d, c, sc=1.0, ang=0.0, valid=True, big=False):
    """the ID card (THE PLANT): 'בתוקף עד: 3.12' readable"""
    x, y = c
    w_, h_ = 300 * sc, 190 * sc
    pts = xform([(-w_ / 2, -h_ / 2), (w_ / 2, -h_ / 2), (w_ / 2, h_ / 2), (-w_ / 2, h_ / 2)], x, y, ang)
    poly(d, pts, fill=(238, 244, 250), outline=(40, 60, 100), width=5 * sc)
    def P_(dx, dy): return xform([(dx * sc, dy * sc)], x, y, ang)[0]
    p0 = P_(0, -h_ / 2 / sc + 24)
    poly(d, xform([(-w_ / 2, -h_ / 2), (w_ / 2, -h_ / 2), (w_ / 2, -h_ / 2 + 44 * sc), (-w_ / 2, -h_ / 2 + 44 * sc)], x, y, ang), fill=(40, 110, 220))
    c1 = P_(0, -h_ / 2 / sc + 22)
    d.text((S(c1[0]), S(c1[1])), 'תעודת זהות', font=font(S(int(26 * sc)), 900), fill=WHITE, anchor='mm')
    ph = P_(-80, 10)
    E(d, ph[0], ph[1], 42 * sc, 52 * sc, fill=(210, 216, 226), outline=(60, 70, 90), width=3 * sc)
    E(d, ph[0], ph[1] - 10 * sc, 16 * sc, 16 * sc, fill=(150, 156, 170))
    for k_ in range(2):
        a = P_(40 - 20, -10 + k_ * 20); b = P_(120, -10 + k_ * 20)
        line(d, [a, b], (160, 168, 184), 5 * sc)
    c2 = P_(40, 62)
    d.text((S(c2[0]), S(c2[1])), 'בתוקף עד: 3.12', font=font(S(int(24 * sc)), 900), fill=RED if not valid else (30, 40, 70), anchor='mm')

def snack_bag(d, c, sc=1.0, ang=0.0):
    SH.snack_bag(d, c, ang, sc)

def phone_back(d, c, w, h, ang=0.0):
    x, y = c
    pts = xform([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], x, y, ang)
    poly(d, pts, fill=(36, 38, 48), outline=(8, 8, 12), width=6)
    cc = xform([(-w / 2 + 50, -h / 2 + 50)], x, y, ang)[0]
    E(d, cc[0], cc[1], 26, 26, fill=(14, 14, 18), outline=(70, 72, 84), width=4); E(d, cc[0], cc[1], 10, 10, fill=(60, 80, 130))

def phone_screen_content(d, box, t, mode, sc=1.0):
    """the app UI inside box=(x0,y0,x1,y1) (world units). mode: 'details' | 'wait' | 'spin' | 'red' | 'gold'"""
    x0, y0, x1, y1 = box
    w_ = x1 - x0; cx = (x0 + x1) / 2
    if mode == 'red': bg = (206, 36, 46)
    elif mode == 'gold': bg = (36, 150, 84)
    else: bg = (244, 247, 252)
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(30 * sc), fill=bg)
    ink = WHITE if mode in ('red', 'gold') else INK
    d.text((S(x0 + 30 * sc), S(y0 + 34 * sc)), '4.12', font=font(S(int(26 * sc)), 800), fill=ink, anchor='lm')
    d.text((S(x1 - 30 * sc), S(y0 + 34 * sc)), '23:5', font=font(S(int(26 * sc)), 800), fill=ink, anchor='rm')
    hy = y0 + 110 * sc
    d.text((S(cx), S(hy)), 'אפליקציית התשלומים', font=font(S(int(40 * sc)), 900), fill=ink, anchor='mm')
    d.text((S(cx), S(hy + 52 * sc)), 'קבוצת מתנה לסבתא', font=font(S(int(28 * sc)), 700), fill=ink if mode in ('red', 'gold') else (90, 96, 110), anchor='mm')
    if mode in ('details', 'wait'):
        d.text((S(cx), S(hy + 150 * sc)), '5,400 ₪', font=font(S(int(96 * sc)), 900), fill=BLUE, anchor='mm')
        d.text((S(cx), S(hy + 235 * sc)), 'מעל 5,000 ₪ צריך שאלון זיהוי', font=font(S(int(28 * sc)), 800), fill=(90, 96, 110), anchor='mm')
        steps = [('פרטים', CHK1), ('סלפי', CHK2), ('תעודה', CHK3)]
        for k_, (lab, tk) in enumerate(steps):
            yy = hy + 330 * sc + k_ * 92 * sc
            ok = t >= tk
            d.rounded_rectangle([S(x0 + 40 * sc), S(yy - 34 * sc), S(x1 - 40 * sc), S(yy + 34 * sc)], radius=S(34 * sc), fill=(226, 252, 232) if ok else (232, 236, 244), outline=(160, 168, 186), width=iw(3))
            d.text((S(x1 - 100 * sc), S(yy)), lab, font=font(S(int(34 * sc)), 900), fill=INK, anchor='rm')
            bx = x0 + 100 * sc
            if ok:
                E(d, bx, yy, 22 * sc, 22 * sc, fill=GREEN); d.line([(S(bx - 11 * sc), S(yy)), (S(bx - 3 * sc), S(yy + 9 * sc)), (S(bx + 12 * sc), S(yy - 10 * sc))], fill=WHITE, width=iw(7 * sc), joint='curve')
            else: E(d, bx, yy, 20 * sc, 20 * sc, fill=None, outline=(150, 156, 172), width=4 * sc)
    elif mode == 'spin':
        cy_ = (y0 + y1) / 2
        for k_ in range(10):
            a = math.radians(k_ * 36 - t * 480)
            r_ = 10 * sc * (0.4 + 0.6 * ((k_ / 10 + t * 1.6) % 1))
            E(d, cx + 96 * sc * math.cos(a), cy_ + 96 * sc * math.sin(a), r_, r_, fill=BLUE)
        d.text((S(cx), S(cy_ + 190 * sc)), 'מאמתים...', font=font(S(int(56 * sc)), 900), fill=INK, anchor='mm')
    elif mode == 'red':
        cy_ = (y0 + y1) / 2
        d.text((S(cx), S(cy_ - 110 * sc)), 'תעודת זהות', font=font(S(int(44 * sc)), 900), fill=WHITE, anchor='mm')
        d.text((S(cx), S(cy_ - 40 * sc)), 'לא בתוקף', font=font(S(int(62 * sc)), 900), fill=WHITE, anchor='mm')
        d.text((S(cx), S(cy_ + 70 * sc)), 'השאלון נדחה', font=font(S(int(36 * sc)), 800), fill=WHITE, anchor='mm')
        d.rounded_rectangle([S(x0 + 40 * sc), S(cy_ + 150 * sc), S(x1 - 40 * sc), S(cy_ + 240 * sc)], radius=S(24 * sc), fill=(120, 14, 22))
        d.text((S(cx), S(cy_ + 195 * sc)), '400 ₪ הועברו לבנק', font=font(S(int(30 * sc)), 900), fill=WHITE, anchor='mm')
    elif mode == 'gold':
        cy_ = (y0 + y1) / 2
        d.text((S(cx), S(cy_)), 'נשלח ✓', font=font(S(int(100 * sc)), 900), fill=WHITE, anchor='mm')

# ------------------------------------------------------------------ the living room
def build_room_bg():
    img = Image.new('RGBA', (W * K, H * K), (22, 28, 58, 255)); d = ImageDraw.Draw(img)
    for yy in range(0, 1500, 6):
        a = yy / 1500; col = (int(lerp(30, 18, a)), int(lerp(38, 24, a)), int(lerp(80, 52, a)))
        d.rectangle([0, S(yy), S(W), S(yy + 6)], fill=col)
    d.rectangle([S(60), S(180), S(380), S(620)], fill=(24, 40, 90), outline=(70, 70, 86), width=iw(10))     # the window at night
    E(d, 250, 330, 44, 44, fill=(246, 240, 210)); E(d, 268, 322, 44, 44, fill=(24, 40, 90))
    for k in range(5): line(d, [(60, 250 + k * 80), (380, 250 + k * 80)], (50, 56, 80), 4)
    d.rectangle([0, S(1500), S(W), S(H)], fill=(58, 46, 46))                                                  # floor
    d.rectangle([0, S(1490), S(W), S(1510)], fill=(40, 32, 34))
    # the sofa back
    d.rounded_rectangle([S(-40), S(820), S(W + 40), S(1480)], radius=S(90), fill=(126, 58, 52), outline=(60, 24, 24), width=iw(8))
    for k in range(3): d.rounded_rectangle([S(10 + k * 350), S(860), S(340 + k * 350), S(1260)], radius=S(60), fill=(146, 72, 62), outline=(80, 34, 32), width=iw(5))
    d.rounded_rectangle([S(-40), S(1250), S(W + 40), S(1520)], radius=S(70), fill=(136, 64, 58), outline=(60, 24, 24), width=iw(8))   # the seat
    # lamp (right)
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for k in range(7): E(od, 980, 640, 340 - k * 40, 340 - k * 40, fill=(255, 210, 120, 10))
    img.alpha_composite(ov); d = ImageDraw.Draw(img)
    line(d, [(980, 700), (980, 1480)], (40, 36, 40), 14); poly(d, [(920, 700), (1040, 700), (1010, 600), (950, 600)], fill=(250, 226, 160), outline=(120, 96, 50), width=5)
    return img

def coffee_table(img):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([S(-20), S(1540), S(W + 20), S(1640)], radius=S(24), fill=(150, 104, 62), outline=(70, 44, 22), width=iw(7))
    d.rectangle([S(-20), S(1610), S(W + 20), S(1640)], fill=(120, 80, 46))
    d.rectangle([S(60), S(1640), S(110), S(1920)], fill=(110, 74, 42)); d.rectangle([S(970), S(1640), S(1020), S(1920)], fill=(110, 74, 42))

def sit_ginger(img, x, y, st, i, f=0.8, ang=0.0, phone='back', paw_heart=False):
    """the ginger sitting on the sofa, the phone big in both paws (screen toward him: we see its back)"""
    s = f / 0.62
    d = ImageDraw.Draw(img)
    bx, by = x, y
    E(d, bx, by, 150 * s, 190 * s, fill=GINGER['FUR'], outline=GINGER['OUT'], width=6)
    E(d, bx, by + 30 * s, 72 * s, 124 * s, fill=GINGER['CREAM'])
    for sx in (-1, 1): capsule(d, (bx + sx * 60 * s, by + 150 * s), (bx + sx * 100 * s, by + 280 * s), 56 * s, GINGER['FUR'], GINGER['OUT'], 4)
    pc = (bx, by + 20 * s)
    if paw_heart:
        capsule(d, (bx + 100 * s, by - 90 * s), (bx + 14 * s, by - 20 * s), 50 * s, GINGER['FUR'], GINGER['OUT'], 4)
        paw(d, (bx + 14 * s, by - 20 * s), GINGER, 0, 0.7 * s)
        capsule(d, (bx - 100 * s, by - 90 * s), (bx - 150 * s, by + 110 * s), 50 * s, GINGER['FUR'], GINGER['OUT'], 4)
    elif phone == 'back':
        phone_back(d, pc, 300 * s, 470 * s, ang)
        for sx in (-1, 1):
            capsule(d, (bx + sx * 110 * s, by - 90 * s), (bx + sx * 150 * s, by + 80 * s), 50 * s, GINGER['FUR'], GINGER['OUT'], 4)
            paw(d, (bx + sx * 150 * s, by + 80 * s), GINGER, 0, 0.7 * s)
    elif phone == 'red':
        scr = (bx - 160 * s, by - 250 * s, bx + 160 * s, by + 210 * s)
        d.rounded_rectangle([S(scr[0] - 14 * s), S(scr[1] - 14 * s), S(scr[2] + 14 * s), S(scr[3] + 14 * s)], radius=S(40 * s), fill=(20, 20, 26))
        phone_screen_content(d, scr, 99.0, 'red', 0.64 * s)
        for sx in (-1, 1):
            capsule(d, (bx + sx * 110 * s, by - 90 * s), (bx + sx * 160 * s, by + 150 * s), 50 * s, GINGER['FUR'], GINGER['OUT'], 4)
            paw(d, (bx + sx * 160 * s, by + 150 * s), GINGER, 0, 0.7 * s)
    hy = by - 290 * s
    head(img, st, i, bx, hy, f, ang * 0.5, GINGER, shades='none', pick=False)
    if phone == 'back' and not paw_heart:                      # the screen glow on his face
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for k in range(5): E(od, bx, hy + 80 * s, 200 * s - k * 30 * s, 160 * s - k * 24 * s, fill=(150, 190, 255, 16))
        img.alpha_composite(ov)

def sit_shoko(img, x, y, st, i, f=0.7, bag=True, feet=True):
    s = f / 0.62
    d = ImageDraw.Draw(img)
    if feet:
        for sx in (-1, 1):
            capsule(d, (x + sx * 50 * s, y + 130 * s), (x + sx * 90 * s - 30 * s, y + 260 * s), 52 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
            E(d, x + sx * 90 * s - 30 * s, y + 268 * s, 50 * s, 26 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=4)
    E(d, x, y, 140 * s, 170 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=6)
    E(d, x, y + 20 * s, 66 * s, 110 * s, fill=SHOKO['CREAM'])
    if bag:
        capsule(d, (x - 90 * s, y - 70 * s), (x - 120 * s, y + 70 * s), 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        snack_bag(d, (x - 126 * s, y + 40 * s), 0.9 * s, -10)
        paw(d, (x - 120 * s, y + 70 * s), SHOKO, 0, 0.6 * s)
    head(img, st, i, x, y - 255 * s, f, 0.0, SHOKO, shades='none', pick=False)

def table_props(img, valid=True, big=1.0, bag_on=True, x=330):
    d = ImageDraw.Draw(img)
    id_card(d, (x, 1515), 0.95 * big, -6, valid)
    if bag_on: snack_bag(d, (x + 100, 1512), 1.05 * big, 24)         # half over the ID card's right side (the plant)

def sofa_bg(t):
    img = ROOM_BG.copy()
    coffee_table(img)
    return img

def scene_sofa(t, i, red=False):
    img = sofa_bg(t)
    gst = ginger_state(t)
    sit_ginger(img, 340, 1290, gst, i, 0.82, 0.0, phone='red' if red else 'back')
    sit_shoko(img, 760, 1330, shoko_state(t), i, 0.70)
    table_props(img, valid=not red, x=640 if red else 330)
    return img

def scene_tight(t, i):
    return scene_sofa(t, i)

def scene_app(t, i):
    img = ROOM_BLUR.copy(); d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 110, 330, 970, 1730
    d.rounded_rectangle([S(x0 - 30), S(y0 - 30), S(x1 + 30), S(y1 + 30)], radius=S(70), fill=(22, 24, 30), outline=(6, 6, 8), width=iw(8))
    mode = 'details'
    phone_screen_content(d, (x0, y0, x1, y1), t, mode, 1.35)
    # the paw tapping on the field (before CHK1)
    if t < CHK1 + 0.4:
        px = lerp(760, 560, ease_out(clamp((t - (CHK1 - 1.0)) / 0.4))); py = lerp(1900, 1020, ease_out(clamp((t - (CHK1 - 1.0)) / 0.4)))
        capsule(d, (900, 2100), (px, py + 140), 110, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (px, py + 100), GINGER, -10, 1.2)
    return img

def scene_selfie(t, i):
    img = ROOM_BLUR.copy(); d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 90, 330, 990, 1740
    d.rounded_rectangle([S(x0 - 26), S(y0 - 26), S(x1 + 26), S(y1 + 26)], radius=S(70), fill=(14, 14, 18), outline=(6, 6, 8), width=iw(8))
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(46), fill=(34, 40, 66))
    d.text((S(540), S(y0 + 70)), 'סלפי: הסתכלו למצלמה', font=font(S(46), 900), fill=WHITE, anchor='mm')
    d.ellipse([S(240), S(480), S(840), S(1260)], outline=(255, 255, 255), width=iw(8))
    gst = ginger_state(t)
    head(img, gst, i, 520, 960, 1.05, -3, GINGER, shades='none', pick=False)
    u = clamp((t - (L[3] + 0.35)) / 0.35)                              # Shoko slides in from the right (photobomb)
    if u > 0:
        sst = shoko_state(t); sst.update(mouth='goofy', lid=0.25)
        head(img, sst, i, lerp(1240, 800, ease_out(u)), lerp(1250, 1020, ease_out(u)), 0.86, -14, SHOKO, shades='none', pick=False)
    d = ImageDraw.Draw(img)
    E(d, 540, 1560, 84, 84, fill=(40, 44, 60), outline=WHITE, width=8); E(d, 540, 1560, 62, 62, fill=WHITE)
    if t >= CHK2:
        k = clamp((t - CHK2) / 0.5)
        E(d, 220, 1560, 62, 62, fill=GREEN); d.line([(S(196), S(1560)), (S(214), S(1580)), (S(246), S(1540))], fill=WHITE, width=iw(12), joint='curve')
        if t - CHK2 < 0.12: img.alpha_composite(Image.new('RGBA', img.size, (255, 255, 255, int(235 * (1 - (t - CHK2) / 0.12)))))
    return img

def scene_chat(t, i):
    img = ROOM_BLUR.copy(); d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 100, 330, 980, 1730
    d.rounded_rectangle([S(x0 - 28), S(y0 - 28), S(x1 + 28), S(y1 + 28)], radius=S(70), fill=(22, 24, 30), outline=(6, 6, 8), width=iw(8))
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(40), fill=(244, 247, 252))
    d.rectangle([S(x0), S(y0), S(x1), S(y0 + 130)], fill=BLUE)
    d.text((S(540), S(y0 + 66)), 'עזרה בצ׳אט', font=font(S(54), 900), fill=WHITE, anchor='mm')
    u = t - L[4]
    # the user's message (right)
    d.rounded_rectangle([S(380), S(470), S(940), S(570)], radius=S(40), fill=(214, 226, 250)); d.text((S(660), S(520)), 'אני תקוע בשאלון', font=font(S(40), 800), fill=INK, anchor='mm')
    if u > 0.05:
        talk = voice_v(t, 'sh') > 0.12
        av = SH_AV[1 if talk and int(t * 8) % 2 else 0]
        img.alpha_composite(av, (int(S(130)), int(S(660))))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([S(500), S(700), S(960), S(1000)], radius=S(40), fill=(255, 255, 255), outline=(150, 158, 176), width=iw(4))
        d.text((S(730), S(790)), 'אני פה לעזור,', font=font(S(46), 900), fill=INK, anchor='mm')
        d.text((S(730), S(860)), 'מותק.', font=font(S(46), 900), fill=INK, anchor='mm')
        d.text((S(730), S(940)), 'צלם תעודה.', font=font(S(52), 900), fill=BLUE, anchor='mm')
    return img

def scene_idshot(t, i):
    img = ROOM_BLUR.copy(); d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 90, 330, 990, 1740
    d.rounded_rectangle([S(x0 - 26), S(y0 - 26), S(x1 + 26), S(y1 + 26)], radius=S(70), fill=(14, 14, 18), outline=(6, 6, 8), width=iw(8))
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(46), fill=(40, 46, 74))
    d.text((S(540), S(y0 + 70)), 'צלמו את התעודה', font=font(S(48), 900), fill=WHITE, anchor='mm')
    d.rounded_rectangle([S(150), S(560), S(930), S(1130)], radius=S(26), outline=(255, 255, 255), width=iw(8))
    u = clamp((t - L[6]) / 0.18)
    cy = lerp(1500, 840, ease_out(u))
    capsule(d, (860, 2100), (700, cy + 330), 120, GINGER['FUR'], GINGER['OUT'], 5)         # the paw holds the card up to the camera
    id_card(d, (540, cy), 2.3, -3, True)
    paw(d, (760, cy + 250), GINGER, 0, 1.3)
    d = ImageDraw.Draw(img)
    if t >= CHK3 - 0.1:
        if t - (CHK3 - 0.1) < 0.12: img.alpha_composite(Image.new('RGBA', img.size, (255, 255, 255, int(235 * (1 - (t - (CHK3 - 0.1)) / 0.12)))))
        else:
            d.rounded_rectangle([S(300), S(1450), S(780), S(1580)], radius=S(40), fill=GREEN)
            d.text((S(540), S(1515)), 'נשלח ✓', font=font(S(78), 900), fill=WHITE, anchor='mm')
    return img

def scene_peak(t, i):
    img = ROOM_BG.copy(); d = ImageDraw.Draw(img)
    gst = ginger_state(t)
    sit_ginger(img, 480, 1250, gst, i, 1.12, 0.0, phone='back', paw_heart=True)
    d = ImageDraw.Draw(img)
    # the phone with the spinner lies in his other paw, screen to us
    scr = (560, 1250, 930, 1700)
    d.rounded_rectangle([S(scr[0] - 12), S(scr[1] - 12), S(scr[2] + 12), S(scr[3] + 12)], radius=S(40), fill=(20, 20, 26))
    phone_screen_content(d, scr, t, 'spin', 0.62)
    paw(d, (560, 1640), GINGER, 0, 1.0); paw(d, (930, 1640), GINGER, 0, 1.0)
    return img

def scene_red(t, i):
    img = scene_sofa(t, i, red=True)
    return img

def scene_tag(t, i):
    img = ROOM_BG.copy(); d = ImageDraw.Draw(img)
    coffee_table(img)
    gst = ginger_state(t)
    sit_ginger(img, 250, 1390, gst, i, 0.50, 0.0, phone='red')
    u = clamp((t - TAG) / 0.45)
    # the cushion lifts and Shoko pulls the fat envelope from under it
    sst = shoko_state(t)
    sx = 690
    sit_shoko(img, sx, 1380, sst, i, 0.92, bag=False, feet=False)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([S(380), S(1330), S(1060), S(1500)], radius=S(50), fill=(150, 72, 64), outline=(70, 30, 28), width=iw(6))   # the cushion (lifted corner)
    ex, ey = lerp(560, 440, ease_out(u)), lerp(1480, 1180, ease_out(u))
    capsule(d, (sx - 100, 1360), (ex + 70, ey + 20), 70, SHOKO['FUR'], SHOKO['OUT'], 5)
    poly(d, xform([(-130, -90), (130, -90), (130, 90), (-130, 90)], ex, ey, -8), fill=(240, 226, 170), outline=(110, 90, 40), width=6)    # the fat envelope
    for k in range(4): line(d, xform([(-110, -70 + k * 40), (110, -70 + k * 40)], ex, ey, -8), (60, 150, 80), 10)                   # banknote edges
    poly(d, xform([(-130, -90), (0, 0), (130, -90)], ex, ey, -8), fill=(224, 208, 150), outline=(110, 90, 40), width=5)
    paw(d, (ex + 70, ey + 20), SHOKO, 0, 0.9)
    return img

def scene(t, i):
    name = shot(t)[0]
    if name == 'tight': img = scene_tight(t, i)
    elif name in ('sofa', 'sofa2', 'sofa3', 'sofab'): img = scene_sofa(t, i)
    elif name in ('app', 'app2'): img = scene_app(t, i)
    elif name == 'selfie': img = scene_selfie(t, i)
    elif name == 'chat': img = scene_chat(t, i)
    elif name == 'idshot': img = scene_idshot(t, i)
    elif name == 'peak': img = scene_peak(t, i)
    elif name == 'red': img = scene_red(t, i)
    else: img = scene_tag(t, i)
    for c_ in (CHK1, CHK2, CHK3):
        if c_ <= t < c_ + 0.5: E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != CHK3 else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < BREAK: E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('פרטים', 820, CHK1), ('סלפי', 540, CHK2), ('תעודה', 260, CHK3)]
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
    if not (STAMP <= t < TAG): return
    u = t - STAMP
    sc = 1.0 + 1.4 * math.exp(-u * 16)
    lay = Image.new('RGBA', (820, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, 810, 190], radius=26, outline=(220, 30, 40, 235), width=14)
    d.text((410, 100), 'לא בתוקף', font=font(116, 900), fill=(220, 30, 40, 235), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 330)

CLOCK_LABEL = ['עד', 'חצות']
def clock_state(t):
    name = shot(t)[0]
    st = story_t(t)
    if name == 'rewind': return C.secs_left(st, ZERO), 'run', True
    s = C.secs_left(st, ZERO)
    return s, ('hot' if s <= 5 else 'run'), False

ROOM_BG = ROOM_BLUR = PILL_EP = PILL_Q = PILL_SER = None
SH_AV = []
def init_all():
    global ROOM_BG, ROOM_BLUR, SH_AV, PILL_EP, PILL_Q, PILL_SER
    B.init_all()
    ROOM_BG = build_room_bg()
    ROOM_BLUR = ROOM_BG.filter(ImageFilter.GaussianBlur(S(14)))
    SH_AV = []
    for mo in ('lazy', 'talk'):
        st = SH.base(); st.update(mouth=mo, lid=0.55, look=(-10, 6), snack=False)
        lay = SH.draw(st, 3).crop((S(110), S(90), S(590), S(520)))
        lay = lay.resize((S(330), int(S(330) * lay.height / lay.width)), Image.LANCZOS)
        bub = Image.new('RGBA', (lay.width + S(20), lay.height + S(20)), (0, 0, 0, 0))
        ImageDraw.Draw(bub).ellipse([0, 0, bub.width - 1, bub.height - 1], fill=(255, 255, 255, 235), outline=(40, 40, 46), width=iw(5))
        bub.alpha_composite(lay, (S(10), S(10)))
        SH_AV.append(bub)
    PILL_EP = HUD._pill(EP_LABEL, None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill(SERIES_LABEL, None, fill=(255, 255, 255), scale=0.8)

def camera(t):
    name, a, b = shot(t)
    z, cx, cy = 1.0, 540.0, 960.0
    pu = t - a
    if name == 'tight':
        z, cx, cy = 1.40 + 0.04 * t, 520, 1190
        if t < 0.3: z = 1.65 - 0.25 * ease_out(t / 0.3)
    elif name == 'sofa': z, cx, cy = 1.10 + 0.03 * pu, 540, 1180
    elif name == 'sofab': z, cx, cy = 1.5, 420, 1000
    elif name == 'sofa2': z, cx, cy = 1.30, 380, 1050
    elif name == 'sofa3': z, cx, cy = 1.45 + 0.05 * pu, 340, 980
    elif name in ('app', 'app2'): z, cx, cy = 1.0 + 0.03 * pu, 540, 1000
    elif name in ('selfie', 'idshot'): z, cx, cy = 1.0 + 0.03 * pu, 540, 990
    elif name == 'chat': z, cx, cy = 1.0 + 0.02 * pu, 540, 980
    elif name == 'peak': z, cx, cy = 1.25 + 0.06 * pu, 540, 1080
    elif name == 'red': z, cx, cy = 1.15, 540, 1280
    elif name == 'tag': z, cx, cy = 1.18 + 0.04 * pu, 560, 1200
    elif name == 'rewind': z, cx, cy = 1.10, 560 + 30 * math.sin(t * 90), 1100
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
    for s_ in (CHK3, BREAK, STAMP):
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
    for s_ in (L[1], L[3], L[4], L[6], L[90], BREAK, TAG):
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
            m.paste_center(frame, m.caption_layer(lines, 86 if t0 < FOLLOW else 76, col), W / 2, 300)
    chips(frame, t); stamp(frame, t)
    for t0, t1, lines, li in SUB_TIMES:
        if t0 <= t < t1:
            col = {'sh': SHARIT_SUB, 'shoko': SHOKO_SUB}.get(SPEAKER[li], WHITE)
            yy = 1700
            if name in ('app', 'app2', 'selfie', 'chat', 'idshot'): yy = 1790
            if name == 'peak': yy = 1790
            m.paste_center(frame, B.sub_layer(lines, col), W / 2, yy)
    if t < COLD_END or (T0 <= t < L[2]):
        frame.alpha_composite(PILL_EP, (40, 60))
        frame.alpha_composite(PILL_SER, (40, 60 + PILL_EP.height + 6))
        frame.alpha_composite(PILL_Q, (W - 40 - PILL_Q.width, 60))
    if t < BREAK + 1.2 and t < FOLLOW:
        s, state, scr = clock_state(t)
        if t >= BREAK: s, state = 0, 'zero'
        C.draw(frame, CLOCK_LABEL, s, state, t, scr)
    return frame.convert('RGB')

# ------------------------------------------------------------------ audio: voices + SFX (no music)
SR = m.SR
def build_audio(path):
    n = int(DUR * SR) + SR; voice = np.zeros(n); sfx = np.zeros(n); add = m.add
    rng = np.random.default_rng(51)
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
    def shutter(t0, g=0.14):
        add(sfx, m.bandpass(nz(0.04), 1500, 7000) * np.exp(-tt_(0.04) * 60), t0, g); add(sfx, m.bandpass(nz(0.05), 800, 4000) * np.exp(-tt_(0.05) * 50), t0 + 0.06, g * 0.7)
    def pop(t0, g=0.10):
        tt = tt_(0.12); add(sfx, np.sin(2 * np.pi * np.cumsum(500 + 700 * np.exp(-tt * 25)) / SR) * np.exp(-tt * 28), t0, g)
    add(sfx, thud(0.45), 0.0)
    rl = RW[1] - RW[0]; tr = tt_(rl)
    fr_ = 300 + 1600 * (tr / rl) + 260 * np.sign(np.sin(2 * np.pi * 11 * tr))
    add(sfx, m.bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(fr_) / SR)) * 0.6 + 0.4 * nz(rl), 400, 6000) * np.sin(np.pi * tr / rl), RW[0], 0.16)
    add(sfx, m.lowpass(nz(DUR), 400) * 0.5, 0.0, 0.02)                                   # night room tone
    for t_ in (L[1], L[3], L[4], L[6], L[90], TAG): whoosh(t_ + 0.05, 0.07, 0.22)
    pop(L[4] + 0.02); pop(L[1] + 0.4)
    shutter(CHK2); shutter(CHK3 - 0.1)
    check(CHK1, 0.15); check(CHK2, 0.16); add(sfx, thud(0.3), CHK3 - 0.05); check(CHK3, 0.2, True)
    hl = BREAK - HOLD[0] + 0.3; add(sfx, np.sin(2 * np.pi * 110 * tt_(hl)) * np.minimum(1, tt_(hl) / 0.3), HOLD[0] - 0.3, 0.05)
    heartbeat(HOLD[0] + 0.02); heartbeat(HOLD[0] + 0.26, 0.5)
    tt = tt_(0.5)
    add(sfx, np.sign(np.sin(2 * np.pi * 180 * tt)) * np.exp(-tt * 5) * 0.5 + m.lowpass(nz(0.5), 300) * np.exp(-tt * 8), BREAK, 0.12)   # the error buzz
    add(sfx, thud(0.6), STAMP)
    tl = DUR - TAG; add(sfx, m.bandpass(nz(0.35), 400, 3000) * np.exp(-tt_(0.35) * 9), TAG, 0.07)                  # cushion + envelope rustle
    add(sfx, m.tone(82.4, 1.0, harm=((1, 1), (2, 0.6), (3, 0.4), (4, 0.2)), decay=2.2), TAG - 0.1, 0.08)
    out = voice + sfx
    out = out[:int(DUR * SR)]
    wl_ = 0.3; add(out, m.bandpass(nz(wl_), 500, 6000) * np.sin(np.pi * tt_(wl_) / wl_) ** 2 * 0.12, DUR - 0.28)
    out /= np.max(np.abs(out)) / 0.89
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(np.repeat(pcm[:, None], 2, axis=1).tobytes())

def _init_worker(): init_all()
def _render(i): return draw_frame(i).tobytes()

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'render'
    if mode == 'times':
        print('DUR', DUR, 'NF', NF, 'COLD_END', COLD_END, 'T0', round(T0, 2))
        print('L', {k: round(v, 2) for k, v in L.items()})
        print('CHK', [round(x, 2) for x in (CHK1, CHK2, CHK3)], 'HOLD', [round(x, 2) for x in HOLD], 'BREAK', round(BREAK, 2),
              'STAMP', round(STAMP, 2), 'TAG', round(TAG, 2), 'FOLLOW', round(FOLLOW, 2), 'tail', round(DUR - BREAK, 2))
        print('SHOTS', [(n, round(a, 2), round(b, 2)) for n, a, b in SHOTS])
        return
    if mode == 'test':
        init_all()
        times = [float(x) for x in sys.argv[2:]]
        frames = [draw_frame(min(NF - 1, int(round(tm * FPS)))) for tm in times]
        tw, th = W // 3, H // 3; cols = min(6, len(frames)); rows = math.ceil(len(frames) / cols)
        sheet = Image.new('RGB', (tw * cols, th * rows))
        for k, f in enumerate(frames): sheet.paste(f.resize((tw, th), Image.LANCZOS), ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep51_contact.png'))); print('ok'); return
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
