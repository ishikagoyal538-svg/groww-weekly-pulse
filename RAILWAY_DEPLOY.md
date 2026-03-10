# Deploy Groww Weekly Pulse to Railway – Step-by-Step

This guide walks you through deploying the Flask web UI to [Railway](https://railway.app).

---

## Prerequisites

- A [Railway](https://railway.app) account (sign up with GitHub).
- Your project in a **Git repository** (e.g. GitHub). Railway deploys from Git.

---

## Step 1: Push Your Project to GitHub

1. **Initialize Git** (if not already):
   ```bash
   cd "D:\OneDrive - Kinetic Green Energy and Power Solutions Ltd\Desktop\Cursor12345"
   git init
   ```

2. **Create a repo on GitHub**:  
   Go to [github.com/new](https://github.com/new), create a repository (e.g. `groww-weekly-pulse`). Do **not** add a README if your folder already has files.

3. **Add remote and push** (replace `YOUR_USERNAME` and `YOUR_REPO` with your GitHub repo):
   ```bash
   git add .
   git commit -m "Initial commit - Groww Weekly Pulse"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
   git push -u origin main
   ```
   - Ensure **`.env` is not committed** (it’s in `.gitignore`). Never push API keys.

---

## Step 2: Create a New Project on Railway

1. Go to [railway.app](https://railway.app) and log in (e.g. with GitHub).
2. Click **“New Project”**.
3. Choose **“Deploy from GitHub repo”**.
4. Select your GitHub account and the repository you pushed (e.g. `groww-weekly-pulse`).
5. Railway will detect the repo and may ask to add a **service**. Confirm **one service** from this repo.

---

## Step 3: Configure the Service

1. Click the new **service** (your app).
2. Open the **Settings** tab.
   - **Build**: Railway usually detects Python and runs `pip install -r requirements.txt`. No change needed if you have `requirements.txt` and `Procfile`.
   - **Start command** (optional): If Railway doesn’t use the Procfile, set:
     ```bash
     gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 300 web_ui.app:app
     ```
   - **Root Directory**: Leave blank (project root).
3. Under **Networking**, click **“Generate Domain”** so Railway gives you a public URL (e.g. `yourapp.up.railway.app`).

---

## Step 4: Add Environment Variables

Your app needs secrets from `.env` on Railway (do **not** commit `.env`).

1. In the service, open the **Variables** tab.
2. Add each variable (same names as in your local `.env`):

   | Variable            | Example / note |
   |---------------------|----------------|
   | `GEMINI_API_KEY`    | Your Gemini key from [aistudio.google.com/apikey](https://aistudio.google.com/apikey) |
   | `OPENAI_API_KEY`    | (Optional) OpenAI key if you use it instead of Gemini |
   | `SMTP_HOST`         | `smtp.gmail.com` |
   | `SMTP_PORT`         | `587` |
   | `SMTP_USER`         | Your Gmail address |
   | `SMTP_PASSWORD`     | Gmail App Password (no quotes) |
   | `FROM_EMAIL`        | Same as SMTP_USER |
   | `REPORT_RECIPIENTS` | Default recipient(s), comma-separated |

3. Click **Add** / **Save** for each. Railway will redeploy when you change variables if “Redeploy on variable change” is on.

---

## Step 5: Deploy and Check

1. After the first deploy (or a new push to `main`), wait for the build to finish (Build → Deploy).
2. Open the **public URL** from the **Networking** tab (e.g. `https://yourapp.up.railway.app`).
3. You should see the **Groww Weekly Pulse** UI. Use it to:
   - Run the full pipeline (fetch reviews → generate note → email draft).
   - Send the report via SMTP (if variables are set).

---

## Step 6: Data and Persistence (Optional)

- **Reviews / output**: By default, `data/` and `output/` are on the container filesystem and **reset on redeploy**. For persistent storage you’d add a Railway **Volume** and point the app to that path (would require a small code change).
- For a **weekly pulse** that doesn’t need history, the default setup is fine: run pipeline → get note → send email.

---

## Troubleshooting

| Issue | What to do |
|-------|------------|
| Build fails | Check **Build** logs. Ensure `requirements.txt` and `Procfile` are in the repo root. |
| “Application failed to respond” | Confirm **Start** command is the `gunicorn` line above and **Variables** are set. Check **Deploy** logs. |
| 500 on “Run pipeline” | Check Deploy logs; often missing env vars (e.g. `GEMINI_API_KEY`) or timeout. Increase timeout in Procfile if needed. |
| SMTP not sending | Verify `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `FROM_EMAIL` in Variables. Use Gmail App Password. |

---

## Summary Checklist

- [ ] Project pushed to GitHub (no `.env` in repo).
- [ ] New Railway project from that GitHub repo.
- [ ] One service; public domain generated.
- [ ] All required variables set in Railway (Gemini/OpenAI, SMTP, etc.).
- [ ] Deploy succeeded; app URL loads and pipeline runs.

Your live app URL will look like: **`https://<your-service>.up.railway.app`**
