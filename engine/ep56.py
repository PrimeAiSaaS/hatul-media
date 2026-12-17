#!/usr/bin/env python3
"""
"חתול בהמתנה" — פרק 56: הסיסמה פגה — Series 2 "שוקו והג׳ינג׳י", season 3 ep3 (VOICED, built 17.12 by the
production agent). Bible Ep 56 block + §X (the ep47 recipe). No music. Hook A (pair 56A/51B in exp-20261207-hook).
Voices = voice bank 2026-12-07 lines 5600-5607 (voice/ep56_prep.py).
Want: set a new password before the account locks. Plant: the yellow sticky note with the OLD password on the laptop bezel (frame 0, mid-climb).
Clock: clock_overlay 'החשבון ננעל' / 'בעוד', real seconds, 00:00 on the red "השתמשת בה בעבר" frame.
Climb: אות גדולה ✓, מספר ✓, סימן ✓ (chips) -> Shoko "תכתוב חתול אחת שתיים שלוש" -> 12/12 ✓ -> twist: the chat is Sharit -> strength bar full, chips gold.
Peak: "אישור... בבקשה... אישור." Break (full_circle): the red line "השתמשת בה בעבר" next to the note: the same string.
Tag: Shoko peels the note off: "זאת מהפתק, אחי."
  python3 voice/ep56_prep.py ; python3 ep56.py times | test t1 t2 ... | render   -> out/ep56_password.mp4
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
from make_video import (W, H, K, FPS, S, iw, E, poly, line, capsule, lerp, lerpc, clamp, epoly, xform,
                        ease_io, ease_out, ease_in, font, WHITE, INK)

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = m.OUTDIR
VDIR = os.path.join(HERE, 'voice', 'ep56', 'proc')
META = {int(k): v for k, v in json.load(open(os.path.join(VDIR, 'meta.json'))).items()}
D = {k: v['dur'] for k, v in META.items()}
GOLD = (255, 196, 40); GREEN = (40, 170, 80); RED = (214, 44, 52); BLUE = (40, 110, 220)
SHARIT_SUB = (255, 182, 210); SHOKO_SUB = (190, 230, 120)
QUEUE = int(os.environ.get('QUEUE', '429'))
EP_LABEL = 'פרק 56'
SERIES_LABEL = 'שוקו והג׳ינג׳י'
OUTNAME = os.environ.get('OUTNAME', 'ep56_password')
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
COLD_END = round(D[0] + 0.30, 2)            # cold open = 5600 "אות גדולה! מספר! סימן! עוד אחד!" (paws hammering the keys, the red rule list)
RW = (COLD_END, COLD_END + 0.28)
T0 = RW[1]
L = {}
L[1] = T0 + 0.05                            # the want: "הסיסמה פגה. החשבון נחסם בעוד דקה."
L['0b'] = L[1] + D[1] + 0.15                # the cold open in context: the rules tick one by one
CHK1 = L['0b'] + 0.12 * D[0]                # אות גדולה ✓
CHK2 = L['0b'] + 0.37 * D[0]                # מספר ✓
CHK3 = L['0b'] + 0.62 * D[0]                # סימן ✓  ("עוד אחד!" -> the 4th rule, 12 characters, appears at 0.8)
L[2] = L['0b'] + D[0] + 0.30                # Shoko: "תכתוב חתול אחת שתיים שלוש."
L[3] = L[2] + D[2] + 0.35                   # "שתים עשרה תווים. יש!"
CHK4 = L[3] + 0.75 * D[3]                   # 12/12 ✓ on screen
L[4] = L[3] + D[3] + 0.50                   # Sharit in the chat: "סיסמה חזקה מאוד, מותק."
GOLDT = L[4] + D[4] + 0.05                  # the strength bar is full green: every chip goes gold
L[5] = GOLDT + 0.45                         # the peak: "אישור... בבקשה... אישור."
HOLD = (L[5] + D[5] + 0.02, L[5] + D[5] + 0.34)
L[6] = HOLD[1]                              # Sharit: "השתמשת בה בעבר, חמוד." — the red line lands on the word "בעבר"
BREAK = L[6] + 0.85                         # 00:00 — the red line "השתמשת בה בעבר"
ZERO = BREAK
STAMP = BREAK + 0.22
L[7] = L[6] + D[6] - 0.20                   # Shoko: "זאת מהפתק, אחי." (peeling the note off the bezel)
TAG = L[7]
FOLLOW = L[7] + D[7] - 0.30
DUR = round(L[7] + D[7] + 0.0, 2)
NF = int(round((LIMIT or DUR) * FPS))
OCC = [(0, 0.0), (1, L[1]), (0, L['0b']), (2, L[2]), (3, L[3]), (4, L[4]), (5, L[5]), (6, L[6]), (7, L[7])]
SPEAKER = {0: 'cat', 1: 'cat', 3: 'cat', 5: 'cat', 2: 'shoko', 7: 'shoko', 4: 'sh', 6: 'sh'}

SUBS = {
    0: [['אות גדולה! מספר!'], ['סימן! עוד אחד!']],
    1: [['הסיסמה פגה.'], ['החשבון נחסם בעוד דקה.']],
    2: [['תכתוב חתול'], ['אחת שתיים שלוש.']],
    3: [['שתים עשרה תווים.'], ['יש!']],
    4: [['סיסמה חזקה מאוד, מותק.']],
    5: [['אישור... בבקשה...'], ['אישור.']],
    6: [['השתמשת בה בעבר, חמוד.']],
    7: [['זאת מהפתק, אחי.']],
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

SHOTS = [('cold', 0.0, COLD_END), ('rewind', COLD_END, T0), ('rules', T0, L['0b']), ('rules_b', L['0b'], L[2]),
         ('shoko', L[2], L[2] + 1.2), ('type', L[2] + 1.2, L[4]), ('sharit', L[4], GOLDT), ('screen', GOLDT, L[5]),
         ('peak', L[5], BREAK), ('break', BREAK, TAG), ('tag', TAG, DUR + 1)]
HOOK = ['סיסמה חדשה?', '12 תווים. הפעם עובר']          # arm A (F16, §X: hope, not outcome)
TOPCAPS = [(0.0, COLD_END + 0.28, HOOK)]
HOOK_END = max(t1 for _, t1, _ in TOPCAPS)
FOLLOW_TXT = ['מחר: המוקד', 'בגשם']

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
    if L[2] - 0.2 <= t < L[2] + D[2] + 0.3: st.update(lid=0.25, look=(-14, -4))            # eating cereal
    if t >= BREAK: st.update(lid=0.2, brow='normal', look=(-10, -2), mouth='goofy' if voice_v(t, 'shoko') < 0.12 else 'w')
    return st

# ------------------------------------------------------------------ the ginger's desk at night
SCR = (330, 985, 860, 1335)             # the laptop screen (world units)
NOTE_C = (905, 985)                     # the sticky note on the laptop bezel (THE PLANT)
PW = 'Cat123!cat12'                     # the old password: on the note, and the same string revealed at the break
KEY_L = (520, 1382); KEY_R = (700, 1382)
GX, GY, GF = 600, 1160, 0.82
SHX, SHY, SHF = 175, 1210, 0.66
SHS = SHF / 0.62
SPOON_HP = (SHX + 40 * SHS, SHY - 20 * SHS)
SIGN_BOX = None

def build_room():
    img = Image.new('RGBA', (W * K, H * K), (0, 0, 0, 255)); d = ImageDraw.Draw(img)
    for yy in range(0, 1500, 6):
        a = yy / 1500; d.rectangle([0, S(yy), S(W), S(yy + 6)], fill=(int(lerp(20, 40, a)), int(lerp(26, 48, a)), int(lerp(54, 84, a))))
    d.rounded_rectangle([S(40), S(450), S(420), S(850)], radius=S(14), fill=(14, 18, 46), outline=(150, 156, 176), width=iw(8))
    d.line([S(230), S(450), S(230), S(850)], fill=(150, 156, 176), width=iw(6)); d.line([S(40), S(650), S(420), S(650)], fill=(150, 156, 176), width=iw(6))
    rng = random.Random(56)
    for k_ in range(9):
        bx = 52 + k_ * 40; bh = rng.randint(80, 220)
        d.rectangle([S(bx), S(842 - bh), S(bx + 34), S(842)], fill=(24, 30, 66))
        for wy in range(0, bh - 20, 26):
            if rng.random() < 0.55: d.rectangle([S(bx + 7), S(842 - bh + 10 + wy), S(bx + 17), S(842 - bh + 22 + wy)], fill=(255, 214, 110))
    E(d, 330, 520, 26, 26, fill=(246, 244, 220))
    glow = Image.new('RGBA', img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    E(gd, 595, 1160, 520, 400, fill=(120, 190, 255, 80))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(S(70))))
    return img

def desk(img):
    d = ImageDraw.Draw(img)
    d.rectangle([0, S(1395), S(W), S(H)], fill=(104, 72, 48))
    d.rectangle([0, S(1395), S(W), S(1438)], fill=(150, 108, 72))
    d.line([0, S(1440), S(W), S(1440)], fill=(60, 40, 26), width=iw(6))
    for yy in (1540, 1660, 1780, 1890): d.line([0, S(yy), S(W), S(yy)], fill=(88, 60, 40), width=iw(3))

def bowl(img, t):
    d = ImageDraw.Draw(img)
    x, y = 150, 1388
    poly(d, [(x - 80, y - 40), (x + 80, y - 40), (x + 56, y + 12), (x - 56, y + 12)], fill=(236, 240, 248), outline=(70, 80, 110), width=iw(4))
    E(d, x, y - 40, 80, 16, fill=(250, 244, 220), outline=(70, 80, 110), width=3)
    for k_ in range(9): E(d, x - 56 + k_ * 14, y - 42 + (k_ % 2) * 4, 8, 6, fill=(226, 170, 80), outline=(130, 90, 30), width=2)

def spoon(d, p, loaded=True):
    capsule(d, (p[0] - 6, p[1] - 8), (p[0] + 56, p[1] - 86), 12, (206, 210, 222), (90, 94, 110), 3)
    E(d, p[0] + 62, p[1] - 96, 22, 14, fill=(206, 210, 222), outline=(90, 94, 110), width=3)
    if loaded: E(d, p[0] + 62, p[1] - 102, 14, 7, fill=(226, 170, 80))

def note(img, pos, ang=8.0, glow=0.0):
    lay = Image.new('RGBA', (S(260), S(170)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if glow > 0:
        E(d, 130, 85, 118, 70, fill=(255, 230, 90, int(130 * glow)))
        lay = lay.filter(ImageFilter.GaussianBlur(S(14))); d = ImageDraw.Draw(lay)
    d.rectangle([S(30), S(30), S(230), S(140)], fill=(255, 228, 92), outline=(150, 120, 20), width=iw(4))
    d.rectangle([S(98), S(16), S(162), S(44)], fill=(238, 238, 228), outline=(150, 150, 140), width=iw(2))
    f = font(S(31), 800)
    d.text((S(130), S(92)), PW, font=f, fill=(30, 30, 52), anchor='mm')
    lay = lay.rotate(ang, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(lay, dest=(int(S(pos[0]) - lay.width / 2), int(S(pos[1]) - lay.height / 2)))

def screen_state(t):
    st = story_t(t)
    ticks = (st >= CHK1, st >= CHK2, st >= CHK3, st >= CHK4)
    rule4 = st >= L['0b'] + 0.8 * D[0]
    ramp0, ramp1 = L[2] + 0.5, CHK4 - 0.05
    if st < ramp0: dots = int((st * 8) % 6)                       # trying and deleting
    else: dots = int(clamp((st - ramp0) / (ramp1 - ramp0)) * 12)
    if st >= ramp1: dots = 12
    strength = 0.12 + 0.30 * dots / 12.0
    if st >= L[4] + 0.15: strength = lerp(0.42, 1.0, clamp((st - (L[4] + 0.15)) / max(0.3, GOLDT - (L[4] + 0.15))))
    chat = ease_out(clamp((t - (L[4] - 0.35)) / 0.30)) if t >= L[4] - 0.35 else 0.0
    return dict(ticks=ticks, rule4=rule4, dots=dots, strength=strength, chat=chat, err=t >= BREAK, reveal=t >= BREAK + 0.15,
                btn=(L[5] <= t), talk=voice_v(t, 'sh') > 0.1, t=t)

def draw_screen(img, sc, frame):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = SCR
    d.rectangle([S(x0), S(y0), S(x1), S(y1)], fill=(244, 247, 252))
    d.rectangle([S(x0), S(y0), S(x1), S(y0 + 40)], fill=BLUE)
    d.text((S((x0 + x1) / 2 - 40), S(y0 + 21)), 'הבנק שלי · סיסמה חדשה', font=font(S(25), 900), fill=WHITE, anchor='mm')
    # the password field (right-aligned dots, RTL)
    d.rounded_rectangle([S(x0 + 16), S(y0 + 54), S(x1 - 16), S(y0 + 104)], radius=S(10), fill=WHITE,
                        outline=(214, 44, 52) if sc['err'] else (90, 100, 130), width=iw(4))
    if sc['reveal']:
        d.text((S(x1 - 30), S(y0 + 80)), PW, font=font(S(34), 800), fill=(30, 30, 52), anchor='rm')
    else:
        for k_ in range(sc['dots']): E(d, x1 - 38 - k_ * 30, y0 + 79, 9, 9, fill=(30, 36, 60))
        if int(sc['t'] * 3) % 2 == 0 and sc['dots'] < 12: d.line([S(x1 - 38 - sc['dots'] * 30 + 14), S(y0 + 64), S(x1 - 38 - sc['dots'] * 30 + 14), S(y0 + 94)], fill=(30, 36, 60), width=iw(3))
    # the rules (right column)
    labs = ['אות גדולה', 'מספר', 'סימן מיוחד', '12 תווים לפחות']
    n = 4 if sc['rule4'] else 3
    for k_ in range(n):
        yy = y0 + 142 + k_ * 38; ok = sc['ticks'][k_]
        E(d, x1 - 30, yy, 13, 13, fill=GREEN if ok else RED)
        if ok: d.line([S(x1 - 37), S(yy), S(x1 - 31), S(yy + 7), S(x1 - 22), S(yy - 7)], fill=WHITE, width=iw(4))
        else:
            d.line([S(x1 - 36), S(yy - 6), S(x1 - 24), S(yy + 6)], fill=WHITE, width=iw(4)); d.line([S(x1 - 36), S(yy + 6), S(x1 - 24), S(yy - 6)], fill=WHITE, width=iw(4))
        d.text((S(x1 - 52), S(yy)), labs[k_], font=font(S(25), 800), fill=(30, 40, 60), anchor='rm')
    # the right-hand slot of the left column: the button or the support chat
    bx0, by0, bx1, by1 = x0 + 16, y0 + 128, x0 + 236, y0 + 280
    if sc['chat'] > 0.02:
        w_ = (bx1 - bx0) * sc['chat']
        d.rounded_rectangle([S(bx1 - w_), S(by0), S(bx1), S(by1)], radius=S(12), fill=WHITE, outline=(90, 100, 130), width=iw(4))
        if sc['chat'] > 0.7:
            st_ = SH.base(); st_.update(mouth='talk' if sc['talk'] else 'lazy', lid=0.55, look=(-8, 6), snack=False)
            lay = SH.draw(st_, frame).crop((S(110), S(90), S(590), S(560)))
            av = S(84); lay = lay.resize((av, int(lay.height * av / lay.width)), Image.LANCZOS).crop((0, 0, av, av)).convert('RGBA')
            bgc = Image.new('RGBA', (av, av), (236, 224, 190, 255)); bgc.alpha_composite(lay)
            m_ = Image.new('L', (av, av), 0); ImageDraw.Draw(m_).ellipse([0, 0, av - 1, av - 1], fill=255); bgc.putalpha(m_)
            img.alpha_composite(bgc, dest=(int(S((bx0 + bx1) / 2)) - av // 2, int(S(by0 + 10))))
            d = ImageDraw.Draw(img)
            d.ellipse([S((bx0 + bx1) / 2) - av // 2, S(by0 + 10), S((bx0 + bx1) / 2) + av // 2, S(by0 + 10) + av], outline=(90, 100, 130), width=iw(4))
            d.text((S((bx0 + bx1) / 2), S(by0 + 106)), 'שרית · תמיכה', font=font(S(22), 800), fill=(60, 70, 100), anchor='mm')
            if not sc['err']:
                if sc['strength'] >= 0.99: d.text((S((bx0 + bx1) / 2), S(by0 + 134)), 'חזקה מאוד ✓', font=font(S(21), 900), fill=(30, 130, 60), anchor='mm')
                else:
                    for k_ in range(3): E(d, (bx0 + bx1) / 2 - 22 + k_ * 22, by0 + 134 + 3 * math.sin(sc['t'] * 14 + k_), 5, 5, fill=(120, 130, 160))
    else:
        d.rounded_rectangle([S(bx0 + 20), S(by0 + 30), S(bx1 - 20), S(by0 + 90)], radius=S(12), fill=(40, 110, 220) if sc['btn'] else (190, 196, 210), outline=(30, 60, 130), width=iw(3))
        d.text((S((bx0 + bx1) / 2), S(by0 + 60)), 'אישור', font=font(S(30), 900), fill=WHITE, anchor='mm')
    # the strength bar
    d.text((S(x1 - 16), S(y0 + 303)), 'חוזק', font=font(S(22), 800), fill=(60, 70, 100), anchor='rm')
    d.rounded_rectangle([S(x0 + 16), S(y0 + 292), S(x1 - 84), S(y0 + 316)], radius=S(12), fill=(214, 218, 230))
    sv = clamp(sc['strength']); col = (lerpc((214, 44, 52), (250, 170, 40), sv / 0.5) if sv < 0.5 else lerpc((250, 170, 40), (40, 170, 80), (sv - 0.5) / 0.5))
    if sv > 0.02: d.rounded_rectangle([S(x1 - 84 - (x1 - 84 - x0 - 16) * sv), S(y0 + 292), S(x1 - 84), S(y0 + 316)], radius=S(12), fill=col)
    if sc['err']:                                           # THE BREAK: the red line, next to the note
        d.rounded_rectangle([S(x0 + 12), S(y0 + 112), S(x1 - 12), S(y0 + 172)], radius=S(10), fill=(214, 44, 52), outline=(120, 20, 28), width=iw(4))
        d.text((S(x1 - 28), S(y0 + 142)), 'השתמשת בה בעבר', font=font(S(40), 900), fill=WHITE, anchor='rm')

def laptop(img, sc, frame):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = SCR
    poly(d, [(x0 - 60, 1335), (x1 + 60, 1335), (x1 + 100, 1408), (x0 - 100, 1408)], fill=(176, 182, 196), outline=(60, 64, 78), width=iw(5))
    for r_ in range(3):
        for c_ in range(15): d.rounded_rectangle([S(x0 - 42 + c_ * 41 + r_ * 4), S(1346 + r_ * 18), S(x0 - 8 + c_ * 41 + r_ * 4), S(1359 + r_ * 18)], radius=S(3), fill=(214, 218, 228), outline=(110, 114, 130), width=iw(1))
    d.rounded_rectangle([S(x0 - 20), S(y0 - 20), S(x1 + 20), S(y1 + 20)], radius=S(18), fill=(30, 32, 40), outline=(70, 74, 88), width=iw(5))
    draw_screen(img, sc, frame)
    if sc['err']: img.alpha_composite(Image.new('RGBA', img.size, (0, 0, 0, 0)))

def ginger_body(img, x, y, st, i, f=0.82):
    s = f / 0.62
    d = ImageDraw.Draw(img)
    E(d, x, y, 150 * s, 190 * s, fill=GINGER['FUR'], outline=GINGER['OUT'], width=6)
    E(d, x, y + 30 * s, 72 * s, 124 * s, fill=GINGER['CREAM'])
    head(img, st, i, x, y - 290 * s, f, 0.0)

def arms_back(img, x, y, f, pose, t):
    s = f / 0.62
    d = ImageDraw.Draw(img)
    sh_r = (x + 110 * s, y - 70 * s); sh_l = (x - 110 * s, y - 70 * s)
    if pose == 'back':
        rp = (x + 250 * s, y - 300 * s); lp = (x - 250 * s, y - 300 * s)
        capsule(d, sh_r, rp, 34 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, rp, GINGER, 0, 0.6 * s)
        capsule(d, sh_l, lp, 34 * s, GINGER['FUR'], GINGER['OUT'], 4); paw(d, lp, GINGER, 0, 0.6 * s)
    else:                                                       # arms hide behind the laptop; the paws are drawn on the keys afterwards
        capsule(d, sh_r, KEY_R, 34 * s, GINGER['FUR'], GINGER['OUT'], 4)
        capsule(d, sh_l, KEY_L, 34 * s, GINGER['FUR'], GINGER['OUT'], 4)

def paws_front(img, pose, t):
    if pose == 'back': return
    d = ImageDraw.Draw(img); s = GF / 0.62
    if pose == 'frozen': wl = wr = 0.0
    else: wl = 10 * math.sin(t * 22); wr = 10 * math.sin(t * 22 + 2.2)
    paw(d, (KEY_L[0], KEY_L[1] + wl), GINGER, 0, 0.6 * s); paw(d, (KEY_R[0], KEY_R[1] + wr), GINGER, 0, 0.6 * s)

def shoko_stand(img, x, y, st, i, f=0.66, spoon_on=True, eat=0.0):
    s = f / 0.62
    d = ImageDraw.Draw(img)
    for sx in (-1, 1):
        capsule(d, (x + sx * 55 * s, y + 140 * s), (x + sx * 70 * s, y + 330 * s), 56 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
        E(d, x + sx * 70 * s - 10 * s, y + 340 * s, 56 * s, 26 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=4)
    E(d, x, y, 140 * s, 170 * s, fill=SHOKO['FUR'], outline=SHOKO['OUT'], width=6)
    E(d, x, y + 20 * s, 66 * s, 110 * s, fill=SHOKO['CREAM'])
    capsule(d, (x - 90 * s, y - 60 * s), (x - 130 * s, y + 80 * s), 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4); paw(d, (x - 130 * s, y + 80 * s), SHOKO, 0, 0.6 * s)
    hp = (x + 40 * s, y - 20 * s - 18 * eat)
    capsule(d, (x + 90 * s, y - 60 * s), hp, 48 * s, SHOKO['FUR'], SHOKO['OUT'], 4)
    if spoon_on: spoon(d, hp, loaded=eat < 0.5)
    paw(d, hp, SHOKO, 0, 0.6 * s)
    head(img, st, i, x, y - 255 * s, f, 0.0, SHOKO)

ROOM = None
def note_pos(t):
    """the note rides the bezel until Shoko peels it off (the tag), then flies to his paw"""
    if t < TAG + 0.15: return NOTE_C, 8.0
    u = ease_io(clamp((t - TAG - 0.15) / 0.45))
    hx, hy = SPOON_HP[0] + 10, SPOON_HP[1] - 40
    return (lerp(NOTE_C[0], hx, u), lerp(NOTE_C[1], hy, u) - 90 * math.sin(math.pi * u)), lerp(8.0, -14.0, u)

def base_scene(t, i, pose, frame_i=None, noteglow=0.0):
    img = ROOM.copy()
    sc = screen_state(t)
    gst = ginger_state(t)
    ginger_body(img, GX, GY, gst, i, GF)
    arms_back(img, GX, GY, GF, pose, t)
    eat = 0.5 + 0.5 * math.sin(t * 5) if (t < TAG and L[2] - 0.6 > t > 0.6) else (0.0 if t < TAG else 0.0)
    shoko_stand(img, SHX, SHY, shoko_state(t), i, SHF, spoon_on=(t < TAG + 0.35), eat=eat)
    desk(img)
    bowl(img, t)
    laptop(img, sc, int(t * 14))
    pos, ang = note_pos(t)
    note(img, pos, ang, noteglow)
    paws_front(img, pose, t)
    return img

def scene(t, i):
    name = shot(t)[0]
    if t < COLD_END:
        img = base_scene(t, i, 'type')
    elif name in ('rewind', 'rules', 'rules_b', 'shoko', 'type', 'sharit'):
        img = base_scene(t, i, 'type')
    elif name == 'screen':
        img = base_scene(t, i, 'type')
    elif name == 'peak':
        img = base_scene(t, i, 'back' if t < HOLD[0] else 'frozen')
    else:                                                       # break / tag
        u = t - BREAK
        img = base_scene(t, i, 'frozen', noteglow=clamp((u - 0.6) / 0.4) if t < TAG else 0.0)
    for c_ in (CHK1, CHK2, CHK3, CHK4):
        if c_ <= t < c_ + 0.5:
            E18.burst(img, (595, 1160), t - c_, (120, 255, 160), 150, 10, 0.4)
    if GOLDT <= t < GOLDT + 0.5: E18.burst(img, (595, 1160), t - GOLDT, (255, 220, 120), 190, 12, 0.45)
    if GOLDT <= t < BREAK:
        E18.confetti(img, t - GOLDT + 0.3)
    return img

# ------------------------------------------------------------------ overlays
CHIP_Y = 230
CHIPS = [('אות גדולה', 820, CHK1), ('מספר', 540, CHK2), ('סימן', 260, CHK3)]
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
    d.text((430, 100), "סיסמה ישנה", font=font(96, 900), fill=(220, 30, 40, 235), anchor='mm')
    lay = lay.rotate(-8, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.LANCZOS)
    m.paste_center(frame, lay, W / 2, 440)

CLOCK_LABEL = ['החשבון ננעל', 'בעוד']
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
    if name == 'cold': z, cx, cy = 1.30 + 0.05 * pu, 650, 1150          # over the shoulder on the screen, the paws, the note on the bezel
    elif name == 'rules': z, cx, cy = 1.30 + 0.03 * pu, 640, 1160
    elif name == 'rules_b': z, cx, cy = 1.45 + 0.04 * pu, 650, 1150
    elif name == 'shoko': z, cx, cy = 1.55, 230, 1250
    elif name == 'type': z, cx, cy = 1.50, 600, 1200
    elif name == 'sharit': z, cx, cy = 1.75 + 0.05 * pu, 590, 1190
    elif name == 'screen': z, cx, cy = 1.60, 595, 1190
    elif name == 'peak': z, cx, cy = 1.45 + 0.10 * min(pu, 2.0), 600, 1180
    elif name == 'break':
        k = ease_io(clamp(pu / 0.40))
        z, cx, cy = lerp(1.80, 2.30, k), lerp(640, 835, k), lerp(1160, 1085, k)
    elif name == 'tag':
        k = ease_io(clamp(pu / 0.75)); z, cx, cy = lerp(2.0, 1.22, k), lerp(760, 520, k), lerp(1100, 1200, k)
    elif name == 'rewind': z, cx, cy = 1.30, 600 + 30 * math.sin(t * 90), 1180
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
    rng = np.random.default_rng(56)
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
    err(0.12)                                                                       # frame 0: the red rule buzz
    for t_ in (L[1], L[3], L[4], L[5]): whoosh(t_ + 0.05, 0.07, 0.22)
    for k in range(int((L[3] - T0) * 7)): click(T0 + 0.1 + k * 0.14, 0.05 + 0.02 * ((k * 7) % 3))   # the keys, all the way
    for k in range(14): click(L[2] + 0.5 + k * ((CHK4 - L[2] - 0.6) / 14), 0.07)                    # typing the 12 characters
    for t_ in (CHK1, CHK2, CHK3): check(t_, 0.15)
    check(CHK4, 0.16)
    sl = 0.35; add(sfx, m.bandpass(nz(sl), 300, 3500) * np.sin(np.pi * tt_(sl) / sl) * 0.9, L[4] - 0.35, 0.08)   # the chat window opens
    for k in range(3): beep(L[4] - 0.2 + k * 0.1, 900 + 150 * k, 0.05)
    check(GOLDT, 0.2, True); add(sfx, thud(0.6), GOLDT - 0.02)
    hl = BREAK - HOLD[0] + 0.1; add(sfx, np.sin(2 * np.pi * 110 * tt_(hl)) * np.minimum(1, tt_(hl) / 0.3), HOLD[0] - 0.1, 0.05)
    heartbeat(HOLD[0] + 0.02); heartbeat(HOLD[0] + 0.24, 0.5)
    # the break: the error buzz, the descending jingle, then the paper peeling off the bezel
    err(BREAK + 0.02, 0.12)
    for k, f in enumerate((880, 740, 600, 440)): add(sfx, m.tone(f, 0.22, harm=((1, 1), (2, 0.3)), decay=7), BREAK + 0.34 + k * 0.12, 0.12)
    add(sfx, thud(0.45), BREAK + 0.02)
    add(sfx, m.tone(130, 0.5, harm=((1, 1), (2, 0.6), (3, 0.4)), decay=3), BREAK + 0.02, 0.09)
    add(sfx, m.bandpass(nz(0.5), 2500, 7000) * np.sin(np.pi * tt_(0.5) / 0.5) * 0.7, TAG + 0.15, 0.06)   # the sticky note peels off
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
        sheet.save(os.path.join(OUTDIR, os.environ.get('SHEET', 'ep56_contact.png'))); print('ok'); return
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

