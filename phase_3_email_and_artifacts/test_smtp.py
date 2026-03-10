"""
Test SMTP config from .env. Run from project root: python phase_3_email_and_artifacts/test_smtp.py
Prints whether config is found and tries a login (no email sent).
"""
import os
import smtplib
import sys
from pathlib import Path

# Project root = folder containing phase_1_extract_reviews, phase_2_themes_and_note, etc.
# Expected .env location: <project_root>\.env  (e.g. ...\Desktop\Cursor12345\.env)
ROOT = Path(__file__).resolve().parent.parent
cwd = Path.cwd()
# Check .env and .env.txt in project root, cwd, and parent (e.g. if saved on Desktop)
candidates = [
    ROOT / ".env",
    ROOT / ".env.txt",
    cwd / ".env",
    cwd / ".env.txt",
    ROOT.parent / ".env",
    ROOT.parent / ".env.txt",
]
# Also scan project root for any file that looks like .env (e.g. "env", ".env ", etc.)
for d in (ROOT, cwd):
    try:
        for f in d.iterdir():
            if f.is_file() and ("env" in f.name.lower() and "example" not in f.name.lower()):
                candidates.append(f)
    except Exception:
        pass
print("Project root (script folder's parent): %s" % ROOT)
print("Current directory: %s" % cwd)
env_path = None
for p in candidates:
    if p.exists():
        env_path = p
        break
if env_path:
    try:
        from dotenv import load_dotenv
        load_dotenv(env_path)
        print("Loaded env from: %s" % env_path)
        if env_path.name == ".env.txt":
            print("NOTE: File is .env.txt. Rename it to .env (no .txt) so other tools find it.")
    except ImportError:
        print("dotenv not installed; run: pip install python-dotenv")
else:
    print("No .env or .env.txt found in:\n  %s\n  %s" % (ROOT, cwd))
    print("Files in project root (check exact name):")
    try:
        for f in sorted(ROOT.iterdir()):
            if f.is_file():
                print("  - %r" % f.name)
    except Exception as e:
        print("  (could not list: %s)" % e)
    print("\n>>> FIX: Save .env IN THE PROJECT FOLDER <<<")
    print("  1. In Notepad: File -> Save As")
    print("  2. Navigate to this folder (copy-paste into address bar):")
    print("     %s" % ROOT)
    print("  3. In 'Save as type' choose: All Files (*.*)")
    print("  4. In 'File name' type exactly: .env  (no asterisk, no .txt)")
    print("  5. Click Save (overwrite if asked).")

host = (os.environ.get("SMTP_HOST") or "").strip()
user = (os.environ.get("SMTP_USER") or "").strip()
raw_pass = os.environ.get("SMTP_PASSWORD")
port = int(os.environ.get("SMTP_PORT", "587"))

def normalize(p):
    if not p:
        return ""
    s = str(p).strip()
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        s = s[1:-1].strip()
    return s.replace(" ", "")

password = normalize(raw_pass)

print("SMTP_HOST: %s" % (host or "(missing)"))
print("SMTP_PORT: %s" % port)
print("SMTP_USER: %s" % (user or "(missing)"))
print("SMTP_PASSWORD: %s" % ("(set, %d chars)" % len(password) if password else "(missing or empty after strip)"))

if not all((host, user, password)):
    print("\nFix: Set SMTP_HOST, SMTP_USER, SMTP_PASSWORD in .env. For Gmail use App Password.")
    sys.exit(1)

print("\nTrying SMTP login (no email sent)...")
try:
    with smtplib.SMTP(host, port, timeout=15) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(user, password)
    print("OK: Login succeeded. You can send emails.")
except smtplib.SMTPAuthenticationError as e:
    print("FAIL: Login failed. Gmail rejected the username/password.")
    print("Error: %s" % e)
    print("\nFix for Gmail:")
    print("  1. Turn on 2-Step Verification: https://myaccount.google.com/security")
    print("  2. Create an App Password: https://myaccount.google.com/apppasswords")
    print("  3. In .env set SMTP_USER=your@gmail.com and SMTP_PASSWORD=\"the 16-char app password\" (no spaces)")
    print("  4. Do not use your normal Gmail password.")
    sys.exit(1)
except Exception as e:
    print("FAIL: %s" % e)
    sys.exit(1)
