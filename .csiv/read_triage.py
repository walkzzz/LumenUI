import json
from pathlib import Path

d = json.loads(Path(r"D:\forMoonbit365\LumenUI\.csiv\triage.json").read_text(encoding="utf-8"))
print("keys:", list(d.keys()))
for k in ("closable", "needsAsset", "undecided", "onlyInJson", "onlyInJsonl"):
    v = d.get(k)
    if isinstance(v, list):
        print(k, len(v))
        for x in v:
            if isinstance(x, dict):
                print("   ", x.get("id"), x.get("severity"), (x.get("summary") or "")[:70])
