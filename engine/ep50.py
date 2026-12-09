#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 50: הרכבת: הסעה חלופית — Series 2 "שוקו והג׳ינג׳י", season 2 ep2 (VOICED, built 10.12 in the project
chat, Gabi "תבנה כן"). Built under the bible's Ep 50 block + §X (the ep47 recipe). No music.
Voices = voice bank 2026-12-07 lines 5000–5007 (Benji = the ginger, Knox = Shoko, Delia = Sharit on the PA), voice/ep50_prep.py.
Want: catch the 07:42 to Tel Aviv for a job interview at 9. Plant: the grey ticker "קו תל אביב: הסעה חלופית מהחניון" on the
departures screen (frame 0, again on the escalator's screen), and the bus in the lot that the ginger sprints past while
Shoko stops and strolls to it ("רוץ. אני הולך לאט.").
Clock: the station's departures board (a world prop in the top band): real seconds, 07:42:00 on the break.
Climb: שער ✓ → מדרגות ✓ → (twist: Sharit on the PA "נוסעים יקרים, מותק..." cut off by a gate beep) → רציף ✓ gold.
Break (one_second_late): 07:42:00, the PA: "ההסעה החלופית יצאה מהחניון, מותק." — through the glass the bus pulls out.
Red stamp "הסעה חלופית" over the gold chips; ≤ 0.5 s later the tag (wrong_one_wins): Shoko in the bus window, shades down,
waving, "אחי, יש פה מזגן."; the follow line in the last 1.2 s.
Hook: experiment arm B (meta/experiment exp-20261207-hook, F14 "מי ש...:"): "מי שרץ לרכבת של 07:42:".
  python3 voice/ep50_prep.py
  python3 ep50.py times | test t1 t2 ... | render   -> out/ep50_rakevet.mp4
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
from make_video import (W, H, K, FPS, S, iw, E, poly, line, capsule, lerp, clamp, epoly, xform,
                        ease_io, ease_out, ease_in, font, WHITE, INK)

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = m.OUTDIR
VDIR = os.path.join(HERE, 'voice', 'ep50', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52); AMBER = (255, 176, 40)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '434'))
EP_LABEL = 'פרק 50'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep50_rakevet')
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
COLD_END = round(D[0] + 0.30, 2)            # cold open = 5000 "רציף שתיים! אני מספיק!" (running side track at platform level)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # the lot: he sprints past the bus: "שבע ארבעים ושתיים. ראיון עבודה בתל אביב."
L[2] = L[1] + D[1] + 0.06                   # Shoko stops, strolls toward the bus: "רוץ. אני הולך לאט."
GATE = L[2] + D[2] + 0.04                   # insert: the QR gate
CHK1 = GATE + 0.35                          # שער ✓
L[3] = GATE + 0.80                          # the escalator: "עברתי! מדרגות! עוד רגע!" (the ticker again on the wall screen)
CHK2 = L[3] + ss(3, 1) + 0.05               # מדרגות ✓
L[4] = L[3] + D[3] + 0.06                   # the PA: "נוסעים יקרים, מותק..." — cut off by a gate beep (the twist)
BEEP = L[4] + D[4] - 0.10
L['0b'] = L[4] + D[4] + 0.04                # platform, running: "רציף שתיים! אני מספיק!" in context
L[5] = L['0b'] + D[0] + 0.06                # the edge: "אני ראשון ברציף. ראשון!"
CHK3 = L[5] + ss(5, 1) - 0.05; GOLDT = CHK3 + 0.04   # רציף ✓ gold
HOLD = (L[5] + D[5] + 0.02, L[5] + D[5] + 0.44)
BREAK = HOLD[1]                             # 07:42:00
ZERO = BREAK
L[6] = BREAK + 0.30                         # the PA: "ההסעה החלופית יצאה מהחניון, מותק."
TAG = L[6] + D[6] + 0.05                    # the bus window: Shoko, shades down, waving
STAMP = TAG - 0.45
L[7] = TAG + 0.10                           # "אחי, יש פה מזגן."
FOLLOW = L[7] + D[7] - 0.25
DUR = round(L[7] + D[7] + 0.95, 2)
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(0, 0.0), (1, L[1]), (2, L[2]), (3, L[3]), (4, L[4]), (0, L['0b']), (5, L[5]), (6, L[6]), (7, L[7])]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 5: 'cat', 2: 'shoko', 7: 'shoko', 4: 'sh', 6: 'sh'}

