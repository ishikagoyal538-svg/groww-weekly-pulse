"""
Quick test that your LLM API key works (Gemini or OpenAI). Run from project root:
  python phase_2_themes_and_note/test_llm.py
Uses GEMINI_API_KEY if set, else OPENAI_API_KEY.
"""
import warnings
warnings.filterwarnings("ignore", category=FutureWarning, message=".*google.generativeai.*")

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in [ROOT / ".env", ROOT / ".env.txt", Path.cwd() / ".env", ROOT.parent / ".env"]:
    if p.exists():
        try:
            from dotenv import load_dotenv
            load_dotenv(p)
            break
        except ImportError:
            break

gemini_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
openai_key = (os.environ.get("OPENAI_API_KEY") or "").strip()

if not gemini_key and not openai_key:
    print("No LLM key set. Add one to .env in project root:")
    print("  GEMINI_API_KEY=your_gemini_key   (get at https://aistudio.google.com/apikey)")
    print("  OPENAI_API_KEY=sk-proj-...        (get at https://platform.openai.com/api-keys)")
    sys.exit(1)


def test_gemini():
    if not gemini_key:
        return False, None
    if "\n" in gemini_key or "\r" in gemini_key:
        return False, "GEMINI_API_KEY contains a newline. Put the entire key on one line in .env"
    print("Calling Google Gemini...")
    try:
        import google.generativeai as genai
        genai.configure(api_key=gemini_key)
        for model_id in ("gemini-2.0-flash", "gemini-1.5-flash", "gemini-pro"):
            try:
                model = genai.GenerativeModel(model_id)
                response = model.generate_content("Reply with exactly: OK")
                reply = (response.text or "").strip()
                print("OK: Gemini is working (%s). Reply: %r" % (model_id, reply))
                return True, None
            except Exception as e:
                if "404" in str(e) or "not found" in str(e).lower():
                    continue
                raise
    except Exception as e:
        err = str(e)
        if "429" in err or "quota" in err.lower() or "RESOURCE_EXHAUSTED" in err:
            return False, (
                "Gemini quota exceeded. Check https://aistudio.google.com/ and billing. "
                "Your pipeline will still run using fallback themes until quota resets."
            )
        if "401" in err or "403" in err or "invalid" in err.lower() or "API key" in err:
            return False, "Invalid Gemini API key. Get one at https://aistudio.google.com/apikey"
        return False, err


def test_openai():
    if not openai_key:
        return False, None
    if "\n" in openai_key or "\r" in openai_key:
        return False, "OPENAI_API_KEY contains a newline. Put the entire key on one line in .env"
    if not openai_key.startswith("sk-"):
        return False, "OPENAI_API_KEY should start with sk-. Check .env (no spaces after =)."
    print("Calling OpenAI (gpt-4o-mini)...")
    try:
        from openai import OpenAI
        client = OpenAI(api_key=openai_key)
        r = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Reply with exactly: OK"}],
            max_tokens=10,
        )
        reply = (r.choices[0].message.content or "").strip()
        print("OK: OpenAI is working. Reply: %r" % reply)
        return True, None
    except Exception as e:
        err = str(e)
        if "401" in err or "invalid_api_key" in err or "Incorrect API key" in err:
            return False, "OpenAI API key invalid. Get one at https://platform.openai.com/api-keys"
        if "429" in err or "insufficient_quota" in err or "exceeded your current quota" in err:
            return False, "OpenAI quota exceeded. Add billing at https://platform.openai.com/account/billing"
        return False, err


# Prefer Gemini if set, else OpenAI
if gemini_key:
    ok, msg = test_gemini()
    if ok:
        sys.exit(0)
    if msg:
        print("FAIL: %s" % msg)
    if openai_key:
        print("Trying OpenAI instead...")
        ok2, msg2 = test_openai()
        if ok2:
            sys.exit(0)
        if msg2:
            print("OpenAI also failed: %s" % msg2)
    sys.exit(1)
else:
    ok, msg = test_openai()
    if ok:
        sys.exit(0)
    print("FAIL: %s" % (msg or "Unknown error"))
    sys.exit(1)
