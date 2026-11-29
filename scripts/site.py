"""Your journal as a website (GitHub Pages): the same page as the artifact, at a link anyone can open.

Optional. Nothing here runs unless the player set the website up; a journal without it works the same.

  py -I scripts/site.py status             # is a website set up? (repo, link, GitHub account)
  py -I scripts/site.py create <repo-name> --user <github-login>
        # make the public GitHub repository, turn on GitHub Pages, remember it (first time only)
  py -I scripts/site.py export [--out DIR] # write the website folder (default <kit>/.website), no upload
  py -I scripts/site.py preview            # the same, plus pictures not uploaded yet (drafts too), into
                                           # <kit>/.preview, for trying a change on a local test page
                                           # (.claude/launch.json -> journal-test) before publishing
  py -I scripts/site.py publish            # export and upload (replaces the previous version).
                                           # Not set up -> prints {"website": "not set up"} and does nothing.

What goes online: only what the page shows (the page, site/data/journal.json and the web copies of the
pictures it uses). Never settings, the WoW path, the account, add-on records or out-of-character notes.
The website repository keeps no history: each publish replaces the last (your journal keeps the history),
so old pictures never pile up there.

Settings: journal/config/journal.json -> "website": {"repo": "<owner>/<name>", "url": "..."};
          journal/config/local.json   -> "github_user": the GitHub login used to upload (per machine).
Uses the GitHub CLI (gh) signed in with that login; it never changes which account gh uses by default.
"""
import contextlib, json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import KIT, ROOT  # noqa: E402
import build  # noqa: E402

OUT = os.path.join(KIT, ".website")
PREVIEW = os.path.join(KIT, ".preview")
CFG = os.path.join(ROOT, "config", "journal.json")
LOCAL = os.path.join(ROOT, "config", "local.json")
HEAD = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n')


def rd(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def wr(p, d):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
        f.write("\n")


def settings():
    cfg, loc = rd(CFG, {}), rd(LOCAL, {})
    return cfg.get("website") or {}, loc.get("github_user")


def safe_name(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", s).strip("-")


def url_map(out_img):
    """{asset url: relative path on the website}, copying each web copy into out_img."""
    m = {}
    for oid, folder, path, d, keys in build.owners():
        pub = d.get("published", {})
        for k in keys:
            if k in pub:
                wc = build.web_copy(folder, k)
                if wc:
                    rel = "img/" + safe_name(oid) + "/" + os.path.basename(wc)
                    os.makedirs(os.path.join(out_img, safe_name(oid)), exist_ok=True)
                    shutil.copyfile(wc, os.path.join(out_img, safe_name(oid), os.path.basename(wc)))
                    m[pub[k]] = rel
    store = rd(os.path.join(ROOT, "data", "worldpvp.json"), {})
    pubs = dict(store.get("published") or {})
    if url_map_pvp_extra:
        for c in store.get("characters", {}).values():
            for enc in c.get("encounters", []):
                for sh in enc.get("shots") or []:
                    pubs.setdefault(sh["file"], "/_blob/preview-pvp-" + safe_name(sh["file"]))
    for f, u in pubs.items():
        wc = os.path.join(ROOT, "pvp", "shots", "web", f)
        if os.path.exists(wc):
            os.makedirs(os.path.join(out_img, "pvp"), exist_ok=True)
            shutil.copyfile(wc, os.path.join(out_img, "pvp", os.path.basename(wc)))
            m[u] = "img/pvp/" + os.path.basename(wc)
    return m


def swap(v, m, missing):
    if isinstance(v, dict):
        return {k: swap(x, m, missing) for k, x in v.items()}
    if isinstance(v, list):
        return [swap(x, m, missing) for x in v]
    if isinstance(v, str) and v.startswith("/_blob/"):
        if v in m:
            return m[v]
        missing.add(v)
    return v


def preview_mode():
    """Treat every picture as uploaded (in memory only) so the local test page shows drafts too."""
    real_owners, real_pvp = build.owners, build.pvp_for_page
    build.INCLUDE_DRAFTS = True  # unfinished adventures ("draft": true) show here only
    build.OUT = os.path.join(KIT, ".preview-build", "journal.json")  # never site/data, which gets published

    def owners():
        for oid, folder, path, d, keys in real_owners():
            pub = dict(d.get("published", {}))
            for k in keys:
                pub.setdefault(k, "/_blob/preview-" + safe_name(oid + "-" + k))
            yield oid, folder, path, {**d, "published": pub}, keys

    def pvp_for_page(store):
        pub = dict(store.get("published", {}))
        for c in store.get("characters", {}).values():
            for enc in c.get("encounters", []):
                for sh in enc.get("shots") or []:
                    pub.setdefault(sh["file"], "/_blob/preview-pvp-" + safe_name(sh["file"]))
        return real_pvp({**store, "published": pub})
    build.owners, build.pvp_for_page = owners, pvp_for_page
    global url_map_pvp_extra
    url_map_pvp_extra = True


url_map_pvp_extra = False


def export(out=OUT):
    out = os.path.abspath(out)
    if os.path.isdir(out):  # keep the upload history folder (.git), replace the rest
        for x in os.listdir(out):
            if x != ".git":
                p = os.path.join(out, x)
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)  # a folder in use stays, emptied
    os.makedirs(os.path.join(out, "data"), exist_ok=True)
    with contextlib.redirect_stdout(sys.stderr):
        build.build()  # fresh site/data/journal.json
    data = rd(build.OUT)
    m = url_map(os.path.join(out, "img"))
    missing = set()
    data = swap(data, m, missing)
    data.pop("artifact_url", None)
    wr(os.path.join(out, "data", "journal.json"), data)
    shutil.copyfile(os.path.join(KIT, "site", "img", "azeroth-classic.jpg"), os.path.join(out, "img", "azeroth-classic.jpg"))
    page = open(os.path.join(KIT, "site", "index.html"), encoding="utf-8").read()
    page = re.sub(r'<meta name="claude:[^>]*>\n?', "", page)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(HEAD + page + "\n</body>\n</html>\n")
    open(os.path.join(out, ".nojekyll"), "w").close()  # serve files as they are
    n = sum(len(fs) for _, _, fs in os.walk(os.path.join(out, "img")))
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) if ".git" not in r for f in fs)
    return {"folder": out, "pictures": n, "size_mb": round(size / 1048576, 1), "not_on_website": len(missing)}


