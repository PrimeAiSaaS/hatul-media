#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 54: החזר המס נמחק בחצות — Series 2 "שוקו והג׳ינג׳י", season 3 ep1 (VOICED, built 14.12 by the
production agent). Bible Ep 54 block + §X (the ep47 recipe). No music. Hook A (pair 54A/58B in exp-20261207-hook).
Voices = voice bank 2026-12-07 lines 5400-5407 (voice/ep54_prep.py).
Want: file the 2020 tax refund (1,240 NIS) before midnight on 31.12. Plant: the wall calendar on 31.12 + Shoko's party hat.
Clock: clock_overlay 'השנה נגמרת' / 'בעוד', real seconds, 00:00 on the frame the fireworks start.
Climb: טופס ✓ (the 2020 form out of the dusty box) -> twist: the shutter rises, the clerk is Sharit -> חותמת ✓ -> ההחזר ✓ gold.
Peak: paw on "שלח", spinner, "עוד שנייה... ואני עשיר." Break (one_second_late): 00:00, fireworks in the window, the screen flips to
"שנת המס 2020 נסגרה", Sharit without looking up: "שנה טובה, מותק." Tag: Shoko blows the noisemaker: "שנה טובה, אחי."
  python3 voice/ep54_prep.py
  python3 ep54.py times | test t1 t2 ... | render   -> out/ep54_hazer.mp4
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
VDIR = os.path.join(HERE, 'voice', 'ep54', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52); BLUE = (40, 110, 220)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '434'))
EP_LABEL = 'פרק 54'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep54_hazer')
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
COLD_END = round(D[0] + 0.30, 2)            # cold open = 5400 "מצאתי את הטופס! אלפיים ועשרים!" (paw over שלח)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # the want: "אלף מאתיים ארבעים שקל. המדינה חייבת לי."
CHK1 = T0 + 0.75                            # טופס ✓: the 2020 form comes out of the dusty box
L[2] = L[1] + D[1] + 0.10                   # Shoko: "יש לך עד חצות."
L['0b'] = L[2] + D[2] + 0.70                # the cold open in context: the form is scanned in
L[3] = L['0b'] + D[0] + 0.38                # the shutter rises: "שרית?! גם במס הכנסה?!"
L[4] = L[3] + D[3] + 0.12                   # Sharit: "חתמתי, מותק. רק ללחוץ שלח."
CHK2 = L[4] + 0.55                          # חותמת ✓ (the stamp lands on "חתמתי")
CHK3 = L[4] + D[4] - 0.05; GOLDT = CHK3 + 0.04   # ההחזר ✓ gold: the screen shows 1,240
L[5] = L[4] + D[4] + 0.60                   # the peak: "עוד שנייה... ואני עשיר."
HOLD = (L[5] + D[5] + 0.02, L[5] + D[5] + 0.34)
BREAK = HOLD[1]                             # 00:00 — fireworks, the screen flips to "נסגרה"
ZERO = BREAK
STAMP = BREAK
L[6] = BREAK + 0.04                         # Sharit without looking up: "שנה טובה, מותק."
L[7] = L[6] + D[6] - 0.15                   # Shoko: "שנה טובה, אחי." (noisemaker)
TAG = L[7]
FOLLOW = L[7] + D[7] - 0.30
DUR = round(L[7] + D[7] + 0.06, 2)
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(0, 0.0), (1, L[1]), (2, L[2]), (0, L['0b']), (3, L[3]), (4, L[4]), (5, L[5]), (6, L[6]), (7, L[7])]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 5: 'cat', 2: 'shoko', 7: 'shoko', 4: 'sh', 6: 'sh'}

