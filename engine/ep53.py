#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 53: ביטול מנוי בטלפון — Series 2 "שוקו והג׳ינג׳י", season 2 finale (VOICED, built 12.12 by the
production agent). Bible Ep 53 block + §X (the ep47 recipe). No music. Hook A (ep53 is outside the hook experiment).
Voices = voice bank 2026-12-07 lines 5300-5309 (voice/ep53_prep.py).
Want: cancel the sports package he never watches (59 NIS a month). Plant: the small grey SMS "ביטול חבילה מצרף אוטומטית למסלול 'חוזרים'"
(frame 0 + again in the cancel menu). Clock: clock_overlay 'החיוב הבא' / 'בעוד', 00:00 on the frame the TV switches itself on.
Climb: מקום 1 ✓ -> הקש 9 ✓ -> (twist: the retention rep is Sharit) -> בוטל ✓ gold. Peak: "חופשי. סוף סוף." he falls back on the couch.
Break (full_circle): the phone buzzes, the TV switches itself on, "ברוך הבא למסלול 'חוזרים'", Sharit from the TV: "ברוך הבא בחזרה, מותק."
Tag <= 0.5 s later: Shoko in the football scarf: "גול!".
  python3 voice/ep53_prep.py
  python3 ep53.py times | test t1 t2 ... | render   -> out/ep53_manui.mp4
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
VDIR = os.path.join(HERE, 'voice', 'ep53', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52); BLUE = (40, 110, 220)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '434'))
EP_LABEL = 'פרק 53'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep53_manui')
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

def snack_bag(d, c, sc=1.0, ang=0.0):
    SH.snack_bag(d, c, ang, sc)

# ------------------------------------------------------------------ the living room
def Q_room():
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

# ------------------------------------------------------------------ timeline
COLD_END = round(D[0] + 0.30, 2)            # cold open = 5300 "מקום אחד! אני הבא!" (over the shoulder, the queue hits 1)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # the want: "חבילת ספורט. חמישים ותשעה שקל. אני לא רואה ספורט."
L[2] = L[1] + D[1] + 0.06                   # Shoko: "אני רואה." (he does)
L['0b'] = L[2] + D[2] + 0.55                # the cold open in context: queue place 1 "אני הבא!"
CHK1 = L['0b'] + D[0] - 0.22                # תור ✓ (place 1)
L[3] = L['0b'] + D[0] + 0.08                # "לביטול הקש תשע. תשע!"
CHK2 = L[3] + D[3] - 0.10                   # 9 ✓ (the tap)
L[4] = CHK2 + 0.28                          # the twist: Sharit on the line, "למה לבטל, מותק? חודש חינם?"
L[5] = L[4] + D[4] + 0.05                   # "לא. לבטל."
L[6] = L[5] + D[5] + 0.05                   # Sharit: "טוב, חמוד... בוטל."
CHK3 = L[6] + D[6] - 0.22; GOLDT = CHK3 + 0.04   # בוטל ✓ gold
L[7] = L[6] + D[6] + 0.30                   # the peak: "חופשי. סוף סוף."
HOLD = (L[7] + D[7] + 0.02, L[7] + D[7] + 0.36)
BREAK = HOLD[1]                             # the TV switches itself on (00:00)
ZERO = BREAK
STAMP = BREAK
L[8] = BREAK + 0.10                         # Sharit from the TV: "ברוך הבא בחזרה, מותק."
TAG = L[8] + D[8] + 0.02                    # Shoko: "גול!"
L[9] = TAG
FOLLOW = L[9] + D[9] - 0.30
DUR = round(L[9] + D[9] + 0.30, 2)
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(0, 0.0), (1, L[1]), (2, L[2]), (0, L['0b']), (3, L[3]), (4, L[4]), (5, L[5]), (6, L[6]), (7, L[7]), (8, L[8]), (9, L[9])]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 5: 'cat', 7: 'cat', 2: 'shoko', 9: 'shoko', 4: 'sh', 6: 'sh', 8: 'sh'}

