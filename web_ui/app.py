"""
Web UI for Groww Weekly Review Pulse.
"""
import json
import os
import smtplib
import subprocess
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from flask import Flask, jsonify, render_template, request

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
# Load .env or .env.txt from project root or cwd (Notepad often saves as .env.txt)
_env_paths = [ROOT / ".env", ROOT / ".env.txt", Path.cwd() / ".env", Path.cwd() / ".env.txt"]
for _d in (ROOT, Path.cwd()):
    try:
        for _f in _d.iterdir():
            if _f.is_file() and "env" in _f.name.lower() and "example" not in _f.name.lower():
                _env_paths.append(_f)
    except Exception:
        pass
try:
    from dotenv import load_dotenv
    for _p in _env_paths:
        if _p.exists():
            load_dotenv(_p)
            break
except ImportError:
    pass

app = Flask(__name__, template_folder="templates", static_folder="static")


def _run_script(script_path):
    try:
        r = subprocess.run(
            [sys.executable, str(ROOT / script_path)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=300,
        )
        return r.returncode == 0, (r.stderr or r.stdout or "Done.").strip()
    except Exception as e:
        return False, str(e)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def status():
    reviews_count = 0
    for name in ["groww_reviews.json", "groww_reviews_sample.json"]:
        p = DATA_DIR / name
        if p.exists():
            try:
                reviews_count = len(json.load(open(p, encoding="utf-8")))
                break
            except Exception:
                pass
    return jsonify({
        "reviewsCount": reviews_count,
        "hasNote": (OUTPUT_DIR / "weekly_note.md").exists(),
        "hasEmail": (OUTPUT_DIR / "email_draft.txt").exists(),
    })


@app.route("/api/reviews")
def get_reviews():
    for name in ["groww_reviews.json", "groww_reviews_sample.json"]:
        p = DATA_DIR / name
        if p.exists():
            try:
                return jsonify({"reviews": json.load(open(p, encoding="utf-8"))})
            except Exception as e:
                return jsonify({"error": str(e)}), 500
    return jsonify({"reviews": []})


@app.route("/api/weekly-note")
def get_weekly_note():
    p = OUTPUT_DIR / "weekly_note.md"
    if not p.exists():
        return jsonify({"content": None})
    try:
        return jsonify({"content": p.read_text(encoding="utf-8")})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/email-draft")
def get_email_draft():
    p = OUTPUT_DIR / "email_draft.txt"
    if not p.exists():
        return jsonify({"content": None})
    try:
        return jsonify({"content": p.read_text(encoding="utf-8")})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/extract", methods=["POST"])
def run_extract():
    ok, msg = _run_script("phase_1_extract_reviews/extract_reviews.py")
    if ok:
        try:
            reviews_count = len(json.load(open(DATA_DIR / "groww_reviews.json", encoding="utf-8")))
        except Exception:
            reviews_count = 0
        return jsonify({"success": True, "message": msg, "reviewsCount": reviews_count})
    return jsonify({"success": False, "message": msg}), 400


@app.route("/api/generate-note", methods=["POST"])
def run_generate_note():
    ok, msg = _run_script("phase_2_themes_and_note/generate_weekly_note.py")
    if ok:
        return jsonify({"success": True, "message": msg})
    return jsonify({"success": False, "message": msg}), 400


@app.route("/api/draft-email", methods=["POST"])
def run_draft_email():
    ok, msg = _run_script("phase_3_email_and_artifacts/draft_email.py")
    if ok:
        return jsonify({"success": True, "message": msg})
    return jsonify({"success": False, "message": msg}), 400


@app.route("/api/run-all", methods=["POST"])
def run_all():
    _run_script("phase_1_extract_reviews/extract_reviews.py")
    ok2, msg2 = _run_script("phase_2_themes_and_note/generate_weekly_note.py")
    if not ok2:
        return jsonify({"success": False, "message": msg2}), 400
    ok3, msg3 = _run_script("phase_3_email_and_artifacts/draft_email.py")
    if not ok3:
        return jsonify({"success": False, "message": msg3}), 400
    return jsonify({"success": True, "message": "Pipeline complete."})


def _normalize_smtp_password(raw):
    if not raw:
        return ""
    s = str(raw).strip()
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        s = s[1:-1].strip()
    return s.replace(" ", "")


def _smtp_config():
    host = (os.environ.get("SMTP_HOST") or "").strip()
    user = (os.environ.get("SMTP_USER") or "").strip()
    raw_pass = os.environ.get("SMTP_PASSWORD")
    if not all((host, user, raw_pass)):
        return None
    password = _normalize_smtp_password(raw_pass)
    if not password:
        return None
    port = int(os.environ.get("SMTP_PORT", "587"))
    from_email = (os.environ.get("FROM_EMAIL") or user).strip()
    return {"host": host, "port": port, "user": user, "password": password, "from_email": from_email}


def _smtp_config_error():
    """Return a short message indicating which SMTP variable is missing (for Railway / .env)."""
    missing = []
    if not (os.environ.get("SMTP_HOST") or "").strip():
        missing.append("SMTP_HOST")
    if not (os.environ.get("SMTP_USER") or "").strip():
        missing.append("SMTP_USER")
    raw = os.environ.get("SMTP_PASSWORD")
    if not raw or not _normalize_smtp_password(raw):
        missing.append("SMTP_PASSWORD")
    if not missing:
        return None
    return "SMTP not configured: missing %s. Set them in Railway Variables (or in .env locally)." % ", ".join(missing)


def _send_email_smtp(to_addresses, subject, body_text):
    cfg = _smtp_config()
    if not cfg:
        msg = _smtp_config_error() or "SMTP not configured. Add SMTP_HOST, SMTP_USER, SMTP_PASSWORD."
        return False, msg
    to_list = [e.strip() for e in to_addresses if e.strip()]
    if not to_list:
        return False, "No recipient addresses"
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = cfg["from_email"]
        msg["To"] = ", ".join(to_list)
        msg.attach(MIMEText(body_text, "plain", "utf-8"))
        with smtplib.SMTP(cfg["host"], cfg["port"], timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(cfg["user"], cfg["password"])
            server.sendmail(cfg["from_email"], to_list, msg.as_string())
        return True, "Sent to %d recipient(s)" % len(to_list)
    except smtplib.SMTPAuthenticationError as e:
        return False, "Gmail login failed. Use an App Password (not your normal password). See https://myaccount.google.com/apppasswords. Error: %s" % e
    except smtplib.SMTPException as e:
        return False, "SMTP error: %s" % e
    except Exception as e:
        return False, "Send failed: %s" % e


@app.route("/api/send-email", methods=["POST"])
def send_email():
    draft_path = OUTPUT_DIR / "email_draft.txt"
    if not draft_path.exists():
        return jsonify({"success": False, "message": "No email draft. Run pipeline first."}), 400
    try:
        raw = request.get_json() or {}
        to_str = (raw.get("to") or "").strip()
        if not to_str:
            return jsonify({"success": False, "message": "Missing 'to' (recipient email)."}), 400
        to_list = [e.strip() for e in to_str.split(",") if e.strip()]
        if not to_list:
            return jsonify({"success": False, "message": "No valid recipients."}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400
    raw_body = draft_path.read_text(encoding="utf-8")
    lines = raw_body.split("\n")
    subject = "Groww – Weekly review pulse"
    body_lines = []
    for line in lines:
        low = line.strip().lower()
        if low.startswith("to:"):
            continue
        if low.startswith("subject:"):
            subject = line.split(":", 1)[1].strip()
            continue
        body_lines.append(line)
    body = "\n".join(body_lines).strip()
    ok, msg = _send_email_smtp(to_list, subject, body)
    if ok:
        return jsonify({"success": True, "message": msg})
    return jsonify({"success": False, "message": msg}), 400


@app.route("/api/smtp-status")
def smtp_status():
    """Return whether SMTP is configured and which vars are missing (for Railway debugging)."""
    err = _smtp_config_error()
    missing = []
    if err:
        if "SMTP_HOST" in err:
            missing.append("SMTP_HOST")
        if "SMTP_USER" in err:
            missing.append("SMTP_USER")
        if "SMTP_PASSWORD" in err:
            missing.append("SMTP_PASSWORD")
    return jsonify({"smtpConfigured": _smtp_config() is not None, "missing": missing, "message": err})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() in ("1", "true", "yes")
    app.run(host="0.0.0.0", port=port, debug=debug)