SUBS = {
    0: [['מצאתי את הטופס!'], ['אלפיים ועשרים!']],
    1: [['אלף מאתיים ארבעים שקל.'], ['המדינה חייבת לי.']],
    2: [['יש לך עד חצות.']],
    3: [['שרית?!'], ['גם במס הכנסה?!']],
    4: [['חתמתי, מותק.'], ['רק ללחוץ שלח.']],
    5: [['עוד שנייה...'], ['ואני עשיר.']],
    6: [['שנה טובה, מותק.']],
    7: [['שנה טובה, אחי.']],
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

SHOTS = [('cold', 0.0, COLD_END), ('rewind', COLD_END, T0), ('box', T0, T0 + 1.6), ('wall', T0 + 1.6, L[2]),
         ('shoko', L[2], L['0b']), ('desk', L['0b'], L[3]), ('react', L[3], L[4]), ('sharit', L[4], CHK3 - 0.25),
         ('screen', CHK3 - 0.25, L[5]), ('peak', L[5], BREAK), ('break', BREAK, TAG), ('tag', TAG, DUR + 1)]
HOOK = ['החזר מס של 1,240 שקל?', 'הפעם מגישים בזמן']          # arm A (F16, §X: hope, not outcome)
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['מחר: קופה', 'בשירות עצמי']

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
    elif t < BREAK:                                           # the peak: wide, trembling, eyes on the spinner
        st.update(lid=0.0, pupil='tiny', brow='up', mouth=mouth_of(t, 'cat', 'smile_small', 'w'), ear_dy=-22, look=(16, 10), sweat=1.0, blush=0.5)
    else:
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='up' if u < 1.0 else 'sad', mouth='flat', ear_droop=clamp((u - 0.3) / 0.6) * 0.7,
                  look=(16, 10), twitch=(u > 0.9 and int(t * 12) % 2 == 0), sweat=1.0)
    return st

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.45, brow='annoyed', mouth='smile_small', look=(-6, 4), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    if L[2] - 0.2 <= t < L[2] + D[2] + 0.3: st.update(lid=0.2, look=(-14, -4))            # "יש לך עד חצות."
    if t >= BREAK: st.update(lid=0.1, brow='up', look=(0, -4), mouth='goofy' if voice_v(t, 'shoko') < 0.12 else 'w')
    return st

# ------------------------------------------------------------------ the night tax office
NIGHT_WIN = (40, 470, 320, 1040)
CAL_BOX = (370, 520, 600, 900)
SERV_WIN = (660, 520, 1040, 1020)
MON = (400, 1010, 820, 1340)            # monitor screen (world units)
BTN = (520, 1245, 700, 1305)             # the green שלח button on the screen

def wall_clock(d, secs_left, cx=530, cy=350, r=96):
    E(d, cx, cy, r + 12, r + 12, fill=(30, 30, 36)); E(d, cx, cy, r, r, fill=(244, 244, 238), outline=(10, 10, 12), width=4)
    for k in range(12):
        a = math.radians(k * 30)
        line(d, [(cx + (r - 14) * math.sin(a), cy - (r - 14) * math.cos(a)), (cx + (r - 4) * math.sin(a), cy - (r - 4) * math.cos(a))], (30, 30, 36), 5)
    s = (60 - secs_left) % 60
    for ang, ln, w, col in ((358, r * 0.48, 9, (24, 24, 30)), (355 + 0.1 * s, r * 0.78, 6, (24, 24, 30)), (s * 6, r * 0.86, 3, (214, 44, 52))):
        a = math.radians(ang)
        line(d, [(cx, cy), (cx + ln * math.sin(a), cy - ln * math.cos(a))], col, w)
    E(d, cx, cy, 8, 8, fill=(214, 44, 52))