SUBS = {
    0: [['מקום אחד!'], ['אני הבא!']],
    1: [['חבילת ספורט.'], ['חמישים ותשעה שקל.'], ['אני לא רואה ספורט.']],
    2: [['אני רואה.']],
    3: [['לביטול הקש תשע.'], ['תשע!']],
    4: [['למה לבטל, מותק?'], ['חודש חינם?']],
    5: [['לא. לבטל.']],
    6: [['טוב, חמוד...'], ['בוטל.']],
    7: [['חופשי.'], ['סוף סוף.']],
    8: [['ברוך הבא בחזרה, מותק.']],
    9: [['גול!']],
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

SHOTS = [('cold', 0.0, COLD_END), ('rewind', COLD_END, T0), ('couch', T0, L['0b']), ('cold', L['0b'], L[3]),
         ('menu', L[3], L[4]), ('sharit', L[4], L[5]), ('react', L[5], L[6]), ('sharit', L[6], L[7]),
         ('peak', L[7], BREAK), ('tv', BREAK, TAG), ('tag', TAG, DUR + 1)]
HOOK = ['לבטל מנוי?', 'רק בטלפון']                       # arm A (F16), not counted in the experiment (ep53 has no pair); the first spoken line says something else
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['עונה חדשה', 'בקרוב']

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

def queue_place(t):
    """the hold-queue position on the phone: 3 -> 2 -> 1"""
    st = story_t(t)
    if st >= L['0b'] - 0.1 or t < COLD_END: return 1
    u = (st - T0) / max(0.3, L['0b'] - T0)
    return 3 if u < 0.45 else (2 if u < 0.85 else 1)

# ------------------------------------------------------------------ states
def ginger_state(t):
    st = E3.base_state(); st.update(red=0.0, blush=0.0, mouth='flat')
    s_t = story_t(t)
    if t < COLD_END:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(s_t, 'cat', 'w', 'w'), ear_dy=-26, sweat=0.9, look=(0, 8), blush=0.3)
    elif t < L['0b']:
        st.update(lid=0.0, pupil='normal', brow='annoyed', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-14, sweat=0.5, look=(-12, 10))
    elif t < L[4]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile_small', 'w'), ear_dy=-22, sweat=0.7, look=(-12, 10))
    elif t < L[7]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-24, sweat=0.8, look=(-14, 10))
    elif t < BREAK:                                           # the peak: eyes closed, fell back on the couch
        st.update(lid=0.97, pupil='normal', brow='none', mouth='smile_small', ear_dy=-8, look=(0, 0), blush=0.9)
    else:
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='up' if u < 1.0 else 'sad', mouth='flat', ear_droop=clamp((u - 0.4) / 0.7) * 0.7,
                  look=(10, 0), twitch=(u > 1.0 and int(t * 12) % 2 == 0), sweat=1.0)
    return st

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.5, brow='annoyed', mouth='smile_small', look=(-14, 6), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    if L[2] - 0.2 <= t < L[2] + D[2] + 0.3: st.update(lid=0.3, look=(10, -2))              # "אני רואה." (he does)
    if t >= BREAK: st.update(lid=0.1, brow='up', look=(0, -6), mouth='goofy' if voice_v(t, 'shoko') < 0.12 else 'w')
    return st

# ------------------------------------------------------------------ props
GREYTXT = (110, 114, 126)
SMS_PLANT = ["ביטול חבילה מצרף אוטומטית", "למסלול 'חוזרים'"]

