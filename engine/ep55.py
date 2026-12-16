#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 55: פריט לא מזוהה — Series 2 "שוקו והג׳ינג׳י", season 3 ep2 (VOICED, built 16.12 by the
production agent). Bible Ep 55 block + §X (the ep47 recipe). No music. Hook A (pair 55A/59B in exp-20261207-hook).
Voices = voice bank 2026-12-07 lines 5500-5507 (voice/ep55_prep.py).
Want: pay for the Shabbat shopping before the supermarket closes. Plant: the ginger's elbow on the bagging scale (frame 0, mid-climb, peak).
Clock: clock_overlay 'הסופר נסגר' / 'בעוד', real seconds, 00:00 on the cancel frame.
Climb: סריקה ✓ -> "פריט לא מזוהה" -> twist: the attendant window opens, Sharit -> אישור ✓ -> תשלום ✓ gold.
Peak: he leans back in relief ON the scale. Break (his_own_hand): "פריט לא מזוהה" again, "העסקה בוטלה", lights go off row by row.
Tag: Shoko walks out peeling his banana: "קופה רגילה, אחי."
  python3 voice/ep55_prep.py ; python3 ep55.py times | test t1 t2 ... | render   -> out/ep55_item.mp4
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
from make_video import (W, H, K, FPS, S, iw, E, poly, line, capsule, lerp, clamp, epoly, xform,
                        ease_io, ease_out, ease_in, font, WHITE, INK)

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = m.OUTDIR
VDIR = os.path.join(HERE, 'voice', 'ep55', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52); BLUE = (40, 110, 220)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '429'))
EP_LABEL = 'פרק 55'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep55_item')
LIMIT = float(os.environ.get('LIMIT', '0'))
GINGER, SHOKO = B.GINGER, B.SHOKO
paw = B.paw

def head(img, st, i, hx, hy, f, rot=0.0, pal=GINGER, hat=False):
    B.palette(pal)
    Lh, _ = m.draw_head(st, i)
    B.palette(GINGER)
    if abs(rot) > 1e-3: Lh = Lh.rotate(rot, resample=Image.BICUBIC, center=(260 * K, 245 * K))
    sz = int(520 * K * f)
    Lh = Lh.resize((sz, sz), Image.BICUBIC)
    img.alpha_composite(Lh, dest=(int(S(hx) - 260 * K * f), int(S(hy) - 245 * K * f)))
    if hat:                                                   # the party hat (plant)
        d = ImageDraw.Draw(img)
        bx, by = hx + 20 * f, hy - 170 * f
        pts = [(bx - 90 * f, by), (bx + 90 * f, by), (bx + 10 * f, by - 260 * f)]
        poly(d, pts, fill=(236, 70, 150), outline=(100, 20, 70), width=iw(5))
        for k_ in range(3):
            yy = by - 50 * f - k_ * 62 * f; hw = 80 * f * (1 - (by - yy) / (260 * f))
            line(d, [(bx + 10 * f * (by - yy) / (260 * f) - hw * 0.8, yy), (bx + 10 * f * (by - yy) / (260 * f) + hw * 0.8, yy)], (255, 220, 70), 9)
        E(d, bx + 10 * f, by - 262 * f, 24 * f, 24 * f, fill=(255, 220, 70), outline=(120, 90, 10), width=3)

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
COLD_END = round(D[0] + 0.30, 2)            # cold open = 5500 "סרקתי! סרקתי! לא נגעתי בכלום!" (paws up, red screen)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # the want: "הסניף נסגר בעוד חצי דקה. שבת."
CHK1 = T0 + 2.15                            # סריקה ✓: the last item beeps through
L[2] = L[1] + D[1] + 0.10                   # Shoko: "אני עם בננה אחת."
L['0b'] = L[2] + D[2] + 0.55                # the cold open in context: the screen goes red
L[3] = L['0b'] + D[0] + 0.30                # "פריט לא מזוהה?! אין שם כלום!"
L[4] = L[3] + D[3] + 0.55                   # Sharit: "שנייה, מותק. אני מאשרת."
CHK2 = L[4] + 0.95                          # אישור ✓ (she taps her key card)
CHK3 = L[4] + D[4] + 0.10; GOLDT = CHK3 + 0.04   # תשלום ✓ gold: the card beeps through
L[5] = CHK3 + 0.45                          # the peak: "כרטיס... עבר. אני בבית."
HOLD = (L[5] + D[5] + 0.02, L[5] + D[5] + 0.34)
BREAK = HOLD[1]                             # 00:00 — the screen flips back to red, then "העסקה בוטלה"
ZERO = BREAK
STAMP = BREAK + 0.22
L[6] = BREAK + 0.04                         # Sharit: "העסקה בוטלה, חמוד."
L[7] = L[6] + D[6] - 0.25                   # Shoko: "קופה רגילה, אחי." (walking out, peeling the banana)
TAG = L[7]
FOLLOW = L[7] + D[7] - 0.30
DUR = round(L[7] + D[7] + 0.06, 2)
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(0, 0.0), (1, L[1]), (2, L[2]), (0, L['0b']), (3, L[3]), (4, L[4]), (5, L[5]), (6, L[6]), (7, L[7])]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 5: 'cat', 2: 'shoko', 7: 'shoko', 4: 'sh', 6: 'sh'}