def build_room():
    img = Image.new('RGBA', (W * K, H * K), (24, 34, 54, 255)); d = ImageDraw.Draw(img)
    for yy in range(0, 1500, 6):
        a = yy / 1500; d.rectangle([0, S(yy), S(W), S(yy + 6)], fill=(int(lerp(34, 20, a)), int(lerp(46, 28, a)), int(lerp(68, 46, a))))
    d.rectangle([0, S(1430), S(W), S(H)], fill=(52, 44, 44)); d.rectangle([0, S(1420), S(W), S(1440)], fill=(36, 30, 32))
    # the night window (fireworks go here)
    x0, y0, x1, y1 = NIGHT_WIN
    d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(10, 14, 34), outline=(120, 122, 134), width=iw(10))
    for bx, bh in ((x0 + 8, 130), (x0 + 70, 200), (x0 + 130, 110), (x0 + 190, 170), (x0 + 240, 140)):
        d.rectangle([S(bx), S(y1 - bh), S(bx + 56), S(y1)], fill=(18, 22, 44))
        for wy in range(int(y1 - bh + 14), int(y1 - 10), 30):
            for wx in (bx + 10, bx + 32):
                if random.Random(int(wx * 7 + wy)).random() < 0.35: d.rectangle([S(wx), S(wy), S(wx + 10), S(wy + 12)], fill=(250, 214, 120))
    d.line([S((x0 + x1) / 2), S(y0), S((x0 + x1) / 2), S(y1)], fill=(120, 122, 134), width=iw(8))
    # the calendar (PLANT)
    x0, y0, x1, y1 = CAL_BOX
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(14), fill=(250, 250, 246), outline=(60, 60, 70), width=iw(6))
    d.rectangle([S(x0), S(y0), S(x1), S(y0 + 90)], fill=(206, 44, 52))
    d.text((S((x0 + x1) / 2), S(y0 + 46)), 'דצמבר', font=font(S(56), 900), fill=WHITE, anchor='mm')
    d.text((S((x0 + x1) / 2), S(y0 + 230)), '31', font=font(S(190), 900), fill=(30, 30, 40), anchor='mm')
    d.text((S((x0 + x1) / 2), S(y0 + 345)), 'יום רביעי', font=font(S(38), 800), fill=(90, 90, 102), anchor='mm')
    E(d, (x0 + x1) / 2, y0 - 8, 10, 10, fill=(60, 60, 70))
    # the sign over the service window
    d.rounded_rectangle([S(SERV_WIN[0]), S(430), S(SERV_WIN[2]), S(504)], radius=S(12), fill=(20, 24, 34), outline=(120, 122, 134), width=iw(5))
    d.text((S((SERV_WIN[0] + SERV_WIN[2]) / 2), S(468)), 'רשות המסים · חלון 3', font=font(S(40), 900), fill=(240, 240, 244), anchor='mm')
    # the desk
    d.rounded_rectangle([S(-30), S(1380), S(W + 30), S(1500)], radius=S(24), fill=(150, 104, 62), outline=(70, 44, 22), width=iw(7))
    d.rectangle([S(-30), S(1470), S(W + 30), S(1500)], fill=(116, 78, 44))
    d.rectangle([S(0), S(1500), S(W), S(1920)], fill=(40, 34, 36))
    return img

def serv_window(img, t, open_u, sh_talk, sh_down, stamped, frame):
    """the clerk's service window: a lit opening behind a rolling shutter; open_u 0..1"""
    x0, y0, x1, y1 = SERV_WIN
    d = ImageDraw.Draw(img)
    d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(226, 232, 244), outline=(120, 122, 134), width=iw(10))
    if open_u > 0.02:
        st = SH.base(); st.update(mouth='talk' if sh_talk else 'lazy', lid=0.78 if sh_down else 0.55, look=(0, 14) if sh_down else (-8, 6), snack=False, finger=True)
        lay = SH.draw(st, frame).crop((S(110), S(90), S(590), S(560)))
        bw = S(x1 - x0 - 20); bh = S(y1 - y0 - 20)
        sc = bw / lay.width
        lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
        bg = Image.new('RGBA', (bw, bh), (236, 224, 190, 255)); bg.alpha_composite(lay, (0, int(S(30))))
        d2 = ImageDraw.Draw(bg)
        d2.rectangle([0, int(bh - S(120)), bw, bh], fill=(120, 84, 52))                          # her counter
        d2.rounded_rectangle([int(S(60)), int(bh - S(110)), int(S(220)), int(bh - S(40))], radius=S(6), fill=(250, 250, 246), outline=(90, 90, 100), width=iw(3))   # a form
        if stamped:
            u = clamp((t - CHK2) / 0.25); s_ = 1.0 + 0.8 * math.exp(-u * 12)
            tw = S(110) * s_
            d2.rounded_rectangle([int(S(115) - tw / 2), int(bh - S(75) - 22 * s_), int(S(115) + tw / 2), int(bh - S(75) + 22 * s_)], radius=S(6), outline=(214, 40, 50), width=iw(5))
            d2.text((int(S(115)), int(bh - S(75))), 'חתום', font=font(S(int(34 * s_)), 900), fill=(214, 40, 50), anchor='mm')
        img.alpha_composite(bg, (S(x0 + 10), S(y0 + 10)))
    # the rolling shutter covers the top (1-open_u) of the opening
    cover = (y1 - y0) * (1 - clamp(open_u))
    if cover > 2:
        d = ImageDraw.Draw(img)
        d.rectangle([S(x0), S(y0), S(x1), S(y0 + cover)], fill=(150, 154, 166))
        for yy in range(int(y0), int(y0 + cover), 28): d.line([S(x0), S(yy), S(x1), S(yy)], fill=(112, 116, 128), width=iw(5))
        d.rectangle([S(x0), S(y0 + cover - 12), S(x1), S(y0 + cover)], fill=(90, 94, 106))

