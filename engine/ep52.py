#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 52: רבע שעה חנייה בדואר — Series 2 "שוקו והג׳ינג׳י", season 2 ep4 (VOICED, built 11.12 by the
production agent). Bible Ep 52 block + §X (the ep47 recipe). No music.
Voices = voice bank 2026-12-07 lines 5200–5207 (voice/ep52_prep.py).
Want: pick up a parcel inside the 15 free parking minutes. Stakes: a parking ticket.
Plant: the parking app chip "רכב פעיל: של סבתא · אילת" on his phone (frame 0 + again when he checks the timer).
Clock: clock_overlay 'חנייה חינם' / 'עוד', real seconds, 00:00 on the frame the slip lands on the glass.
Climb: מספר ✓ (board 29) → חלון ✓ (board 32, "זה אני!") → twist: the clerk's arm pushes a giant box → חבילה ✓ gold.
Peak: at the car, no ticket on the glass, he kisses the box. Break (mixup): Sharit on a scooter, inspector's cap, slaps a slip:
"שילמת על הרכב באילת, מותק." Tag ≤ 0.5 s later: Shoko wakes: "מה... היה פקח?" Hook: experiment arm B (F14 "מי ש...:").
  python3 voice/ep52_prep.py
  python3 ep52.py times | test t1 t2 ... | render   -> out/ep52_hanaya.mp4