SUBS = {
    0: [['סרקתי! סרקתי!'], ['לא נגעתי בכלום!']],
    1: [['הסניף נסגר בעוד חצי דקה.'], ['שבת.']],
    2: [['אני עם בננה אחת.']],
    3: [['פריט לא מזוהה?!'], ['אין שם כלום!']],
    4: [['שנייה, מותק.'], ['אני מאשרת.']],
    5: [['כרטיס... עבר.'], ['אני בבית.']],
    6: [['העסקה בוטלה, חמוד.']],
    7: [['קופה רגילה, אחי.']],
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

SHOTS = [('cold', 0.0, COLD_END), ('rewind', COLD_END, T0), ('scan', T0, L[2]),
         ('shoko', L[2], L[2] + 1.0), ('shoko_b', L[2] + 1.0, L['0b']), ('desk', L['0b'], L[3]), ('react', L[3], L[4]), ('sharit', L[4], CHK3 - 0.25),
         ('screen', CHK3 - 0.25, L[5]), ('peak', L[5], BREAK), ('break', BREAK, TAG), ('tag', TAG, DUR + 1)]
HOOK = ['קופה בשירות עצמי?', '30 שניות לשבת']          # arm A (F16, §X: hope, not outcome)
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['מחר: הסיסמה', 'פגה']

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
        st.update(lid=0.0, pupil='normal', brow='annoyed', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-14, sweat=0.5, look=(12, 8))
    elif t < L[5]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-24, sweat=0.8, look=(14, 8))
    elif t < BREAK:                                           # the peak: relief, then the held breath
        relax = t < HOLD[0]
        st.update(lid=0.25 if relax else 0.0, pupil='normal' if relax else 'tiny', brow='normal' if relax else 'up',
                  mouth=mouth_of(t, 'cat', 'smile_small', 'w'), ear_dy=-6 if relax else -22, look=(10, 6), sweat=0.2 if relax else 1.0, blush=0.5)
    else:
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='up' if u < 1.0 else 'sad', mouth='flat', ear_droop=clamp((u - 0.3) / 0.6) * 0.7,
                  look=(16, 10), twitch=(u > 0.9 and int(t * 12) % 2 == 0), sweat=1.0)
    return st

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.45, brow='annoyed', mouth='smile_small', look=(-6, 4), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    if L[2] - 0.2 <= t < L[2] + D[2] + 0.3: st.update(lid=0.25, look=(-14, -4))            # "אני עם בננה אחת."
    if t >= BREAK: st.update(lid=0.2, brow='normal', look=(-10, -2), mouth='goofy' if voice_v(t, 'shoko') < 0.12 else 'w')
    return st

# ------------------------------------------------------------------ the supermarket at closing time
SIGN_BOX = (40, 540, 330, 640)          # "קופה רגילה" sign over the staffed lane (the tag payoff)
SERV_WIN = (660, 520, 1040, 1020)       # the attendant's window (Sharit)
MON = (400, 1010, 820, 1340)            # the self-checkout touchscreen (world units)
PLATE = (60, 1392, 440, 1440)           # the bagging scale plate (the PLANT: his elbow rests here)
ELBOW = (330, 1396)
LED = (470, 1405)                       # the scale's status LED (blinks yellow = never pointed at)
BTN = (520, 1245, 700, 1305)

def wall_clock(d, secs_left, cx=530, cy=350, r=96):
    return                                   # the supermarket has no wall clock: the red LED box carries the time

