#!/usr/bin/env python3
"""Build the pronunciation dictionary (מילון הגייה) for Hebrew TTS.

Inputs
  voice/voice_bank_*.json      every voiced line: text, tts_text actually used, take Gabi picked
  engine/pron_corrections.json the mistakes log: words Gabi flagged, what failed, what he picked, rules
  --review FILE (optional)     JSON {index: {"verdict":..., "applied":...}} exported from the
                               pronunciation page (voice_review), to mark lines approved there

Outputs
  engine/PRONUNCIATION_DICTIONARY.json   machine-readable (for agents and other projects)
  engine/PRONUNCIATION_DICTIONARY.md     the same for people

Run after every round of Gabi's marks:  python3 tools/build_pron_dictionary.py [--review review.json]
"""
import argparse, glob, json, os, re, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NIQQUD = re.compile(r"[֑-ׇ]")


def has_niqqud(s):
    return bool(s) and bool(NIQQUD.search(s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", help="voice_review export {index: {verdict, applied}}")
    a = ap.parse_args()

    corr = json.load(open(os.path.join(ROOT, "engine/pron_corrections.json"), encoding="utf-8"))
    review = {}
    if a.review:
        review = {int(k): v for k, v in json.load(open(a.review, encoding="utf-8")).items()}

    pending = {i for w in corr["words"] if w["status"] == "pending" for i in w["lines"]}
    flagged = {i for w in corr["words"] for i in w["lines"]}

    lines = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "voice/voice_bank_*.json"))):
        bank = os.path.basename(f)[11:21]
        for l in json.load(open(f, encoding="utf-8"))["lines"]:
            lines[l["index"]] = (bank, l)  # later bank wins

    out = []
    for idx in sorted(lines):
        bank, l = lines[idx]
        tts = l.get("tts_text") or l["text"]
        r = review.get(idx, {})
        if idx in pending:
            status = "pending"
        elif l.get("pron_ok") or r.get("applied") or (r.get("verdict") not in (None, "bad") and r):
            status = "approved"
        else:
            status = "not_checked"
        out.append({
            "index": idx, "ep": l.get("ep"), "speaker": l.get("speaker"), "voice": l.get("voice"),
            "text": l["text"],
            "tts_text": tts if not tts.startswith("spliced") else l["text"],
            "spliced": tts.startswith("spliced"),
            "niqqud": has_niqqud(tts),
            "take": l.get("pron_take") or r.get("verdict"),
            "status": status, "flagged": idx in flagged,
            "file": l.get("file"), "bank": bank,
        })

    approved = [x for x in out if x["status"] == "approved"]
    stats = {
        "lines_total": len(out),
        "approved": len(approved),
        "pending": sum(x["status"] == "pending" for x in out),
        "not_checked": sum(x["status"] == "not_checked" for x in out),
        "approved_with_niqqud": sum(x["niqqud"] for x in approved),
        "approved_without_niqqud": sum(not x["niqqud"] for x in approved),
        "words_confirmed": sum(w["status"] == "confirmed" for w in corr["words"]),
        "words_pending": sum(w["status"] == "pending" for w in corr["words"]),
    }

    d = {
        "name": "מילון הגייה · עברית ל-TTS",
        "built_at": datetime.datetime.now().astimezone().isoformat(timespec="minutes"),
        "built_by": "tools/build_pron_dictionary.py",
        "engine": corr["engine"],
        "use": "לכל פרסום עם קול עברי (חתול בהמתנה, פייר קארדן, לקוחות): לפני ששולחים טקסט ל-TTS, עוברים על rules ועל words. מילה שמופיעה ב-words: כותבים אותה כמו ב-say. מילה חדשה שגבי מסמן: נכנסת ל-engine/pron_corrections.json ובונים מחדש.",
        "stats": stats,
        "rules": corr["rules"],
        "words": corr["words"],
        "voice_notes": corr.get("voice_notes", []),
        "lines": out,
    }
    json.dump(d, open(os.path.join(ROOT, "engine/PRONUNCIATION_DICTIONARY.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    md = [f"# מילון הגייה · עברית ל-TTS", "",
          f"נבנה {d['built_at'][:16].replace('T', ' ')} מתוך {stats['lines_total']} שורות קול ומיומן הטעויות. "
          f"מאושרות: {stats['approved']} ({stats['approved_without_niqqud']} בלי ניקוד, {stats['approved_with_niqqud']} עם). "
          f"ממתינות לגבי: {stats['pending']}. סטטוס לא אומת מול דף ההגייה: {stats['not_checked']} (שורות ישנות, לא נבדק).", "",
          "**איך משתמשים:** " + d["use"], "", f"מנוע: {d['engine']}", "", "## כללים (נלמדו מהטעויות)", ""]
    for r in corr["rules"]:
        md.append(f"- **{r['id']}** {r['rule']} _({r['evidence']})_")
    md += ["", "## מילים", "", "| מילה | איך לכתוב ל-TTS | לא לכתוב | סטטוס | שורות | גבי אמר |", "|---|---|---|---|---|---|"]
    for w in corr["words"]:
        st = "✅ נקבע" if w["status"] == "confirmed" else "⏳ ממתין לסימון"
        say = w["say"] if w["status"] == "confirmed" else "נוסה: " + " / ".join(w.get("tried", []))
        md.append(f"| {w['word']} | {say} | {' · '.join(w.get('avoid', [])) or '—'} | {st} | {', '.join(map(str, w['lines']))} | {w['gabi']} |")
    if corr.get("voice_notes"):
        md += ["", "## הערות על קולות", ""]
        for v in corr["voice_notes"]:
            md.append(f"- {v['voice']} ({', '.join(map(str, v['lines']))}, {v['date']}): {v['note']}")
    md += ["", "## השורות המאושרות", "", "הרשימה המלאה (טקסט, הטקסט שנשלח ל-TTS, הגרסה שנבחרה והקובץ) נמצאת ב-PRONUNCIATION_DICTIONARY.json תחת lines."]
    open(os.path.join(ROOT, "engine/PRONUNCIATION_DICTIONARY.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
