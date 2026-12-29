#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 61: תמונה לרישיון — Series 2 season 3 finale (VOICED). Bible Ep 61 block + §X. No music.
Voices 6100–6107 (voice/ep61_prep.py). Licensing office: photo booth + counter.
THE PLANT: the booth sign "אין להצטלם בעיניים עצומות" and the ginger blinking at every flash.
Climb: מרכז ✓ משקפיים ✓ מדפסת ✓ (gold) → peak: the licence slides out → break: eyes closed, back to the line
→ tag: Shoko's perfect licence.   python3 ep61.py times | beats | test ... | render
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
VDIR = os.path.join(HERE, 'voice', 'ep61', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
KEEP = {6: 1.50}                            # the break line keeps "העיניים עצומות, חמוד." (drops "לתור.") so the break sits in the last 2.5 s
for _k, _v in KEEP.items():
    META[_k]['env'] = META[_k]['env'][:int(_v * FPS)]; META[_k]['dur'] = _v
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52)
POST_RED = (178, 40, 44); PARCEL = (196, 148, 92); PARCEL_D = (120, 84, 44); TAPE = (232, 204, 140)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '418'))
SWIPE_OUT = os.environ.get('SWIPE_OUT', '1') == '1'
OUTNAME = os.environ.get('OUTNAME', 'ep61_rishayon')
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
COLD_END = round(D[0] + 0.5, 2)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                  # "הרישיון פג היום. רק תמונה אחת." shades on
CHK1 = L[1] + 0.9                 # פנים במרכז ✓
CHK2 = L[1] + D[1] - 0.15         # בלי משקפיים ✓
L[2] = L[1] + D[1] + 0.12         # Shoko: "תחייך. זה לעשר שנים."
L[3] = L[2] + D[2] + 0.30         # "פלאש! יצאתי מושלם!"
FLASH = L[3] + 0.02
SHOW = L[2] + 1.05                # Shoko pushes his new licence to the lens
RETAKE1 = L[3] + D[3] + 0.25      # the booth flashes again (he blinks: the plant)
RETAKE2 = RETAKE1 + 0.75
L[4] = RETAKE2 + 1.10             # Sharit: "אני מדפיסה לך, מותק."
CHK3 = L[4] + 0.95
GOLDT = CHK3 + 0.04
L[5] = L[4] + D[4] + 0.90         # "רישיון חדש... עוד שנייה." (the printer rattles first)
HOLD = (L[5] + D[5] + 0.02, L[5] + D[5] + 1.70)
BREAK = HOLD[1]                   # the card pops: eyes shut
L[6] = BREAK - 0.50               # "העיניים עצומות, חמוד." ("עצומות" lands on the card)
STAMP = L[6] + D[6] - 0.45
L[7] = L[6] + D[6]                # Shoko: "אני יצאתי טוב."
TAG = L[7] - 0.15
BACK = TAG
DUR = round(L[7] + D[7] + 0.10, 2)
FOLLOW = DUR - 1.2
NF = int(round(DUR * FPS))
OCC = [(k, (0.0 if k == 0 else L[k])) for k in range(8)]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 5: 'cat', 2: 'shoko', 7: 'shoko', 4: 'sh', 6: 'sh'}

SUBS = {
    0: [['פנים במרכז!'], ['בלי משקפיים! לא זז!']],
    1: [['הרישיון פג היום.'], ['רק תמונה אחת.']],
    2: [['תחייך. זה לעשר שנים.']],
    3: [['פלאש! יצאתי מושלם!']],
    4: [['אני מדפיסה לך, מותק.']],
    5: [['רישיון חדש...'], ['עוד שנייה.']],
    6: [['העיניים עצומות, חמוד.']],
    7: [['אני יצאתי טוב.']],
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

SHOTS = [('close', 0.0, COLD_END), ('rewind', COLD_END, T0), ('booth', T0, L[2]), ('shoko', L[2], L[3]),
         ('flash', L[3], L[4]), ('till', L[4], L[5]), ('printer', L[5], BREAK), ('card', BREAK, TAG),
         ('tag', TAG, DUR + 1)]
HOOK = ['חידוש רישיון?', 'רק תמונה אחת']
FOLLOW_TXT = ['סוף העונה. מי יצא יותר טוב?']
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

FLASHES = [0.0, CHK1, CHK2, FLASH, RETAKE1, RETAKE2]

def blink(t):
    return any(f + 0.05 <= t < f + 0.3 for f in FLASHES[1:])

def ginger_state(t):
    st = E3.base_state(); st.update(red=0.0, blush=0.0, mouth='flat')
    if t < COLD_END:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-24, look=(0, 0), sweat=0.7)
    elif t < L[3]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile', 'w'), ear_dy=-18, look=(0, 2), sweat=0.3)
    elif t < L[4]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile', 'w'), ear_dy=-22, blush=0.6)
    elif t < BREAK:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile', 'w'), ear_dy=-20, look=(22, 8), blush=0.4)
    else:
        st.update(lid=0.0, pupil='tiny', brow='sad' if t >= BACK else 'none', mouth='flat', ear_droop=clamp((t - BREAK - 0.3) / 0.8) * 0.7,
                  look=(24, 4) if t >= TAG else (0, 10), sweat=1.0)
    if blink(t): st.update(lid=1.0)
    return st

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.6, brow='annoyed', mouth='smile_small', look=(-14, 6), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    if t >= L[7]: st.update(lid=0.35, brow='none', look=(0, 0))
    return st