def build_room():
    img = Image.new('RGBA', (W * K, H * K), (214, 226, 238, 255)); d = ImageDraw.Draw(img)
    for yy in range(0, 1500, 6):
        a = yy / 1500; d.rectangle([0, S(yy), S(W), S(yy + 6)], fill=(int(lerp(236, 206, a)), int(lerp(240, 218, a)), int(lerp(246, 230, a))))
    d.rectangle([0, S(1430), S(W), S(H)], fill=(196, 198, 204))
    for xx in range(-200, W + 400, 160):                      # floor tiles
        d.line([S(xx), S(1440), S(xx - 260 + 0), S(H)], fill=(170, 172, 180), width=iw(3))
    for yy in (1560, 1700, 1850): d.line([0, S(yy), S(W), S(yy)], fill=(170, 172, 180), width=iw(3))
    d.rectangle([0, S(1420), S(W), S(1440)], fill=(120, 124, 136))
    # back shelves with generic colourful packages (no brands)
    rng = random.Random(55)
    for row, (ya, hh) in enumerate(((520, 150), (700, 150), (880, 150))):
        d.rectangle([0, S(ya + hh), S(W), S(ya + hh + 14)], fill=(150, 154, 166))
        x = 0
        while x < W:
            bw = rng.choice((46, 58, 70, 84)); bh = rng.randint(70, hh - 10)
            col = rng.choice(((236, 90, 80), (250, 190, 60), (80, 160, 230), (110, 190, 120), (230, 230, 236), (190, 120, 210), (250, 140, 60)))
            d.rectangle([S(x + 3), S(ya + hh - bh), S(x + bw), S(ya + hh)], fill=col, outline=(70, 74, 86), width=iw(3))
            d.rectangle([S(x + 3), S(ya + hh - bh * 0.55), S(x + bw), S(ya + hh - bh * 0.35)], fill=(255, 255, 255))
            x += bw + 4
    # ceiling light bars (the lights that go off at the break)
    for k_ in range(4):
        d.rounded_rectangle([S(120 + k_ * 230), S(430), S(300 + k_ * 230), S(452)], radius=S(8), fill=(255, 252, 232), outline=(150, 150, 160), width=iw(3))
    # overhead sign for the self-checkout row
    d.rounded_rectangle([S(380), S(470), S(1040), S(540)], radius=S(12), fill=(20, 110, 200), outline=(10, 50, 100), width=iw(5))
    d.text((S(710), S(506)), 'קופות · שירות עצמי', font=font(S(40), 900), fill=WHITE, anchor='mm')
    # the staffed lane sign (Shoko's lane)
    x0, y0, x1, y1 = SIGN_BOX
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(12), fill=(250, 214, 60), outline=(120, 90, 10), width=iw(5))
    d.text((S((x0 + x1) / 2), S((y0 + y1) / 2)), 'קופה רגילה', font=font(S(40), 900), fill=INK, anchor='mm')
    d.rectangle([0, S(1500), S(W), S(1920)], fill=(176, 178, 186))
    return img

def counter(img):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([S(-30), S(1380), S(W + 30), S(1500)], radius=S(24), fill=(172, 178, 190), outline=(70, 76, 90), width=iw(7))
    d.rectangle([S(-30), S(1470), S(W + 30), S(1500)], fill=(140, 146, 160))
    d.rounded_rectangle([S(PLATE[0]), S(PLATE[1]), S(PLATE[2]), S(PLATE[3])], radius=S(10), fill=(236, 238, 244), outline=(60, 64, 76), width=iw(5))
    d.text((S((PLATE[0] + PLATE[2]) / 2 - 20), S(PLATE[3] + 22)), 'אזור האריזה', font=font(S(26), 800), fill=(60, 64, 76), anchor='mm')

def serv_window(img, t, open_u, sh_talk, sh_down, stamped, frame):
    """the attendant's window: a lit opening behind a sliding panel; open_u 0..1"""
    x0, y0, x1, y1 = SERV_WIN
    d = ImageDraw.Draw(img)
    d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(226, 232, 244), outline=(90, 94, 108), width=iw(10))
    if open_u > 0.02:
        st = SH.base(); st.update(mouth='talk' if sh_talk else 'lazy', lid=0.78 if sh_down else 0.55, look=(0, 14) if sh_down else (-8, 6), snack=False, finger=True)
        lay = SH.draw(st, frame).crop((S(110), S(90), S(590), S(560)))
        bw = S(x1 - x0 - 20); bh = S(y1 - y0 - 20)
        sc = bw / lay.width
        lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
        bg = Image.new('RGBA', (bw, bh), (236, 224, 190, 255)); bg.alpha_composite(lay, (0, int(S(30))))
        d2 = ImageDraw.Draw(bg)
        d2.rectangle([0, int(bh - S(120)), bw, bh], fill=(120, 84, 52))                          # her counter
        d2.rounded_rectangle([int(S(60)), int(bh - S(110)), int(S(220)), int(bh - S(40))], radius=S(6), fill=(250, 250, 246), outline=(90, 90, 100), width=iw(3))   # a key card pad
        d2.rounded_rectangle([int(S(240)), int(bh - S(104)), int(S(330)), int(bh - S(52))], radius=S(6), fill=(30, 100, 200), outline=(10, 40, 90), width=iw(3))   # her key card
        if stamped:
            u = clamp((t - CHK2) / 0.25); s_ = 1.0 + 0.8 * math.exp(-u * 12)
            tw = S(110) * s_
            d2.rounded_rectangle([int(S(115) - tw / 2), int(bh - S(75) - 22 * s_), int(S(115) + tw / 2), int(bh - S(75) + 22 * s_)], radius=S(6), outline=(40, 150, 70), width=iw(5))
            d2.text((int(S(115)), int(bh - S(75))), 'אושר', font=font(S(int(34 * s_)), 900), fill=(40, 150, 70), anchor='mm')
        img.alpha_composite(bg, (S(x0 + 10), S(y0 + 10)))
    cover = (x1 - x0) * (1 - clamp(open_u))                  # the sliding panel covers from the right
    if cover > 2:
        d = ImageDraw.Draw(img)
        d.rectangle([S(x1 - cover), S(y0), S(x1), S(y1)], fill=(60, 120, 200), outline=(30, 70, 140), width=iw(6))
        d.text((S(x1 - cover / 2), S((y0 + y1) / 2)), 'עמדת מפעילה', font=font(S(46), 900), fill=WHITE, anchor='mm')

