# Groww Weekly Pulse – Step by step

## Step 1: Open Command Prompt

1. Press **Windows key**, type **cmd**, press **Enter**.
2. You should see a black window with something like `C:\Users\Ishika Goel>`.

---

## Step 2: Go to the project folder

Type this **exactly** (including the quotes) and press **Enter**:

```cmd
cd /d "d:\OneDrive - Kinetic Green Energy and Power Solutions Ltd\Desktop\Cursor12345"
```

3. The prompt should change to: `d:\OneDrive - Kinetic Green Energy and Power Solutions Ltd\Desktop\Cursor12345>`
4. If you see "The system cannot find the path specified", check that the folder **Cursor12345** exists on your Desktop under OneDrive.

---

## Step 3: Check that the project has the right files

Type this and press **Enter**:

```cmd
dir
```

5. You should see folders: **data**, **output**, **phase_1_extract_reviews**, **phase_2_themes_and_note**, **phase_3_email_and_artifacts**, **web_ui**.
6. You should also see files: **.env**, **run_weekly_pulse.py**, **run_send_report.bat**, **run_web_ui.bat**.
7. If **.env** is missing, create it in this folder (same place as run_weekly_pulse.py) with your SMTP and API key (see README or .env.example).

---

## Step 4: (Optional) Run the full pipeline – fetch reviews, generate note, create email draft

Type this and press **Enter**:

```cmd
python run_weekly_pulse.py
```

8. Wait until it finishes. You should see messages like "Collected … reviews", "Themes: …", "Saved: … email_draft.txt", and finally "Done. Check output/weekly_note.md and output/email_draft.txt".
9. If you see "No such file or directory" for a script, go back to Step 2 and make sure you are in **Cursor12345**.

---

## Step 5: Start the web UI

Type this and press **Enter**:

```cmd
python web_ui\app.py
```

10. Wait until you see a line like: **Running on http://127.0.0.1:5000**
11. **Do not close** this Command Prompt window. If you close it, the web page will stop working.

---

## Step 6: Open the web page in your browser

12. Open your browser (Chrome, Edge, etc.).
13. In the address bar, type: **http://127.0.0.1:5000** and press **Enter**.
14. You should see the **Groww – Weekly Review Pulse** page with buttons: "Run full pipeline", "1. Fetch reviews", "2. Generate weekly note", "3. Create email draft", and sections for Reviews, Weekly note, Email draft.

---

## Step 7: Send the weekly report by email (from the web page)

15. In the **Send to email** box, type the recipient(s), e.g. **ishikagoyal538@gmail.com** (or several addresses separated by commas).
16. Click the green button **Send via SMTP**.
17. You should see a green message like "Sent to 1 recipient(s)". Check the inbox (and spam) of that email.

---

## Step 8: Send the report from Command Prompt (without opening the browser)

If you prefer to send from the command line:

18. Open a **new** Command Prompt (keep the one running the web UI open if you still use it).
19. Run Step 2 again to go to the project folder.
20. Type one of these and press **Enter**:

**Use recipients from .env:**
```cmd
python phase_3_email_and_artifacts\send_via_smtp.py
```

**Or send to a specific email:**
```cmd
python phase_3_email_and_artifacts\send_via_smtp.py ishikagoyal538@gmail.com
```

21. You should see: **Sent to 1 recipient(s)**.

---

## If something goes wrong

| Problem | What to do |
|--------|------------|
| "No such file or directory" for app.py or send_via_smtp.py | Make sure you ran Step 2 and your prompt shows `...\Cursor12345>`. Then run the command again. |
| "No .env file" or "SMTP not configured" | Create a file named **.env** (not .env.txt) in the Cursor12345 folder with SMTP_HOST, SMTP_USER, SMTP_PASSWORD, etc. See .env.example. |
| Web page says "This site can’t be reached" | Make sure the Command Prompt from Step 5 is still open and shows "Running on http://127.0.0.1:5000". Restart with Step 5 if you closed it. |
| "No recipients" when running send_via_smtp.py | Add REPORT_RECIPIENTS=your@email.com to .env, or pass the email: `python phase_3_email_and_artifacts\send_via_smtp.py your@email.com` |

---

## Quick reference – copy and paste

**Go to project and run pipeline:**
```cmd
cd /d "d:\OneDrive - Kinetic Green Energy and Power Solutions Ltd\Desktop\Cursor12345"
python run_weekly_pulse.py
```

**Start web UI (keep this window open):**
```cmd
cd /d "d:\OneDrive - Kinetic Green Energy and Power Solutions Ltd\Desktop\Cursor12345"
python web_ui\app.py
```
Then open in browser: **http://127.0.0.1:5000**

**Send report by email:**
```cmd
cd /d "d:\OneDrive - Kinetic Green Energy and Power Solutions Ltd\Desktop\Cursor12345"
python phase_3_email_and_artifacts\send_via_smtp.py ishikagoyal538@gmail.com
```
