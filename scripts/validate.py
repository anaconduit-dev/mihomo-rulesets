from pathlib import Path
import ipaddress
import json
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads(
    (ROOT / "manifest.json").read_text(encoding="utf-8")
)
catalog = yaml.safe_load(
    (ROOT / "sources" / "external-rulesets.yaml").read_text(
        encoding="utf-8"
    )
) or {}

errors = []
names = set()
paths = set()

ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"


def check_unique(name, path, source):
    if name in names:
        errors.append(f"{source}: duplicate name {name}")
    names.add(name)

    if path in paths:
        errors.append(f"{source}: duplicate output path {path}")
    paths.add(path)


# Validate local providers.
for item in manifest["providers"]:
    name = item.get("name", "<unnamed>")
    source = item.get("source", "")

    check_unique(name, source, "manifest")

    path = ROOT / source
    if not path.is_file():
        errors.append(f"{name}: missing file {source}")
        continue

    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        payload = doc.get("payload")

        if not isinstance(payload, list) or not payload:
            raise ValueError("payload must be a non-empty YAML list")

        behavior = item.get("behavior")

        if behavior == "ipcidr":
            expected = item.get("ip_version")
            if expected not in (4, 6):
                raise ValueError("ip_version must be 4 or 6")

            for value in payload:
                net = ipaddress.ip_network(value, strict=False)
                if net.version != expected:
                    raise ValueError(f"{value} is not IPv{expected}")

        elif behavior in ("domain", "classical"):
            for value in payload:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"invalid {behavior} item: {value!r}")

                if behavior == "classical":
                    if not value.startswith(("AND,", "OR,", "NOT,")):
                        raise ValueError(f"unsupported classical rule: {value}")

                    if value.count("(") != value.count(")"):
                        raise ValueError(f"unbalanced parentheses: {value}")

            if behavior == "classical" and item.get("build_mrs", False):
                raise ValueError("classical providers must remain YAML-only")

        else:
            raise ValueError(f"unsupported behavior: {behavior}")

    except Exception as exc:
        errors.append(f"{name}: {exc}")


# Validate external source catalog.
for item in catalog.get("sources", []):
    if item.get("format") == "domainlist":
        continue

    if item.get("format") != "mrs":
        errors.append(
            f"{item.get('name', '<unnamed>')}: unsupported external format"
        )
        continue

    name = item.get("name", "<unnamed>")
    output = item.get("output", "")

    check_unique(name, output, "external catalog")

    if item.get("behavior") not in ("domain", "ipcidr"):
        errors.append(f"{name}: unsupported MRS behavior")

    if not item.get("url", "").startswith("https://"):
        errors.append(f"{name}: source URL must use HTTPS")

    path = ROOT / output
    if not path.is_file():
        errors.append(f"{name}: missing external MRS file {output}")
        continue

    try:
        with path.open("rb") as handle:
            if handle.read(4) != ZSTD_MAGIC:
                raise ValueError("invalid Zstandard/MRS signature")
    except Exception as exc:
        errors.append(f"{name}: {exc}")


if errors:
    print("\n".join(f"ERROR: {error}" for error in errors))
    sys.exit(1)

print(
    f"Validated {len(manifest['providers'])} local providers "
    f"and {sum(1 for x in catalog.get('sources', []) if x.get('format') == 'mrs')} "
    f"external MRS files."
)