def monitor(img, t, mode, paw_over=False):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = MON
    d.rounded_rectangle([S(x0 - 16), S(y0 - 16), S(x1 + 16), S(y1 + 16)], radius=S(20), fill=(14, 14, 18), outline=(60, 62, 70), width=iw(6))
    d.rectangle([S((x0 + x1) / 2 - 24), S(y1 + 16), S((x0 + x1) / 2 + 24), S(y1 + 56)], fill=(30, 30, 36))
    cx = (x0 + x1) / 2
    if mode == 'cancel':
        d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(120, 20, 30))
        d.text((S(cx), S(y0 + 120)), 'סל הקניות', font=font(S(54), 900), fill=WHITE, anchor='mm')
        d.text((S(cx), S(y0 + 220)), 'בוטל', font=font(S(110), 900), fill=WHITE, anchor='mm')
        return
    d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(244, 247, 252))
    d.rectangle([S(x0), S(y0), S(x1), S(y0 + 54)], fill=BLUE)
    d.text((S(cx), S(y0 + 28)), 'קופה עצמית · סל קניות', font=font(S(30), 900), fill=WHITE, anchor='mm')
    items = [('חלב', '6.90'), ('לחם', '12.50'), ('חלות', '28.00'), ('יין', '39.90'), ('עוף', '64.00')]
    nshow = {'scan': 0, 'red': 5, 'ok': 5, 'pay': 5}.get(mode, 5)
    if mode == 'scan':
        nshow = 1 + int(clamp((t - T0) / max(0.5, (CHK1 - T0))) * 4.2)
    for k_ in range(min(5, nshow)):
        yy = y0 + 84 + k_ * 40
        d.text((S(x1 - 24), S(yy)), items[k_][0], font=font(S(28), 700), fill=(40, 46, 60), anchor='rm')
        d.text((S(x0 + 24), S(yy)), items[k_][1], font=font(S(28), 700), fill=(40, 46, 60), anchor='lm')
    if mode == 'red' and int(t * 6) % 2 == 0 or mode == 'redsolid':
        d.rounded_rectangle([S(x0 + 14), S(y0 + 214), S(x1 - 14), S(y0 + 330)], radius=S(14), fill=(214, 44, 52), outline=(120, 20, 28), width=iw(4))
        d.text((S(cx), S(y0 + 250)), 'פריט לא מזוהה', font=font(S(46), 900), fill=WHITE, anchor='mm')
        d.text((S(cx), S(y0 + 300)), 'באזור האריזה', font=font(S(34), 800), fill=WHITE, anchor='mm')
    elif mode == 'red':
        d.rounded_rectangle([S(x0 + 14), S(y0 + 214), S(x1 - 14), S(y0 + 330)], radius=S(14), fill=(250, 190, 190), outline=(214, 44, 52), width=iw(4))
        d.text((S(cx), S(y0 + 250)), 'פריט לא מזוהה', font=font(S(46), 900), fill=(150, 20, 28), anchor='mm')
        d.text((S(cx), S(y0 + 300)), 'באזור האריזה', font=font(S(34), 800), fill=(150, 20, 28), anchor='mm')
    elif mode == 'scan':
        d.rounded_rectangle([S(x0 + 14), S(y0 + 214), S(x1 - 14), S(y0 + 300)], radius=S(14), fill=(214, 240, 222), outline=(60, 140, 90), width=iw(3))
        d.text((S(cx), S(y0 + 257)), 'מעבירים פריט...', font=font(S(34), 800), fill=(30, 100, 60), anchor='mm')
    elif mode == 'ok':
        d.rounded_rectangle([S(x0 + 14), S(y0 + 214), S(x1 - 14), S(y0 + 330)], radius=S(14), fill=(214, 240, 222), outline=(60, 140, 90), width=iw(4))
        d.text((S(cx), S(y0 + 250)), 'אושר ע״י מפעילה', font=font(S(40), 900), fill=(30, 100, 60), anchor='mm')
        d.text((S(cx), S(y0 + 300)), 'סך הכול: 151.30 ₪', font=font(S(32), 800), fill=(30, 100, 60), anchor='mm')
    elif mode == 'pay':
        d.rounded_rectangle([S(x0 + 14), S(y0 + 214), S(x1 - 14), S(y0 + 330)], radius=S(14), fill=(255, 226, 120), outline=(190, 140, 20), width=iw(4))
        d.text((S(cx), S(y0 + 252)), 'התשלום עבר', font=font(S(46), 900), fill=INK, anchor='mm')
        d.text((S(cx), S(y0 + 304)), '151.30 ₪', font=font(S(44), 900), fill=INK, anchor='mm')

