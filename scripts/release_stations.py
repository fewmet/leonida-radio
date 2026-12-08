"""Unpack station zips into media/ so GitHub Pages can stream every song.

Called by .github/workflows/release-stations.yml. Zips come from a published
release (attached files) or from download links. Each audio file is written to
$MEDIA_OUT/media/<section>/<station>/<file>; the workflow copies that into the
repo and merges _delta.json into release-stations.json. (Release files can't be
streamed by a web page, so songs live in the site itself.)
"""
import json, os, re, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DELTA = ROOT / "_delta.json"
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


def strip_wrappers(paths):
    """Drop a wrapper folder that every file shares when it's clearly a container
    ("Radio Stations/A/x.mp3" -> "A/x.mp3"). A plain station folder with its own
    subfolders ("Flash Mix/Songs/x.mp3") stays one station."""
    paths = [list(p) for p in paths]
    generic = re.compile(r"station|radio|music|podcast|talk|show|pack|collection|archive|all", re.I)
    while paths and all(len(p) > 2 for p in paths) and len({p[0] for p in paths}) == 1 and generic.search(paths[0][0]):
        paths = [p[1:] for p in paths]
    return paths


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
    stations = {}
    meta_file = Path(zips[0]).parent / "meta.json" if zips else None
    meta = json.loads(meta_file.read_text()) if meta_file and meta_file.exists() else {}
    out_root = Path(os.environ.get("MEDIA_OUT", ROOT / "_media"))
    existing = set()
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
            raw = [[p for p in i.filename.replace("\\", "/").split("/") if p and p not in (".", "..")] for i in infos]
            if not any(d.strip().lower() == "radio" for p in raw for d in p[:-1]):
                raw = strip_wrappers(raw)
            found = {station_for(zip_name, p) for p in raw}
            rename = m.get("name") if m.get("name") and len(found) == 1 else None
            for info, parts in zip(infos, raw):
                station = rename or station_for(zip_name, parts)
                base = parts[-1]
                rel = f"media/{kind}/{safe(station)}/{safe(base)}"
                n = 2
                while rel in existing or (ROOT / rel).exists():
                    stem, ext = os.path.splitext(safe(base))
                    rel = f"media/{kind}/{safe(station)}/{stem}-{n}{ext}"
                    n += 1
                dest = out_root / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as src, open(dest, "wb") as out:
                    while chunk := src.read(1 << 20):
                        out.write(chunk)
                if dest.stat().st_size > 95 * 1024 * 1024:
                    print(f"::warning::Skipped {base}: over 95 MB, too big for GitHub")
                    dest.unlink()
                    continue
                existing.add(rel)
                st = stations.setdefault((kind, station), {"name": station, "cat": kind, "tracks": []})
                st["tracks"].append({
                    "name": os.path.splitext(base)[0],
                    "path": rel,
                    "size": dest.stat().st_size,
                })
                added += 1
                print(f"saved [{kind}] {station} / {base}")
    DELTA.write_text(json.dumps({"stations": list(stations.values())}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"added {added} songs")


if __name__ == "__main__":
    main(sys.argv[1:])