def sharit_st(t):
    st = SH.base(); st.update(mouth='talk' if voice_v(t, 'sh') > 0.12 else 'lazy', lid=0.55, look=(-12, 8), snack=False, finger=True)
    return st

# ------------------------------------------------------------------ props
CURTAIN = (58, 92, 170)
def sign(d, x, y, sc=1.0):
    box(d, x - 300 * sc, y - 56 * sc, x + 300 * sc, y + 56 * sc, (255, 236, 120), INK, 14 * sc, 6)
    txt(d, (x, y - 2 * sc), 'אין להצטלם בעיניים עצומות', 42 * sc, INK)

def licence(img, x, y, sc=1.0, ang=0.0, who='ginger', closed=False, expired=False):
    """a licence card with a photo; closed=True: the eyes are shut in the photo"""
    lay = Image.new('RGBA', (560 * K, 380 * K), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    box(d, 6, 6, 554, 374, (255, 226, 228) if closed else (226, 244, 232), (40, 60, 50), 28, 8)
    txt(d, (280, 52), 'רישיון נהיגה', 48, (30, 60, 50))
    box(d, 34, 100, 280, 346, (150, 190, 232), (40, 60, 90), 8, 5)
    pal = GINGER if who == 'ginger' else SHOKO
    st = E3.base_state(); st.update(red=0.0, blush=0.0, mouth='flat' if closed else 'smile', lid=1.0 if closed else (0.0 if who == 'ginger' else 0.45), look=(0, 0))
    head(lay, st, 0, 157, 236, 0.5, 0, pal, shades='none', pick=False)
    d = ImageDraw.Draw(lay)
    for k in range(4): line(d, [(316, 150 + k * 54), (522 - (k % 2) * 60, 150 + k * 54)], (90, 120, 110), 10)
    if expired:
        box(d, 300, 200, 530, 290, (255, 255, 255), RED, 12, 8); txt(d, (415, 244), 'פג היום', 50, RED)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    if ang: lay = lay.rotate(ang, resample=Image.BICUBIC, expand=True)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    layer.paste(lay, (int(S(x) - lay.width / 2), int(S(y) - lay.height / 2)), lay)
    img.alpha_composite(layer)

def guides(d, x, y, w, h, col):
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = x + sx * w, y + sy * h
            line(d, [(cx - sx * 90, cy), (cx, cy), (cx, cy - sy * 90)], col, 14)

def booth_bg():
    img = Image.new('RGBA', (W * K, H * K), CURTAIN + (255,)); d = ImageDraw.Draw(img)
    for k in range(9): box(d, k * 130, 0, k * 130 + 55, H, (72, 112, 196))
    box(d, 0, 0, W, 90, (40, 44, 56)); box(d, 0, 1700, W, H, (44, 48, 60))
    return img

def build_office():
    img = Image.new('RGBA', (W * K, H * K), (224, 228, 220, 255)); d = ImageDraw.Draw(img)
    box(d, 0, 0, W, 90, (196, 200, 192))
    for k in range(3): box(d, 80 + k * 340, 26, 330 + k * 340, 56, (255, 250, 236), None, 10)
    box(d, 430, 330, 1050, 450, (32, 98, 96), (16, 52, 50), 16, 6); txt(d, (740, 390), 'משרד הרישוי', 60, WHITE)
    box(d, 40, 520, 400, 1420, (52, 58, 72), (20, 22, 30), 20, 8)        # the booth
    box(d, 70, 620, 370, 1400, CURTAIN)
    for k in range(4): box(d, 80 + k * 76, 620, 110 + k * 76, 1400, (72, 112, 196))
    box(d, 80, 535, 360, 605, (255, 255, 255), None, 12); txt(d, (220, 570), 'צילום', 46, INK)
    box(d, 0, 1420, W, H, (172, 164, 150))
    for yy in (1540, 1700): line(d, [(0, yy), (W, yy)], (150, 142, 130), 4)
    return img

def flash_at(frame, t):
    for f in FLASHES:
        u = t - f
        if f == 0.0:
            a = int(80 * math.exp(-u * 9)) if u < 0.5 else 0
        else:
            a = int(230 * math.exp(-u * 11)) if 0 <= u < 0.4 else 0
        if a > 4: frame.alpha_composite(Image.new('RGBA', frame.size, (255, 255, 255, a)))

# ------------------------------------------------------------------ scenes
def booth_cat(img, t, i, hy=1080, f=1.55, shades='none'):
    d = ImageDraw.Draw(img)
    E(d, 540, hy + 780, 390, 520, fill=GINGER['FUR'], outline=GINGER['OUT'], width=8); E(d, 540, hy + 820, 200, 350, fill=GINGER['CREAM'])
    head(img, ginger_state(t), i, 540, hy, f, 0, GINGER, shades=shades, pick=False)
    return ImageDraw.Draw(img)

def scene_close(t, i):
    img = BOOTH.copy()
    d = booth_cat(img, t, i, 1180, 1.55)
    sign(d, 540, 660, 1.25)
    guides(d, 540, 1160, 440, 440, WHITE)
    return img

def scene_booth(t, i):
    img = BOOTH.copy()
    off = ease_in(clamp((t - CHK2 + 0.25) / 0.25))
    cx = lerp(330, 540, ease_io(clamp((t - L[1]) / 0.9)))
    d = ImageDraw.Draw(img)
    E(d, cx, 1860, 390, 520, fill=GINGER['FUR'], outline=GINGER['OUT'], width=8); E(d, cx, 1900, 200, 350, fill=GINGER['CREAM'])
    head(img, ginger_state(t), i, cx, 1100, 1.4, 0, GINGER, shades='down' if t < CHK2 - 0.1 else 'none', pick=False)
    d = ImageDraw.Draw(img)
    sign(d, 540, 560, 1.1)
    guides(d, 540, 1090, 400, 390, GREEN if t >= CHK1 else WHITE)
    if t < L[1] + 1.5:
        licence(img, 800, 1600, 0.66, 8, expired=True)
        d = ImageDraw.Draw(img); paw(d, (940, 1690), GINGER, 0, 1.0)
    if CHK2 - 0.1 <= t < CHK2 + 0.6:                               # the shades fly off
        u = (t - CHK2 + 0.1) / 0.7
        gx, gy = 540 + 620 * u, 1060 - 500 * u + 700 * u * u
        for sx in (-1, 1): poly(d, xform([(sx * 100 - 70, -34), (sx * 100 + 70, -34), (sx * 100 + 56, 34), (sx * 100 - 56, 34)], gx, gy, 500 * u), fill=(16, 16, 20), outline=(0, 0, 0), width=iw(5))
    return img

def scene_shoko(t, i):
    """Shoko leans in with his new licence; the booth and the sign behind"""
    img = BOOTH.copy(); d = ImageDraw.Draw(img)
    sign(d, 540, 560, 1.0)
    E(d, 930, 1560, 210, 470, fill=GINGER['FUR'], outline=GINGER['OUT'], width=8)
    head(img, ginger_state(t), i, 870, 1010, 0.8, -8, GINGER, shades='none', pick=False)
    def arm(d_, c, s):
        capsule(d_, (c[0] + 90 * s, c[1] - 60 * s), (c[0] + 250 * s, c[1] - 20 * s), 58 * s, SHOKO['FUR'], SHOKO['OUT'], 5)
    Q.stand(img, 370, 1990, SHOKO, shoko_state(t), i, 1.02, 3 * math.sin(t * 2), shades='up', pick=True, wob=4 * math.sin(t * 3), arm=arm)
    u = ease_out(clamp((t - SHOW) / 0.18))
    licence(img, lerp(730, 640, u), lerp(1520, 1440, u), lerp(0.74, 1.12, u), -7 + 4 * u, 'shoko')
    d = ImageDraw.Draw(img); paw(d, (lerp(890, 900, u), lerp(1620, 1610, u)), SHOKO, 0, 0.95)
    return img

def scene_flash(t, i):
    img = BOOTH.copy()
    jump = 60 * abs(math.sin((t - L[3]) * 8)) if t > L[3] + 0.6 else 0
    d = booth_cat(img, t, i, 1100 - jump, 1.45)
    sign(d, 540, 560, 1.1)
    for x_ in (150, 930):
        capsule(d, (x_, 1900), (x_, 1420 - jump), 84, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (x_, 1410 - jump), GINGER, 0, 1.15)
    if t >= FLASH + 0.5: E18.confetti(img, t - FLASH - 0.2)
    return img

def printer(d, x, y):
    box(d, x - 250, y, x + 250, y + 220, (70, 76, 90), (26, 28, 36), 26, 8)
    box(d, x - 190, y + 20, x + 190, y + 52, (16, 16, 20), None, 8)
    E(d, x + 190, y + 160, 18, 18, fill=GREEN); txt(d, (x - 40, y + 150), 'מדפסת', 40, WHITE)

def sharit_layer(t, i, width):
    lay = SH.draw(sharit_st(t), i).crop((S(60), S(60), S(640), S(640)))
    sc = S(width) / lay.width
    return lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)