def gh_env(user):
    """Environment for gh/git as <user>, without touching gh's default account."""
    tok = subprocess.run(["gh", "auth", "token", "--user", user], capture_output=True, text=True)
    if tok.returncode or not tok.stdout.strip():
        sys.exit(json.dumps({"error": f"GitHub account {user} is not signed in on this computer (gh auth login)"}))
    return {**os.environ, "GH_TOKEN": tok.stdout.strip()}


def helper(user):
    """git credential helper that answers only with <user>'s gh sign-in (gh's default account untouched)."""
    return '!f(){ GH_TOKEN=$(gh auth token --user %s) gh auth git-credential "$@"; }; f' % user


def git(out, *a, env=None):
    return subprocess.run(["git", "-C", out, *a], check=True, capture_output=True, text=True, env=env)


def publish():
    site, user = settings()
    if not site.get("repo") or not user:
        print(json.dumps({"website": "not set up"}))
        return
    res = export()
    if res["size_mb"] > 900:
        print(json.dumps({"warning": f"the website is {res['size_mb']} MB; GitHub Pages allows 1 GB. "
                                     "Ask the player about smaller pictures (docs/WEBSITE.md)."}), file=sys.stderr)
    out, env = res["folder"], gh_env(user)
    remote = f"https://github.com/{site['repo']}.git"
    if not os.path.isdir(os.path.join(out, ".git")):
        git(out, "init", "-q")
    git(out, "config", "user.name", user)
    git(out, "config", "user.email", noreply(user, env))
    subprocess.run(["git", "-C", out, "config", "--unset-all", "credential.helper"], capture_output=True)
    git(out, "config", "--add", "credential.helper", "")  # only gh, signed in as <user>, gives the password
    git(out, "config", "--add", "credential.helper", helper(user))
    git(out, "checkout", "-q", "--orphan", "publish")
    git(out, "add", "-A")
    git(out, "commit", "-q", "-m", "Journal website")
    git(out, "branch", "-q", "-M", "main")
    for b in [x.strip(" *") for x in git(out, "branch").stdout.split()]:
        if b and b != "main":
            git(out, "branch", "-q", "-D", b)
    git(out, "push", "-q", "--force", remote, "main")
    print(json.dumps({**res, "uploaded": site["repo"], "url": site.get("url")}, indent=2))


def noreply(user, env):
    r = subprocess.run(["gh", "api", "user", "--jq", ".id"], capture_output=True, text=True, env=env)
    uid = r.stdout.strip()
    return f"{uid}+{user}@users.noreply.github.com" if uid.isdigit() else f"{user}@users.noreply.github.com"


def create(name, user):
    env = gh_env(user)
    repo = f"{user}/{name}"
    r = subprocess.run(["gh", "repo", "view", repo], capture_output=True, text=True, env=env)
    if r.returncode:
        subprocess.run(["gh", "repo", "create", repo, "--public", "--description",
                        "My World of Warcraft adventure journal, made with Claude and the WoW Adventure Journal kit"],
                       check=True, capture_output=True, text=True, env=env)
    cfg, loc = rd(CFG, {}), rd(LOCAL, {})
    url = f"https://{user.lower()}.github.io/{name}/"
    cfg["website"] = {"repo": repo, "url": url}
    loc["github_user"] = user
    wr(CFG, cfg); wr(LOCAL, loc)
    publish()  # Pages needs a branch to serve
    p = subprocess.run(["gh", "api", "-X", "POST", f"repos/{repo}/pages", "-f", "source[branch]=main", "-f", "source[path]=/"],
                       capture_output=True, text=True, env=env)
    print(json.dumps({"repo": repo, "url": url, "pages": "on" if p.returncode == 0 or "already" in p.stderr + p.stdout else p.stderr.strip(),
                      "note": "the first time, GitHub needs a minute or two before the link works"}, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["status"]:
        site, user = settings()
        print(json.dumps({"website": site or "not set up", "github_user": user}, indent=2))
    elif a[:1] == ["preview"]:
        preview_mode()
        print(json.dumps(export(PREVIEW), indent=2))
    elif a[:1] == ["export"]:
        print(json.dumps(export(a[2] if a[1:2] == ["--out"] and len(a) > 2 else OUT), indent=2))
    elif a[:1] == ["publish"]:
        publish()
    elif a[:1] == ["create"] and len(a) == 4 and a[2] == "--user":
        create(a[1], a[3])
    else:
        sys.exit(__doc__)
