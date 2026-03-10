# Email (SMTP) setup and troubleshooting

## .env format

In your project root `.env`:

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=yourname@gmail.com
SMTP_PASSWORD=your_16_char_app_password
FROM_EMAIL=yourname@gmail.com
REPORT_RECIPIENTS=recipient@example.com
```

- **Gmail:** Use an [App Password](https://myaccount.google.com/apppasswords), not your normal password. You can write it with or without spaces; the app strips spaces and surrounding quotes.
- **Quotes:** If the password has spaces, you can use `SMTP_PASSWORD="g1hp vsau zjtx edmt"` or `SMTP_PASSWORD=g1hpvsauzjtxedmt`. Both work.

## Test SMTP (no email sent)

From project root:

```cmd
python phase_3_email_and_artifacts\test_smtp.py
```

This checks that `.env` is loaded and that SMTP login works. If it says "OK: Login succeeded", sending from the app or CLI should work.

## If send still fails

1. Run `test_smtp.py` and read the message (e.g. "Login failed" → wrong App Password or 2FA not set up).
2. In the Web UI, after clicking "Send via SMTP", the red toast shows the exact error (e.g. "Gmail login failed. Use an App Password...").
3. Ensure `.env` is in the **project root** (same folder as `run_weekly_pulse.py`), not inside `web_ui` or `phase_3`.
4. Restart the web app after changing `.env` (stop and run `python web_ui\app.py` again).
