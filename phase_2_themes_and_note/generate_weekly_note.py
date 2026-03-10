"""
Phase 2: Group reviews into 3-5 themes using LLM, then generate a one-page weekly note.
Output: Top 3 themes, 3 user quotes, 3 action ideas. No PII.
"""
import warnings
warnings.filterwarnings("ignore", category=FutureWarning, message=".*google.generativeai.*")

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in [ROOT / ".env", ROOT / ".env.txt", Path.cwd() / ".env", ROOT.parent / ".env"]:
    if _p.exists():
        try:
            from dotenv import load_dotenv
            load_dotenv(_p)
            break
        except ImportError:
            break

DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
REVIEWS_JSON = DATA_DIR / "groww_reviews.json"
SAMPLE_JSON = DATA_DIR / "groww_reviews_sample.json"
WEEKLY_NOTE_PATH = OUTPUT_DIR / "weekly_note.md"
THEMES_PATH = OUTPUT_DIR / "theme_assignments.json"

FALLBACK_THEMES = [
    "App performance / crashes",
    "Login, KYC & verification",
    "UI/UX & navigation",
    "Fees, charges & pricing",
    "Support & resolution",
]

LLM_BATCH_REVIEWS = 30
LLM_MAX_PROMPT_CHARS = 3500
LLM_MAX_OUTPUT_TOKENS = 150
# Use only substantive reviews (filters out "good", "awesome", emoji-only, etc.)
MIN_REVIEW_CHARS = 250


def load_reviews():
    if REVIEWS_JSON.exists():
        with open(REVIEWS_JSON, encoding="utf-8") as f:
            data = json.load(f)
    elif SAMPLE_JSON.exists():
        with open(SAMPLE_JSON, encoding="utf-8") as f:
            data = json.load(f)
    else:
        raise FileNotFoundError("No reviews found in %s. Run phase_1 first." % DATA_DIR)
    # Keep only reviews with at least MIN_REVIEW_CHARS (relevant, substantive feedback)
    filtered = [r for r in data if len((r.get("text") or "").strip()) >= MIN_REVIEW_CHARS]
    if not filtered and data:
        print("Warning: no reviews with >= %d chars; using all %d reviews." % (MIN_REVIEW_CHARS, len(data)))
        return data
    if not filtered:
        return data
    print("Using %d reviews with >= %d characters (out of %d total)." % (len(filtered), MIN_REVIEW_CHARS, len(data)))
    return filtered


def _build_themes_prompt(reviews_texts):
    """Build prompt and sample text from reviews (shared for Gemini and OpenAI)."""
    batch = list(reviews_texts)[:LLM_BATCH_REVIEWS]
    sample_parts = []
    total_chars = 0
    for t in batch:
        if not t:
            continue
        snippet = (t[:200] if isinstance(t, str) else str(t)[:200]).strip()
        if total_chars + len(snippet) + 1 > LLM_MAX_PROMPT_CHARS:
            break
        sample_parts.append(snippet)
        total_chars += len(snippet) + 1
    sample = "\n".join(sample_parts)
    return (
        "Based on these app store review snippets (finance/investment app), suggest exactly 5 short theme names "
        "(2-5 words each). Return only the theme names, one per line, no numbering or bullets.\n\nSnippets:\n" + sample
    )


def _parse_themes_from_response(text):
    """Parse 3-5 theme names from LLM response."""
    text = (text or "").strip()
    themes = [line.strip() for line in re.split(r"[\n\-•]", text) if line.strip()][:5]
    return themes if len(themes) >= 3 else None


def get_themes_via_gemini(prompt):
    """Use Google Gemini for theme generation. Returns list of themes or None."""
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        return None
    import google.generativeai as genai
    genai.configure(api_key=api_key)
    for model_id in ("gemini-2.0-flash", "gemini-1.5-flash", "gemini-pro"):
        try:
            model = genai.GenerativeModel(model_id)
            response = model.generate_content(prompt)
            text = (response.text or "").strip()
            themes = _parse_themes_from_response(text)
            if themes:
                print("Themes from LLM (Google Gemini, %s)." % model_id)
                return themes
        except Exception as e:
            if "404" in str(e) or "not found" in str(e).lower():
                continue
            print("Gemini call failed (%s)." % e)
            return None
    return None


def get_themes_via_openai(prompt):
    """Use OpenAI for theme generation. Returns list of themes or None."""
    api_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
    if not api_key:
        return None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        r = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=LLM_MAX_OUTPUT_TOKENS,
        )
        text = (r.choices[0].message.content or "").strip()
        themes = _parse_themes_from_response(text)
        if themes:
            print("Themes from LLM (OpenAI gpt-4o-mini).")
            return themes
    except Exception as e:
        print("OpenAI call failed (%s)." % e)
    return None