def scene_till(t, i):
    img = OFFICE.copy()
    lay = sharit_layer(t, i, 700)
    img.alpha_composite(lay, (int(S(370)), int(S(1210) - lay.height)))
    d = ImageDraw.Draw(img)
    box(d, 400, 1210, 1100, 1256, (90, 96, 108)); box(d, 400, 1256, 1100, 1660, (120, 128, 142), (60, 66, 80), 0, 5)
    printer(d, 800, 1300 + (6 * math.sin(t * 40) if t >= CHK3 - 0.3 else 0))
    head(img, ginger_state(t), i, 280, 1480, 0.95, -6, GINGER, shades='none', pick=False)
    return img

def scene_printer(t, i):
    """the peak: the licence creeps out of the printer; only its top edge (no photo yet)"""
    img = OFFICE_BLUR.copy()
    head(img, ginger_state(t), i, 540, 720, 1.2 + 0.05 * (t - L[5]), 0, GINGER, shades='none', pick=False)
    out = ease_out(clamp((t - L[5]) / (BREAK - L[5])))
    d = ImageDraw.Draw(img)
    top = 1330; hgt = 40 + 130 * out
    box(d, 260, top - 40, 820, top + 90, (16, 16, 20), None, 14)
    box(d, 290, top, 790, top + hgt, (226, 244, 232), (40, 60, 50), 10, 8)
    if hgt > 90: txt(d, (540, top + 56), 'רישיון נהיגה', 52, (30, 60, 50))
    box(d, 180, 1100, 900, top + 6, (70, 76, 90), (26, 28, 36), 30, 8); txt(d, (540, 1225), 'מדפסת', 56, WHITE)
    for x_ in (130, 950):
        capsule(d, (x_, 1960), (x_, 1600), 84, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (x_, 1590), GINGER, 0, 1.15)
    return img