def scale_led(img, t, mode):
    """the scale's LED + the groceries on the plate. mode 'yellow' blinks (the plant)"""
    d = ImageDraw.Draw(img)
    on = int(t * 4) % 2 == 0
    col = {'yellow': (255, 210, 40) if on else (120, 100, 20), 'red': (214, 44, 52), 'off': (60, 60, 66), 'green': (40, 200, 90)}[mode]
    E(d, LED[0], LED[1], 12, 12, fill=col, outline=(40, 40, 46), width=3)

def groceries(img, on_plate=True):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = PLATE
    # milk carton, bread bag, a wine bottle, a chicken pack — generic, no brands
    poly(d, [(x0 + 24, y0 + 8), (x0 + 74, y0 + 8), (x0 + 74, y0 - 74), (x0 + 24, y0 - 74)], fill=(250, 250, 255), outline=(60, 80, 140), width=iw(4))
    poly(d, [(x0 + 24, y0 - 74), (x0 + 49, y0 - 100), (x0 + 74, y0 - 74)], fill=(220, 226, 246), outline=(60, 80, 140), width=iw(4))
    d.rectangle([S(x0 + 24), S(y0 - 48), S(x0 + 74), S(y0 - 28)], fill=(80, 140, 230))
    poly(d, [(x0 + 90, y0 + 8), (x0 + 190, y0 + 8), (x0 + 200, y0 - 56), (x0 + 80, y0 - 56)], fill=(226, 170, 90), outline=(120, 76, 28), width=iw(4))
    for k_ in range(3): line(d, [(x0 + 104 + k_ * 34, y0 - 52), (x0 + 108 + k_ * 34, y0 + 2)], (180, 120, 56), 3)
    poly(d, [(x0 + 214, y0 + 8), (x0 + 244, y0 + 8), (x0 + 244, y0 - 66), (x0 + 236, y0 - 120), (x0 + 222, y0 - 120), (x0 + 214, y0 - 66)], fill=(70, 120, 70), outline=(30, 60, 30), width=iw(4))

def ginger_body(img, x, y, st, i, f=0.82, reach=None):
    s = f / 0.62
    d = ImageDraw.Draw(img)
    E(d, x, y, 150 * s, 190 * s, fill=GINGER['FUR'], outline=GINGER['OUT'], width=6)
    E(d, x, y + 30 * s, 72 * s, 124 * s, fill=GINGER['CREAM'])
    head(img, st, i, x, y - 290 * s, f, 0.0)
    return d

def arms_front(img, x, y, f, pose, t=0.0):
    """arms are drawn AFTER the counter/monitor. The LEFT arm ALWAYS has its elbow on the bagging plate (the plant).
    pose: 'up' (cold open: both paws in the air, elbow still on the scale) | 'tap' (right paw at the screen)
          | 'lift' (lifting groceries, still red) | 'back' (leaning back, paw behind the head, elbow on the scale) | 'frozen'"""
    s = f / 0.62
    d = ImageDraw.Draw(img)
    sh_r = (x + 110 * s, y - 70 * s); sh_l = (x - 110 * s, y - 70 * s)
    wob = 6 * math.sin(t * 20)
    if pose == 'up':
        rp = (x + 230 * s + wob, y - 360 * s)
        lp = (ELBOW[0] - 30, ELBOW[1] - 300 + wob)
    elif pose == 'lift':
        rp = (BTN[2] + 4, BTN[1] + 46)
        lp = (ELBOW[0] - 20, ELBOW[1] - 190 + 40 * math.sin(t * 9))
    elif pose == 'back':
        rp = (x + 160 * s, y + 90 * s)
        lp = (x - 60 * s, y - 330 * s)
    else:  # tap / frozen
        rp = (BTN[2] + 4 + (6 * math.sin(t * 20) if pose == 'tap' else 0), BTN[1] + 46)
        lp = (ELBOW[0] - 10, ELBOW[1] - 150)
    # right arm
    capsule(d, sh_r, rp, 34 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, rp, GINGER, 0, 0.6 * s)
    # left arm: shoulder -> elbow ON THE PLATE -> paw
    capsule(d, sh_l, ELBOW, 40 * s, GINGER['FUR'], GINGER['OUT'], 4)
    E(d, ELBOW[0], ELBOW[1], 30 * s, 24 * s, fill=GINGER['FUR'], outline=GINGER['OUT'], width=4)      # the elbow
    capsule(d, ELBOW, lp, 34 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, lp, GINGER, 0, 0.6 * s)

