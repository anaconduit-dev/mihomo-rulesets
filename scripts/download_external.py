from pathlib import Path
import sys
import tempfile

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "sources" / "external-rulesets.yaml"

ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"


def download_source(session, item):
    name = item["name"]
    url = item["url"]
    output = ROOT / item["output"]

    if output.suffix != ".mrs":
        raise ValueError(f"unexpected output extension: {output}")

    print(f"[{name}] Downloading...")

    response = session.get(url, timeout=(15, 120))
    response.raise_for_status()

    content = response.content

    if not content.startswith(ZSTD_MAGIC):
        raise ValueError(
            f"not a Zstandard-compressed MRS file; "
            f"first bytes: {content[:8]!r}"
        )

    if len(content) < 16:
        raise ValueError(f"file is unexpectedly small: {len(content)} bytes")

    output.parent.mkdir(parents=True, exist_ok=True)

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=output.parent,
            prefix=f".{output.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            handle.write(content)

        temp_path.replace(output)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()

    print(
        f"[{name}] Saved {len(content):,} bytes "
        f"-> {output.relative_to(ROOT)}"
    )


def main():
    catalog = yaml.safe_load(CATALOG.read_text(encoding="utf-8"))
    sources = [
        item for item in catalog["sources"]
        if item.get("format") == "mrs"
    ]

    if not sources:
        raise SystemExit("No MRS sources found")

    outputs = [item["output"] for item in sources]
    if len(outputs) != len(set(outputs)):
        raise SystemExit("Duplicate MRS output paths in catalog")

    session = requests.Session()
    session.headers["User-Agent"] = "mihomo-rulesets/2.0"

    errors = []

    for item in sources:
        try:
            download_source(session, item)
        except Exception as exc:
            errors.append(f"{item['name']}: {exc}")
            print(f"[ERROR] {item['name']}: {exc}", file=sys.stderr)

    if errors:
        print("\nDownload failed:", file=sys.stderr)
        for error in errors:
            print(f" - {error}", file=sys.stderr)
        sys.exit(1)

    print(f"\nSuccessfully downloaded {len(sources)} MRS files.")


if __name__ == "__main__":
    main()