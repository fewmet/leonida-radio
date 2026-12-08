"""Turn station zips into individually playable songs stored as GitHub Release assets.

Called by .github/workflows/release-stations.yml. Zips come from a published
release (attached files) or from a download link. Each audio file inside is
uploaded to the release on its own, then release-stations.json is updated so
the site can stream them. The original zips are removed from the release.
"""
import json, os, re, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "release-stations.json"
AUDIO = re.compile(r"\.(mp3|ogg|oga|opus|wav|m4a|aac|flac|webm|weba|m4b)$", re.I)
REPO = os.environ["GITHUB_REPOSITORY"]
TAG = os.environ["TAG"]


def gh(*args, capture=False):
    r = subprocess.run(["gh", *args], check=True, text=True, capture_output=capture)
    return r.stdout if capture else None


def station_for(zip_name, parts):
    dirs = parts[:-1]
    idx = max((i for i, d in enumerate(dirs) if d.strip().lower() == "radio"), default=-1)
    if idx >= 0:
        return dirs[idx + 1] if idx + 1 < len(dirs) else zip_name
    return dirs[0] if dirs else zip_name


def safe(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", s).strip("-.") or "file"


def kind_from_name(name):
    low = name.lower()
    if "(podcast)" in low or "(talk)" in low:
        return "talk"
    if "(music)" in low:
        return "music"
    return "radio"


def main(zips):
    data = json.loads(MANIFEST.read_text("utf-8")) if MANIFEST.exists() else {"stations": []}
    stations = {(s.get("cat", "radio"), s["name"]): s for s in data["stations"]}
    meta_file = Path(zips[0]).parent / "meta.json" if zips else None
    meta = json.loads(meta_file.read_text()) if meta_file and meta_file.exists() else {}
    existing = {a["name"] for a in json.loads(gh("release", "view", TAG, "-R", REPO, "--json", "assets", capture=True))["assets"]}
    work = ROOT / "_unpacked"
    work.mkdir(exist_ok=True)
    added = 0
    for zpath in zips:
        zpath = Path(zpath)
        if not zipfile.is_zipfile(zpath):
            print(f"::error::{zpath.name} is not a zip file (if it came from a link, the link has to download the file directly)")
            continue
        m = meta.get(zpath.name, {})
        kind = m.get("type") or kind_from_name(zpath.name)
        zip_name = re.sub(r"\.zip$", "", zpath.name, flags=re.I)
        zip_name = re.sub(r"^\d\d ", "", zip_name) if m else zip_name
        zip_name = re.sub(r"\s*\((podcast|talk|music|radio)\)\s*", " ", zip_name, flags=re.I).strip() or "Station"
        with zipfile.ZipFile(zpath) as z:
            infos = sorted((i for i in z.infolist() if not i.is_dir() and AUDIO.search(i.filename) and "__MACOSX" not in i.filename),
                           key=lambda i: i.filename.lower())
            split = lambda i: [p for p in i.filename.replace("\\", "/").split("/") if p and p not in (".", "..")]
            found = {station_for(zip_name, split(i)) for i in infos}
            rename = m.get("name") if m.get("name") and len(found) == 1 else None
            for info in infos:
                parts = split(info)
                station = rename or station_for(zip_name, parts)
                base = parts[-1]
                asset = safe(station) + "__" + safe(base)
                n = 2
                while asset in existing:
                    stem, ext = os.path.splitext(safe(base))
                    asset = f"{safe(station)}__{stem}-{n}{ext}"
                    n += 1
                dest = work / asset
                with z.open(info) as src, open(dest, "wb") as out:
                    while chunk := src.read(1 << 20):
                        out.write(chunk)
                gh("release", "upload", TAG, str(dest), "-R", REPO, "--clobber")
                existing.add(asset)
                st = stations.setdefault((kind, station), {"name": station, "cat": kind, "tracks": []})
                st["tracks"].append({
                    "name": os.path.splitext(base)[0],
                    "url": f"https://github.com/{REPO}/releases/download/{TAG}/{asset}",
                    "size": dest.stat().st_size,
                    "release": TAG,
                })
                dest.unlink()
                added += 1
                print(f"uploaded [{kind}] {station} / {base}")
    data["stations"] = sorted(stations.values(), key=lambda s: (s.get("cat", "radio"), s["name"].lower()))
    MANIFEST.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"added {added} songs")


if __name__ == "__main__":
    main(sys.argv[1:])
