#!/usr/bin/env python3
"""hebrew_check.py — "עברית של AI" ופרופיל קול, לפני review.

שימוש:
  python3 tools/hebrew_check.py --episode ep.json            # כיתובים ושדות טקסט של מסמך הפרק
  python3 tools/hebrew_check.py --lines lines.json           # שורות קול [{index, speaker, text}] או voice_requests
  python3 tools/hebrew_check.py --episode ep.json --lines lines.json --out result.json

יוצא עם קוד 1 אם יש סימון. הסוכן מתקן כל סימון לפני review, או כותב למה הוא משאיר
אותו (field "keep_reason" במסמך הפרק). הכללים: engine/VOICE_PROFILES.md.
"""
import argparse, json, re, sys

TEXT_FIELDS = ("caption", "caption_fb", "caption_tiktok", "yt_title", "yt_description", "first_comment")

# מילים ובניינים שמסגירים טקסט "של AI" או משלב של מכתב רשמי
AI_WORDS = ["בעצם", "למעשה", "יתרה מזאת", "יתר על כן", "על מנת", "ניתן", "הנך", "כמו כן", "באופן", "בהחלט",
            "אכן", "לסיכום", "חשוב לציין", "ראוי לציין", "ללא ספק", "עקב", "הינו", "הינה", "מהווה",
            "בהתאם ל", "במסגרת", "בעת", "מאפשר לך", "חוויה", "מסע", "בואו נדבר", "בואו נגלה"]
BANNED = ["ג'וינט", "גראס", "וויד", "סטלן", "ג׳וינט"]
SPEAKER_MAX_WORDS = {"cat": 8, "sharit": 7, "shoko": 6}
SPEAKER_ALIASES = {"ginger": "cat", "the cat": "cat", "Sharit": "sharit", "Shoko": "shoko"}

def words(t):
    return [w for w in re.split(r"[\s,.!?…׳״\"'־\-–—:()]+", t) if w]

def has_word(text, w):
    # מילה שלמה, עם אות שימוש עברית אפשרית לפניה (ו/ה/ב/כ/ל/מ/ש)
    return re.search(r"(?:^|[\s\"'״׳(])[והבכלמש]?" + re.escape(w) + r"(?=$|[\s.,!?…:\"'״׳)])", text) is not None

def check_text(field, text):
    hits = []
    if not text:
        return hits
    for w in AI_WORDS:
        if has_word(text, w):
            hits.append({"field": field, "rule": "ai_word", "detail": w})
    for w in BANNED:
        if w in text:
            hits.append({"field": field, "rule": "banned_word", "detail": w})
    if "—" in text or re.search(r"\s–\s", text):
        hits.append({"field": field, "rule": "long_dash", "detail": "קו מפריד ארוך: לפרק לשני משפטים או לנקודתיים"})
    if re.search(r"לא רק\b.*\bאלא (?:גם)?", text):
        hits.append({"field": field, "rule": "symmetric", "detail": "״לא רק... אלא גם״"})
    if re.search(r"(?:^|[\s])לא [^,.!?\n]{1,25}[,.] ?אלא ", text):
        hits.append({"field": field, "rule": "symmetric", "detail": "״לא X, אלא Y״"})
    # רשימה של שלוש: "א, ב ו-ג" / "א, ב וג" בשורה אחת (צ'יפים עם ✓ מותרים: הם ביט מהפרק)
    for line in text.split("\n"):
        if "✓" in line:
            continue
        if re.search(r"[^,\n]{2,25}, [^,\n]{2,25} ו-?[^\s,.!?]{2,}", line):
            hits.append({"field": field, "rule": "list_of_three", "detail": line.strip()[:60]})
    return hits

def check_episode(ep):
    hits = []
    for f in TEXT_FIELDS:
        hits += check_text(f, ep.get(f) or "")
    for i, r in enumerate(ep.get("velocity_replies") or []):
        hits += check_text(f"velocity_replies[{i}]", r)
    return hits

def norm_speaker(s):
    s = (s or "").strip()
    return SPEAKER_ALIASES.get(s, s.lower())

def check_lines(lines, shoko_panic_ok=()):
    hits = []
    sharit_lines = []
    for l in lines:
        sp, t, idx = norm_speaker(l.get("speaker")), l.get("text") or "", l.get("index")
        if l.get("reuse"):
            continue  # שורות מלאי / שורות שכבר אושרו לא נבדקות שוב
        field = f"line {idx} ({sp})"
        hits += [h for h in check_text(field, t) if h["rule"] != "list_of_three"]
        mx = SPEAKER_MAX_WORDS.get(sp)
        n = len(words(t))
        if mx and n > mx:
            hits.append({"field": field, "rule": "too_long_for_voice", "detail": f"{n} מילים (גבול {mx})"})
        if sp == "shoko" and idx not in shoko_panic_ok and ("!" in t or "..." in t or "…" in t):
            hits.append({"field": field, "rule": "shoko_calm", "detail": "שוקו בלי ! ובלי ... (חוץ מפרצוף הפאניקה, פעם בעונה)"})
        if re.search(r"\d", t):
            hits.append({"field": field, "rule": "digits_in_line", "detail": "מספרים במילים בכתובית ובשורה"})
        if sp == "sharit":
            sharit_lines.append(t)
    if sharit_lines and not any(("מותק" in t or "חמוד" in t) for t in sharit_lines):
        hits.append({"field": "sharit", "rule": "sharit_pet_name", "detail": "אין אף שורה של שרית עם מותק/חמוד"})
    return hits

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode"); ap.add_argument("--lines"); ap.add_argument("--out")
    ap.add_argument("--shoko-panic-ok", default="", help="אינדקסים מופרדים בפסיק של שורות פאניקה מאושרות")
    a = ap.parse_args()
    hits = []
    if a.episode:
        hits += check_episode(json.load(open(a.episode, encoding="utf-8")))
    if a.lines:
        d = json.load(open(a.lines, encoding="utf-8"))
        groups = d if isinstance(d, dict) and "lines" not in d else {"": d}
        if isinstance(d, dict) and "lines" in d:
            groups = {d.get("ep", ""): d["lines"]}
        ok = tuple(int(x) for x in a.shoko_panic_ok.split(",") if x.strip())
        for ep, ls in groups.items():
            ls = ls["lines"] if isinstance(ls, dict) else ls
            for h in check_lines(ls, ok):
                h["ep"] = ep
                hits.append(h)
    res = {"pass": not hits, "n_hits": len(hits), "hits": hits}
    s = json.dumps(res, ensure_ascii=False, indent=1)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(s)
    print(s)
    sys.exit(0 if not hits else 1)

if __name__ == "__main__":
    main()