def hold_screen(d, box, t, place, sc=1.0, sms=True, mode='hold', cust=None):
    """the phone screen (world units). mode: hold (queue) | menu | sharit | done"""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(26 * sc), fill=(244, 247, 252))
    d.rectangle([S(x0), S(y0), S(x1), S(y0 + 70 * sc)], fill=BLUE)
    d.text((S(cx), S(y0 + 36 * sc)), 'חברת הטלוויזיה שלי', font=font(S(int(28 * sc)), 900), fill=WHITE, anchor='mm')
    if sms:                                                   # THE PLANT: a small grey SMS banner
        by = y0 + 86 * sc
        d.rounded_rectangle([S(x0 + 14 * sc), S(by), S(x1 - 14 * sc), S(by + 74 * sc)], radius=S(14 * sc), fill=(226, 228, 234), outline=(190, 194, 204), width=iw(2))
        for k_, ln in enumerate(SMS_PLANT):
            d.text((S(cx), S(by + 22 * sc + k_ * 30 * sc)), ln, font=font(S(int(22 * sc)), 700), fill=GREYTXT, anchor='mm')
    my = y0 + 190 * sc
    if mode == 'hold':
        d.text((S(cx), S(my + 40 * sc)), 'ממתינים למוקד', font=font(S(int(36 * sc)), 800), fill=(60, 66, 80), anchor='mm')
        d.text((S(cx), S(my + 190 * sc)), str(place), font=font(S(int(230 * sc)), 900), fill=RED if place > 1 else GREEN, anchor='mm')
        d.text((S(cx), S(my + 330 * sc)), 'מקומך בתור', font=font(S(int(34 * sc)), 800), fill=(90, 96, 110), anchor='mm')
    elif mode == 'menu':
        d.text((S(cx), S(my + 20 * sc)), 'לשירות הקש 1', font=font(S(int(34 * sc)), 700), fill=(90, 96, 110), anchor='mm')
        d.text((S(cx), S(my + 76 * sc)), 'לתשלום הקש 2', font=font(S(int(34 * sc)), 700), fill=(90, 96, 110), anchor='mm')
        d.rounded_rectangle([S(x0 + 30 * sc), S(my + 130 * sc), S(x1 - 30 * sc), S(my + 230 * sc)], radius=S(24 * sc), fill=(255, 236, 170), outline=(200, 150, 30), width=iw(4))
        d.text((S(cx), S(my + 180 * sc)), 'לביטול הקש 9', font=font(S(int(48 * sc)), 900), fill=INK, anchor='mm')
        for k_, dg in enumerate('123456789'):
            gx = cx + ((k_ % 3) - 1) * 110 * sc; gy = my + 300 * sc + (k_ // 3) * 84 * sc
            hot = (dg == '9' and cust == 'tap')
            E(d, gx, gy, 34 * sc, 34 * sc, fill=(255, 196, 40) if hot else (226, 230, 240), outline=(150, 156, 172), width=3)
            d.text((S(gx), S(gy)), dg, font=font(S(int(36 * sc)), 900), fill=INK, anchor='mm')
    elif mode == 'done':
        d.rounded_rectangle([S(x0 + 30 * sc), S(my + 80 * sc), S(x1 - 30 * sc), S(my + 280 * sc)], radius=S(28 * sc), fill=(36, 150, 84))
        d.text((S(cx), S(my + 180 * sc)), 'המנוי בוטל', font=font(S(int(58 * sc)), 900), fill=WHITE, anchor='mm')
    elif mode == 'welcome':
        d.rounded_rectangle([S(x0 + 20 * sc), S(my), S(x1 - 20 * sc), S(my + 400 * sc)], radius=S(26 * sc), fill=(206, 36, 46))
        for k_, (ln, fs) in enumerate((("ברוך הבא", 60), ("למסלול 'חוזרים'", 44), ("ספורט + סרטים", 40), ("חודש ראשון חינם", 40))):
            d.text((S(cx), S(my + 70 * sc + k_ * 82 * sc)), ln, font=font(S(int(fs * sc)), 900), fill=WHITE, anchor='mm')

def sharit_in_box(img, box, t, talking, frame=0):
    st = SH.base(); st.update(mouth='talk' if talking else 'grin', lid=0.5, look=(-8, 6), snack=False)
    lay = SH.draw(st, frame).crop((S(110), S(90), S(590), S(520)))
    bw = S(box[2] - box[0]); bh = S(box[3] - box[1])
    sc = max(bw / lay.width, bh / lay.height)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    ox = (lay.width - bw) // 2; oy = (lay.height - bh) // 3
    lay = lay.crop((ox, oy, ox + bw, oy + bh))
    bgc = Image.new('RGBA', lay.size, (222, 232, 246, 255)); bgc.alpha_composite(lay)
    img.alpha_composite(bgc, (S(box[0]), S(box[1])))

TV_BOX = (450, 330, 930, 640)
def tv_draw(img, t, on):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = TV_BOX
    d.rounded_rectangle([S(x0 - 16), S(y0 - 16), S(x1 + 16), S(y1 + 16)], radius=S(20), fill=(10, 10, 12), outline=(60, 62, 70), width=iw(6))
    d.rectangle([S((x0 + x1) / 2 - 20), S(y1 + 16), S((x0 + x1) / 2 + 20), S(y1 + 80)], fill=(30, 30, 36))
    d.rounded_rectangle([S((x0 + x1) / 2 - 130), S(y1 + 74), S((x0 + x1) / 2 + 130), S(y1 + 96)], radius=S(8), fill=(40, 40, 46))
    if not on:
        d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(14, 16, 22))
        poly(d, [(x0, y0), (x0 + 150, y0), (x0 + 60, y1), (x0, y1)], fill=(24, 28, 38))      # a faint reflection
    else:
        u = t - BREAK
        d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(24, 130, 56))
        for k_ in range(0, 480, 60): d.rectangle([S(x0 + k_), S(y0), S(x0 + k_ + 30), S(y1)], fill=(30, 146, 64))
        line(d, [((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], (240, 250, 240), 4)
        E(d, (x0 + x1) / 2, (y0 + y1) / 2 + 20, 56, 56, fill=None, outline=(240, 250, 240), width=4)
        d.rounded_rectangle([S(x0 + 20), S(y0 + 14), S(x0 + 190), S(y0 + 64)], radius=S(10), fill=(16, 18, 30))
        d.text((S(x0 + 105), S(y0 + 39)), 'ספורט 1', font=font(S(28), 900), fill=WHITE, anchor='mm')
        bx = (x0 + x1) / 2 + 160 * math.sin(u * 5.0); by_ = (y0 + y1) / 2 + 60 * math.sin(u * 7.3 + 1)
        E(d, bx, by_, 14, 14, fill=WHITE, outline=INK, width=3)
        for k_ in range(4):
            px = x0 + 80 + k_ * 100 + 20 * math.sin(u * 6 + k_); py = y0 + 110 + (k_ % 2) * 80 + 14 * math.cos(u * 5 + k_)
            E(d, px, py, 14, 18, fill=(230, 60, 50) if k_ % 2 else (240, 240, 250))
        if u > 0.12:                                            # Sharit's recorded voice, picture-in-picture bottom right
            bw_ = (x1 - 190, y1 - 170, x1 - 14, y1 - 14)
            sharit_in_box(img, bw_, t, voice_v(t, 'sh') > 0.1, int(t * 14))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([S(bw_[0]), S(bw_[1]), S(bw_[2]), S(bw_[3])], radius=S(8), outline=WHITE, width=iw(4))

def build_room53():
    img = Q_room()
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([S(-60), S(1180), S(150), S(1540)], radius=S(60), fill=(116, 52, 48), outline=(60, 24, 24), width=iw(8))   # the left armrest
    return img

def phone_stand(img, c, w, h, screen_fn):
    d = ImageDraw.Draw(img)
    x, y = c
    d.rounded_rectangle([S(x - w / 2 - 10), S(y - h / 2 - 10), S(x + w / 2 + 10), S(y + h / 2 + 10)], radius=S(34), fill=(16, 16, 20), outline=(4, 4, 6), width=iw(5))
    screen_fn(d, (x - w / 2, y - h / 2, x + w / 2, y + h / 2))

def sit_g(img, x, y, st, i, f=0.82, pose='sit', tap=False):
    s = f / 0.62
    d = ImageDraw.Draw(img)
    if pose == 'back':                                        # fell back on the couch: relaxed, head tilted, arms open
        E(d, x, y, 150 * s, 190 * s, fill=GINGER['FUR'], outline=GINGER['OUT'], width=6)
        E(d, x, y + 30 * s, 72 * s, 124 * s, fill=GINGER['CREAM'])
        capsule(d, (x - 110 * s, y - 80 * s), (x - 230 * s, y + 90 * s), 50 * s, GINGER['FUR'], GINGER['OUT'], 4)
        capsule(d, (x + 110 * s, y - 80 * s), (x + 230 * s, y + 90 * s), 50 * s, GINGER['FUR'], GINGER['OUT'], 4)
        head(img, st, i, x + 10 * s, y - 280 * s, f, -10)
        return
    E(d, x, y, 150 * s, 190 * s, fill=GINGER['FUR'], outline=GINGER['OUT'], width=6)
    E(d, x, y + 30 * s, 72 * s, 124 * s, fill=GINGER['CREAM'])
    for sx in (-1, 1): capsule(d, (x + sx * 60 * s, y + 150 * s), (x + sx * 100 * s, y + 280 * s), 56 * s, GINGER['FUR'], GINGER['OUT'], 4)
    capsule(d, (x + 110 * s, y - 80 * s), (x + 150 * s, y + 100 * s), 50 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (x + 150 * s, y + 100 * s), GINGER, 0, 0.7 * s)
    ex, ey = (x - 200 * s, y - 20 * s) if tap else (x - 150 * s, y + 90 * s)           # the left paw toward the phone on the armrest
    capsule(d, (x - 110 * s, y - 80 * s), (ex, ey), 50 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, (ex, ey), GINGER, 0, 0.7 * s)
    head(img, st, i, x, y - 290 * s, f, 0.0)

def sit_s(img, x, y, st, i, f=0.7, jump=0.0):
    s = f / 0.62
    d = ImageDraw.Draw(img)
    y = y - jump
    for sx in (-1, 1):
        capsule(d, (x + sx * 50 * s, y + 130 * s), (x + sx * 90 * s - 30 * s, y + 260 * s), 52 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        E(d, x + sx * 90 * s - 30 * s, y + 268 * s, 50 * s, 26 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=4)
    E(d, x, y, 140 * s, 170 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=6)
    E(d, x, y + 20 * s, 66 * s, 110 * s, fill=SHOKO['CREAM'])
    # the football scarf (blue/white stripes) + the hanging tail
    for k_ in range(7):
        a = k_ / 6
        E(d, x - 90 * s + a * 180 * s, y - 138 * s + 20 * s * math.sin(a * math.pi), 34 * s, 28 * s, fill=(40, 110, 220) if k_ % 2 == 0 else (240, 244, 250), outline=(12, 40, 100), width=3)
    poly(d, [(x + 40 * s, y - 120 * s), (x + 100 * s, y - 100 * s), (x + 110 * s, y + 90 * s), (x + 50 * s, y + 90 * s)], fill=(40, 110, 220), outline=(12, 40, 100), width=4)
    for k_ in range(4): d.rectangle([S(x + 50 * s), S(y - 90 * s + k_ * 52 * s), S(x + 108 * s), S(y - 70 * s + k_ * 52 * s)], fill=(240, 244, 250))
    if jump > 1:                                              # arms up with the scarf
        capsule(d, (x - 100 * s, y - 80 * s), (x - 190 * s, y - 330 * s), 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        capsule(d, (x + 100 * s, y - 80 * s), (x + 190 * s, y - 330 * s), 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        poly(d, [(x - 190 * s, y - 340 * s), (x + 190 * s, y - 340 * s), (x + 170 * s, y - 300 * s), (x - 170 * s, y - 300 * s)], fill=(40, 110, 220), outline=(12, 40, 100), width=4)
    else:
        capsule(d, (x - 90 * s, y - 60 * s), (x - 130 * s, y + 60 * s), 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        poly(d, xform([(-22 * s, -50 * s), (22 * s, -50 * s), (22 * s, 50 * s), (-22 * s, 50 * s)], x - 138 * s, y + 40 * s, 18), fill=(24, 24, 28), outline=(0, 0, 0), width=3)   # the remote
        E(d, x - 140 * s, y + 20 * s, 8 * s, 8 * s, fill=(255, 60, 50))
        paw(d, (x - 130 * s, y + 70 * s), SHOKO, 0, 0.6 * s)
        capsule(d, (x + 90 * s, y - 60 * s), (x + 120 * s, y + 80 * s), 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
    head(img, st, i, x, y - 255 * s - (0 if jump < 1 else 40), f, 0.0, SHOKO)

# ------------------------------------------------------------------ scenes
def lit_room(t, tv_on):
    img = ROOM.copy(); tv_draw(img, t, tv_on)
    if tv_on:
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for k in range(6): E(od, 690, 900, 700 - k * 100, 700 - k * 100, fill=(80, 220, 120, 10 + k * 3))
        img.alpha_composite(ov)
    return img

ARM_PHONE = (66, 1130)
def couch_scene(t, i, tv_on=False, gpose='sit', tap=False, jump=0.0, screen_mode='hold', shoko_tag=False, big=False):
    img = lit_room(t, tv_on)
    gst = ginger_state(t)
    def scr(d, box):
        hold_screen(d, box, t, queue_place(t), 0.56 if big else 0.28, True, screen_mode)
    if big: phone_stand(img, (170, 1170), 300, 540, scr)
    else: phone_stand(img, ARM_PHONE, 150, 270, scr)
    sit_g(img, 360, 1290, gst, i, 0.82, gpose, tap)
    sit_s(img, 790, 1330, shoko_state(t), i, 0.70, jump)
    return img

def scene_cold(t, i):
    img = couch_scene(t, i, big=True)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([S(-80), S(1640), S(W + 80), S(H + 80)], radius=S(40), fill=(8, 8, 12))      # the TV's back/shoulder at the bottom: over the shoulder of the TV
    poly(d, [(-80, 1640), (-80, 700), (50, 800), (80, 1640)], fill=(8, 8, 12))
    return img

def scene_couch(t, i):
    return couch_scene(t, i)

def scene_menu(t, i):
    img = lit_room(t, False)
    img = img.filter(ImageFilter.GaussianBlur(S(10)))
    d = ImageDraw.Draw(img)
    gst = ginger_state(t)
    box = (260, 520, 820, 1500)
    d.rounded_rectangle([S(box[0] - 18), S(box[1] - 18), S(box[2] + 18), S(box[3] + 18)], radius=S(54), fill=(16, 16, 20), outline=(4, 4, 6), width=iw(6))
    tap = t >= CHK2 - 0.45
    hold_screen(d, box, t, 1, 0.95, True, 'menu', 'tap' if tap else None)
    # the paw taps the 9 (bottom right key of the pad)
    k9 = (540 + 110 * 0.95, 520 + 190 * 0.95 + 300 * 0.95 + 2 * 84 * 0.95)
    u = clamp((t - (CHK2 - 0.55)) / 0.5)
    px, py = lerp(900, k9[0] + 20, ease_out(u)), lerp(1700, k9[1] + 30, ease_out(u)) + (14 if t >= CHK2 - 0.08 else 0)
    capsule(d, (1060, 1900), (px, py), 70, GINGER['FUR'], GINGER['OUT'], 5); paw(d, (px, py), GINGER, 0, 0.95)
    return img

def scene_sharit(t, i):
    img = lit_room(t, False).filter(ImageFilter.GaussianBlur(S(10)))
    d = ImageDraw.Draw(img)
    box = (240, 480, 840, 1440)
    d.rounded_rectangle([S(box[0] - 18), S(box[1] - 18), S(box[2] + 18), S(box[3] + 18)], radius=S(54), fill=(16, 16, 20), outline=(4, 4, 6), width=iw(6))
    d.rounded_rectangle([S(box[0]), S(box[1]), S(box[2]), S(box[3])], radius=S(30), fill=(244, 247, 252))
    d.rectangle([S(box[0]), S(box[1]), S(box[2]), S(box[1] + 80)], fill=BLUE)
    d.text((S(540), S(box[1] + 40)), 'חברת הטלוויזיה שלי · נציגה', font=font(S(32), 900), fill=WHITE, anchor='mm')
    sp = voice_v(t, 'sh') > 0.1
    sharit_in_box(img, (box[0] + 20, box[1] + 100, box[2] - 20, box[1] + 720), t, sp, int(t * 14))
    d = ImageDraw.Draw(img)
    if t >= GOLDT - 0.3 and t >= L[6]:
        d.rounded_rectangle([S(box[0] + 30), S(box[1] + 760), S(box[2] - 30), S(box[1] + 900)], radius=S(26), fill=(36, 150, 84))
        d.text((S(540), S(box[1] + 830)), 'המנוי בוטל', font=font(S(64), 900), fill=WHITE, anchor='mm')
    return img

def scene_react(t, i):
    img = lit_room(t, False)
    gst = ginger_state(t)
    img = img.filter(ImageFilter.GaussianBlur(S(6)))
    sit_g(img, 540, 1400, gst, i, 1.25, 'sit', False)
    return img

def scene_peak(t, i):
    img = lit_room(t, False)
    gst = ginger_state(t)
    def scr(d, box): hold_screen(d, box, t, 1, 0.28, True, 'done')
    phone_stand(img, ARM_PHONE, 150, 270, scr)
    sit_g(img, 380, 1310, gst, i, 0.82, 'back')
    sit_s(img, 800, 1330, shoko_state(t), i, 0.70)
    return img

def scene_tv(t, i):
    img = couch_scene(t, i, True, 'sit', False, 0.0, 'welcome')
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([S(40), S(676), S(1040), S(808)], radius=S(30), fill=(250, 250, 252), outline=(206, 36, 46), width=iw(8))
    d.text((S(540), S(724)), "ברוך הבא למסלול 'חוזרים'", font=font(S(58), 900), fill=(206, 36, 46), anchor='mm')
    d.text((S(540), S(784)), "ספורט + סרטים · חודש ראשון חינם", font=font(S(40), 800), fill=(40, 44, 60), anchor='mm')
    return img

def scene_tag(t, i):
    u = clamp((t - TAG) / 0.35)
    img = couch_scene(t, i, True, 'sit', False, 140 * ease_out(u) * (1 - 0.0), 'welcome')
    return img

def scene(t, i):
    name = shot(t)[0]
    fn = {'cold': scene_cold, 'couch': scene_couch, 'menu': scene_menu, 'sharit': scene_sharit, 'react': scene_react, 'peak': scene_peak, 'tv': scene_tv, 'tag': scene_tag}.get(name, scene_couch)
    img = fn(t, i)
    for c_ in (CHK1, CHK2, CHK3):
        if c_ <= t < c_ + 0.5:
            E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != CHK3 else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < BREAK:
        E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('מקום 1', 820, CHK1), ('הקש 9', 540, CHK2), ('בוטל', 260, CHK3)]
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
    d.text((430, 100), "חוזרים", font=font(130, 900), fill=(220, 30, 40, 235), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 440)

CLOCK_LABEL = ['החיוב הבא', 'בעוד']
def clock_state(t):
    name = shot(t)[0]
    st = story_t(t)
    if t < COLD_END or (RW[0] <= t < RW[1]): pass
    if name == 'rewind': return C.secs_left(st, ZERO), 'run', True
    s = C.secs_left(st, ZERO)
    return s, ('hot' if s <= 5 else 'run'), False

ROOM = PILL_EP = PILL_Q = PILL_SER = None
def init_all():
    global ROOM, PILL_EP, PILL_Q, PILL_SER
    m.init_static(); E3.init_all()
    ROOM = build_room53()
    PILL_EP = HUD._pill(EP_LABEL, None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill(SERIES_LABEL, None, fill=(255, 255, 255), scale=0.8)

def camera(t):
    name, a, b = shot(t)
    z, cx, cy, rot = 1.0, 540.0, 960.0, 0.0
    pu = t - a
    if name == 'cold': z, cx, cy = 1.40 + 0.05 * pu, 380, 1230
    elif name == 'couch': z, cx, cy = 1.12 + 0.03 * pu, 520, 1200
    elif name == 'menu': z, cx, cy = 1.0, 540, 960
    elif name == 'sharit': z, cx, cy = 1.0, 540, 960
    elif name == 'react': z, cx, cy = 1.0, 540, 1080
    elif name == 'peak': z, cx, cy = 1.30 + 0.08 * pu, 520, 1230
    elif name == 'tv': z, cx, cy = 1.08, 540, 1000
    elif name == 'tag': z, cx, cy = 1.15, 700, 1050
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
    if name == 'cold' and t < COLD_END:                       # Dutch angle on frame 0 (ep52 was a low angle at a board)
        img = img.rotate(5, resample=Image.BICUBIC, center=(W * K // 2, H * K // 2)); z = max(z, 1.10)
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
    for s_ in (L[1], L[3], L[4], L[7], BREAK, TAG):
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
    rng = np.random.default_rng(53)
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
    def beep(t0, f=1040, g=0.07): add(sfx, m.tone(f, 0.12, harm=((1, 1), (2, 0.2)), decay=14), t0, g)
    add(sfx, thud(0.45), 0.0)
    rl = RW[1] - RW[0]; tr = tt_(rl)
    fr_ = 300 + 1600 * (tr / rl) + 260 * np.sign(np.sin(2 * np.pi * 11 * tr))
    add(sfx, m.bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(fr_) / SR)) * 0.6 + 0.4 * nz(rl), 400, 6000) * np.sin(np.pi * tr / rl), RW[0], 0.16)
    add(sfx, m.lowpass(nz(DUR), 500) * 0.5, 0.0, 0.015)                              # room tone
    for t_ in (L[1], L[3], L[4], L[7]): whoosh(t_ + 0.05, 0.07, 0.22)
    for k in range(5): beep(T0 + 0.4 + k * 0.9, 880 + 40 * (k % 2), 0.045)           # hold muzak blips
    beep(CHK2 - 0.1, 1318, 0.12)                                                     # the 9 key
    check(CHK1, 0.15); check(CHK2, 0.16); add(sfx, thud(0.3), CHK3 - 0.05); check(CHK3, 0.2, True)
    hl = BREAK - HOLD[0] + 0.1; add(sfx, np.sin(2 * np.pi * 110 * tt_(hl)) * np.minimum(1, tt_(hl) / 0.3), HOLD[0] - 0.1, 0.05)
    heartbeat(HOLD[0] + 0.02); heartbeat(HOLD[0] + 0.24, 0.5)
    # the phone buzz + the TV switching itself on: a crowd roar and a whistle
    for k in range(3): add(sfx, m.lowpass(nz(0.12), 300) * 1.0, BREAK - 0.02 + k * 0.16, 0.12)
    rl_ = DUR - BREAK; add(sfx, m.bandpass(nz(rl_), 300, 3000) * np.minimum(1, tt_(rl_) / 0.12) * (0.7 + 0.3 * np.sin(2 * np.pi * 3 * tt_(rl_))), BREAK, 0.07)
    add(sfx, m.tone(3200, 0.30, harm=((1, 1), (1.02, 0.6)), decay=5), BREAK + 0.06, 0.05)
    add(sfx, thud(0.6), BREAK)
    add(sfx, m.tone(82.4, 1.0, harm=((1, 1), (2, 0.6), (3, 0.4), (4, 0.2)), decay=2.2), BREAK + 0.05, 0.08)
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
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep53_contact.png'))); print('ok'); return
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
