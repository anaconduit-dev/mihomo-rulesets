from pathlib import Path
import ipaddress
import yaml
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
errors = []

for item in manifest["providers"]:
    path = ROOT / item["source"]
    if not path.exists():
        errors.append(f"{item['name']}: missing file {item['source']}")
        continue
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        payload = doc.get("payload")
        if not isinstance(payload, list):
            raise ValueError("payload must be a YAML list")
        if item["behavior"] == "ipcidr":
            expected = 4 if item["name"].endswith("ipv4") else 6
            for value in payload:
                net = ipaddress.ip_network(value, strict=False)
                if net.version != expected:
                    raise ValueError(f"{value} is not IPv{expected}")
        elif item["behavior"] == "domain":
            for value in payload:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"invalid domain item: {value!r}")
        else:
            raise ValueError(f"unsupported behavior: {item['behavior']}")
    except Exception as exc:
        errors.append(f"{item['name']}: {exc}")

if errors:
    print("\n".join(f"ERROR: {e}" for e in errors))
    sys.exit(1)
print(f"Validated {len(manifest['providers'])} providers.")