"""
import json, math, os, sys, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from multiprocessing import Pool
import make_video as m
import sharit as SH
import ep3 as E3
import ep44 as B
import hud as HUD
import clock_overlay as C
from make_video import (W, H, K, FPS, S, iw, E, poly, line, capsule, lerp, clamp, epoly, xform,
                        ease_io, ease_out, ease_in, font, WHITE, INK)

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = m.OUTDIR
VDIR = os.path.join(HERE, 'voice', 'ep52', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52); BLUE = (40, 110, 220)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
POSTRED = (206, 36, 40)
QUEUE = int(os.environ.get('QUEUE', '434'))
EP_LABEL = 'פרק 52'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep52_hanaya')
LIMIT = float(os.environ.get('LIMIT', '0'))
GINGER, SHOKO = B.GINGER, B.SHOKO
paw = B.paw

def head(img, st, i, hx, hy, f, rot=0.0, pal=GINGER, shades='none', pick=False, wob=0.0):
    B.palette(pal)
    Lh, _ = m.draw_head(st, i)
    dl = ImageDraw.Draw(Lh)
    if shades == 'up': B.shades(dl)
    if pick: B.toothpick(dl, wob)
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
COLD_END = round(D[0] + 0.30, 2)            # cold open = 5200 "שלושים ושתיים! זה אני!" (inside the post office, the board 32)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # the want: "חבילה בדואר. רבע שעה חנייה חינם."
L[2] = L[1] + D[1] + 0.06                   # Shoko: "לך. אם בא פקח, אני מעיר אותך." (falls asleep)
ASLEEP = L[2] + D[2] - 0.35
DOOR = L[2] + D[2] + 0.04                   # he runs to the door (0.4 s)
L[3] = DOOR + 0.42                          # inside, board 29: "עוד עשרים שניות... יש לי זמן..."
CHK1 = L[3] + 0.55                          # מספר ✓ (ticket 32, the board at 29)
L['0b'] = L[3] + D[3] + 0.50                # the cold open in context: board 32 "זה אני!"
CHK2 = L['0b'] + D[0] - 0.25                # חלון ✓
TW = L['0b'] + D[0] + 0.05                  # the twist: the clerk's arm pushes the giant box
L[4] = TW + 1.05                            # "יש חבילה! עשר שניות!"
CHK3 = L[4] + 0.12; GOLDT = CHK3 + 0.04     # חבילה ✓ gold
RUN = L[4] + D[4] + 0.04                    # the run to the car
L[5] = RUN + 0.95                           # the peak: "אין דוח. אין דוח!" he kisses the box
HOLD = (L[5] + D[5] + 0.02, L[5] + D[5] + 0.30)
L[6] = HOLD[1] - 0.05                       # Sharit arrives on the scooter: "שילמת על הרכב באילת, מותק."
BREAK = L[6] + D[6] - 0.28                  # the slip lands on the glass (on "מותק")
ZERO = BREAK
STAMP = BREAK
TAG = BREAK + 0.10
L[7] = TAG                                  # Shoko wakes: "מה... היה פקח?"
FOLLOW = L[7] + D[7] - 0.55
DUR = round(L[7] + D[7] + 0.28, 2)
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(0, 0.0), (1, L[1]), (2, L[2]), (3, L[3]), (0, L['0b']), (4, L[4]), (5, L[5]), (6, L[6]), (7, L[7])]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 4: 'cat', 5: 'cat', 2: 'shoko', 7: 'shoko', 6: 'sh'}

SUBS = {
    0: [['שלושים ושתיים!'], ['זה אני! זה אני!']],
    1: [['חבילה בדואר.'], ['רבע שעה חנייה חינם.']],
    2: [['לך.'], ['אם בא פקח, אני מעיר אותך.']],
    3: [['עוד עשרים שניות...'], ['יש לי זמן...']],
    4: [['יש חבילה!'], ['עשר שניות!']],
    5: [['אין דוח.'], ['אין דוח!']],
    6: [['שילמת על הרכב באילת, מותק.']],
    7: [['מה... היה פקח?']],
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
        if li == 6: b = min(b, BREAK + 0.05)
        if li == 7: b = min(b, FOLLOW - 0.02)
        SUB_TIMES.append((a, b, c, li))

SHOTS = [('board', 0.0, COLD_END), ('rewind', COLD_END, T0), ('street', T0, L[2]), ('window', L[2], DOOR), ('door', DOOR, L[3]),
         ('queue', L[3], L['0b']), ('board', L['0b'], TW), ('counter', TW, L[4] + D[4] - 0.2), ('run', L[4] + D[4] - 0.2, L[5]),
         ('peak', L[5], L[6] - 0.45), ('scoot', L[6] - 0.45, BREAK), ('tag', BREAK, DUR + 1)]
HOOK = ['מי שחיפש חנייה', 'ליד הדואר:']                  # arm B (F14); the first spoken line says something else
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['מחר: ביטול מנוי', 'רק בטלפון']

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

def board_num(t):
    """the number on the post office board"""
    if t < COLD_END or t >= L['0b']: return 32
    if t < L[3]: return 29
    u = (t - L[3]) / max(0.2, L['0b'] - L[3])
    return 29 + min(3, int(u * 4.2))

# ------------------------------------------------------------------ states
def ginger_state(t):
    st = E3.base_state(); st.update(red=0.0, blush=0.0, mouth='flat')
    s_t = story_t(t)
    if t < COLD_END:                                          # the cold open: jumping, "זה אני!"
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(s_t, 'cat', 'w', 'w'), ear_dy=-26, sweat=0.8, look=(0, -8), blush=0.4)
    elif t < L[2]:
        st.update(lid=0.0, pupil='normal', brow='annoyed', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-14, sweat=0.4, look=(-14, 14))
    elif t < L[3]:
        st.update(lid=0.0, pupil='big', brow='up', mouth='flat', ear_dy=-18, sweat=0.5, look=(14, 0))
    elif t < L['0b'] + D[0]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(s_t if t >= L['0b'] else t, 'cat', 'smile_small', 'w'), ear_dy=-22, sweat=0.7, look=(0, 8))
    elif t < L[5]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'w', 'w'), ear_dy=-24, sweat=0.9, look=(0, 6))
    elif t < BREAK:                                           # the peak: eyes closed, kissing the box
        st.update(lid=0.97, pupil='normal', brow='none', mouth='smile_small', ear_dy=-8, look=(0, 0), blush=0.9)
    else:
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='up' if u < 1.0 else 'sad', mouth='flat', ear_droop=clamp((u - 0.4) / 0.7) * 0.7,
                  look=(0, 6), twitch=(u > 1.0 and int(t * 12) % 2 == 0), sweat=1.0)
    return st

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.55, brow='annoyed', mouth='smile_small', look=(-14, 10), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if t >= ASLEEP + 0.35 and t < TAG: st.update(lid=0.97, brow='none', mouth='flat')          # asleep
    elif ASLEEP <= t < ASLEEP + 0.35: st.update(lid=0.8 + 0.17 * clamp((t - ASLEEP) / 0.35))
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    if t >= TAG:
        u = t - TAG
        st.update(lid=lerp(0.9, 0.35, clamp(u / 0.4)), brow='annoyed', look=(-10, 6), mouth=mouth_of(t, 'shoko', 'smile_small', 'w'))
    return st

# ------------------------------------------------------------------ props
def phone_front(img, c, sc=1.0, ang=0.0, chip=True, timer='15:00'):
    """the parking app on his phone (THE PLANT: the grey chip 'רכב פעיל: של סבתא · אילת')"""
    d = ImageDraw.Draw(img)
    w_, h_ = 330 * sc, 560 * sc
    x, y = c
    pts = xform([(-w_ / 2, -h_ / 2), (w_ / 2, -h_ / 2), (w_ / 2, h_ / 2), (-w_ / 2, h_ / 2)], x, y, ang)
    poly(d, pts, fill=(18, 18, 24), outline=(4, 4, 6), width=6)
    lay = Image.new('RGBA', (S(int(w_ - 24 * sc)), S(int(h_ - 24 * sc))), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([0, 0, lay.width - 1, lay.height - 1], radius=S(22 * sc), fill=(244, 247, 252))
    cx = lay.width / 2
    ld.rectangle([0, 0, lay.width, S(86 * sc)], fill=BLUE)
    ld.text((cx, S(44 * sc)), 'אפליקציית החנייה', font=font(S(int(30 * sc)), 900), fill=WHITE, anchor='mm')
    ld.text((cx, S(150 * sc)), 'חנייה חינם', font=font(S(int(34 * sc)), 800), fill=(60, 66, 80), anchor='mm')
    ld.text((cx, S(240 * sc)), timer, font=font(S(int(92 * sc)), 900), fill=GREEN, anchor='mm')
    ld.text((cx, S(322 * sc)), 'דקות', font=font(S(int(30 * sc)), 800), fill=(90, 96, 110), anchor='mm')
    if chip:
        cy = S(430 * sc)
        ld.rounded_rectangle([S(14 * sc), cy - S(46 * sc), lay.width - S(14 * sc), cy + S(46 * sc)], radius=S(24 * sc), fill=(214, 218, 226), outline=(150, 156, 170), width=iw(3))
        ld.text((cx, cy - S(15 * sc)), 'רכב פעיל: של סבתא', font=font(S(int(26 * sc)), 800), fill=(70, 76, 92), anchor='mm')
        ld.text((cx, cy + S(20 * sc)), 'אילת', font=font(S(int(26 * sc)), 800), fill=(70, 76, 92), anchor='mm')
    lay = lay.rotate(-ang, resample=Image.BICUBIC, expand=True) if abs(ang) > 0.01 else lay
    img.alpha_composite(lay, (int(S(x) - lay.width / 2), int(S(y) - lay.height / 2)))

def box_big(img, c, sc=1.0, ang=0.0, kiss=False):
    """the parcel: twice his size"""
    d = ImageDraw.Draw(img)
    x, y = c
    w_, h_ = 520 * sc, 420 * sc
    pts = xform([(-w_ / 2, -h_ / 2), (w_ / 2, -h_ / 2), (w_ / 2, h_ / 2), (-w_ / 2, h_ / 2)], x, y, ang)
    poly(d, pts, fill=(204, 150, 92), outline=(104, 70, 36), width=7)
    poly(d, xform([(-w_ / 2, -h_ / 2), (w_ / 2, -h_ / 2), (w_ / 2 - 30 * sc, -h_ / 2 + 60 * sc), (-w_ / 2 + 30 * sc, -h_ / 2 + 60 * sc)], x, y, ang), fill=(186, 134, 80))
    line(d, xform([(0, -h_ / 2), (0, h_ / 2)], x, y, ang), (232, 214, 160), 38 * sc)                 # tape
    lab = xform([(-w_ / 2 + 40 * sc, h_ / 2 - 150 * sc), (-w_ / 2 + 230 * sc, h_ / 2 - 150 * sc), (-w_ / 2 + 230 * sc, h_ / 2 - 40 * sc), (-w_ / 2 + 40 * sc, h_ / 2 - 40 * sc)], x, y, ang)
    poly(d, lab, fill=(250, 250, 246), outline=(70, 70, 76), width=3)
    c0 = xform([(-w_ / 2 + 135 * sc, h_ / 2 - 95 * sc)], x, y, ang)[0]
    d.text((S(c0[0]), S(c0[1])), 'דואר', font=font(S(int(46 * sc)), 900), fill=POSTRED, anchor='mm')
    for k_ in range(3): line(d, xform([(w_ / 2 - 210 * sc + k_ * 30 * sc, -h_ / 2 + 120 * sc), (w_ / 2 - 210 * sc + k_ * 30 * sc, -h_ / 2 + 200 * sc)], x, y, ang), (40, 40, 44), 5)
    if kiss:                                                  # a lipstick-free kiss: two hearts
        for hx, hy, hs in ((-140, -110, 1.0), (120, -150, 0.7)):
            p_ = xform([(hx * sc, hy * sc)], x, y, ang)[0]
            E(d, p_[0] - 14 * hs * sc, p_[1], 18 * hs * sc, 18 * hs * sc, fill=(255, 92, 120)); E(d, p_[0] + 14 * hs * sc, p_[1], 18 * hs * sc, 18 * hs * sc, fill=(255, 92, 120))
            poly(d, [(p_[0] - 30 * hs * sc, p_[1] + 6 * sc), (p_[0] + 30 * hs * sc, p_[1] + 6 * sc), (p_[0], p_[1] + 40 * hs * sc)], fill=(255, 92, 120))

def bust(img, x, y, st, i, f=0.8, mode='plain', t=0.0, phone_chip=True):
    """the ginger from the chest up. x,y = torso centre. mode: plain | up (jumping, phone raised) | phone | box"""
    s = f / 0.62
    d = ImageDraw.Draw(img)
    E(d, x, y, 150 * s, 190 * s, fill=GINGER['FUR'], outline=GINGER['OUT'], width=6)
    E(d, x, y + 30 * s, 72 * s, 124 * s, fill=GINGER['CREAM'])
    hy = y - 290 * s
    if mode == 'up':
        capsule(d, (x - 110 * s, y - 90 * s), (x - 170 * s, y - 360 * s), 52 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (x - 170 * s, y - 368 * s), GINGER, 0, 0.7 * s)
        capsule(d, (x + 110 * s, y - 90 * s), (x + 190 * s, y - 330 * s), 52 * s, GINGER['FUR'], GINGER['OUT'], 4)
        phone_front(img, (x + 215 * s, y - 380 * s), 0.7 * s, 12, phone_chip)
        paw(d, (x + 190 * s, y - 330 * s), GINGER, 0, 0.7 * s)
    elif mode == 'phone':
        capsule(d, (x - 110 * s, y - 80 * s), (x - 130 * s, y + 140 * s), 52 * s, GINGER['FUR'], GINGER['OUT'], 4)
        capsule(d, (x + 110 * s, y - 80 * s), (x + 150 * s, y - 120 * s), 52 * s, GINGER['FUR'], GINGER['OUT'], 4)
        phone_front(img, (x + 190 * s, y - 250 * s), 0.78 * s, 8, phone_chip)
        paw(d, (x + 156 * s, y - 110 * s), GINGER, 0, 0.7 * s)
    elif mode == 'box':
        pass
    else:
        for sx in (-1, 1): capsule(d, (x + sx * 110 * s, y - 80 * s), (x + sx * 130 * s, y + 140 * s), 52 * s, GINGER['FUR'], GINGER['OUT'], 4)
    head(img, st, i, x, hy, f, 0.0)
    return hy

def ticket_in_paw(img, c, sc=1.0, ang=-8):
    d = ImageDraw.Draw(img)
    x, y = c
    poly(d, xform([(-90 * sc, -60 * sc), (90 * sc, -60 * sc), (90 * sc, 60 * sc), (-90 * sc, 60 * sc)], x, y, ang), fill=(252, 250, 240), outline=(120, 110, 90), width=4)
    d.text((S(x), S(y - 14 * sc)), '32', font=font(S(int(70 * sc)), 900), fill=(30, 30, 40), anchor='mm')
    d.text((S(x), S(y + 38 * sc)), 'מספרך', font=font(S(int(24 * sc)), 800), fill=(90, 90, 100), anchor='mm')

# ------------------------------------------------------------------ the world
def build_interior_bg():
    img = Image.new('RGBA', (W * K, H * K), (232, 226, 210, 255)); d = ImageDraw.Draw(img)
    for yy in range(0, 1100, 8):
        a = yy / 1100; col = (int(lerp(240, 222, a)), int(lerp(234, 214, a)), int(lerp(216, 196, a)))
        d.rectangle([0, S(yy), S(W), S(yy + 8)], fill=col)
    d.rectangle([0, S(900), S(W), S(1000)], fill=POSTRED)                                          # the red stripe
    d.rectangle([0, S(1000), S(W), S(H)], fill=(188, 186, 176))                                    # floor
    for x in range(-300, 1500, 150): line(d, [(540 + (x - 540) * 0.35, 1000), (x, 1920)], (160, 158, 148), 4)
    for yy in (1120, 1280, 1500, 1780): line(d, [(0, yy), (W, yy)], (160, 158, 148), 4)
    d.rectangle([0, S(1380), S(W), S(1450)], fill=(120, 94, 66)); d.rectangle([0, S(1450), S(W), S(1920)], fill=(176, 174, 164))   # counter top + front
    d.rectangle([S(60), S(1250), S(1020), S(1390)], fill=(170, 206, 228), outline=(80, 90, 104), width=iw(8))    # the glass
    return img

def led_board(img, n, c=(540, 520), sc=1.0, lit=1.0):
    d = ImageDraw.Draw(img)
    x, y = c
    w_, h_ = 700 * sc, 430 * sc
    d.rounded_rectangle([S(x - w_ / 2), S(y - h_ / 2), S(x + w_ / 2), S(y + h_ / 2)], radius=S(34 * sc), fill=(18, 18, 22), outline=(90, 92, 104), width=iw(8))
    d.text((S(x), S(y - h_ / 2 + 56 * sc)), 'המספר הבא', font=font(S(int(48 * sc)), 800), fill=(236, 236, 240), anchor='mm')
    col = (255, 70, 56)
    d.text((S(x), S(y + 36 * sc)), str(n), font=font(S(int(270 * sc)), 900), fill=col, anchor='mm')

def build_street_bg():
    img = Image.new('RGBA', (W * K, H * K), (200, 226, 246, 255)); d = ImageDraw.Draw(img)
    for yy in range(0, 1000, 8):
        a = yy / 1000; col = (int(lerp(150, 214, a)), int(lerp(206, 238, a)), int(lerp(246, 252, a)))
        d.rectangle([0, S(yy), S(W), S(yy + 8)], fill=col)
    d.rectangle([0, S(380), S(W), S(1300)], fill=(238, 226, 200))                                  # stone facade
    for yy in range(430, 1300, 64): line(d, [(0, yy), (W, yy)], (222, 208, 178), 3)
    d.rounded_rectangle([S(60), S(500), S(520), S(640)], radius=S(16), fill=POSTRED, outline=(120, 16, 20), width=iw(6))
    d.text((S(290), S(572)), 'דואר', font=font(S(120), 900), fill=WHITE, anchor='mm')
    d.rectangle([S(120), S(720), S(420), S(1300)], fill=(120, 150, 172), outline=(70, 74, 84), width=iw(8))      # the glass door
    d.line([(S(270), S(720)), (S(270), S(1300))], fill=(70, 74, 84), width=iw(6))
    d.rectangle([S(660), S(700), S(1000), S(1120)], fill=(176, 204, 224), outline=(120, 110, 96), width=iw(7))   # a window
    d.rectangle([0, S(1300), S(W), S(1420)], fill=(196, 196, 200))                                  # sidewalk
    d.rectangle([0, S(1420), S(W), S(H)], fill=(84, 86, 94))                                       # road
    for x in range(-100, 1300, 260): d.rectangle([S(x), S(1760), S(x + 140), S(1780)], fill=(236, 226, 150))
    d.rectangle([0, S(1410), S(W), S(1430)], fill=(236, 226, 150))                                 # the kerb stripe (free parking)
    return img

def ground_shadow(img, x, y, w):
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    E(od, x, y, w, 30, fill=(0, 0, 0, 90)); img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(S(6))))

CAR_X, CAR_Y, CAR_SC = 720, 1640, 1.45
WIN_SHOKO = (CAR_X + 62 * CAR_SC, CAR_Y - 220 * CAR_SC)                       # roughly where Shoko's head sits in the passenger window

def car_with_shoko(img, t, slip=False, zzz=True):
    ground_shadow(img, CAR_X, CAR_Y + 6, 330 * CAR_SC)
    sst = shoko_state(t)
    B.car_side(img, CAR_X, CAR_Y, CAR_SC, (236, 238, 242), [('shoko', sst, 60, 0.36)], 1, None, t)
    d = ImageDraw.Draw(img)
    if zzz and sst['lid'] > 0.9 and t < TAG:
        for k_ in range(3):
            d.text((S(CAR_X + 150 * CAR_SC + k_ * 30), S(CAR_Y - 330 * CAR_SC - k_ * 44 - 8 * math.sin(t * 3 + k_))), 'Z', font=font(S(34 + k_ * 12), 900), fill=(40, 44, 80), anchor='mm')
    if slip:
        sx, sy = CAR_X - 60 * CAR_SC, CAR_Y - 150 * CAR_SC - 52 * CAR_SC
        poly(d, xform([(-100, -70), (100, -70), (100, 70), (-100, 70)], sx, sy, -6), fill=(252, 248, 230), outline=(100, 20, 24), width=6)
        d.rectangle([S(sx - 100), S(sy - 70), S(sx + 100), S(sy - 30)], fill=(214, 44, 52))
        d.text((S(sx), S(sy + 18)), 'דוח', font=font(S(64), 900), fill=(150, 20, 28), anchor='mm')

def scooter(img, x, y, sc, t, lean=0.0):
    d = ImageDraw.Draw(img)
    for wx in (-120, 130): E(d, x + wx * sc, y, 52 * sc, 52 * sc, fill=(26, 26, 30)); E(d, x + wx * sc, y, 22 * sc, 22 * sc, fill=(170, 170, 180))
    poly(d, [(x - 130 * sc, y - 50 * sc), (x + 40 * sc, y - 50 * sc), (x + 60 * sc, y - 110 * sc), (x - 100 * sc, y - 110 * sc)], fill=(230, 160, 40), outline=(100, 60, 10), width=5)
    line(d, [(x + 120 * sc, y - 50 * sc), (x + 80 * sc, y - 230 * sc)], (60, 60, 66), 12 * sc)        # the fork + handlebar
    line(d, [(x + 50 * sc, y - 238 * sc), (x + 110 * sc, y - 222 * sc)], (40, 40, 44), 12 * sc)
    E(d, x + 170 * sc, y - 90 * sc, 12 * sc, 9 * sc, fill=(255, 246, 190))

def sharit_cap(img, x, y, sc, st, frame=0):
    """Sharit in an inspector's cap (the break)"""
    lay = SH.draw(st, frame).crop((S(110), S(90), S(590), S(520)))
    w = int(S(300 * sc)); lay = lay.resize((w, int(w * lay.height / lay.width)), Image.LANCZOS)
    img.alpha_composite(lay, (int(S(x) - lay.width / 2), int(S(y) - lay.height / 2)))
    d = ImageDraw.Draw(img)
    cx, cy = x, y - lay.height / S(1) / 2 + 20 * sc
    poly(d, [(cx - 120 * sc, cy + 30 * sc), (cx + 120 * sc, cy + 30 * sc), (cx + 100 * sc, cy - 40 * sc), (cx - 100 * sc, cy - 40 * sc)], fill=(24, 40, 96), outline=(8, 12, 40), width=5)
    poly(d, [(cx - 130 * sc, cy + 30 * sc), (cx + 170 * sc, cy + 30 * sc), (cx + 150 * sc, cy + 56 * sc), (cx - 130 * sc, cy + 56 * sc)], fill=(16, 24, 70), outline=(8, 12, 40), width=5)
    E(d, cx, cy - 4 * sc, 26 * sc, 20 * sc, fill=(240, 200, 60), outline=(120, 90, 10), width=3)

