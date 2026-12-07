#!/usr/bin/env python3
"""story_timing.py — רצון, מכשול ושבירה בשניות אמיתיות (§P, §R1), לא בעין.

קלט: JSON עם הזמנים של הפרק כפי שנבנה (מהמצב `times` של engine/epN.py, או ממה שהסוכן חישב בבנייה):
  {"dur": 22.6,               # אורך הפרק
   "want_on_screen": 0.4,     # מתי הרצון (טקסט/מד/פעולה) על המסך
   "wins": [6.1, 9.8, 13.2],  # הניצחונות של הטיפוס (✓)
   "beats": [0.0, 1.2, ...],  # כל ביט חדש: שורה, חיתוך, צ'יפ, תפנית
   "plant": [0.3, 11.0],      # מתי השתילה נראית
   "peak": 18.9,              # תחילת השיא המוחזק
   "break": 20.4}             # רגע השבירה

שימוש: python3 tools/story_timing.py beats.json [--out result.json]
יוצא עם קוד 1 אם יש כשל. ההרצה נכתבת במסמך הפרק כ-story_timing.
"""
import json, sys

RULES = [
    ("want_by_1s", "הרצון על המסך עד שנייה 1 (§P1)"),
    ("first_win_by_5s", "ניצחון ראשון עד שנייה 5 (§R1, analysis: הצופה החציוני עוזב ב-5.5 ש׳)"),
    ("beat_every_1_5s_2_to_9", "ביט חדש לפחות כל 1.5 ש׳ בין שנייה 2 ל-9 (§R1)"),
    ("three_wins", "לפחות 3 ניצחונות בטיפוס (§P)"),
    ("plant_early_and_mid", "השתילה נראית ב-0–3 ש׳ ושוב באמצע (§P)"),
    ("break_in_last_2_5s", "השבירה ב-2.5 השניות האחרונות (Voiced §P shape)"),
    ("peak_before_break", "השיא לפני השבירה, ולא נפתר לפני 1.5 השניות האחרונות"),
]

def check(d):
    dur = float(d["dur"]); res = []
    def add(key, ok, note): res.append({"rule": key, "ok": bool(ok), "note": note})
    w = d.get("want_on_screen")
    add("want_by_1s", w is not None and w <= 1.0, f"want_on_screen={w}")
    wins = sorted(d.get("wins") or [])
    add("first_win_by_5s", bool(wins) and wins[0] <= 5.0, f"first win={wins[0] if wins else None}")
    beats = sorted(set([b for b in (d.get("beats") or []) if b is not None] + wins))
    pts = [2.0] + [b for b in beats if 2.0 < b < 9.0] + [9.0]
    gaps = [(round(a, 2), round(b, 2)) for a, b in zip(pts, pts[1:]) if b - a > 1.5]
    add("beat_every_1_5s_2_to_9", not gaps, "gaps>1.5s: " + (str(gaps) if gaps else "none"))
    add("three_wins", len(wins) >= 3, f"wins={wins}")
    pl = d.get("plant") or []
    add("plant_early_and_mid", any(p <= 3.0 for p in pl) and any(dur * 0.3 <= p <= dur * 0.8 for p in pl), f"plant={pl}")
    br = d.get("break")
    add("break_in_last_2_5s", br is not None and dur - br <= 2.5, f"break={br}, tail={round(dur - br, 2) if br is not None else None}")
    pk = d.get("peak")
    add("peak_before_break", pk is not None and br is not None and pk < br, f"peak={pk}")
    return {"pass": all(r["ok"] for r in res), "dur": dur, "checks": res}

if __name__ == "__main__":
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    out = check(d)
    s = json.dumps(out, ensure_ascii=False, indent=1)
    if "--out" in sys.argv:
        open(sys.argv[sys.argv.index("--out") + 1], "w", encoding="utf-8").write(s)
    print(s)
    sys.exit(0 if out["pass"] else 1)