SUBS = {
    0: [['רציף שתיים!'], ['אני מספיק!']],
    1: [['שבע ארבעים ושתיים.'], ['ראיון עבודה בתל אביב.']],
    2: [['רוץ.'], ['אני הולך לאט.']],
    3: [['עברתי! מדרגות!'], ['עוד רגע!']],
    4: [['נוסעים יקרים, מותק...']],
    5: [['אני ראשון ברציף.'], ['ראשון!']],
    6: [['ההסעה החלופית'], ['יצאה מהחניון, מותק.']],
    7: [['אחי, יש פה מזגן.']],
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

SHOTS = [('run', 0.0, COLD_END), ('rewind', COLD_END, T0), ('lot', T0, GATE), ('gate', GATE, L[3]), ('esc', L[3], L['0b']),
         ('run', L['0b'], L[5]), ('edge', L[5], BREAK), ('plat', BREAK, TAG), ('bus', TAG, DUR + 1)]
HOOK = ['מי שרץ לרכבת של 07:42:']                    # arm B (F14), one line; the first spoken line says something else
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['מחר: אפליקציית התשלומים', 'והשאלון שלה']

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

def station_clock(t):
    s = max(0.0, ZERO - story_t(t))
    tot = 7 * 3600 + 42 * 60 - math.ceil(s - 1e-6)
    return f'{tot // 3600:02d}:{(tot // 60) % 60:02d}:{tot % 60:02d}'

# ------------------------------------------------------------------ states
def ginger_state(t):
    st = E3.base_state(); st.update(red=0.0, blush=0.0, mouth='flat')
    s_t = story_t(t)
    if t < COLD_END or L['0b'] <= t < L[5]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(s_t, 'cat', 'smile_small', 'w'), ear_dy=-24, sweat=0.8, look=(30, -6))
    elif t < L[2]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'flat', 'w'), ear_dy=-20, sweat=1.0, look=(34, 0))
    elif t < L[4]:
        st.update(lid=0.0, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile_small', 'w'), ear_dy=-20, sweat=1.0, look=(30, -20))
    elif t < L['0b']:
        st.update(lid=0.0, pupil='normal', brow='up', mouth='flat', ear_dy=-30, sweat=0.8, look=(-20, -26))
    elif t < BREAK:
        st.update(lid=0.0 if voice_v(t, 'cat') > 0.12 else 0.2, pupil='big', brow='up', mouth=mouth_of(t, 'cat', 'smile', 'smile'),
                  ear_dy=-26, sweat=0.4, look=(30, -10), blush=0.6)
    else:
        u = t - BREAK
        st.update(lid=0.0, pupil='tiny', brow='none' if u < 1.0 else 'sad', mouth='flat', ear_droop=clamp((u - 0.4) / 0.8) * 0.7,
                  look=(-30, 0), twitch=(u > 1.0 and int(t * 12) % 2 == 0), sweat=1.0)
    return st

def shoko_state(t):
    st = E3.base_state(); st.update(lid=0.55, brow='annoyed', mouth='smile_small', look=(-14, 6), red=0.0, blush=0.0)
    v = voice_v(t, 'shoko')
    if v > 0.12: st['mouth'] = 'w' if v > 0.32 else 'smile_small'
    return st

# ------------------------------------------------------------------ bodies + props
def run_body(img, x, yf, pal, st, i, f, t, speed=9.0, lean=1.0, arm_fn=None):
    """a running cat seen from the side-ish front: legs and arms swing"""
    s = f / 0.62
    d = ImageDraw.Draw(img)
    ph = t * speed
    bx, by = x + 30 * s * lean, yf - 240 * s - 14 * s * abs(math.sin(ph))
    for k, sx in enumerate((-1, 1)):
        sw = math.sin(ph + k * math.pi)
        capsule(d, (bx + sx * 40 * s, by + 120 * s), (bx + sx * 30 * s + 110 * s * sw, yf - 20 * s - 40 * s * max(0, -sw)), 54 * s, pal['FUR'], pal['OUT'], 4)
    E(d, bx, by, 145 * s, 195 * s, fill=pal['FUR'], outline=pal['OUT'], width=6)
    E(d, bx + 6 * s, by + 30 * s, 70 * s, 125 * s, fill=pal['CREAM'])
    for k, sx in enumerate((-1, 1)):
        sw = math.sin(ph + k * math.pi + math.pi)
        p = (bx + sx * 120 * s + 80 * s * sw, by - 60 * s + 40 * s * abs(sw))
        if arm_fn and sx == 1: arm_fn(d, (bx + 100 * s, by - 90 * s), s); continue
        capsule(d, (bx + sx * 90 * s, by - 80 * s), p, 50 * s, pal['FUR'], pal['OUT'], 4); paw(d, p, pal, 0, 0.65 * s)
    head(img, st, i, bx + 20 * s * lean, by - 250 * s, f, -8 * lean, pal, shades='none', pick=False)

def tie(d, c, s):
    poly(d, [(c[0] - 18 * s, c[1]), (c[0] + 18 * s, c[1]), (c[0] + 26 * s, c[1] + 150 * s), (c[0], c[1] + 186 * s), (c[0] - 26 * s, c[1] + 150 * s)],
         fill=(40, 70, 160), outline=(14, 20, 50), width=4)

def ticket(d, c, s, qr=True):
    x, y = c
    d.rounded_rectangle([S(x - 60 * s), S(y - 90 * s), S(x + 60 * s), S(y + 90 * s)], radius=S(12 * s), fill=(24, 24, 30), outline=(6, 6, 8), width=iw(4))
    d.rectangle([S(x - 46 * s), S(y - 74 * s), S(x + 46 * s), S(y + 74 * s)], fill=(250, 250, 248))
    r_ = random.Random(50)
    for gy in range(6):
        for gx in range(6):
            if r_.random() < 0.55: d.rectangle([S(x - 40 * s + gx * 13 * s), S(y - 50 * s + gy * 13 * s), S(x - 28 * s + gx * 13 * s), S(y - 38 * s + gy * 13 * s)], fill=(20, 20, 24))

def bus(img, x, y, sc, t, shoko_wave=True, sign=True):
    """the replacement bus (generic): Shoko in the 3rd window"""
    d = ImageDraw.Draw(img)
    w_, h_ = 1200 * sc, 400 * sc
    d.rounded_rectangle([S(x - w_ / 2), S(y - h_), S(x + w_ / 2), S(y)], radius=S(30 * sc), fill=(244, 244, 240), outline=(20, 20, 24), width=iw(4))
    d.rectangle([S(x - w_ / 2), S(y - 80 * sc), S(x + w_ / 2), S(y - 48 * sc)], fill=(40, 140, 90))
    if sign:
        d.rounded_rectangle([S(x - w_ / 2 + 30 * sc), S(y - h_ + 14 * sc), S(x - w_ / 2 + 420 * sc), S(y - h_ + 64 * sc)], radius=S(8 * sc), fill=(18, 18, 22))
        d.text((S(x - w_ / 2 + 225 * sc), S(y - h_ + 40 * sc)), 'הסעה חלופית', font=font(S(34 * sc), 900), fill=AMBER, anchor='mm')
    for k_ in range(6):
        wx = x - w_ / 2 + 60 * sc + k_ * 185 * sc
        d.rectangle([S(wx), S(y - h_ + 80 * sc), S(wx + 150 * sc), S(y - h_ + 230 * sc)], fill=(170, 204, 228), outline=(30, 30, 34), width=iw(3))
    if shoko_wave:
        wx = x - w_ / 2 + 60 * sc + 2 * 185 * sc + 75 * sc
        st = shoko_state(t); st.update(mouth='goofy', lid=0.5)
        head(img, st, 0, wx, y - h_ + 170 * sc, 0.26 * sc / 0.5, 0.0, SHOKO, shades='down', pick=True)
        d = ImageDraw.Draw(img)
        hw = (wx + 66 * sc, y - h_ + 110 * sc + 14 * sc * math.sin(t * 14))
        paw(d, hw, SHOKO, 0, 0.45 * sc / 0.5)
    for wx2 in (-0.36, 0.36):
        E(d, x + w_ * wx2, y, 56 * sc, 56 * sc, fill=(24, 24, 28)); E(d, x + w_ * wx2, y, 26 * sc, 26 * sc, fill=(160, 160, 170))

def screen(d, c, w, h, t, sc=1.0, scroll=True):
    """the departures screen: big line + the grey ticker (THE PLANT)"""
    x, y = c
    d.rounded_rectangle([S(x - w / 2), S(y - h / 2), S(x + w / 2), S(y + h / 2)], radius=S(12 * sc), fill=(16, 18, 26), outline=(60, 62, 70), width=iw(5 * sc))
    d.text((S(x + w / 2 - 24 * sc), S(y - h / 2 + 44 * sc)), 'תל אביב', font=font(S(40 * sc), 900), fill=AMBER, anchor='rm')
    d.text((S(x), S(y - h / 2 + 44 * sc)), '07:42', font=font(S(40 * sc), 900), fill=AMBER, anchor='mm')
    d.text((S(x - w / 2 + 24 * sc), S(y - h / 2 + 44 * sc)), 'רציף 2', font=font(S(36 * sc), 800), fill=AMBER, anchor='lm')
    ty = y + h / 2 - 30 * sc
    d.rectangle([S(x - w / 2 + 10 * sc), S(ty - 22 * sc), S(x + w / 2 - 10 * sc), S(ty + 22 * sc)], fill=(36, 38, 46))
    txt = 'קו תל אביב: הסעה חלופית מהחניון'
    f_ = font(S(26 * sc), 700)
    tw = d.textlength(txt, font=f_) / K
    off = ((t * 90) % (tw + w)) if scroll else (w - tw) / 2 + tw
    lay = Image.new("RGBA", (int(S(w - 20 * sc)), int(S(44 * sc))), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.text((S(w - 20 * sc - off + tw), S(22 * sc)), txt, font=f_, fill=(176, 180, 192), anchor='rm')
    return lay, (int(S(x - w / 2 + 10 * sc)), int(S(ty - 22 * sc)))

def paste_screen(img, c, w, h, t, sc=1.0, scroll=True):
    d = ImageDraw.Draw(img)
    lay, pos = screen(d, c, w, h, t, sc, scroll)
    img.alpha_composite(lay, pos)

# ------------------------------------------------------------------ sets
def build_plat_bg():
    """platform level, side view: the glass wall to the lot behind; the floor, the yellow line, the rails in front"""
    img = Image.new('RGBA', (W * 3 * K, H * K), (210, 214, 220, 255)); d = ImageDraw.Draw(img)
    WW = W * 3
    d.rectangle([0, S(180), S(WW), S(1360)], fill=(196, 222, 236))                       # outside, through the glass
    d.rectangle([0, S(980), S(WW), S(1360)], fill=(120, 124, 130))                       # the lot asphalt
    for k in range(0, WW, 220): line(d, [(k, 1040), (k + 120, 1040)], (240, 240, 240), 6)
    for k in range(0, WW, 140): d.rectangle([S(k), S(180), S(k + 14), S(1360)], fill=(120, 126, 136))   # mullions
    d.rectangle([0, S(160), S(WW), S(200)], fill=(90, 94, 104))
    d.rectangle([0, S(1340), S(WW), S(1380)], fill=(90, 94, 104))
    d.rectangle([0, S(1380), S(WW), S(1700)], fill=(176, 172, 164))                      # platform floor
    for k in range(0, WW, 160): line(d, [(k, 1380), (k - 60, 1700)], (160, 156, 148), 3)
    d.rectangle([0, S(1650), S(WW), S(1690)], fill=(250, 210, 40))                       # the yellow line
    d.rectangle([0, S(1700), S(WW), S(1730)], fill=(120, 116, 110))                      # the edge
    d.rectangle([0, S(1730), S(WW), S(1920)], fill=(60, 54, 50))                         # the track bed
    for k in range(0, WW, 70): d.rectangle([S(k), S(1790), S(k + 40), S(1900)], fill=(96, 78, 62))
    for yy in (1800, 1880): d.rectangle([0, S(yy), S(WW), S(yy + 14)], fill=(170, 172, 180))
    return img

def scene_run(t, i):
    """running side track: the background scrolls, the ginger stays centre-left"""
    s_t = story_t(t)
    off = (s_t * 620) % (W * 2)
    img = PLAT_BG.crop((int(S(off)), 0, int(S(off + W)), H * K)).copy()
    d = ImageDraw.Draw(img)
    # the departures screen hanging, scrolling past
    xx = 290 - (s_t - L['0b']) * 140                  # the hanging departures screen (THE PLANT, in frame 0)
    line(d, [(xx - 170, 160), (xx - 170, 860)], (60, 60, 66), 8); line(d, [(xx + 170, 160), (xx + 170, 860)], (60, 60, 66), 8)
    paste_screen(img, (xx, 990), 460, 250, s_t, 1.05); d = ImageDraw.Draw(img)
    def arm(d_, c, s):
        p = (c[0] + 120 * s, c[1] - 120 * s)
        capsule(d_, (c[0], c[1]), p, 50 * s, GINGER['FUR'], GINGER['OUT'], 4)
        ticket(d_, (p[0] + 10 * s, p[1] - 70 * s), 0.8 * s); paw(d_, p, GINGER, 0, 0.65 * s)
    run_body(img, 620, 1680, GINGER, ginger_state(t), i, 0.80, s_t, 11.0, 1.0, arm)
    d = ImageDraw.Draw(img)
    tie(d, (650, 1280), 1.0)
    for k in range(4):                                         # speed lines
        yy = 1100 + k * 120; xx = 80 - ((s_t * 2000 + k * 170) % 300)
        line(d, [(xx, yy), (xx + 160, yy)], (255, 255, 255), 6)
    return img

def build_lot_bg():
    img = Image.new('RGBA', (W * K, H * K), (190, 222, 244, 255)); d = ImageDraw.Draw(img)
    E(d, 880, 220, 70, 70, fill=(255, 236, 150))
    d.rectangle([0, S(700), S(W), S(1080)], fill=(214, 210, 198))                         # the station building
    for k in range(5): d.rectangle([S(40 + k * 210), S(760), S(200 + k * 210), S(960)], fill=(150, 190, 214), outline=(90, 94, 104), width=iw(4))
    d.rounded_rectangle([S(330), S(620), S(750), S(700)], radius=S(12), fill=(30, 90, 170))
    d.text((S(540), S(660)), 'תחנת רכבת', font=font(S(46), 900), fill=WHITE, anchor='mm')
    d.rectangle([0, S(1080), S(W), S(1920)], fill=(110, 114, 120))                        # the lot
    for k in range(-2, 8): line(d, [(k * 180, 1300), (k * 180 + 120, 1920)], (235, 235, 235), 8)
    return img

def scene_lot(t, i):
    img = LOT_BG.copy(); d = ImageDraw.Draw(img)
    bus(img, 640, 1300, 0.62, t, shoko_wave=False, sign=True)
    d = ImageDraw.Draw(img)
    # Shoko (towel, flip-flops) stops and strolls toward the bus during his line
    if t < L[2]: sx = lerp(-80, 240, clamp((t - T0) / (L[2] - T0)))
    else: sx = 240 + 80 * clamp((t - L[2]) / 2.0)
    sst = shoko_state(t)
    def s_arm(d_, c, s):
        p = (c[0] + 100 * s, c[1] - 40 * s)
        capsule(d_, (c[0] + 80 * s, c[1] - 60 * s), p, 46 * s, SHOKO['FUR'], SHOKO['OUT'], 4); paw(d_, p, SHOKO, 0, 0.55 * s)
        poly(d_, [(c[0] - 120 * s, c[1] - 140 * s), (c[0] - 40 * s, c[1] - 160 * s), (c[0] - 20 * s, c[1] + 40 * s), (c[0] - 110 * s, c[1] + 50 * s)],
             fill=(250, 120, 140), outline=(120, 40, 60), width=4)       # the beach towel
    Q.stand(img, sx, 1640, SHOKO, sst, i, 0.56, 0.0, shades='up', pick=True, wob=4 * math.sin(t * 3), arm=s_arm)
    # the ginger sprints across the front, never looking at the bus
    if t < L[2] + 0.6:
        gx = lerp(-200, 1300, clamp((t - T0) / (L[2] + 0.6 - T0)))
        def arm(d_, c, s):
            p = (c[0] + 120 * s, c[1] - 120 * s)
            capsule(d_, (c[0], c[1]), p, 50 * s, GINGER['FUR'], GINGER['OUT'], 4)
            ticket(d_, (p[0] + 10 * s, p[1] - 70 * s), 0.8 * s); paw(d_, p, GINGER, 0, 0.65 * s)
        run_body(img, gx, 1880, GINGER, ginger_state(t), i, 0.92, t, 11.0, 1.0, arm)
        d = ImageDraw.Draw(img); tie(d, (gx + 30, 1440), 1.15)
    return img

def scene_gate(t, i):
    img = GATE_BG.copy(); d = ImageDraw.Draw(img)
    u = clamp((t - CHK1 + 0.1) / 0.25)
    # the reader + paddles
    d.rounded_rectangle([S(300), S(760), S(780), S(1700)], radius=S(30), fill=(180, 184, 194), outline=(40, 40, 46), width=iw(6))
    d.rounded_rectangle([S(380), S(820), S(700), S(1040)], radius=S(20), fill=(20, 22, 28))
    lit = (40, 200, 90) if t >= CHK1 else (220, 40, 40)
    E(d, 540, 1120, 40, 40, fill=lit, outline=(20, 20, 24), width=4)
    for sx in (-1, 1):
        ang = sx * 80 * u
        pts = xform([(0, -30), (360, -30), (360, 30), (0, 30)], 540 + sx * 250, 1350, math.radians(180 if sx < 0 else 0) + math.radians(-ang * sx))
        poly(d, pts, fill=(200, 60, 60, 220), outline=(80, 20, 20), width=5)
    # his paw with the phone QR on the reader
    py = lerp(1900, 930, ease_out(clamp((t - GATE) / 0.25)))
    capsule(d, (760, 2000), (560, py + 120), 110, GINGER['FUR'], GINGER['OUT'], 5)
    ticket(d, (540, py), 1.6)
    paw(d, (600, py + 100), GINGER, -20, 1.2)
    return img

def build_gate_bg():
    img = Image.new('RGBA', (W * K, H * K), (204, 208, 214, 255)); d = ImageDraw.Draw(img)
    for k in range(0, 1920, 200): line(d, [(0, k), (W, k + 40)], (190, 194, 200), 6)
    return img

def scene_esc(t, i):
    img = ESC_BG.copy(); d = ImageDraw.Draw(img)
    paste_screen(img, (760, 520), 520, 260, t, 1.1); d = ImageDraw.Draw(img)      # the ticker again (mid-climb)
    u = clamp((t - L[3]) / (L['0b'] - L[3]))
    gx, gy = lerp(220, 860, u), lerp(1760, 980, u)
    def arm(d_, c, s):
        p = (c[0] + 120 * s, c[1] - 130 * s)
        capsule(d_, (c[0], c[1]), p, 50 * s, GINGER['FUR'], GINGER['OUT'], 4)
        ticket(d_, (p[0] + 10 * s, p[1] - 70 * s), 0.8 * s); paw(d_, p, GINGER, 0, 0.65 * s)
    run_body(img, gx, gy, GINGER, ginger_state(t), i, 0.62, t, 12.0, 1.0, arm)
    d = ImageDraw.Draw(img); tie(d, (gx + 26, gy - 400), 0.8)
    # the PA horn + Sharit's face in a bubble while she talks
    if t >= L[4] - 0.1:
        line(d, [(170, 300), (170, 380)], (60, 60, 66), 10)
        poly(d, [(120, 380), (220, 380), (260, 470), (80, 470)], fill=(230, 230, 236), outline=(40, 40, 46), width=5)
        talk = voice_v(t, 'sh') > 0.12
        av = SH_AV[1 if talk and int(t * 8) % 2 else 0]
        img.alpha_composite(av, (int(S(300)), int(S(330))))
        d = ImageDraw.Draw(img)
        if talk:
            for j in range(3):
                r_ = 40 + 22 * j + 12 * ((t * 4) % 1)
                d.arc([S(170 - r_), S(480 - r_), S(170 + r_), S(480 + r_)], 30, 150, fill=(255, 200, 80), width=iw(6))
        if t >= BEEP:                                          # the gate beep cuts her off
            d.text((S(200), S(620)), 'ביפ!', font=font(S(80), 900), fill=RED, anchor='mm', stroke_width=iw(6), stroke_fill=WHITE)
    return img

def build_esc_bg():
    img = Image.new('RGBA', (W * K, H * K), (220, 222, 226, 255)); d = ImageDraw.Draw(img)
    poly(d, [(0, 1920), (240, 1920), (1080, 1000), (1080, 820)], fill=(70, 74, 84), outline=(30, 30, 36), width=6)   # the escalator
    for k in range(18):
        x = 80 + k * 56; y = 1900 - k * 56
        line(d, [(x, y), (x + 120, y - 110)], (110, 114, 124), 6)
    line(d, [(0, 1720), (1080, 640)], (40, 40, 46), 22)                                  # the rubber handrail
    line(d, [(140, 1920), (1080, 900)], (40, 40, 46), 22)
    d.rectangle([0, 0, S(W), S(220)], fill=(200, 202, 208))
    return img

def scene_edge(t, i):
    """the platform edge, static: ticket up, the rails hum, the clock on the board"""
    img = PLAT_BG.crop((0, 0, W * K, H * K)).copy(); d = ImageDraw.Draw(img)
    paste_screen(img, (760, 600), 460, 230, t, 1.0); d = ImageDraw.Draw(img)
    def arm(d_, c, s):
        up = clamp((t - CHK3 + 0.3) / 0.3)
        p = (c[0] + 110 * s, c[1] - 120 * s - 160 * s * up)
        capsule(d_, (c[0] + 90 * s, c[1] - 70 * s), p, 54 * s, GINGER['FUR'], GINGER['OUT'], 4)
        ticket(d_, (p[0] + 8 * s, p[1] - 80 * s), 0.9 * s); paw(d_, p, GINGER, 0, 0.7 * s)
    Q.stand(img, 520, 1690, GINGER, ginger_state(t), i, 0.92, 0.0, arm=arm)
    d = ImageDraw.Draw(img); tie(d, (548, 1190), 1.25)
    if t >= HOLD[0] - 0.3:                                     # the rails hum
        for k in range(3): line(d, [(0, 1806 + k * 3), (W, 1806 + k * 3)], (255, 255, 255), 2)
    return img

def scene_plat(t, i):
    """the break: the empty platform at 07:42:00; through the glass the bus pulls out of the lot, Shoko waving"""
    img = PLAT_BG.crop((0, 0, W * K, H * K)).copy(); d = ImageDraw.Draw(img)
    u = t - BREAK
    bx = 760 + 600 * ease_in(clamp(u / 2.6))
    bus(img, bx, 1300, 0.72, t, shoko_wave=True, sign=True)
    d = ImageDraw.Draw(img)
    for k in range(0, W, 140): d.rectangle([S(k), S(180), S(k + 14), S(1360)], fill=(120, 126, 136))     # mullions over the bus
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rectangle([0, S(180), S(W), S(1360)], fill=(220, 236, 246, 40)); img.alpha_composite(ov)
    paste_screen(img, (300, 600), 460, 230, t, 1.0); d = ImageDraw.Draw(img)
    def arm(d_, c, s):
        p = (c[0] + 110 * s, c[1] - 280 * s)
        capsule(d_, (c[0] + 90 * s, c[1] - 70 * s), p, 54 * s, GINGER['FUR'], GINGER['OUT'], 4)
        ticket(d_, (p[0] + 8 * s, p[1] - 80 * s), 0.9 * s); paw(d_, p, GINGER, 0, 0.7 * s)
    st = ginger_state(t)
    Q.stand(img, 300, 1690, GINGER, st, i, 0.80, 0.0, arm=arm)
    d = ImageDraw.Draw(img); tie(d, (326, 1250), 1.1)
    return img

def scene_bus(t, i):
    """the tag: inside the bus, Shoko by the window, shades down, the AC blowing on him; the ginger's phone bubble"""
    img = BUS_BG.copy(); d = ImageDraw.Draw(img)
    for k in range(4):                                         # the AC breeze
        yy = 470 + k * 50 + 10 * math.sin(t * 6 + k)
        line(d, [(560, yy), (760, yy + 30)], (200, 230, 255), 6)
    sst = shoko_state(t)
    if voice_v(t, 'shoko') <= 0.12: sst['mouth'] = 'goofy'
    def arm(d_, c, s):
        p = (c[0] + 130 * s, c[1] - 230 * s + 30 * math.sin(t * 12))
        capsule(d_, (c[0] + 80 * s, c[1] - 80 * s), p, 50 * s, SHOKO['FUR'], SHOKO['OUT'], 4); paw(d_, p, SHOKO, 0, 0.7 * s)
    Q.sit(img, 480, 1300, SHOKO, sst, i, 0.80, shades='down', pick=True, wob=4 * math.sin(t * 3), arm=arm)
    d = ImageDraw.Draw(img)
    for k in range(3):                                         # fur ruffled by the AC
        line(d, [(420 + k * 40, 640), (440 + k * 40, 600 + 6 * math.sin(t * 20 + k))], SHOKO['FUR'], 10)
    return img

def build_bus_bg():
    img = Image.new('RGBA', (W * K, H * K), (232, 228, 214, 255)); d = ImageDraw.Draw(img)
    d.rectangle([S(80), S(560), S(1000), S(1160)], fill=(140, 200, 236), outline=(40, 40, 46), width=iw(10))   # the window
    E(d, 820, 700, 120, 120, fill=(255, 236, 150))
    d.rectangle([S(80), S(980), S(1000), S(1160)], fill=(120, 124, 130))
    d.rounded_rectangle([S(560), S(380), S(860), S(460)], radius=S(16), fill=(200, 204, 214), outline=(60, 60, 70), width=iw(4))   # the AC vent
    for k in range(5): line(d, [(580 + k * 56, 400), (600 + k * 56, 440)], (90, 94, 104), 6)
    d.rounded_rectangle([S(120), S(1200), S(940), S(1920)], radius=S(60), fill=(40, 120, 90), outline=(20, 60, 44), width=iw(8))   # the seat
    return img

def scene(t, i):
    name = shot(t)[0]
    if name == 'run': img = scene_run(t, i)
    elif name == 'lot': img = scene_lot(t, i)
    elif name == 'gate': img = scene_gate(t, i)
    elif name == 'esc': img = scene_esc(t, i)
    elif name == 'edge': img = scene_edge(t, i)
    elif name == 'plat': img = scene_plat(t, i)
    else: img = scene_bus(t, i)
    for c_ in (CHK1, CHK2, CHK3):
        if c_ <= t < c_ + 0.5: E18.burst(img, (540, 1050), t - c_, (120, 255, 160) if c_ != CHK3 else (255, 220, 120), 170, 10, 0.4)
    if GOLDT <= t < BREAK: E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('שער', 820, CHK1), ('מדרגות', 540, CHK2), ('רציף', 260, CHK3)]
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
    lay = Image.new('RGBA', (760, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([10, 10, 750, 190], radius=26, outline=(220, 30, 40, 235), width=14)
    d.text((380, 100), 'הסעה חלופית', font=font(110, 900), fill=(220, 30, 40, 235), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 290)

def clock_board(frame, t):
    """the station's departures-board clock (real seconds; 07:42:00 on the break)"""
    d = ImageDraw.Draw(frame)
    x0, y0, x1, y1 = 432, 52, 892, 176
    sh = Image.new('RGBA', frame.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 4, y0 + 8, x1 + 4, y1 + 8], radius=16, fill=(0, 0, 0, 110)); frame.alpha_composite(sh)
    d.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=(14, 16, 22, 245), outline=(70, 72, 80), width=5)
    name = shot(t)[0]
    if name == 'rewind':
        r_ = random.Random(int(t * 60)); txt = f'07:41:{r_.randint(0, 59):02d}'
    else: txt = station_clock(t)
    col = AMBER
    if t >= BREAK: col = (255, 70, 60) if int(t * 6) % 2 == 0 else (120, 30, 24)
    elif ZERO - story_t(t) <= 5 and int(t * 4) % 2: col = (255, 220, 160)
    d.text((x0 + 150, (y0 + y1) / 2 + 2), txt, font=font(62, 900), fill=col, anchor='mm')
    d.text((x1 - 20, (y0 + y1) / 2 - 18), 'תל אביב', font=font(30, 800), fill=(236, 236, 240), anchor='rm')
    d.text((x1 - 20, (y0 + y1) / 2 + 20), 'רציף 2', font=font(28, 800), fill=(176, 180, 192), anchor='rm')

PLAT_BG = LOT_BG = GATE_BG = ESC_BG = BUS_BG = PILL_EP = PILL_Q = PILL_SER = None
SH_AV = []
def init_all():
    global PLAT_BG, LOT_BG, GATE_BG, ESC_BG, BUS_BG, SH_AV, PILL_EP, PILL_Q, PILL_SER
    B.init_all()
    PLAT_BG = build_plat_bg(); LOT_BG = build_lot_bg(); GATE_BG = build_gate_bg(); ESC_BG = build_esc_bg(); BUS_BG = build_bus_bg()
    SH_AV = []
    for mo in ('lazy', 'talk'):
        st = SH.base(); st.update(mouth=mo, lid=0.55, look=(-10, 6), snack=False)
        lay = SH.draw(st, 3).crop((S(110), S(90), S(590), S(520)))
        lay = lay.resize((S(220), int(S(220) * lay.height / lay.width)), Image.LANCZOS)
        bub = Image.new('RGBA', (lay.width + S(20), lay.height + S(20)), (0, 0, 0, 0))
        ImageDraw.Draw(bub).ellipse([0, 0, bub.width - 1, bub.height - 1], fill=(255, 255, 255, 230), outline=(40, 40, 46), width=iw(5))
        bub.alpha_composite(lay, (S(10), S(10)))
        SH_AV.append(bub)
    PILL_EP = HUD._pill(EP_LABEL, None, fill=HUD.YELLOW, scale=0.8)
    PILL_Q = HUD._pill(str(QUEUE), 'ticket', scale=0.8)
    PILL_SER = HUD._pill(SERIES_LABEL, None, fill=(255, 255, 255), scale=0.8)

def camera(t):
    name, a, b = shot(t)
    z, cx, cy = 1.0, 540.0, 960.0
    pu = t - a
    if name == 'run':
        if a == 0.0:
            z, cx, cy = 1.45 + 0.04 * t, 460, 1150
            if t < 0.3: z = 1.70 - 0.25 * ease_out(t / 0.3)
        else: z, cx, cy = 1.25, 500, 1200
    elif name == 'lot': z, cx, cy = 1.04 + 0.02 * pu, 540, 1200
    elif name == 'gate': z, cx, cy = 1.0, 540, 1100
    elif name == 'esc': z, cx, cy = 1.06, 540, 1100
    elif name == 'edge': z, cx, cy = 1.25 + 0.05 * pu, 540, 1120
    elif name == 'plat': z, cx, cy = 1.04, 540, 1080
    elif name == 'bus': z, cx, cy = 1.15 + 0.04 * pu, 520, 1050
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
    if name == 'run': shake = max(shake, 4)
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
    for s_ in (L[2], GATE, L[3], L['0b'], L[5], BREAK, TAG):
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
            yy = 1560
            if name in ('gate', 'esc'): yy = 1780
            if name == 'bus': yy = 1640
            m.paste_center(frame, B.sub_layer(lines, col), W / 2, yy)
    if t < COLD_END or (T0 <= t < L[2]):
        frame.alpha_composite(PILL_EP, (40, 60))
        frame.alpha_composite(PILL_SER, (40, 60 + PILL_EP.height + 6))
        frame.alpha_composite(PILL_Q, (W - 40 - PILL_Q.width, 60))
    if t < BREAK + 1.2 and t < FOLLOW: clock_board(frame, t)
    return frame.convert('RGB')

# ------------------------------------------------------------------ audio: voices + SFX (no music)
SR = m.SR
def build_audio(path):
    n = int(DUR * SR) + SR; voice = np.zeros(n); sfx = np.zeros(n); add = m.add
    rng = np.random.default_rng(50)
    nz = lambda d_: rng.standard_normal(int(d_ * SR))
    tt_ = lambda d_: np.arange(int(d_ * SR)) / SR
    for i0, s0 in OCC:
        y = np.load(os.path.join(VDIR, f'line{i0:03d}.npy')).astype(np.float64)
        g = 0.95
        if SPEAKER[i0] == 'sh': y = m.bandpass(y, 300, 3800) * 1.3; g = 0.9          # the PA
        add(voice, y, s0, g)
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
    def chime(t0, g=0.10):
        for k, f in enumerate((784.0, 659.3, 523.3)): add(sfx, m.tone(f, 0.6, harm=((1, 1), (2, 0.2)), decay=4), t0 + k * 0.22, g)
    add(sfx, thud(0.45), 0.0)
    rl = RW[1] - RW[0]; tr = tt_(rl)
    fr_ = 300 + 1600 * (tr / rl) + 260 * np.sign(np.sin(2 * np.pi * 11 * tr))
    add(sfx, m.bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(fr_) / SR)) * 0.6 + 0.4 * nz(rl), 400, 6000) * np.sin(np.pi * tr / rl), RW[0], 0.16)
    add(sfx, m.lowpass(nz(DUR), 500) * 0.5, 0.0, 0.02)                                   # station room tone
    for a_, b_ in ((0.0, COLD_END), (T0, L[2] + 0.6), (L[3], L['0b']), (L['0b'], L[5])):   # running footsteps
        for t_ in np.arange(a_, b_, 0.17): add(sfx, m.lowpass(nz(0.06), 600) * np.exp(-tt_(0.06) * 50), t_, 0.12)
    for t_ in (L[2], GATE, L[3], L['0b'], L[5], TAG): whoosh(t_ + 0.05, 0.07, 0.22)
    tt = tt_(0.15); add(sfx, np.sin(2 * np.pi * 1600 * tt) * np.exp(-tt * 20), CHK1 - 0.05, 0.10)          # the QR beep
    add(sfx, m.lowpass(nz(0.25), 300) * np.exp(-tt_(0.25) * 12), CHK1, 0.2)                                    # paddles
    chime(L[4] - 0.75, 0.08)                                                                                   # PA chime
    tt = tt_(0.35); add(sfx, np.sign(np.sin(2 * np.pi * 1200 * tt)) * np.exp(-tt * 6), BEEP, 0.10)            # the gate beep cuts her off
    check(CHK1, 0.15); check(CHK2, 0.16); add(sfx, thud(0.3), CHK3 - 0.05); check(CHK3, 0.2, True)
    hl = BREAK - HOLD[0] + 0.3; add(sfx, np.sin(2 * np.pi * 120 * tt_(hl)) * np.minimum(1, tt_(hl) / 0.3), HOLD[0] - 0.3, 0.05)   # rails hum
    heartbeat(HOLD[0] + 0.02); heartbeat(HOLD[0] + 0.26, 0.5)
    chime(BREAK - 0.05, 0.08)
    bl = TAG - BREAK; add(sfx, m.lowpass(nz(bl), 160) * np.minimum(1, tt_(bl) / 0.5) * np.exp(-tt_(bl) * 0.6), BREAK + 0.2, 0.10)   # the bus pulls out
    add(sfx, thud(0.6), STAMP)
    tl = DUR - TAG; add(sfx, m.bandpass(nz(tl), 2000, 7000) * 0.5, TAG, 0.03)                                  # the AC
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
        print('GATE', round(GATE, 2), 'CHK', [round(x, 2) for x in (CHK1, CHK2, CHK3)], 'BEEP', round(BEEP, 2), 'BREAK', round(BREAK, 2),
              'STAMP', round(STAMP, 2), 'TAG', round(TAG, 2), 'FOLLOW', round(FOLLOW, 2), 'tail', round(DUR - BREAK, 2))
        print('clock frame0', station_clock(0), 'after rewind', station_clock(T0 + 0.01), 'peak', station_clock(L[5]))
        return
    if mode == 'test':
        init_all()
        times = [float(x) for x in sys.argv[2:]]
        frames = [draw_frame(min(NF - 1, int(round(tm * FPS)))) for tm in times]
        tw, th = W // 3, H // 3; cols = min(6, len(frames)); rows = math.ceil(len(frames) / cols)
        sheet = Image.new('RGB', (tw * cols, th * rows))
        for k, f in enumerate(frames): sheet.paste(f.resize((tw, th), Image.LANCZOS), ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep50_contact.png'))); print('ok'); return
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