# ------------------------------------------------------------------ scenes
def scene_board(t, i):
    """inside the post office, low angle on the board"""
    img = INTERIOR.copy()
    led_board(img, board_num(t), (540, 760), 1.1)
    d = ImageDraw.Draw(img)
    gst = ginger_state(t)
    if t < COLD_END or t >= L['0b']:
        tc = t if t < COLD_END else t - L['0b']
        u = clamp(tc / 0.28)
        by = lerp(2150, 1510, ease_out(u)) - 40 * abs(math.sin(tc * 9)) * (1 if tc > 0.28 else 0)
        bust(img, 420, by, gst, i, 0.92, 'up', t)
    return img

def scene_queue(t, i):
    img = INTERIOR.copy()
    led_board(img, board_num(t), (540, 440), 0.95)
    gst = ginger_state(t)
    bust(img, 410, 1570, gst, i, 0.86, 'plain', t)
    d = ImageDraw.Draw(img)
    tp = (760, 1420)
    capsule(d, (520, 1560), tp, 52, GINGER['FUR'], GINGER['OUT'], 4)
    ticket_in_paw(img, (tp[0] + 40, tp[1] - 60), 1.3, -8)
    paw(d, tp, GINGER, 0, 0.7)
    return img

def scene_street(t, i, ginger_x=330, face='phone'):
    img = STREET.copy()
    car_with_shoko(img, t)
    gst = ginger_state(t)
    s_ = shot(t)[0]
    if s_ == 'door':
        u = clamp((t - DOOR) / (L[3] - DOOR))
        bust(img, lerp(ginger_x, 250, ease_in(u)), 1300 - 20 * abs(math.sin(u * 20)), gst, i, 0.84, 'plain', t)
    else:
        bust(img, ginger_x, 1320, gst, i, 0.86, 'phone', t)
    return img