def scene_card(t, i):
    """the break: the photo, eyes shut"""
    img = OFFICE_BLUR.copy()
    head(img, ginger_state(t), i, 540, 700, 0.95, 0, GINGER, shades='none', pick=False)
    pop = 1.0 + 0.25 * math.exp(-(t - BREAK) * 12)
    licence(img, 540, 1270, 1.75 * pop, -3, 'ginger', closed=True)
    d = ImageDraw.Draw(img)
    for x_ in (110, 970):
        capsule(d, (x_, 1960), (x_, 1560), 84, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (x_, 1550), GINGER, 0, 1.1)
    return img

def scene_line(t, i):
    """back at the end of the line for the booth of frame 0"""
    img = OFFICE.copy(); d = ImageDraw.Draw(img)
    sign(d, 320, 720, 0.82)
    for k, x_ in enumerate((470, 640)):
        pal = SHOKO if k else GINGER
        def none_(d_, c, s): pass
        st = E3.base_state(); st.update(red=0.0, blush=0.0, lid=0.7, mouth='flat', brow='annoyed', look=(-20, 0))
        Q.stand(img, x_, 1560 + k * 60, dict(GINGER, FUR=(150, 150, 160), OUT=(70, 70, 82), CREAM=(212, 212, 218)), st, i, 0.42 + 0.04 * k, 0, shades='none')
    u = ease_out(clamp((t - BACK) / 0.3))
    Q.stand(img, lerp(1300, 850, u), 1800, GINGER, ginger_state(t), i, 0.68, 0.0)
    return img