def monitor(img, t, mode, paw_over=False):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = MON
    d.rounded_rectangle([S(x0 - 16), S(y0 - 16), S(x1 + 16), S(y1 + 16)], radius=S(20), fill=(14, 14, 18), outline=(60, 62, 70), width=iw(6))
    d.rectangle([S((x0 + x1) / 2 - 24), S(y1 + 16), S((x0 + x1) / 2 + 24), S(y1 + 56)], fill=(30, 30, 36))
    cx = (x0 + x1) / 2
    if mode == 'closed':
        d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(120, 20, 30))
        d.text((S(cx), S(y0 + 120)), 'שנת המס 2020', font=font(S(54), 900), fill=WHITE, anchor='mm')
        d.text((S(cx), S(y0 + 210)), 'נסגרה', font=font(S(96), 900), fill=WHITE, anchor='mm')
        d.rounded_rectangle([S(BTN[0]), S(BTN[1]), S(BTN[2]), S(BTN[3])], radius=S(14), fill=(90, 90, 100))
        d.text((S((BTN[0] + BTN[2]) / 2), S((BTN[1] + BTN[3]) / 2)), 'שלח', font=font(S(46), 900), fill=(180, 180, 190), anchor='mm')
        return
    d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(244, 247, 252))
    d.rectangle([S(x0), S(y0), S(x1), S(y0 + 54)], fill=BLUE)
    d.text((S(cx), S(y0 + 28)), 'רשות המסים · החזר מס', font=font(S(30), 900), fill=WHITE, anchor='mm')
    d.text((S(cx), S(y0 + 90)), 'שנת מס: 2020', font=font(S(34), 800), fill=(60, 66, 80), anchor='mm')
    if mode in ('refund', 'spin'):
        d.rounded_rectangle([S(x0 + 20), S(y0 + 116), S(x1 - 20), S(y0 + 214)], radius=S(18), fill=(255, 226, 120), outline=(190, 140, 20), width=iw(4))
        d.text((S(cx), S(y0 + 144)), 'ההחזר שלך', font=font(S(34), 800), fill=INK, anchor='mm')
        d.text((S(cx), S(y0 + 186)), '1,240 ₪', font=font(S(62), 900), fill=INK, anchor='mm')
    else:
        d.text((S(cx), S(y0 + 150)), 'סכום: 1,240 ₪', font=font(S(44), 900), fill=(30, 110, 60), anchor='mm')
        ok = mode in ('scanned',)
        d.rounded_rectangle([S(x0 + 20), S(y0 + 190), S(x1 - 20), S(y0 + 240)], radius=S(12), fill=(214, 240, 222) if ok else (254, 226, 224), outline=(120, 120, 130), width=iw(2))
        d.text((S(cx), S(y0 + 215)), 'טופס 2020 נקלט ✓ · חסרה חותמת' if ok else 'חסר: טופס 2020', font=font(S(26), 800), fill=(40, 90, 60) if ok else (170, 30, 40), anchor='mm')
    live = mode in ('scanned', 'refund', 'spin')
    d.rounded_rectangle([S(BTN[0]), S(BTN[1]), S(BTN[2]), S(BTN[3])], radius=S(14), fill=(40, 170, 80) if live else (150, 154, 164), outline=(20, 100, 50) if live else (110, 114, 124), width=iw(4))
    d.text((S((BTN[0] + BTN[2]) / 2), S((BTN[1] + BTN[3]) / 2)), 'שלח', font=font(S(46), 900), fill=WHITE, anchor='mm')
    if mode == 'spin':
        a = t * 540
        for k_ in range(10):
            aa = math.radians(a + k_ * 36); r_ = 7 - k_ * 0.5
            E(d, cx + 74 * math.cos(aa) - 150, 1265 + 28 * math.sin(aa), max(2, r_), max(2, r_), fill=WHITE)

