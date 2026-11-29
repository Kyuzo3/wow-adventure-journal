"""Generate a journal illustration through the Gemini API.

Not used today: the Gemini API free tier gives 0 images (tested 2026-11-25), so this only works with
billing, which needs the user's yes in chat. Images are made in the Gemini web app in the user's
Chrome instead (docs/ART_STYLE.md). Cloudflare was tried as a backup and removed at the user's request.

Usage (only after the user approved the cost):
  py -I scripts/gen_image.py --prompt-file <prompt.txt> --out <png> --ref <character> --ref journal/style/house-style.webp --allow-paid

The key (GEMINI_API_KEY) is read from the environment or the Windows user environment, never printed.
"""
import argparse, base64, json, mimetypes, os, sys, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import KIT, ROOT  # noqa: E402  (ROOT = your journal folder, KIT = this kit)
GEMINI_DEFAULT = "gemini-2.5-flash-image"
GEMINI_API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def env(name, required=True):
    v = os.environ.get(name)
    if not v and sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                v = winreg.QueryValueEx(k, name)[0]
        except OSError:
            v = None
    if not v and required:
        sys.exit(f"{name} is not set. See docs/SETUP.md.")
    return (v or "").strip()


def run_gemini(a, prompt):
    model = a.model or GEMINI_DEFAULT
    if not a.allow_paid:
        sys.exit("Refusing Gemini API: its free tier gives 0 images, so it would cost money. "
                 "Ask the user first (CLAUDE.md, cost rule), then pass --allow-paid.")
    parts = []
    for p in a.ref:
        with open(p, "rb") as f:
            parts.append({"inline_data": {"mime_type": mimetypes.guess_type(p)[0] or "image/png",
                                          "data": base64.b64encode(f.read()).decode()}})
    parts.append({"text": prompt})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE", "TEXT"], "imageConfig": {"aspectRatio": "16:9"}}}
    req = urllib.request.Request(GEMINI_API.format(model=model), data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": env("GEMINI_API_KEY")})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode(errors='replace')[:1200]}")
    for cand in res.get("candidates", []):
        for p in cand.get("content", {}).get("parts", []):
            data = p.get("inlineData") or p.get("inline_data")
            if data:
                return base64.b64decode(data["data"])
    sys.exit("No image returned: " + json.dumps(res)[:1500])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref", action="append", default=[], help="character reference first, style reference last")
    ap.add_argument("--model")
    ap.add_argument("--allow-paid", action="store_true")
    a = ap.parse_args()
    with open(a.prompt_file, encoding="utf-8") as f:
        prompt = " ".join(f.read().split())
    data = run_gemini(a, prompt)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "wb") as f:
        f.write(data)
    print(f"saved {a.out} (gemini {a.model or GEMINI_DEFAULT})")


if __name__ == "__main__":
    main()
