"""
Re-run for a new week: Phase 1 (extract) -> Phase 2 (themes + note) -> Phase 3 (email draft).
Run from project root: python run_weekly_pulse.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(script, required=True):
    r = subprocess.run([sys.executable, str(ROOT / script)], cwd=str(ROOT))
    if required and r.returncode != 0:
        sys.exit(r.returncode)
    return r.returncode


def main():
    run("phase_1_extract_reviews/extract_reviews.py", required=False)
    run("phase_2_themes_and_note/generate_weekly_note.py")
    run("phase_3_email_and_artifacts/draft_email.py")
    print("Done. Check output/weekly_note.md and output/email_draft.txt")


if __name__ == "__main__":
    main()