def scene_counter(t, i):
    img = INTERIOR.copy(); d = ImageDraw.Draw(img)
    gst = ginger_state(t)
    u = clamp((t - TW) / (L[4] - TW))
    bust(img, 540, 1620, gst, i, 0.78, 'plain', t)
    d = ImageDraw.Draw(img)
    poly(d, [(0, 1380), (W, 1380), (W, 1480), (0, 1480)], fill=(140, 108, 74), outline=(70, 50, 30), width=6)
    # the clerk's sleeve + hand pushes the giant box from the left window
    bx = lerp(-250, 560, ease_out(u)); by = 1330
    sx0 = lerp(-500, bx - 330, ease_out(u))
    poly(d, [(sx0 - 400, by - 70), (bx - 250, by - 70), (bx - 250, by + 70), (sx0 - 400, by + 70)], fill=(40, 70, 130), outline=(14, 28, 70), width=6)
    E(d, bx - 255, by, 54, 56, fill=SH.SKIN, outline=SH.SKIN_O, width=5)
    box_big(img, (bx, by - 40), 0.95, 0)
    d = ImageDraw.Draw(img)
    capsule(d, (440, 1560), (bx - 160, by + 40), 50, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (bx - 160, by + 40), GINGER, 0, 0.7)
    capsule(d, (640, 1560), (bx + 160, by + 40), 50, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (bx + 160, by + 40), GINGER, 0, 0.7)
    return img

