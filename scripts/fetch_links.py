"""Download the zips for a batch of stations given as JSON in the ITEMS env var.

ITEMS = [{"url": "...", "type": "radio|talk|music", "name": "optional"}, ...]
imgur.gg share pages (imgur.gg/f/ID) are turned into their direct b.imgur.gg file link.
Writes the zips to _incoming/ plus _incoming/meta.json (zip file name -> type and name).
"""
import json, os, re, subprocess, sys, urllib.parse as up
from pathlib import Path

out = Path("_incoming")
out.mkdir(exist_ok=True)
items = json.loads(os.environ.get("ITEMS") or "[]")
# old style: space separated links, all radio
for link in (os.environ.get("URLS") or "").replace(",", " ").split():
    items.append({"url": link, "type": "radio"})
meta = {}
for n, it in enumerate(items, 1):
    url = (it.get("url") or "").strip()
    kind = it.get("type") if it.get("type") in ("radio", "talk", "music") else "radio"
    if not url:
        continue
    if re.match(r"^https?://(www\.)?imgur\.gg/f/", url):
        page = subprocess.run(["curl", "-fsL", url], capture_output=True, text=True).stdout
        m = re.search(r"https://b\.imgur\.gg/[^\"'<> ]+", page)
        if not m:
            print(f"::error::Couldn't find the file link on {url}. Use the b.imgur.gg link from its View File button instead.")
            sys.exit(1)
        print(f"Resolved {url} -> {m.group(0)}")
        url = m.group(0)
    base = os.path.basename(up.unquote(up.urlparse(url).path))
    if "imgur.gg" in url:
        base = re.sub(r"^[A-Za-z0-9]{6,8}-", "", base)
    base = re.sub(r"[^A-Za-z0-9._ -]", "", base.replace("_", " ")).strip() or "Station"
    if not base.lower().endswith(".zip"):
        base += ".zip"
    fname = f"{n:02d} {base}"
    print(f"Downloading {fname} ({kind})")
    subprocess.run(["curl", "-fL", "--retry", "3", "-sS", "-o", str(out / fname), url], check=True)
    meta[fname] = {"type": kind, "name": (it.get("name") or "").strip()}
(out / "meta.json").write_text(json.dumps(meta, indent=1))