def ginger_body(img, x, y, st, i, f=0.82, reach=None):
    """behind the desk: torso + head; reach = world point the right-side paw goes to (the screen); the left paw holds the form / rests"""
    s = f / 0.62
    d = ImageDraw.Draw(img)
    E(d, x, y, 150 * s, 190 * s, fill=GINGER['FUR'], outline=GINGER['OUT'], width=6)
    E(d, x, y + 30 * s, 72 * s, 124 * s, fill=GINGER['CREAM'])
    head(img, st, i, x, y - 290 * s, f, 0.0)
    return d

def arms_front(img, x, y, f, reach, form=None, spin_pose=False):
    """arms are drawn AFTER the desk/monitor so the paw is over the button"""
    s = f / 0.62
    d = ImageDraw.Draw(img)
    sh_r = (x + 110 * s, y - 70 * s); sh_l = (x - 110 * s, y - 70 * s)
    if reach is not None:
        capsule(d, sh_r, reach, 34 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, reach, GINGER, 0, 0.6 * s)
    else:
        capsule(d, sh_r, (x + 150 * s, y + 110 * s), 52 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (x + 150 * s, y + 110 * s), GINGER, 0, 0.7 * s)
    if form is not None:                                      # the 2020 form held up by the left paw
        fx, fy, ang = form
        poly(d, xform([(-70, -90), (70, -90), (70, 90), (-70, 90)], fx, fy, ang), fill=(250, 246, 226), outline=(110, 96, 60), width=iw(4))
        for k_ in range(5): line(d, xform([(-48, -56 + k_ * 26), (48, -56 + k_ * 26)], fx, fy, ang), (150, 140, 110), 3)
        poly(d, xform([(-60, -86), (60, -86), (60, -60), (-60, -60)], fx, fy, ang), fill=(206, 190, 130))
        d.text((S(fx), S(fy - 72)), '2020', font=font(S(30), 900), fill=INK, anchor='mm')
        capsule(d, sh_l, (fx - 30, fy + 70), 52 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (fx - 30, fy + 70), GINGER, 0, 0.7 * s)
    else:
        capsule(d, sh_l, (x - 160 * s, y + 100 * s), 52 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (x - 160 * s, y + 100 * s), GINGER, 0, 0.7 * s)

def dusty_box(img, open_amt=1.0, form_out=0.0):
    d = ImageDraw.Draw(img)
    x, y = 930, 1320
    poly(d, [(x - 130, y - 70), (x + 130, y - 70), (x + 150, y + 60), (x - 150, y + 60)], fill=(176, 136, 86), outline=(90, 62, 30), width=iw(5))
    for k_ in range(3): line(d, [(x - 120 + k_ * 30, y - 70 + k_ * 4), (x - 110 + k_ * 50, y + 60)], (150, 112, 66), 4)
    for (dx, dy, r) in ((-60, -20, 8), (30, 20, 10), (80, -30, 6), (-10, 40, 7)): E(d, x + dx, y + dy, r, r, fill=(204, 190, 160))   # dust
    poly(d, [(x - 130, y - 70), (x - 70, y - 120), (x - 20, y - 70)], fill=(190, 150, 98), outline=(90, 62, 30), width=iw(4))
    poly(d, [(x + 130, y - 70), (x + 80, y - 118), (x + 30, y - 70)], fill=(190, 150, 98), outline=(90, 62, 30), width=iw(4))
    d.text((S(x), S(y - 10)), 'מסמכים', font=font(S(34), 800), fill=(110, 76, 40), anchor='mm')