def scene_run(t, i):
    img = STREET.copy()
    u = clamp((t - SHOTS[8][1]) / (SHOTS[8][2] - SHOTS[8][1]))
    car_with_shoko(img, t)
    gst = ginger_state(t)
    x = lerp(120, 470, ease_in(u)); y = 1330 + 18 * math.sin(t * 24)
    bust(img, x, y, gst, i, 0.8, 'plain', t)
    box_big(img, (x + 20, y + 20), 0.72, 6 * math.sin(t * 18))
    d = ImageDraw.Draw(img)
    for k_ in range(4): line(d, [(x - 360 - k_ * 40, y - 140 + k_ * 70), (x - 220 - k_ * 40, y - 140 + k_ * 70)], (255, 255, 255, 140), 6)
    return img

def scene_peak(t, i):
    img = STREET.copy()
    car_with_shoko(img, t)
    gst = ginger_state(t)
    x = 470
    hy = bust(img, x, 1330, gst, i, 0.8, 'plain', t)
    box_big(img, (x + 10, 1360), 0.76, 0, kiss=True)
    d = ImageDraw.Draw(img)
    capsule(d, (x - 90, 1330), (x - 150, 1400), 46, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (x - 150, 1410), GINGER, 0, 0.6)
    capsule(d, (x + 90, 1330), (x + 170, 1400), 46, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (x + 170, 1410), GINGER, 0, 0.6)
    return img

