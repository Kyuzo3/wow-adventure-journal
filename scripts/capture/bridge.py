"""Picture bridge: ChatGPT Images in the Claude app's own browser pane, with no screenshots, no
clipboard and no save window.

The pane's page may not call this computer in the background, but it may navigate to it and send it
a form. So:

  to ChatGPT   the pane opens  http://127.0.0.1:8781/give?n=a.png,b.webp&back=<chatgpt url>
               and comes straight back to <chatgpt url>#ajrefs=<name>:<base64>|...; a small script
               on the ChatGPT page turns that into files on ChatGPT's own "attach" input.
  from ChatGPT a small script on the ChatGPT page sends the finished picture as a form to
               http://127.0.0.1:8781/in; it is saved full size and the page returns to the chat.

The page scripts and the steps are in docs/ART_STYLE.md ("ChatGPT in the app's browser pane").

  py -I scripts/capture/bridge.py serve [port]     run by .claude/launch.json -> "picture-bridge"
  py -I scripts/capture/bridge.py put <file>...    copy pictures into the out folder (big ones as JPEG)
  py -I scripts/capture/bridge.py clear            empty the in and out folders

Folders: %TEMP%/AdventureJournal/bridge/out (to ChatGPT) and .../in (from ChatGPT). It listens on
127.0.0.1 only, only sends back to https://chatgpt.com/, and only serves files from out by plain name.
"""
import base64, json, os, re, shutil, subprocess, sys, tempfile, urllib.parse
from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.join(tempfile.gettempdir(), "AdventureJournal", "bridge")
OUT, IN = os.path.join(BASE, "out"), os.path.join(BASE, "in")
CHAT = "https://chatgpt.com/"
NAME = re.compile(r"^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,119}$")
LIMIT = 1_400_000      # one trip carries about this many bytes (a URL holds at most 2 MB of text)
MAX_IN = 40_000_000


def safe_back(url):
    return url if isinstance(url, str) and url.startswith(CHAT) else CHAT


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", location=None):
        self.send_response(code)
        if location:
            self.send_header("Location", location)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/give":
            back = safe_back(q.get("back", [CHAT])[0])
            parts, total = [], 0
            for n in q.get("n", [""])[0].split(","):
                p = os.path.join(OUT, n)
                if not NAME.match(n) or not os.path.isfile(p):
                    continue
                data = open(p, "rb").read()
                total += len(data)
                parts.append(n + ":" + base64.b64encode(data).decode())
            if total > LIMIT:
                self._send(413, f"too much for one trip ({total} bytes); send fewer files".encode())
                return
            frag = "ajrefs=" + "|".join(parts)
            page = "<!doctype html><title>bridge</title><script>location.replace(%s + '#' + %s)</script>" % (
                json.dumps(back), json.dumps(frag))
            self._send(200, page.encode(), "text/html; charset=utf-8")
        elif u.path == "/ping":
            self._send(200, b"ok")
        else:
            self._send(404, b"not found")

    def do_POST(self):
        if urllib.parse.urlparse(self.path).path != "/in":
            self._send(404); return
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_IN:
            self._send(400, b"bad size"); return
        raw = b"Content-Type: " + self.headers.get("Content-Type", "").encode() + b"\r\n\r\n" + self.rfile.read(n)
        fields = {}
        for part in BytesParser(policy=default).parsebytes(raw).iter_parts():
            fields[part.get_param("name", header="content-disposition")] = part.get_payload(decode=True) or b""
        name = fields.get("name", b"").decode(errors="ignore")
        data = fields.get("data", b"").split(b",", 1)[-1]
        if not NAME.match(name) or not data:
            self._send(400, b"bad form"); return
        os.makedirs(IN, exist_ok=True)
        with open(os.path.join(IN, name), "wb") as f:
            f.write(base64.b64decode(data))
        print(f"bridge: saved {name}", flush=True)
        self._send(303, location=safe_back(fields.get("back", b"").decode(errors="ignore")))

    def log_message(self, fmt, *args):
        pass


def to_jpeg(src, dst):
    """Big pictures go as JPEG (quality 90, then smaller sides until they fit one trip)."""
    ps = (
        "Add-Type -AssemblyName System.Drawing;"
        "$s=[System.Drawing.Image]::FromFile($env:AJ_SRC);"
        "$enc=[System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders()|?{$_.MimeType -eq 'image/jpeg'};"
        "$p=New-Object System.Drawing.Imaging.EncoderParameters 1;"
        "$p.Param[0]=New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality,[long]90);"
        "$k=1.0;do{$w=[int]($s.Width*$k);$h=[int]($s.Height*$k);$b=New-Object System.Drawing.Bitmap $w,$h;"
        "$g=[System.Drawing.Graphics]::FromImage($b);$g.InterpolationMode='HighQualityBicubic';$g.DrawImage($s,0,0,$w,$h);$g.Dispose();"
        "$b.Save($env:AJ_DST,$enc,$p);$b.Dispose();$k=$k*0.85}while((Get-Item $env:AJ_DST).Length -gt %d -and $k -gt 0.3);$s.Dispose()"
    ) % LIMIT
    env = dict(os.environ, AJ_SRC=os.path.abspath(src), AJ_DST=os.path.abspath(dst))
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env, check=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def put(files):
    os.makedirs(OUT, exist_ok=True)
    done = []
    for f in files:
        base = re.sub(r"[^A-Za-z0-9_.-]", "-", os.path.basename(f)).lstrip(".-") or "picture"
        if os.path.getsize(f) <= LIMIT:
            dst = os.path.join(OUT, base); shutil.copyfile(f, dst)
        else:
            dst = os.path.join(OUT, os.path.splitext(base)[0] + ".jpg"); to_jpeg(f, dst)
        done.append({"name": os.path.basename(dst), "bytes": os.path.getsize(dst)})
    print(json.dumps({"out": OUT, "files": done, "trip_limit": LIMIT}, indent=2))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if cmd == "serve":
        os.makedirs(OUT, exist_ok=True); os.makedirs(IN, exist_ok=True)
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8781
        print(f"bridge on 127.0.0.1:{port}  out={OUT}  in={IN}", flush=True)
        ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
    elif cmd == "put":
        put(sys.argv[2:])
    elif cmd == "clear":
        for d in (OUT, IN):
            shutil.rmtree(d, ignore_errors=True); os.makedirs(d, exist_ok=True)
        print(json.dumps({"cleared": BASE}))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
