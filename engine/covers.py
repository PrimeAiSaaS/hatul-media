#!/usr/bin/env python3
"""Reel covers (1080x1920) per episode: a key frame + episode badge + title, inside the 3:4 grid-safe area."""
import os, sys, subprocess
from PIL import Image, ImageDraw, ImageFilter
import make_video as m

OUT = os.path.join(m.OUTDIR, 'covers'); os.makedirs(OUT, exist_ok=True)
BRAND = (255, 204, 64)
EPISODES = [
    ('ep55_item_norm.mp4', 12.4, 55, 'פריט לא מזוהה'),   # the peak hold: elbow on the scale, the paid screen (no subtitle from 17.65)
    ('ep54_hazer_norm.mp4', 18.7, 54, 'החזר המס נמחק בחצות'),   # the peak hold: paw on שלח, the spinner, 00:01  # file, frame time (no on-screen caption there), episode number, title
    ('cat_on_hold.mp4', 9.8, 1, 'ביטוח לאומי'),
    ('ep2_bank_sms.mp4', 9.8, 2, 'קוד ה-SMS'),
    ('ep3_branch.mp4', 8.8, 3, 'הסניף'),
    ('ep4_fax.mp4', 9.7, 4, 'הפקס'),
    ('ep5_finale.mp4', 6.2, 5, 'סוף עונה'),
    ('ep6_voter.mp4', 7.0, 6, 'ההודעה לבוחר'),
    ('ep7_payment.mp4', 5.3, 7, 'הקצבה של ה-12'),
    ('ep8_arnona.mp4', 9.05, 8, 'ארנונה'),
    ('ep9_address.mp4', 4.3, 9, 'שינוי כתובת'),
    ('ep10_election.mp4', 9.7, 10, 'יום הבחירות'),
    ('arc1_pilot.mp4', 11.0, 'arc1', 'אתם מחליטים'),   # arc episodes: n = doc key, badge 'החלטה N'
    ('ep11_outage.mp4', 3.3, 11, 'תקלה אזורית'),
    ('ep12_sms.mp4', 6.3, 12, 'קוד ה-SMS'),
    ('ep13.mp4', 8.23, 13, 'משרד הפנים בלי תור'),
    ('ep14_80s.mp4', 5.2, 14, 'ביטוח לאומי, שנות ה-80'),
    ('ep15_norm.mp4', 7.12, 15, 'הטכנאי מגיע'),
    ('arc2_final.mp4', 9.0, 'arc2', 'ספח לקלפי?'),
    ('ep16_norm.mp4', 3.3, 16, 'טסט לרכב'),
    ('ep17_norm.mp4', 9.15, 17, 'ביטוח רכב'),
    ('ep18_v2_norm.mp4', 3.65, 18, 'דוח חניה'),   # v2 (§P, 28.10): two-shot, the stamp in the air, no caption
    ('ep19.mp4', 6.4, 19, 'התמונה לרישיון'),   # two-shot before the punchline (no caption there)   # built from ep18.draw_frame(210) with CAPTIONS=[] (every cat frame has a caption)
    # ('ep20_v2_norm.mp4', 11.0, 20, 'הגרר'),  # replaced 1.11 by v8   # v2 (§P, 29.10): peak in the car, eyes closed, the clock at 15:59 (no caption 9.8–)
    ('ep20_v8_norm.mp4', 11.0, 20, 'הגרר'),   # v8 (6ג, 1.11): CROWDCAR probe, same story
    ('ep21_v2_norm.mp4', 10.95, 21, 'החשבון הוקפא'),   # v2 (§P, 30.10): peak, card over the terminal (no caption 10.65–)
    # ('ep22_leak_v2_norm.mp4', 11.4, 22, 'הפרטים דלפו'),   # v2 silent, replaced 14.11 by the voiced v3
    ('ep22_leak_v3_norm.mp4', 20.75, 22, 'הפרטים דלפו'),   # v3 VOICED (14.11): the peak hold, eyes closed, bag on the counter (no subtitle 20.52–21.17)
    ('ep34_ptor_v2_norm.mp4', 17.55, 34, 'הפטור של 75 דולר'),   # v2 VOICED (18.11, Gabi's pronunciation picks): the peak hold
    # ('ep34_ptor_norm.mp4', ...)   # §P voiced peak: eyes closed, paw over לתשלום, $74.99 (no subtitle)   # v2 (R8 5.11): new frame 0, same story
    ('ep23_sms_v3_norm.mp4', 11.5, 23, 'קוד ה-SMS'),   # v3 (R8 5.11): new frame 0, same story
    # ('ep24_human_v2_norm.mp4', 11.2, 24, 'נציג אנושי'),  # v2 silent, replaced 10.11 by the voiced v3
    ('ep24_v3_norm.mp4', 24.0, 24, 'נציג אנושי'),   # v3 VOICED (10.11): the peak, he inhales, Sharit on the call screen (no subtitle 23.73–24.37)
    ('ep26_norm.mp4', 28.45, 26, 'דרכון תוך 3 ימים'),
    ('ep28_norm.mp4', 17.9, 28, 'ארנונה 2027'),
    ('ep27_singles_v2_norm.mp4', 18.25, 27, 'יום הרווקים'),   # v2 (R8 6.11): new frame 0, same story
    # ('ep29_norm.mp4', 6.8, 29, 'הקצבה נופלת בשבת'),  # v1 silent, replaced 7.11 by the voiced v2
    ('ep29_v3_norm.mp4', 23.5, 29, 'הקצבה נופלת בשבת'),   # v3 VOICED (10.11, Gabi's 9.11 picks 2904-2906): the peak (no subtitle 23.37–24.18)
    # ('ep29_v2_norm.mp4', 22.8, 29, 'הקצבה נופלת בשבת'),   # v2 VOICED (7.11): the peak, paw over "אשר" (no subtitle 22.57–23.38)   # §P: two-shot, the orange paw print on the form, the stamp in the air (no caption 5.55–7.0)
    # ('ep31_club_v2_norm.mp4', 9.1, 31, 'הוראות קבע'),  # v2 silent, replaced 7.11 by the voiced v3
    ('ep31_v4_norm.mp4', 21.3, 31, 'הוראות קבע'),   # v4 VOICED (10.11, Gabi's 9.11 pick 3103 'וארנונה... עברה!')
    # ('ep31_club_v3_norm.mp4', 21.3, 31, 'הוראות קבע'),   # v3 VOICED (7.11): the peak, scissors open around the old card (no subtitle 20.2–21.9)   # §P: the old card held up, scissors coming in (no caption 8.65–9.9)
    ('ep30_v3_norm.mp4', 27.0, 30, 'מענק "אוטומטי"'),   # v3 VOICED (10.11, Gabi's pick 3006): the peak hush (no subtitle 26.78–27.28)
    # ('ep30_norm.mp4', 27.1, 30, 'מענק "אוטומטי"'),   # §P voiced peak: eyes closed, the approval letter raised, the hush (no subtitle 26.96–27.26)
    ('ep32_v6_norm.mp4', 16.8, 32, 'מספר אחת בדואר'),   # v6 VOICED (10.11, Gabi's pick 3202): the peak hold (no subtitle 16.51–17.06)
    # ('ep32_v5_norm.mp4', 17.0, 32, 'מספר אחת בדואר'),   # §P voiced peak: eyes closed, ticket "1" by his cheek, clock 10:30:59 (no subtitle 16.85–17.2)
    ('ep33_kitsba_v2_norm.mp4', 13.2, 33, 'הקצבה נכנסה'),   # §P voiced peak: hugging the basket, eyes closed (no subtitle 13.05–13.4)
    ('ep38_hachzara_v2_norm.mp4', 17.28, 38, 'החזרה'),   # v2 VOICED (18.11, Gabi's pronunciation picks): the peak hold
    # ('ep38_hachzara_norm.mp4', ...)   # §P voiced peak: leaning back, eyes closed, the stamped form (no subtitle 17.46–17.89)
    ('ep37_isuf_v2_norm.mp4', 18.22, 37, 'נקודת איסוף'),   # v2 VOICED (18.11, Gabi's pronunciation picks): the peak hold
    # ('ep37_isuf_norm.mp4', ...)   # §P voiced peak: the box hugged, eyes closed (no subtitle 18.56–19.03)
    ('ep36_mishloach_v2_norm.mp4', 18.2, 36, 'המשלוח בדרך'),   # v2 VOICED (18.11, Gabi's pronunciation picks): the peak hold
    # ('ep36_mishloach_norm.mp4', ...)   # §P voiced peak: paw on the door handle, eyes closed, the hush (no subtitle 17.9–18.4)
    ('ep35_hatzot_v2_norm.mp4', 20.25, 35, 'חצות של בלאק פריידיי'),   # v2 VOICED (18.11, Gabi's pronunciation picks): the peak hold
    # ('ep35_hatzot_norm.mp4', ...)   # §P voiced peak: eyes closed, paw over לתשלום, the LED clock 23:59:59 (no subtitle 20.76–21.29)
    ('ep48_nura_norm.mp4', 17.6, 48, 'על הנורה'),   # Series 2 ep5 finale, §P voiced peak hold: under the canopy, both cheering, the fuel cluster on the dash (no subtitle 17.42–17.74)
    ('ep47_test_norm.mp4', 16.75, 47, 'טסט'),   # Series 2 ep4, §P voiced peak hold: Sharit's stamp up, the ginger's eyes sliding to the door (no subtitle 16.64–16.91)
    ('ep46_yarok_norm.mp4', 20.85, 46, 'ירוק'),   # Series 2 ep3, §P voiced peak: 00:02, the ginger rigid at the wheel, the truck behind in the rear window (no subtitle 20.69–21.09)
    ('ep45_prika_norm.mp4', 19.8, 45, 'פריקה וטעינה'),   # Series 2 ep2, §P voiced peak: the lights down, the ginger relaxed with the giant bucket, Shoko goofy (no subtitle 19.59–20.07)
    ('ep44_smola_v5_norm.mp4', 22.2, 44, 'שמאלה. עכשיו.'),   # v5 (1.12, Gabi's Telegram note 30.11 18:04: one interior angle, green before the turn, no stop, the bike passenger turns and claps): same peak hold
    # ('ep44_smola_v4_norm.mp4', 22.2, 44, 'שמאלה. עכשיו.'),   # v4 (30.11, Gabi's Telegram note: the left light red→amber, first off on green, the rider overtakes clapping): same peak hold
    # ('ep44_smola_v3_norm.mp4', 22.2, 44, 'שמאלה. עכשיו.'),   # v3 (28.11, Gabi's note: all from inside, the nav between them): the peak hold, eyes closed, 'במסלול' (no subtitle 21.94–22.46)
    # ('ep44_smola_v2_norm.mp4', 22.2, 44, 'שמאלה. עכשיו.'),   # v2 (27.11, Gabi's note: the drift): the peak hold, through (no subtitle 21.94–22.46)
    # ('ep44_smola_norm.mp4', 20.3, 44, 'שמאלה. עכשיו.'),   # Series 2 ep1, §P voiced peak: through, the ginger's eyes squeezed, Shoko smug (no subtitle 20.01–20.53)
    ('ep41_mail_norm.mp4', 18.2, 41, 'המייל נפל'),   # §P voiced peak: the mail app spinner, breath held (no subtitle 17.94–18.52)
    ('ep43_april_v3_norm.mp4', 19.0, 43, 'תור אונליין: אפריל'),   # v3 (23.11, rebuild_polish): blurred top band under the hook, chips clear of the board; same peak
    # ('ep43_april_v2_norm.mp4', 19.0, 43, 'תור אונליין: אפריל'),   # v2 (22.11, rebuild_clock): + the real-seconds clock, same peak
    # ('ep43_april_norm.mp4', 19.0, 43, 'תור אונליין: אפריל'),   # §P voiced peak: booked, the phone hugged to his cheek, eyes closed (no subtitle 18.75–19.25)
    ('ep42_hashmal_v3_norm.mp4', 15.95, 42, 'הפסקת חשמל'),   # v3 (23.11, rebuild_polish): the ice cream cup + scoops + spoon, melting with the clock
    # ('ep42_hashmal_v2_norm.mp4', 15.95, 42, 'הפסקת חשמל'),   # v2 (22.11, rebuild_clock): + the real-seconds clock, same peak
    # ('ep42_hashmal_norm.mp4', 15.4, 42, 'הפסקת חשמל'),   # §P voiced peak: the blackout, phone at his cheek, eyes closed (no subtitle 15.15–15.65)
    ('ep40_rofe_v2_norm.mp4', 19.4, 40, 'תור לרופא: עוד 8 חודשים'),   # v2 (23.11, rebuild_polish): the LED clock fully in frame
    # ('ep40_rofe_norm.mp4', 19.4, 40, 'תור לרופא: עוד 8 חודשים'),   # §P voiced peak: night, asleep hugging the phone, alarm 06:00 (no subtitle 18.81–19.66)
    ('ep39_hakalata_norm.mp4', 23.55, 39, 'השיחה מוקלטת'),   # §P voiced peak: eyes closed, the player by his face, the hush (no subtitle 23.31–23.74)
    ('ep25_norm.mp4', 29.1, 25, 'סגירת חשבון'),   # §P voiced peak: at the door, eyes closed, sunlight (no subtitle 28.96–29.26)   # §P voiced peak: flaps open, golden light, the hush (frame drawn without the subtitle: ep27.draw_frame with SUB_TIMES=[])   # §P voiced peak: the stamp raised, clock 12:59, the last chip pulsing (no subtitle 17.87–17.95)   # §P voiced peak: eyes closed, passport + pass raised, the hush (no subtitle 28.37–28.67)   # §P peak: Sharit on the call screen, he inhales (no caption 9.6–)   # §P peak: paw over "כניסה", 23:59:57 (no caption 11.05–)   # §P peak: eyes closed, the bag with the code on the counter (no caption 11.15–12.0)   # two-shot before "וואלה." (no caption 7.8–8.15)   # Eilat, the new notice just slapped on (no caption 10.3–11.2)
]