def scene_scoot(t, i):
    img = STREET.copy()
    car_with_shoko(img, t)
    gst = ginger_state(t)
    x = 370
    bust(img, x, 1330, gst, i, 0.8, 'plain', t)
    box_big(img, (x + 10, 1360), 0.76, 0)
    d = ImageDraw.Draw(img)
    capsule(d, (x - 90, 1330), (x - 150, 1400), 46, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (x - 150, 1410), GINGER, 0, 0.6)
    capsule(d, (x + 90, 1330), (x + 170, 1400), 46, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (x + 170, 1410), GINGER, 0, 0.6)
    a = SHOTS[10][1]; u = clamp((t - a) / (BREAK - a - 0.12))
    sxp = lerp(1600, 990, ease_out(u)); syp = 1560
    scooter(img, sxp, syp, 1.1, t)
    sst = SH.base(); sst.update(mouth='talk' if voice_v(t, 'sh') > 0.12 else 'grin', lid=0.5, look=(-8, 6), snack=False)
    sharit_cap(img, sxp + 10, syp - 260, 1.0, sst, int(t * 14))
    d = ImageDraw.Draw(img)
    pa = clamp((t - (BREAK - 0.25)) / 0.25)                                   # her arm swings the slip toward the glass
    if t < BREAK:
        hx_, hy_ = lerp(sxp - 40, CAR_X - 60 * CAR_SC + 60, ease_out(pa)), lerp(syp - 190, CAR_Y - 150 * CAR_SC - 52 * CAR_SC, ease_out(pa))
        capsule(d, (sxp - 20, syp - 200), (hx_, hy_), 40, SH.BLOUSE, SH.BLOUSE_O, 4)
        E(d, hx_, hy_, 30, 26, fill=SH.SKIN, outline=SH.SKIN_O, width=4)
        poly(d, xform([(-40, -28), (40, -28), (40, 28), (-40, 28)], hx_ + 20, hy_ - 10, -10), fill=(252, 248, 230), outline=(100, 20, 24), width=3)
    return img