def get_themes_via_llm(reviews_texts):
    prompt = _build_themes_prompt(reviews_texts)
    # Prefer Gemini if key set, else OpenAI, else fallback
    themes = get_themes_via_gemini(prompt)
    if themes is not None:
        return themes
    themes = get_themes_via_openai(prompt)
    if themes is not None:
        return themes
    print("No LLM key set (GEMINI_API_KEY or OPENAI_API_KEY) or both failed; using fallback themes.")
    return list(FALLBACK_THEMES)


def assign_review_to_theme(text, themes):
    text_lower = (text or "").lower()
    keywords = {
        "App performance / crashes": ["crash", "slow", "hang", "freeze", "loading", "bug", "performance"],
        "Login, KYC & verification": ["kyc", "login", "otp", "verify", "verification", "account", "sign"],
        "UI/UX & navigation": ["ui", "design", "navigation", "find", "chart", "dark mode", "interface"],
        "Fees, charges & pricing": ["fee", "charge", "brokerage", "hidden", "cost", "price", "zero"],
        "Support & resolution": ["support", "customer", "reply", "response", "complaint", "resolve"],
    }
    for theme in themes:
        kws = keywords.get(theme, [])
        if any(kw in text_lower for kw in kws):
            return theme
    for theme in themes:
        if any(w in text_lower for w in theme.lower().split()):
            return theme
    return themes[0] if themes else FALLBACK_THEMES[0]


def build_weekly_note(reviews, themes, theme_to_reviews):
    sorted_themes = sorted(
        [(t, len(theme_to_reviews.get(t, []))) for t in themes],
        key=lambda x: -x[1],
    )[:3]
    top_themes = [t[0] for t in sorted_themes]
    all_texts = [r.get("text") or "" for r in reviews if (r.get("text") or "").strip()]
    quotes = []
    for t in top_themes:
        pool = theme_to_reviews.get(t, [])
        for r in pool:
            txt = (r.get("text") or "").strip()
            if txt and len(txt) < 200 and txt not in quotes:
                quotes.append(txt)
                break
    while len(quotes) < 3 and all_texts:
        for t in all_texts:
            if t and t not in quotes and len(t) < 200:
                quotes.append(t)
                break
        break
    quotes = quotes[:3]
    action_templates = {
        "App performance / crashes": "Prioritise stability: fix top crash points and improve loading during market hours.",
        "Login, KYC & verification": "Streamline KYC and OTP flow; add status tracking and faster support for stuck cases.",
        "UI/UX & navigation": "Improve discoverability of order history and key actions; consider dark mode.",
        "Fees, charges & pricing": "Surface zero-brokerage and fee clarity in onboarding and help.",
        "Support & resolution": "Reduce support response time and add in-app status for open tickets.",
    }
    actions = []
    for t in top_themes:
        a = action_templates.get(t) or ("Review feedback on: %s." % t)
        if a not in actions:
            actions.append(a)
    actions = actions[:3]
    lines = [
        "# Groww – Weekly review pulse",
        "",
        "## Top 3 themes",
        "",
    ]
    for i, t in enumerate(top_themes, 1):
        count = len(theme_to_reviews.get(t, []))
        lines.append("%d. **%s** (%d mentions)" % (i, t, count))
    lines.extend(["", "## User quotes", ""])
    for i, q in enumerate(quotes, 1):
        lines.append('%d. "%s"' % (i, q))
    lines.extend(["", "## Action ideas", ""])
    for i, a in enumerate(actions, 1):
        lines.append("%d. %s" % (i, a))
    lines.append("")
    return "\n".join(lines)


def main():
    reviews = load_reviews()
    texts = [r.get("text") or "" for r in reviews]
    themes = get_themes_via_llm(texts)
    theme_to_reviews = {t: [] for t in themes}
    for r in reviews:
        t = r.get("text") or ""
        theme = assign_review_to_theme(t, themes)
        theme_to_reviews.setdefault(theme, []).append(r)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(THEMES_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {t: [{"text": (r.get("text") or "")[:100], "rating": r.get("rating")} for r in revs[:5]]
             for t, revs in theme_to_reviews.items()},
            f,
            indent=2,
            ensure_ascii=False,
        )
    note = build_weekly_note(reviews, themes, theme_to_reviews)
    with open(WEEKLY_NOTE_PATH, "w", encoding="utf-8") as f:
        f.write(note)
    print("Themes: %s" % themes)
    print("Written: %s, %s" % (WEEKLY_NOTE_PATH, THEMES_PATH))
    return note


if __name__ == "__main__":
    main()
