from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "manifest.json"
CATALOG = ROOT / "sources" / "external-rulesets.yaml"
RELEASE = ROOT / "release"

ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def verify_mrs(path):
    if not path.is_file():
        raise ValueError(f"Missing MRS file: {path}")

    with path.open("rb") as handle:
        magic = handle.read(4)

    if magic != ZSTD_MAGIC:
        raise ValueError(f"Invalid MRS/Zstandard signature: {path}")


def main():
    manifest = load_json(MANIFEST)
    catalog = load_yaml(CATALOG)

    providers = manifest["providers"]
    external_sources = [
        item for item in catalog.get("sources", [])
        if item.get("format") == "mrs"
    ]

    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate.py")],
        check=True,
    )

    needs_mihomo = any(
        item.get("build_mrs", False) for item in providers
    )

    mihomo = shutil.which("mihomo")
    if needs_mihomo and not mihomo:
        raise SystemExit(
            "mihomo binary not found in PATH; "
            "install Mihomo to generate MRS files"
        )

    with tempfile.TemporaryDirectory(
        prefix=".mihomo-rulesets-",
        dir=ROOT,
    ) as tmp_name:
        tmp = Path(tmp_name)
        yaml_dir = tmp / "yaml"
        mrs_dir = tmp / "mrs"
        yaml_dir.mkdir()
        mrs_dir.mkdir()

        # Build local YAML providers.
        for item in providers:
            name = item["name"]
            source = ROOT / item["source"]

            yaml_out = yaml_dir / f"{name}.yaml"
            shutil.copy2(source, yaml_out)

            if item.get("build_mrs", False):
                mrs_out = mrs_dir / f"{name}.mrs"

                subprocess.run(
                    [
                        mihomo,
                        "convert-ruleset",
                        item["behavior"],
                        "yaml",
                        str(source),
                        str(mrs_out),
                    ],
                    check=True,
                )

                verify_mrs(mrs_out)
                print(f"[BUILD] {name}.mrs")

            else:
                print(f"[YAML] {name}.yaml (no MRS conversion)")

        # Copy externally maintained MRS files without conversion.
        for item in external_sources:
            name = item["name"]
            source = ROOT / item["output"]
            output = mrs_dir / f"{name}.mrs"

            verify_mrs(source)
            shutil.copy2(source, output)
            verify_mrs(output)

            print(f"[EXTERNAL] {name}.mrs")

        # Prepare a complete release before replacing the current one.
        staged = tmp / "release"
        staged.mkdir()

        shutil.copy2(ROOT / "index.html", staged / "index.html")
        shutil.copytree(yaml_dir, staged / "yaml")
        shutil.copytree(mrs_dir, staged / "mrs")

        backup = ROOT / "release.previous"

        if backup.exists():
            shutil.rmtree(backup)

        had_previous_release = RELEASE.exists()

        if had_previous_release:
            RELEASE.rename(backup)

        try:
            staged.rename(RELEASE)
        except Exception:
            if had_previous_release and backup.exists():
                backup.rename(RELEASE)
            raise
        else:
            if backup.exists():
                shutil.rmtree(backup)

    print(
        f"Built {len(providers)} YAML providers and "
        f"{len(external_sources)} external MRS files into {RELEASE}"
    )


if __name__ == "__main__":
    main()