def grab(mp4, t):
    png = os.path.join(OUT, f'_frame_{os.path.basename(mp4)}.png')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', os.path.join(m.OUTDIR, mp4), '-frames:v', '1', png], check=True)
    return Image.open(png).convert('RGBA')

def shade(img):
    """darken the top band so the title pops, keep the cat bright"""
    W, H = img.size
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for y in range(0, 760, 4):
        a = int(150 * (1 - y / 760) ** 1.4)
        d.rectangle([0, y, W, y + 4], fill=(10, 10, 14, a))
    img.alpha_composite(ov)

def cover(mp4, t, n, title):
    img = grab(mp4, t); shade(img); d = ImageDraw.Draw(img)
    W = img.width
    # title plate (solid, so the busy set behind never fights the text)
    size = 138
    while d.textlength(title, font=m.font(size, 900)) > W - 220: size -= 4
    tw = int(d.textlength(title, font=m.font(size, 900))) + 110
    d.rounded_rectangle([W / 2 - tw / 2, 400, W / 2 + tw / 2, 590], radius=36, fill=(16, 16, 20))
    d.text((W / 2, 498), title, font=m.font(size, 900), fill=(255, 255, 255), anchor='mm')
    # episode badge, overlapping the plate's top edge
    bf = m.font(54, 900); label = f'החלטה {str(n)[3:]}' if str(n).startswith('arc') else f'פרק {n}'
    bw = int(d.textlength(label, font=bf)) + 70
    d.rounded_rectangle([W / 2 - bw / 2, 340, W / 2 + bw / 2, 430], radius=45, fill=BRAND, outline=(16, 16, 20), width=6)
    d.text((W / 2, 385), label, font=bf, fill=(20, 18, 14), anchor='mm')
    # series name at the bottom of the safe area
    sf = m.font(52, 800); s = 'חתול בהמתנה'
    sw = int(d.textlength(s, font=sf)) + 60
    d.rounded_rectangle([W / 2 - sw / 2, 1548, W / 2 + sw / 2, 1626], radius=39, fill=(10, 10, 14, 230))
    d.text((W / 2, 1587), s, font=sf, fill=BRAND, anchor='mm')
    path = os.path.join(OUT, f'cover_{n}.png' if str(n).startswith('arc') else f'cover_ep{n}.png')
    img.convert('RGB').save(path, optimize=True)
    return path

def grid_preview(paths):
    """how the covers sit in the profile grid (3:4 crop of the 9:16 frame)"""
    tw, th = 300, 400
    sheet = Image.new('RGB', (tw * 3 + 8, th), (255, 255, 255))
    for k, p in enumerate(paths):
        im = Image.open(p); cw, ch = 1080, 1440
        im = im.crop((0, (1920 - ch) // 2, cw, (1920 + ch) // 2)).resize((tw, th), Image.LANCZOS)
        sheet.paste(im, (k * (tw + 4), 0))
    p = os.path.join(OUT, 'grid_preview.png'); sheet.save(p); return p

if __name__ == '__main__':
    only = sys.argv[1:]
    ps = [cover(*e) for e in EPISODES if not only or str(e[2]) in only]
    for p in ps: print(p)
    print(grid_preview(ps[::-1]))
    for f in os.listdir(OUT):
        if f.startswith('_frame_'): os.remove(os.path.join(OUT, f))