def scene_tag(t, i):
    """the tag: Shoko's perfect licence next to the ginger's shut-eyes one"""
    img = OFFICE_BLUR.copy()
    Q.stand(img, 780, 1660, SHOKO, shoko_state(t), i, 0.8, -3, shades='up', pick=True, wob=4 * math.sin(t * 3))
    head(img, ginger_state(t), i, 270, 760, 0.85, 8, GINGER, shades='none', pick=False)
    pop = 1.0 + 0.2 * math.exp(-(t - TAG) * 10)
    licence(img, 290, 1420, 0.9, 6, 'ginger', closed=True)
    licence(img, 790, 1420, 0.9 * pop, -6, 'shoko')
    d = ImageDraw.Draw(img); paw(d, (290, 1620), GINGER, 0, 1.1); paw(d, (800, 1620), SHOKO, 0, 1.0)
    return img

def scene(t, i):
    name = shot(t)[0]
    fn = {'close': scene_close, 'booth': scene_booth, 'shoko': scene_shoko, 'flash': scene_flash, 'till': scene_till,
          'printer': scene_printer, 'card': scene_card, 'line': scene_line, 'tag': scene_tag}[name]
    img = fn(t, i)
    for c_ in (CHK1, CHK2, CHK3):
        if c_ <= t < c_ + 0.5: E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != CHK3 else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < L[5]: E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('מרכז', 820, CHK1), ('משקפיים', 540, CHK2), ('מדפסת', 260, CHK3)]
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
    lay = Image.new('RGBA', (560, 210), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, 550, 200], radius=26, fill=(255, 255, 255, 225), outline=(220, 30, 40, 245), width=14)
    d.text((280, 106), 'לתור', font=font(132, 900), fill=(220, 30, 40, 255), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 330)

CLOCK0 = 10 * 60 - 4                       # time left until closing at story time T0
def clock(frame, t):
    s = max(0, CLOCK0 - int(math.floor(story_t(t) - T0)))
    C.draw(frame, ['המשרד נסגר', 'בעוד'], s, 'run', t, scramble=shot(t)[0] == 'rewind')

