"""
Send the current email draft to REPORT_RECIPIENTS (from .env) or to addresses passed as arguments.
Run from project root: python phase_3_email_and_artifacts/send_via_smtp.py [email1,email2,...]
"""
import os
import smtplib
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Load .env from project root, cwd, or parent (e.g. Desktop); also scan for any file with "env" in name
_env_paths = [
    ROOT / ".env",
    ROOT / ".env.txt",
    Path.cwd() / ".env",
    Path.cwd() / ".env.txt",
    ROOT.parent / ".env",
    ROOT.parent / ".env.txt",
]
for d in (ROOT, Path.cwd()):
    try:
        for f in d.iterdir():
            if f.is_file() and "env" in f.name.lower() and "example" not in f.name.lower():
                _env_paths.append(f)
    except Exception:
        pass
try:
    from dotenv import load_dotenv
    for p in _env_paths:
        if p.exists():
            load_dotenv(p)
            break
except ImportError:
    pass

OUTPUT_DIR = ROOT / "output"
DRAFT_PATH = OUTPUT_DIR / "email_draft.txt"


def _normalize_password(raw):
    """Strip quotes and spaces so Gmail app password works (env may have 'g1hp vsau zjtx edmt' or "..." )."""
    if not raw:
        return ""
    s = str(raw).strip()
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        s = s[1:-1].strip()
    # Gmail accepts app password with or without spaces; use without spaces to avoid issues
    return s.replace(" ", "")


def _smtp_config():
    host = os.environ.get("SMTP_HOST")
    user = (os.environ.get("SMTP_USER") or "").strip()
    raw_pass = os.environ.get("SMTP_PASSWORD")
    if not all((host, user, raw_pass)):
        return None
    password = _normalize_password(raw_pass)
    if not password:
        return None
    port = int(os.environ.get("SMTP_PORT", "587"))
    from_email = (os.environ.get("FROM_EMAIL") or user).strip()
    return {"host": host.strip(), "port": port, "user": user, "password": password, "from_email": from_email}


def _env_found():
    for p in _env_paths:
        if p.exists():
            return True
    return False


def _smtp_config_error():
    """Return a helpful message if .env is missing or SMTP vars are not set."""
    if not _env_found():
        return (
            "No .env file found. Put .env (or .env.txt) in project root:\n  %s\n"
            "With: SMTP_HOST=smtp.gmail.com, SMTP_PORT=587, SMTP_USER=your@gmail.com, "
            'SMTP_PASSWORD="your app password", FROM_EMAIL=your@gmail.com'
        ) % ROOT
    missing = []
    if not os.environ.get("SMTP_HOST"): missing.append("SMTP_HOST")
    if not os.environ.get("SMTP_USER"): missing.append("SMTP_USER")
    if not os.environ.get("SMTP_PASSWORD"): missing.append("SMTP_PASSWORD")
    if missing:
        env_file = next((str(p) for p in _env_paths if p.exists()), str(ROOT))
        return ".env found but missing or empty: %s. Add them to: %s" % (", ".join(missing), env_file)
    return None


def send_report(to_addresses):
    if not DRAFT_PATH.exists():
        return False, "No email draft. Run pipeline first (phase 2 + phase 3)."
    cfg = _smtp_config()
    if not cfg:
        err = _smtp_config_error()
        return False, err
    to_list = [e.strip() for e in to_addresses if e.strip()]
    if not to_list:
        return False, "No recipients"
    raw = DRAFT_PATH.read_text(encoding="utf-8")
    lines = raw.split("\n")
    subject = "Groww – Weekly review pulse"
    body_lines = []
    for line in lines:
        low = line.strip().lower()
        if low.startswith("to:") or low.startswith("subject:"):
            if low.startswith("subject:"):
                subject = line.split(":", 1)[1].strip()
            continue
        body_lines.append(line)
    body = "\n".join(body_lines).strip()
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = cfg["from_email"]
        msg["To"] = ", ".join(to_list)
        msg.attach(MIMEText(body, "plain", "utf-8"))
        with smtplib.SMTP(cfg["host"], cfg["port"], timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(cfg["user"], cfg["password"])
            server.sendmail(cfg["from_email"], to_list, msg.as_string())
        return True, "Sent to %d recipient(s)" % len(to_list)
    except smtplib.SMTPAuthenticationError as e:
        return False, "SMTP login failed. For Gmail use an App Password (not your normal password). Check .env SMTP_USER and SMTP_PASSWORD. Error: %s" % e
    except smtplib.SMTPException as e:
        return False, "SMTP error: %s" % e
    except Exception as e:
        return False, "Send failed: %s" % e


def main():
    if len(sys.argv) > 1:
        to_str = " ".join(sys.argv[1:])
        to_list = [e.strip() for e in to_str.replace(",", " ").split() if e.strip()]
    else:
        recipients = os.environ.get("REPORT_RECIPIENTS", "")
        to_list = [e.strip() for e in recipients.split(",") if e.strip()]
    if not to_list:
        print("No recipients. Set REPORT_RECIPIENTS in .env or pass emails: python send_via_smtp.py a@x.com b@x.com")
        sys.exit(1)
    ok, msg = send_report(to_list)
    print(msg)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
