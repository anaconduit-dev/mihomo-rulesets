from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import re
import sys
import tempfile

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "sources" / "external-rulesets.yaml"

DOMAIN_RE = re.compile(
    r"^(?:\*\.)?"
    r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+"
    r"(?:[a-zA-Z]{2,63}|xn--[a-zA-Z0-9-]{2,59})\.?$"
)

def normalize_domain(line):
    value = line.strip()

    if not value or value.startswith(("#", "!", ";")):
        return None
    items = ["adult", "porn", "sex", "xxx"]
    if value.lower() in items:
        return None

    # Accept common hosts-file entries.
    parts = value.split()
    if len(parts) == 2 and parts[0] in {
        "0.0.0.0", "127.0.0.1", "::", "::1"
    }:
        value = parts[1]

    # Convert common wildcard / AdBlock domain notation.
    if value.startswith("||"):
        value = value[2:]
        value = value.removesuffix("^")
    elif value.startswith("*."):
        value = value[2:]

    value = value.lower().rstrip(".")

    if not DOMAIN_RE.fullmatch(value):
        raise ValueError(f"invalid domain entry: {line!r}")

    # Mihomo domain rule: match the domain and its subdomains.
    return "+." + value.removeprefix("*.")


def download_source(session, item):
    name = item["name"]
    url = item["url"]
    output = ROOT / item["output"]

    print(f"[{name}] Downloading...")

    response = session.get(url, timeout=(15, 90))
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "").lower()
    text = response.text

    if "text/html" in content_type or text.lstrip().lower().startswith(
        ("<!doctype html", "<html")
    ):
        raise ValueError("server returned HTML instead of a domain list")

    domains = set()

    for line_number, line in enumerate(text.splitlines(), 1):
        try:
            domain = normalize_domain(line)
            if domain:
                domains.add(domain)
        except ValueError as exc:
            raise ValueError(
                f"line {line_number}: {exc}"
            ) from exc

    if len(domains) < 10:
        raise ValueError(
            f"unexpectedly small list: only {len(domains)} domains"
        )

    payload = sorted(domains)
    rendered = yaml.safe_dump(
        {"payload": payload},
        allow_unicode=True,
        sort_keys=False,
        width=1000,
    )

    output.parent.mkdir(parents=True, exist_ok=True)

    # Write to a temporary file in the destination directory,
    # then atomically replace the previous file.
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=output.parent,
            prefix=f".{output.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            handle.write(rendered)

        temp_path.replace(output)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()

    print(f"[{name}] Saved {len(payload)} domains -> {output.relative_to(ROOT)}")


def main():
    catalog = yaml.safe_load(CATALOG.read_text(encoding="utf-8"))
    sources = [
        item for item in catalog["sources"]
        if item.get("format") == "domainlist"
    ]

    if not sources:
        raise SystemExit("No domainlist sources found")

    session = requests.Session()
    session.headers["User-Agent"] = "mihomo-rulesets/2.0"

    retry = Retry(
        total=5,
        connect=5,
        read=5,
        status=5,
        backoff_factor=2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )

    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)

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

    print(f"\nSuccessfully downloaded {len(sources)} OISD lists.")


if __name__ == "__main__":
    main()