def scene_tag(t, i):
    img = STREET.copy()
    car_with_shoko(img, t, slip=True, zzz=False)
    gst = ginger_state(t)
    x = 370
    bust(img, x, 1330, gst, i, 0.8, 'plain', t)
    box_big(img, (x + 10, 1360), 0.76, 0)
    d = ImageDraw.Draw(img)
    capsule(d, (x - 90, 1330), (x - 150, 1400), 46, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (x - 150, 1410), GINGER, 0, 0.6)
    capsule(d, (x + 90, 1330), (x + 170, 1400), 46, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (x + 170, 1410), GINGER, 0, 0.6)
    sxp = 990 + 1000 * ease_in(clamp((t - BREAK - 0.25) / 0.9))
    scooter(img, sxp, 1560, 1.1, t)
    sst = SH.base(); sst.update(mouth='grin', lid=0.5, look=(-8, 6), snack=False)
    sharit_cap(img, sxp + 10, 1300, 1.0, sst, 0)
    return img

def scene_window(t, i):
    img = STREET.copy()
    car_with_shoko(img, t)
    return img

def scene(t, i):
    name = shot(t)[0]
    if name == 'board': img = scene_board(t, i)
    elif name == 'queue': img = scene_queue(t, i)
    elif name in ('street', 'door'): img = scene_street(t, i)
    elif name == 'window': img = scene_window(t, i)
    elif name == 'counter': img = scene_counter(t, i)
    elif name == 'run': img = scene_run(t, i)
    elif name == 'peak': img = scene_peak(t, i)
    elif name == 'scoot': img = scene_scoot(t, i)
    else: img = scene_tag(t, i)
    for c_ in (CHK1, CHK2, CHK3):
        if c_ <= t < c_ + 0.5:
            import ep18 as E18
            E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != CHK3 else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < BREAK:
        import ep18 as E18
        E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('מספר', 820, CHK1), ('חלון', 540, CHK2), ('חבילה', 260, CHK3)]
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
    if not (STAMP <= t < STAMP + 0.5): return
    u = t - STAMP
    sc = 1.0 + 1.4 * math.exp(-u * 16)
    lay = Image.new('RGBA', (820, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, 810, 190], radius=26, outline=(220, 30, 40, 235), width=14)
    d.text((410, 100), 'דוח חנייה', font=font(116, 900), fill=(220, 30, 40, 235), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 440)

CLOCK_LABEL = ['חנייה חינם', 'עוד']
def clock_state(t):
    name = shot(t)[0]
    st = story_t(t)
    if name == 'rewind': return C.secs_left(st, ZERO), 'run', True
    s = C.secs_left(st, ZERO)
    return s, ('hot' if s <= 5 else 'run'), False