def banana(d, p, ang=0.0, s=1.0, peeled=0.0):
    pts = [(p[0] + 120 * s * math.sin(math.radians(-60 + k * 15)), p[1] - 120 * s * (math.cos(math.radians(-60 + k * 15)) - 0.5)) for k in range(9)]
    for k in range(8):
        capsule(d, pts[k], pts[k + 1], 46 * s, (250, 220, 60), (120, 90, 10), 4)
    E(d, pts[0][0], pts[0][1], 9 * s, 9 * s, fill=(90, 60, 20))
    E(d, pts[-1][0], pts[-1][1], 9 * s, 9 * s, fill=(90, 60, 20))
    if peeled > 0:
        for k_ in range(3):
            q = pts[7]; ang_ = math.radians(20 + k_ * 40)
            capsule(d, q, (q[0] + 90 * s * peeled * math.cos(ang_), q[1] + 90 * s * peeled * math.sin(ang_) + 30 * s * peeled), 20 * s, (240, 210, 60), (120, 90, 10), 3)

def shoko_stand(img, x, y, st, i, f=0.7, walk=0.0, peeled=0.0):
    s = f / 0.62
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):                                        # legs
        capsule(d, (x + sx * 55 * s, y + 140 * s), (x + sx * 70 * s, y + 330 * s), 56 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        E(d, x + sx * 70 * s - 10 * s, y + 340 * s, 56 * s, 26 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=4)
    E(d, x, y, 140 * s, 170 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=6)
    E(d, x, y + 20 * s, 66 * s, 110 * s, fill=SHOKO['CREAM'])
    capsule(d, (x - 90 * s, y - 60 * s), (x - 130 * s, y + 80 * s), 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4); paw(d, (x - 130 * s, y + 80 * s), SHOKO, 0, 0.6 * s)
    hp = (x + 40 * s, y - 20 * s)                             # the banana paw, held up by his chest
    capsule(d, (x + 90 * s, y - 60 * s), hp, 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
    banana(d, (hp[0] - 10 * s, hp[1] - 10 * s), 0.0, 0.62 * s, peeled)
    paw(d, hp, SHOKO, 0, 0.6 * s)
    head(img, st, i, x, y - 255 * s, f, 0.0, SHOKO)

# ------------------------------------------------------------------ scenes
ROOM = None
def darkness(t):
    """lights off row by row after the break: 0..4 steps"""
    if t < BREAK + 0.30: return 0
    return min(4, 1 + int((t - BREAK - 0.30) / 0.22))

def base_scene(t, i, mode, pose, open_u=0.0, sh_talk=False, sh_down=False, stamped=False, shoko_x=175, shoko_walk=0.0, peeled=0.0, led='yellow'):
    img = ROOM.copy()
    d = ImageDraw.Draw(img)
    serv_window(img, t, open_u, sh_talk, sh_down, stamped, int(t * 14))
    gst = ginger_state(t)
    ginger_body(img, 560, 1225, gst, i, 0.82)
    d = ImageDraw.Draw(img)
    shoko_stand(img, shoko_x, 1230 - 20, shoko_state(t), i, 0.66, shoko_walk, peeled)
    counter(img)
    groceries(img)
    d = ImageDraw.Draw(img)
    scale_led(img, t, led)
    monitor(img, t, mode)
    arms_front(img, 560, 1225, 0.82, pose, t)
    dk = darkness(t)
    if dk:
        img.alpha_composite(Image.new('RGBA', img.size, (4, 6, 18, int(46 * dk))))
        monitor(img, t, mode)                                  # the screen stays lit
    return img

def scene(t, i):
    name = shot(t)[0]
    if t < COLD_END:
        img = base_scene(t, i, 'red', 'up')                    # frame 0: paws up, the red screen, the elbow on the scale
    elif name in ('rewind', 'scan'):
        u = clamp((t - T0) / max(0.4, CHK1 - T0))
        img = base_scene(t, i, 'scan', 'tap')
    elif name in ('shoko', 'shoko_b'):
        img = base_scene(t, i, 'scan', 'tap')
    elif name == 'desk':
        img = base_scene(t, i, 'red', 'up')
    elif name == 'react':
        ou = clamp((t - (L[3] + D[3] * 0.4)) / 0.45)
        img = base_scene(t, i, 'red', 'lift', ease_out(ou), voice_v(t, 'sh') > 0.1)
    elif name == 'sharit':
        img = base_scene(t, i, 'ok' if t >= CHK2 else 'red', 'tap', 1.0, voice_v(t, 'sh') > 0.1, False, t >= CHK2)
    elif name == 'screen':
        img = base_scene(t, i, 'pay', 'tap', 1.0, False, False, True, led='green')
    elif name == 'peak':
        img = base_scene(t, i, 'pay', 'back' if t < HOLD[0] else 'frozen', 1.0, False, False, True, led='yellow' if t >= HOLD[0] - 0.05 else 'green')
    elif name == 'break':
        u = t - BREAK
        img = base_scene(t, i, 'redsolid' if u < 0.3 else 'cancel', 'frozen', 1.0, voice_v(t, 'sh') > 0.1, True, True, led='red')
    else:
        u = t - TAG
        img = base_scene(t, i, 'cancel', 'frozen', 1.0, False, True, True, shoko_x=175 - 330 * ease_in(clamp(u / 1.0)), peeled=clamp(u / 0.5), led='red')
    for c_ in (CHK1, CHK2, CHK3):
        if c_ <= t < c_ + 0.5:
            E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != CHK3 else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < BREAK:
        E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('סריקה', 820, CHK1), ('אישור', 540, CHK2), ('תשלום', 260, CHK3)]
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
    if not (STAMP <= t < STAMP + 0.6): return
    u = t - STAMP
    sc = 1.0 + 1.4 * math.exp(-u * 16)
    lay = Image.new('RGBA', (860, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, 850, 190], radius=26, outline=(220, 30, 40, 235), width=14)
    d.text((430, 100), "העסקה בוטלה", font=font(96, 900), fill=(220, 30, 40, 235), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 440)

CLOCK_LABEL = ['הסופר נסגר', 'בעוד']
def clock_state(t):
    name = shot(t)[0]
    st = story_t(t)
    if name == 'rewind': return C.secs_left(st, ZERO), 'run', True
    s = C.secs_left(st, ZERO)
    return s, ('hot' if s <= 5 else 'run'), False

PILL_EP = PILL_Q = PILL_SER = None
def init_all():
    global ROOM, PILL_EP, PILL_Q, PILL_SER
    m.init_static(); E3.init_all()
    ROOM = build_room()
    PILL_EP = HUD._pill(EP_LABEL, None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill(SERIES_LABEL, None, fill=(255, 255, 255), scale=0.8)

def camera(t):
    name, a, b = shot(t)
    z, cx, cy = 1.0, 540.0, 960.0
    pu = t - a
    if name == 'cold': z, cx, cy = 1.28 + 0.05 * pu, 520, 1060          # top-down-ish on the plate, the screen and both paws
    elif name == 'scan': z, cx, cy = 1.30 + 0.03 * pu, 560, 1250
    elif name == 'shoko': z, cx, cy = 1.55, 230, 1280
    elif name == 'shoko_b': z, cx, cy = 2.05 + 0.04 * pu, 190, 1090
    elif name == 'desk': z, cx, cy = 1.20 + 0.03 * pu, 520, 1180
    elif name == 'react': z, cx, cy = 1.12, 640, 1000
    elif name == 'sharit': z, cx, cy = 1.80 + 0.05 * pu, 800, 840
    elif name == 'screen': z, cx, cy = 1.55, 600, 1230
    elif name == 'peak': z, cx, cy = 1.45 + 0.12 * pu, 540, 1230
    elif name == 'break': z, cx, cy = 1.10 + 0.04 * pu, 520, 1180
    elif name == 'tag': z, cx, cy = 1.45, 300, 1250
    elif name == 'rewind': z, cx, cy = 1.30, 600 + 30 * math.sin(t * 90), 1200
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
    if shake:
        rng = random.Random(i); ccx += rng.uniform(-shake, shake); ccy += rng.uniform(-shake, shake); z = max(z, 1.03)
    if name == 'cold' and t < COLD_END:                       # Dutch angle on frame 0 (ep53: couch/TV; ep52: low angle at a board)
        img = img.rotate(-6, resample=Image.BICUBIC, center=(W * K // 2, H * K // 2)); z = max(z, 1.10)
    if z > 1.0005:
        cw, ch = W * K / z, H * K / z
        left = clamp(S(ccx) - cw / 2, 0, W * K - cw); top = clamp(S(ccy) - ch / 2, 0, H * K - ch)
        img = img.crop((int(left), int(top), int(left + cw), int(top + ch)))
    frame = img.resize((W, H), Image.LANCZOS)
    frame.alpha_composite(m.VIG)
    if HOLD[0] <= t < BREAK:
        k = clamp((t - HOLD[0]) / 0.15)
        pulse = sum(math.exp(-((t - (HOLD[0] + 0.03 + 0.2 * j)) * 14) ** 2) for j in range(2))
        frame.alpha_composite(Image.new('RGBA', frame.size, (0, 0, 0, int(40 * k + 30 * pulse))))
    if RW[0] <= t < RW[1]: B.rewind_overlay(frame, t)
    for s_ in (L[1], L[3], L[5], BREAK, TAG):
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
    rng = np.random.default_rng(54)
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
    def click(t0, g=0.05): add(sfx, m.bandpass(nz(0.02), 2000, 6000) * np.exp(-tt_(0.02) * 120), t0, g)
    add(sfx, thud(0.45), 0.0)
    rl = RW[1] - RW[0]; tr = tt_(rl)
    fr_ = 300 + 1600 * (tr / rl) + 260 * np.sign(np.sin(2 * np.pi * 11 * tr))
    add(sfx, m.bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(fr_) / SR)) * 0.6 + 0.4 * nz(rl), 400, 6000) * np.sin(np.pi * tr / rl), RW[0], 0.16)
    add(sfx, m.lowpass(nz(DUR), 700) * 0.5, 0.0, 0.02)                              # store room tone + fridge hum
    def beep(t0, f=1500, g=0.07, d_=0.07): add(sfx, m.tone(f, d_, harm=((1, 1),), decay=20), t0, g)
    def err(t0, g=0.09):
        for k in range(2): add(sfx, m.tone(180, 0.16, harm=((1, 1), (2, 0.5), (3, 0.4)), decay=6), t0 + k * 0.2, g)
    err(0.12)                                                                       # frame 0: the red screen buzz
    for t_ in (L[1], L[3], L[4], L[5]): whoosh(t_ + 0.05, 0.07, 0.22)
    nsc = 5
    for k in range(nsc): beep(T0 + 0.1 + k * (CHK1 - T0 - 0.1) / nsc, 1500 + 90 * k)  # the scanner beeps
    err(L['0b'] + 0.05)
    err(L[3] + 0.02)
    sl = 0.45; add(sfx, m.bandpass(nz(sl), 300, 3500) * np.sin(np.pi * tt_(sl) / sl) * 0.9, L[3] + D[3] * 0.4, 0.09)   # the window slides open
    check(CHK1, 0.15); add(sfx, thud(0.6), CHK2 - 0.05); check(CHK2, 0.16); check(CHK3, 0.2, True)
    for k in range(3): beep(CHK2 - 0.35 + k * 0.1, 1100 + 200 * k, 0.05)           # her key card
    hl = BREAK - HOLD[0] + 0.1; add(sfx, np.sin(2 * np.pi * 110 * tt_(hl)) * np.minimum(1, tt_(hl) / 0.3), HOLD[0] - 0.1, 0.05)
    heartbeat(HOLD[0] + 0.02); heartbeat(HOLD[0] + 0.24, 0.5)
    # the break: the error buzz, the cancel jingle going DOWN, the lights thunking off one row at a time
    err(BREAK + 0.02, 0.12)
    for k, f in enumerate((880, 740, 600, 440)): add(sfx, m.tone(f, 0.22, harm=((1, 1), (2, 0.3)), decay=7), BREAK + 0.34 + k * 0.12, 0.12)
    for k in range(4): add(sfx, thud(0.45), BREAK + 0.30 + 0.22 * k)
    add(sfx, m.tone(130, 0.5, harm=((1, 1), (2, 0.6), (3, 0.4)), decay=3), BREAK + 0.02, 0.09)
    add(sfx, m.bandpass(nz(0.5), 2500, 7000) * np.sin(np.pi * tt_(0.5) / 0.5) * 0.7, TAG + 0.35, 0.06)   # the banana peel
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
        print('CHK', [round(x, 2) for x in (CHK1, CHK2, CHK3)], 'HOLD', [round(x, 2) for x in HOLD], 'BREAK', round(BREAK, 2),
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
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep55_contact.png'))); print('ok'); return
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
