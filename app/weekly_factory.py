"""v9.6 (switch: weekly_factory = haan):
Kaggle Free T4 GPU Weekly Batch Factory — ek chosen category ke
30 Shorts + 7 ya 14 Longs ki non-repeat scripts queue karta hai (100% Review-Only Draft mode).
"""
import json
import time
from pathlib import Path

from common import log, read_style
ROOT = Path(__file__).resolve().parent.parent

STATE_FILE = ROOT / "seekha" / "weekly_factory.json"

CATEGORIES = {
    "legends": "Legends & Unsung Indian Heroes",
    "history": "Indian & World History Mysteries",
    "business": "Business, Brands & Economy Case Studies",
    "science": "Space, ISRO & Science Breakthroughs",
    "mystery": "Unsolved Mysteries & True Crime",
    "economy": "Finance, Markets & Geopolitics",
    "army": "Indian Armed Forces & Defence Operations",
}


def load_batch_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"active": False, "category": "", "shorts_target": 30, "longs_target": 7, "done_shorts": 0, "done_longs": 0, "topics_used": []}


def save_batch_state(st):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    st["updated_at"] = int(time.time())
    STATE_FILE.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def start_weekly_batch(category="legends", shorts_n=30, longs_n=7, style=None):
    style = style or (read_style(ROOT / 'style.txt') if (ROOT / 'style.txt').exists() else {})
    if str(style.get("weekly_factory", "haan")).strip().lower() in ("nahi", "no", "false", "0", "off"):
        log("weekly_factory = nahi (skipped)", show=True)
        return None
    cat_key = str(category or "legends").strip().lower()
    if cat_key not in CATEGORIES:
        cat_key = "legends"
    st = {
        "active": True,
        "category": cat_key,
        "category_label": CATEGORIES[cat_key],
        "shorts_target": max(1, min(35, int(shorts_n))),
        "longs_target": max(0, min(14, int(longs_n))),
        "done_shorts": 0,
        "done_longs": 0,
        "review_only": True,
        "topics_used": [],
    }
    save_batch_state(st)
    log(f"🏭 Weekly Batch ready: {CATEGORIES[cat_key]} ({st['shorts_target']} Shorts + {st['longs_target']} Longs, Review-Only ✓)", show=True)
    return st


def batch_summary(st=None):
    st = st or load_batch_state()
    if not st.get("active"):
        return "🏭 Koi active Weekly Batch nahi hai. `/weekbatch` bhej kar shuru karein."
    return (
        f"🏭 *Weekly Factory Active*\n"
        f"• Category: *{st.get('category_label', st.get('category'))}*\n"
        f"• Shorts: *{st.get('done_shorts', 0)}/{st.get('shorts_target', 30)}*\n"
        f"• Longs: *{st.get('done_longs', 0)}/{st.get('longs_target', 7)}*\n"
        f"• Mode: *100% Review-Only* (jo aap bolenge wahi publish hoga)"
    )
