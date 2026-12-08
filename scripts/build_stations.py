"""Unpack station zips in stations/ and rebuild stations.json for the site.

Layout (same as Radio.zip):
  stations/My Station.zip           -> zip with audio files at the top = one station named "My Station"
  stations/Pack.zip with folders    -> one station per top-level folder in the zip
  stations/Pack.zip with Radio/X/.. -> one station per folder inside Radio
  stations/My Station/*.mp3         -> plain folders work too
"""
import json, os, re, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIONS = ROOT / "stations"
AUDIO = re.compile(r"\.(mp3|ogg|oga|opus|wav|m4a|aac|flac|webm|weba|m4b)$", re.I)


def clean(part):
    part = re.sub(r'[<>:"|?*\x00-\x1f]', "", part).strip().strip(".")
    return part or "untitled"


def station_for(zip_name, parts):
    dirs = parts[:-1]
    idx = max((i for i, d in enumerate(dirs) if d.strip().lower() == "radio"), default=-1)
    if idx >= 0:
        rest = dirs[idx + 1:]
        return (rest[0], rest[1:]) if rest else (zip_name, [])
    if dirs:
        return dirs[0], dirs[1:]
    return zip_name, []


def strip_wrappers(paths):
    """Drop a wrapper folder that every file shares when it's clearly a container
    ("Radio Stations/A/x.mp3" -> "A/x.mp3"). A plain station folder with its own
    subfolders ("Flash Mix/Songs/x.mp3") stays one station."""
    paths = [list(p) for p in paths]
    generic = re.compile(r"station|radio|music|podcast|talk|show|pack|collection|archive|all", re.I)
    while paths and all(len(p) > 2 for p in paths) and len({p[0] for p in paths}) == 1 and generic.search(paths[0][0]):
        paths = [p[1:] for p in paths]
    return paths


def unpack(zpath):
    zip_name = zpath.stem
    with zipfile.ZipFile(zpath) as z:
        infos = [i for i in z.infolist() if not i.is_dir() and "__MACOSX" not in i.filename and AUDIO.search(i.filename)]
        raw = [[p for p in i.filename.replace("\\", "/").split("/") if p and p not in (".", "..")] for i in infos]
        if not any(d.strip().lower() == "radio" for p in raw for d in p[:-1]):
            raw = strip_wrappers(raw)
        for info, parts in zip(infos, raw):
            station, sub = station_for(zip_name, parts)
            dest = STATIONS.joinpath(clean(station), *[clean(s) for s in sub], clean(parts[-1]))
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(dest, "wb") as out:
                while chunk := src.read(1 << 20):
                    out.write(chunk)
            print("unpacked", dest.relative_to(ROOT))
    zpath.unlink()


def main():
    STATIONS.mkdir(exist_ok=True)
    for zpath in sorted(STATIONS.rglob("*.zip")):
        unpack(zpath)
    stations = []
    for d in sorted(p for p in STATIONS.iterdir() if p.is_dir()):
        tracks = [
            {"name": f.stem, "path": f.relative_to(ROOT).as_posix(), "size": f.stat().st_size}
            for f in sorted(d.rglob("*"), key=lambda p: p.as_posix().lower())
            if f.is_file() and AUDIO.search(f.name)
        ]
        if tracks:
            stations.append({"name": d.name, "tracks": tracks})
    # loose audio files directly in stations/ become one station
    loose = [f for f in sorted(STATIONS.iterdir()) if f.is_file() and AUDIO.search(f.name)]
    if loose:
        stations.append({"name": "Leonida Radio", "tracks": [
            {"name": f.stem, "path": f.relative_to(ROOT).as_posix(), "size": f.stat().st_size} for f in loose]})
    rel = ROOT / "release-stations.json"
    if rel.exists():
        by_key = {(s.get("cat", "radio"), s["name"]): s for s in stations}
        for rs in json.loads(rel.read_text("utf-8")).get("stations", []):
            key = (rs.get("cat", "radio"), rs["name"])
            if key in by_key:
                by_key[key]["tracks"] += rs["tracks"]
            else:
                stations.append(rs)
                by_key[key] = rs
    (ROOT / "stations.json").write_text(json.dumps({"stations": stations}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(stations)} stations in stations.json")


if __name__ == "__main__":
    main()