OFFICE = OFFICE_BLUR = BOOTH = PILL_EP = PILL_Q = PILL_SER = None
def init_all():
    global BOOTH, OFFICE, OFFICE_BLUR, PILL_EP, PILL_Q, PILL_SER
    B.init_all()
    BOOTH = booth_bg()
    OFFICE = build_office()
    OFFICE_BLUR = OFFICE.filter(ImageFilter.GaussianBlur(S(9)))
    PILL_EP = HUD._pill('פרק 61', None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill('שוקו והג׳ינג׳י', None, fill=(255, 255, 255), scale=0.8)

def camera(t):
    name, a, b = shot(t)
    pu = t - a
    z, cx, cy = 1.0, 540.0, 960.0
    if name == 'close':
        z, cx, cy = 1.0 + 0.03 * t, 540, 1100
        if t < 0.3: z = 1.16 - 0.15 * ease_out(t / 0.3)
    elif name in ('booth', 'shoko', 'flash'): z, cx, cy = 1.0 + 0.03 * pu, 540, 1100
    elif name == 'till': z, cx, cy = 1.02 + 0.03 * pu, 560, 1150
    elif name == 'printer': z, cx, cy = 1.0 + 0.06 * pu, 540, 1100
    elif name in ('card', 'line', 'tag'): z, cx, cy = 1.0 + 0.03 * pu, 540, 1150
    elif name == 'rewind': z, cx, cy = 1.10, 560 + 30 * math.sin(t * 90), 1150
    return z, cx, cy

def draw_frame(i):
    t = i / FPS
    name, a, b = shot(t)
    if name == 'rewind':
        u = (t - a) / (b - a)
        img = scene_booth(lerp(L[2] - 0.1, T0 + 0.1, ease_in(u)), i)
    else: img = scene(t, i)
    z, ccx, ccy = camera(t)
    shake = 0.0
    if t < 0.5: shake = 12 * math.exp(-t * 5)
    for s_ in (FLASH, GOLDT, BREAK, STAMP, TAG):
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
    for s_ in (L[2], L[4], L[5], BACK, TAG):
        if s_ <= t < s_ + 0.06: frame.alpha_composite(Image.new('RGBA', frame.size, (255, 255, 255, int(90 * (1 - (t - s_) / 0.06)))))
    if SWIPE_OUT and t >= DUR - 0.25:   # 29.12: Gabi saw the black bar on the right in the last 0.2 s; v3 renders with SWIPE_OUT=0
        k_ = (t - (DUR - 0.25)) / 0.25
        moved = Image.new('RGBA', frame.size, (0, 0, 0, 255)); moved.paste(frame, (-int(700 * k_ * k_), 0))
        frame = moved.filter(ImageFilter.BoxBlur(int(2 + 26 * k_)))
    flash_at(frame, t)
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
            yy = {'close': 1830, 'booth': 1830, 'shoko': 1790, 'flash': 1800, 'till': 1800, 'printer': 1800, 'card': 1800, 'line': 1700, 'tag': 1760}.get(name, 1650)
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
    rng = np.random.default_rng(61)
    nz = lambda d_: rng.standard_normal(int(d_ * SR))
    tt_ = lambda d_: np.arange(int(d_ * SR)) / SR
    for i0, s0 in OCC:
        y = np.load(os.path.join(VDIR, f'line{i0:03d}.npy')).astype(np.float64)
        if i0 in KEEP: y = y[:int(KEEP[i0] * SR)]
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
    def shutter_click(t0, g=0.3):
        add(sfx, m.bandpass(nz(0.05), 1500, 7000) * np.exp(-tt_(0.05) * 60), t0, g)
        add(sfx, m.bandpass(nz(0.07), 800, 4000) * np.exp(-tt_(0.07) * 45), t0 + 0.09, g * 0.8)
    for f_ in FLASHES: shutter_click(f_ + 0.01)
    add(sfx, thud(0.45), 0.0)
    rl = RW[1] - RW[0]; tr = tt_(rl)
    fr_ = 300 + 1600 * (tr / rl) + 260 * np.sign(np.sin(2 * np.pi * 11 * tr))
    add(sfx, m.bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(fr_) / SR)) * 0.6 + 0.4 * nz(rl), 400, 6000) * np.sin(np.pi * tr / rl), RW[0], 0.16)
    add(sfx, m.bandpass(nz(DUR), 200, 1500) * 0.4, 0.0, 0.015)
    for t_ in (L[2], L[4], L[5], BACK, TAG): whoosh(t_ + 0.05, 0.07, 0.22)
    whoosh(CHK2 + 0.05, 0.1, 0.25)
    whoosh(SHOW + 0.05, 0.08, 0.2); add(sfx, m.tone(1318.5, 0.3, harm=((1, 1),), decay=8), SHOW + 0.1, 0.1)
    rattle(CHK3 - 0.3, 0.4, 0.14); rattle(L[5], max(0.3, HOLD[0] - L[5]), 0.05)
    check(CHK1, 0.15); check(CHK2, 0.16); check(CHK3, 0.2, True)
    heartbeat(HOLD[0] + 0.04); heartbeat(HOLD[0] + 0.26, 0.5)
    add(sfx, thud(0.7), BREAK)
    add(sfx, thud(0.8), STAMP + 0.08)
    add(sfx, thud(0.4), TAG + 0.02)
    add(sfx, m.tone(82.4, 1.0, harm=((1, 1), (2, 0.6), (3, 0.4), (4, 0.2)), decay=2.2), TAG + 0.05, 0.08)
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
                beats=sorted([0.0, 0.3, r(COLD_END), r(L[1]), r(CHK1), r(CHK2), r(L[2]), r(SHOW), r(L[3]), r(RETAKE1), r(RETAKE2), r(L[4]), r(CHK3), r(L[5]), r(HOLD[0]), r(BREAK), r(STAMP), r(TAG), r(FOLLOW)]),
                plant=[0.0, r(L[2]), r(L[3])], peak=r(L[5]), **{'break': r(BREAK)})

def _init_worker(): init_all()
def _render(i): return draw_frame(i).tobytes()

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'render'
    if mode == 'times':
        print('DUR', DUR, 'NF', NF, 'COLD_END', COLD_END, 'T0', round(T0, 2))
        print('L', {k: round(v, 2) for k, v in L.items()})
        print('CHK', [round(x, 2) for x in (CHK1, CHK2, CHK3)], 'BREAK', round(BREAK, 2), 'BACK', round(BACK, 2), 'TAG', round(TAG, 2))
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
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep61_contact.png'))); print('ok'); return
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
