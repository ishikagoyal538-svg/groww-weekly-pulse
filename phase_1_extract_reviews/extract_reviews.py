"""
Phase 1: Extract Groww reviews from Google Play Store (last 8-12 weeks).
Keeps only substantive reviews (e.g. at least MIN_REVIEW_CHARS). Uses public API only. No PII.
"""
import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from google_play_scraper import Sort, reviews

PACKAGE = "com.nextbillion.groww"
WEEKS_BACK = 12
# Only save reviews with at least this many characters (filters out "good", "awesome", emoji-only, etc.)
MIN_REVIEW_CHARS = 250
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_CSV = DATA_DIR / "groww_reviews.csv"
OUTPUT_JSON = DATA_DIR / "groww_reviews.json"


def _dt_naive(dt):
    if dt is None:
        return None
    if hasattr(dt, "replace"):
        return dt.replace(tzinfo=None) if getattr(dt, "tzinfo", None) else dt
    return None


def extract_reviews():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(weeks=WEEKS_BACK)
    all_reviews = []
    token = None
    max_items = 2500

    print("Fetching Groww reviews from last %d weeks (cutoff: %s)..." % (WEEKS_BACK, cutoff.date()))
    while len(all_reviews) < max_items:
        batch, token = reviews(
            PACKAGE,
            lang="en",
            country="in",
            sort=Sort.NEWEST,
            count=200,
            continuation_token=token,
        )
        if not batch:
            break
        for r in batch:
            at = r.get("at")
            at_naive = _dt_naive(at)
            if at_naive and at_naive < cutoff:
                token = None
                break
            content = (r.get("content") or "").strip()
            if not content:
                continue
            all_reviews.append({
                "rating": int(r.get("score", 0)),
                "title": None,
                "text": content,
                "date": at.isoformat() if at else None,
            })
        if token is None or (token and getattr(token, "token", None) is None):
            break
    seen = set()
    unique = []
    for r in all_reviews:
        key = (r["date"], r["text"])
        if key not in seen:
            seen.add(key)
            unique.append(r)
    unique.sort(key=lambda x: x["date"] or "", reverse=True)

    def in_range(date_str):
        if not date_str:
            return False
        try:
            s = date_str.split(".")[0].replace("Z", "").replace("+00:00", "").strip()
            d = datetime.fromisoformat(s)
            return (d if d.tzinfo else d).replace(tzinfo=None) >= cutoff
        except Exception:
            return True

    in_window = [r for r in unique if in_range(r["date"])]
    if not in_window:
        in_window = unique[:800]
    # Keep only substantive reviews (min length); skip "good", "awesome", emoji-only, etc.
    before = len(in_window)
    in_window = [r for r in in_window if len((r.get("text") or "").strip()) >= MIN_REVIEW_CHARS]
    print("Collected %d reviews in window; %d with >= %d characters (saved)." % (before, len(in_window), MIN_REVIEW_CHARS))
    if not in_window:
        print("Warning: no reviews met the minimum length. Saving all for this run; consider lowering MIN_REVIEW_CHARS.")
        in_window = [r for r in unique if in_range(r["date"])][:800]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["rating", "title", "text", "date"])
        w.writeheader()
        w.writerows(in_window)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(in_window, f, indent=2, ensure_ascii=False)
    print("Saved: %s, %s" % (OUTPUT_CSV, OUTPUT_JSON))
    return in_window


if __name__ == "__main__":
    extract_reviews()