def plastic_chair(d, x, y):
    d.rounded_rectangle([S(x - 150), S(y - 40), S(x + 150), S(y + 20)], radius=S(24), fill=(236, 236, 240), outline=(120, 124, 136), width=iw(5))
    d.rounded_rectangle([S(x - 140), S(y - 360), S(x + 140), S(y - 60)], radius=S(40), fill=(226, 230, 238), outline=(120, 124, 136), width=iw(5))
    for sx in (-100, 100): d.rectangle([S(x + sx - 10), S(y + 20), S(x + sx + 10), S(y + 260)], fill=(150, 154, 166))

def shoko_sit(img, x, y, st, i, f=0.7, horn=0.0, hat=True):
    s = f / 0.62
    d = ImageDraw.Draw(img)
    plastic_chair(d, x, y + 170 * s)
    for sx in (-1, 1):
        capsule(d, (x + sx * 50 * s, y + 130 * s), (x + sx * 90 * s - 30 * s, y + 260 * s), 52 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        E(d, x + sx * 90 * s - 30 * s, y + 268 * s, 50 * s, 26 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=4)
    E(d, x, y, 140 * s, 170 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=6)
    E(d, x, y + 20 * s, 66 * s, 110 * s, fill=SHOKO['CREAM'])
    capsule(d, (x - 90 * s, y - 60 * s), (x - 120 * s, y + 80 * s), 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4); paw(d, (x - 120 * s, y + 80 * s), SHOKO, 0, 0.6 * s)
    hp = (x + 30 * s, y - 120 * s) if horn > 0 else (x + 120 * s, y + 80 * s)
    capsule(d, (x + 90 * s, y - 60 * s), hp, 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4); paw(d, hp, SHOKO, 0, 0.6 * s)
    hy = y - 255 * s
    head(img, st, i, x, hy, f, 0.0, SHOKO, hat=hat)
    if horn > 0:                                              # the noisemaker: a tube that unrolls from his mouth
        ln = 40 + 240 * ease_out(clamp(horn)); mx, my = x - 20 * s, hy + 80 * s
        poly(d, [(mx, my - 12), (mx - ln, my - 28), (mx - ln, my + 12), (mx, my + 12)], fill=(255, 214, 64), outline=(120, 90, 10), width=iw(3))
        for k_ in range(5): line(d, [(mx - ln * k_ / 5, my - 12), (mx - ln * k_ / 5, my + 12)], (236, 70, 150), 4)
    else:
        poly(d, xform([(-16, -50), (16, -50), (10, 50), (-10, 50)], x + 150 * s, y + 70 * s, -20), fill=(255, 214, 64), outline=(120, 90, 10), width=iw(3))   # the rolled horn in his paw

# ------------------------------------------------------------------ scenes
ROOM = None
def base_scene(t, i, mode, ginger_reach, form=None, open_u=0.0, sh_talk=False, sh_down=False, stamped=False, horn=0.0, shoko_x=175):
    img = ROOM.copy()
    d = ImageDraw.Draw(img)
    wall_clock(d, C.secs_left(story_t(t), ZERO) if t < BREAK else 0)
    serv_window(img, t, open_u, sh_talk, sh_down, stamped, int(t * 14))
    gst = ginger_state(t)
    ginger_body(img, 560, 1225, gst, i, 0.82)
    d = ImageDraw.Draw(img)
    dusty_box(img)
    monitor(img, t, mode)
    arms_front(img, 560, 1225, 0.82, ginger_reach, form)
    shoko_sit(img, shoko_x, 1330, shoko_state(t), i, 0.66, horn)
    return img

def fireworks(img, u):
    """bursts in the night window (u = seconds since BREAK)"""
    if u < 0: return
    x0, y0, x1, y1 = NIGHT_WIN
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    bursts = [(0.00, 180, 640, (255, 90, 90)), (0.18, 120, 800, (90, 220, 255)), (0.30, 230, 560, (255, 220, 80)), (0.55, 170, 740, (200, 120, 255)), (0.80, 100, 620, (120, 255, 160))]
    for (b0, bx, by, col) in bursts:
        a = u - b0
        if a < 0 or a > 1.6: continue
        R = 24 + 120 * (1 - math.exp(-a * 3.2)); alpha = int(255 * max(0, 1 - a / 1.4))
        E(od, x0 + bx, by, R * 1.5, R * 1.5, fill=col + (int(40 * max(0, 1 - a / 0.5)),))
        for k_ in range(18):
            ang = math.radians(k_ * 20); r0 = R * 0.35; r1 = R
            line(od, [(x0 + bx + r0 * math.cos(ang), by + r0 * math.sin(ang) + a * 20), (x0 + bx + r1 * math.cos(ang), by + r1 * math.sin(ang) + a * 40)], col + (alpha,), 5)
            E(od, x0 + bx + r1 * math.cos(ang), by + r1 * math.sin(ang) + a * 40, 5, 5, fill=(255, 255, 255, alpha))
    clip = Image.new('RGBA', img.size, (0, 0, 0, 0)); clip.paste(ov.crop((S(x0), S(y0), S(x1), S(y1))), (S(x0), S(y0)))
    img.alpha_composite(clip)

def scene(t, i):
    name = shot(t)[0]
    st = story_t(t)
    scanned = st >= L['0b'] + D[0] * 0.55 if t >= T0 else True
    if t < COLD_END:
        # cold open: over the desk, the paw hovers over שלח
        img = base_scene(t, i, 'scanned', (BTN[2] + 4 + 6 * math.sin(t * 20), BTN[1] + 46))
    elif name == 'rewind' or name == 'box':
        u = clamp((t - T0) / 0.7)
        form = (440 + 490 * (1 - ease_out(u)), 930 + 330 * (1 - ease_out(u)), -8) if t >= CHK1 - 0.5 else None
        img = base_scene(t, i, 'edit', None, form if t >= T0 + 0.05 else None)
    elif name in ('wall', 'shoko'):
        img = base_scene(t, i, 'edit', None, (440, 930, -8))
    elif name == 'desk':
        img = base_scene(t, i, 'scanned', (BTN[2] + 4, BTN[1] + 46))
    elif name in ('react', 'sharit'):
        ou = clamp((t - (L[3] - 0.25)) / 0.45)
        img = base_scene(t, i, 'scanned', (BTN[2] + 4, BTN[1] + 46), None, ease_out(ou), voice_v(t, 'sh') > 0.1, False, t >= CHK2)
    elif name == 'screen':
        img = base_scene(t, i, 'refund', (BTN[2] + 4, BTN[1] + 46), None, 1.0, voice_v(t, 'sh') > 0.1, False, True)
    elif name == 'peak':
        img = base_scene(t, i, 'spin', (BTN[2] + 4, BTN[1] + 46 + (6 if t >= HOLD[0] else 0)), None, 1.0, False, False, True)
    elif name == 'break':
        img = base_scene(t, i, 'closed', (BTN[2] + 4, BTN[1] + 46), None, 1.0, voice_v(t, 'sh') > 0.1, True, True)
    else:
        img = base_scene(t, i, 'closed', (BTN[2] + 4, BTN[1] + 46), None, 1.0, False, True, True, clamp((t - TAG) / 0.5))
    fireworks(img, t - BREAK)
    for c_ in (CHK1, CHK2, CHK3):
        if c_ <= t < c_ + 0.5:
            E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != CHK3 else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < BREAK:
        E18.confetti(img, t - GOLDT + 0.3)
    if t >= BREAK and t < BREAK + 1.8:                        # the room flickers with the fireworks
        ov = Image.new('RGBA', img.size, (255, 200, 160, int(26 * max(0, math.sin((t - BREAK) * 14)) * (1 - (t - BREAK) / 1.8))))
        img.alpha_composite(ov)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('טופס', 820, CHK1), ('חותמת', 540, CHK2), ('ההחזר', 260, CHK3)]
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
    d.text((430, 100), "נסגרה", font=font(130, 900), fill=(220, 30, 40, 235), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 440)