INTERIOR = STREET = PILL_EP = PILL_Q = PILL_SER = None
def init_all():
    global INTERIOR, STREET, PILL_EP, PILL_Q, PILL_SER
    m.init_static(); E3.init_all()
    INTERIOR = build_interior_bg(); STREET = build_street_bg()
    PILL_EP = HUD._pill(EP_LABEL, None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill(SERIES_LABEL, None, fill=(255, 255, 255), scale=0.8)

def camera(t):
    name, a, b = shot(t)
    z, cx, cy = 1.0, 540.0, 960.0
    pu = t - a
    if name == 'board':
        z, cx, cy = 1.10 + 0.05 * pu, 540, 1000
        if t < 0.3: z = 1.35 - 0.25 * ease_out(t / 0.3)
    elif name == 'street': z, cx, cy = 1.20 + 0.04 * pu, 520, 1330
    elif name == 'window': z, cx, cy = 1.55 + 0.05 * pu, 790, 1360
    elif name == 'door': z, cx, cy = 1.20, 300, 1320
    elif name == 'queue': z, cx, cy = 1.05 + 0.03 * pu, 540, 1000
    elif name == 'counter': z, cx, cy = 1.10 + 0.04 * pu, 540, 1200
    elif name == 'run': z, cx, cy = 1.15, 520, 1340
    elif name == 'peak': z, cx, cy = 1.35 + 0.08 * pu, 520, 1330
    elif name == 'scoot': z, cx, cy = 1.15, 600, 1330
    elif name == 'tag': z, cx, cy = 1.15 + 0.04 * pu, 620, 1330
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
    for s_ in (CHK3, BREAK):
        if 0 <= t - s_ < 0.35: shake = 18 * math.exp(-(t - s_) * 7)
    if shake:
        rng = random.Random(i); ccx += rng.uniform(-shake, shake); ccy += rng.uniform(-shake, shake); z = max(z, 1.03)
    if z > 1.0005:
        cw, ch = W * K / z, H * K / z
        left = clamp(S(ccx) - cw / 2, 0, W * K - cw); top = clamp(S(ccy) - ch / 2, 0, H * K - ch)
        img = img.crop((int(left), int(top), int(left + cw), int(top + ch)))
    frame = img.resize((W, H), Image.LANCZOS)
    frame.alpha_composite(m.VIG)
    if HOLD[0] <= t < L[6] + 0.05:
        k = clamp((t - HOLD[0]) / 0.15)
        pulse = sum(math.exp(-((t - (HOLD[0] + 0.03 + 0.2 * j)) * 14) ** 2) for j in range(2))
        frame.alpha_composite(Image.new('RGBA', frame.size, (0, 0, 0, int(40 * k + 30 * pulse))))
    if RW[0] <= t < RW[1]: B.rewind_overlay(frame, t)
    for s_ in (L[1], L[3], L[4], L[5], BREAK, TAG):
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
    chips(frame, t); stamp(frame, t)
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
    rng = np.random.default_rng(52)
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
    def snore(t0, g=0.09):
        L_ = 0.8; tt = tt_(L_); env = np.sin(np.pi * tt / L_) ** 2
        add(sfx, m.lowpass(nz(L_), 260) * env * (0.6 + 0.4 * np.sin(2 * np.pi * 26 * tt)), t0, g)
    def bell(t0, g=0.12):
        add(sfx, m.tone(1568.0, 0.6, harm=((1, 1), (2.76, 0.3)), decay=7), t0, g); add(sfx, m.tone(1175.0, 0.8, harm=((1, 1), (2.76, 0.3)), decay=6), t0 + 0.12, g)
    add(sfx, thud(0.45), 0.0)
    rl = RW[1] - RW[0]; tr = tt_(rl)
    fr_ = 300 + 1600 * (tr / rl) + 260 * np.sign(np.sin(2 * np.pi * 11 * tr))
    add(sfx, m.bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(fr_) / SR)) * 0.6 + 0.4 * nz(rl), 400, 6000) * np.sin(np.pi * tr / rl), RW[0], 0.16)
    add(sfx, m.lowpass(nz(DUR), 500) * 0.5, 0.0, 0.02)                                   # street tone
    for t_ in (L[1], L[3], L[4], L[5]): whoosh(t_ + 0.05, 0.07, 0.22)
    whoosh(DOOR + 0.1, 0.1, 0.3); bell(DOOR + 0.3); whoosh(RUN + 0.1, 0.12, 0.5)
    for k in range(3): snore(ASLEEP + 0.5 + k * 1.0) if ASLEEP + 0.5 + k * 1.0 < L[3] else None
    for tk in (L[3] + 0.3, L[3] + 0.9, L[3] + 1.5, L[3] + 2.1): add(sfx, m.tone(880, 0.25, harm=((1, 1), (2, 0.3)), decay=8), tk, 0.05)   # the board ticking up
    check(CHK1, 0.15); check(CHK2, 0.16); add(sfx, thud(0.3), CHK3 - 0.05); check(CHK3, 0.2, True)
    hl = BREAK - HOLD[0] + 0.1; add(sfx, np.sin(2 * np.pi * 110 * tt_(hl)) * np.minimum(1, tt_(hl) / 0.3), HOLD[0] - 0.1, 0.05)
    heartbeat(HOLD[0] + 0.02); heartbeat(HOLD[0] + 0.24, 0.5)
    # the scooter: a small engine buzz coming in from the right
    se = L[6] - 0.4; sl = BREAK - se; ts = tt_(sl)
    env = np.minimum(1, ts / sl * 1.6) * 0.9
    eng = np.sign(np.sin(2 * np.pi * np.cumsum(115 + 40 * ts / sl + 10 * np.sin(ts * 70)) / SR)) * 0.5 + 0.5 * m.lowpass(nz(sl), 900)
    add(sfx, m.lowpass(eng, 1400) * env, se, 0.10)
    add(sfx, thud(0.7), BREAK)                                                           # the slap on the glass
    add(sfx, m.highpass(nz(0.06), 1500) * np.exp(-tt_(0.06) * 60), BREAK, 0.12)
    add(sfx, m.tone(82.4, 1.0, harm=((1, 1), (2, 0.6), (3, 0.4), (4, 0.2)), decay=2.2), BREAK + 0.05, 0.08)
    out = voice + sfx
    out = out[:int(DUR * SR)]
    wl_ = 0.3; add(out, m.bandpass(nz(wl_), 500, 6000) * np.sin(np.pi * tt_(wl_) / wl_) ** 2 * 0.12, DUR - 0.28)
    out /= np.max(np.abs(out)) / 0.89
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(np.repeat(pcm[:, None], 2, axis=1).tobytes())
    # soft real-seconds clock ticks (one per displayed second) from frame 0 to the break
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
        print('CHK', [round(x, 2) for x in (CHK1, CHK2, CHK3)], 'HOLD', [round(x, 2) for x in HOLD], 'BREAK', round(BREAK, 2),
              'TAG', round(TAG, 2), 'FOLLOW', round(FOLLOW, 2), 'tail', round(DUR - BREAK, 2), 'ASLEEP', round(ASLEEP, 2), 'clock@T0', C.secs_left(T0, ZERO))
        print('SHOTS', [(n, round(a, 2), round(b, 2)) for n, a, b in SHOTS])
        return
    if mode == 'test':
        init_all()
        times = [float(x) for x in sys.argv[2:]]
        frames = [draw_frame(min(NF - 1, int(round(tm * FPS)))) for tm in times]
        tw, th = W // 3, H // 3; cols = min(6, len(frames)); rows = math.ceil(len(frames) / cols)
        sheet = Image.new('RGB', (tw * cols, th * rows))
        for k, f in enumerate(frames): sheet.paste(f.resize((tw, th), Image.LANCZOS), ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep52_contact.png'))); print('ok'); return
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
