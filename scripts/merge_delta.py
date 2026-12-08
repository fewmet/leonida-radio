"""Merge _delta.json (songs a job just uploaded) into release-stations.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
manifest = ROOT / "release-stations.json"
delta = json.loads((ROOT / "_delta.json").read_text("utf-8"))
data = json.loads(manifest.read_text("utf-8")) if manifest.exists() else {"stations": []}
by_key = {(s.get("cat", "radio"), s["name"]): s for s in data["stations"]}
for st in delta["stations"]:
    key = (st.get("cat", "radio"), st["name"])
    if key in by_key:
        have = {t.get("path") or t.get("url") for t in by_key[key]["tracks"]}
        by_key[key]["tracks"] += [t for t in st["tracks"] if (t.get("path") or t.get("url")) not in have]
    else:
        data["stations"].append(st)
        by_key[key] = st
data["stations"].sort(key=lambda s: (s.get("cat", "radio"), s["name"].lower()))
manifest.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"merged {sum(len(s['tracks']) for s in delta['stations'])} songs")