CLOCK_LABEL = ['השנה נגמרת', 'בעוד']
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
    if name == 'cold': z, cx, cy = 1.40 + 0.05 * pu, 520, 1090
    elif name == 'box': z, cx, cy = 1.32 + 0.03 * pu, 700, 1180
    elif name == 'wall': z, cx, cy = 1.30, 540, 760 + 20 * pu
    elif name == 'shoko': z, cx, cy = 1.55, 230, 1280
    elif name == 'desk': z, cx, cy = 1.15 + 0.03 * pu, 520, 1120
    elif name == 'react': z, cx, cy = 1.12, 620, 930
    elif name == 'sharit': z, cx, cy = 1.85 + 0.05 * pu, 850, 800
    elif name == 'screen': z, cx, cy = 1.7, 610, 1120
    elif name == 'peak': z, cx, cy = 1.60 + 0.12 * pu, 600, 1110
    elif name == 'break': z, cx, cy = 1.10 + 0.04 * pu, 520, 1020
    elif name == 'tag': z, cx, cy = 1.55, 230, 1250
    elif name == 'rewind': z, cx, cy = 1.30, 600 + 30 * math.sin(t * 90), 1100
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
    add(sfx, m.lowpass(nz(DUR), 500) * 0.5, 0.0, 0.015)                              # night office room tone
    for t_ in (L[1], L[3], L[4], L[5]): whoosh(t_ + 0.05, 0.07, 0.22)
    for k in range(6): click(L['0b'] + 0.2 + k * 0.17, 0.05)                           # typing/scanning
    sl = 0.45; add(sfx, m.bandpass(nz(sl), 300, 3500) * np.sin(np.pi * tt_(sl) / sl) * 0.9, L[3] - 0.25, 0.10)   # the shutter rattle
    check(CHK1, 0.15); add(sfx, thud(0.8), CHK2); check(CHK2, 0.16); check(CHK3, 0.2, True)
    hl = BREAK - HOLD[0] + 0.1; add(sfx, np.sin(2 * np.pi * 110 * tt_(hl)) * np.minimum(1, tt_(hl) / 0.3), HOLD[0] - 0.1, 0.05)
    heartbeat(HOLD[0] + 0.02); heartbeat(HOLD[0] + 0.24, 0.5)
    for k in range(9): add(sfx, m.tone(900 + 60 * (k % 3), 0.09, harm=((1, 1),), decay=18), L[5] + 0.05 + k * 0.17, 0.035)   # the spinner ticks
    # the break: fireworks booms + crackle + a distant crowd, the error buzz
    for b0, g in ((0.0, 0.7), (0.18, 0.5), (0.30, 0.55), (0.55, 0.4), (0.80, 0.4)): add(sfx, thud(g), BREAK + b0)
    cl = DUR - BREAK; add(sfx, m.bandpass(nz(cl), 3000, 9000) * np.exp(-tt_(cl) * 1.1) * (nz(cl) > 1.6) * 0.8, BREAK, 0.06)
    add(sfx, m.bandpass(nz(cl), 300, 3000) * np.minimum(1, tt_(cl) / 0.12) * (0.7 + 0.3 * np.sin(2 * np.pi * 3 * tt_(cl))), BREAK, 0.05)
    add(sfx, m.tone(130, 0.5, harm=((1, 1), (2, 0.6), (3, 0.4)), decay=3), BREAK + 0.02, 0.09)
    ho = 0.7; add(sfx, m.tone(620, ho, harm=((1, 1), (1.5, 0.5), (2, 0.4)), decay=1.5) * np.minimum(1, tt_(ho) / 0.05), TAG + 0.55, 0.07)   # the party horn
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
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep54_contact.png'))); print('ok'); return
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
