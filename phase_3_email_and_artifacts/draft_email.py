"""
Phase 3: Draft email containing the weekly note. No PII.
"""
from pathlib import Path

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
WEEKLY_NOTE_PATH = OUTPUT_DIR / "weekly_note.md"
EMAIL_DRAFT_PATH = OUTPUT_DIR / "email_draft.txt"


def main():
    if not WEEKLY_NOTE_PATH.exists():
        raise FileNotFoundError("Run phase_2 first to generate %s" % WEEKLY_NOTE_PATH)
    note = WEEKLY_NOTE_PATH.read_text(encoding="utf-8")
    email = """To: [Your email or alias]
Subject: Groww – Weekly review pulse

Hi,

Please find this week's one-page pulse from recent Play Store reviews.

---
%s
---
No usernames or PII included. Re-run Phase 1 -> 2 -> 3 for the next week.
""" % note
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    EMAIL_DRAFT_PATH.write_text(email, encoding="utf-8")
    print("Saved: %s" % EMAIL_DRAFT_PATH)
    return email


if __name__ == "__main__":
    main()
