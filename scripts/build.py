import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "rules"
OUTPUT = ROOT / "release"

def main():
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)

    yaml_out = OUTPUT / "yaml"
    mrs_out = OUTPUT / "mrs"
    yaml_out.mkdir(parents=True)
    mrs_out.mkdir(parents=True)

    sources = sorted(SOURCE.rglob("*.yaml"))
    if not sources:
        raise SystemExit("ERROR: no YAML rule files found")

    for src in sources:
        rel = src.relative_to(SOURCE)
        is_ip = src.stem.endswith("-ip")
        behavior = "ipcidr" if is_ip else "domain"

        dst_yaml = yaml_out / rel
        dst_mrs = (mrs_out / rel).with_suffix(".mrs")
        dst_yaml.parent.mkdir(parents=True, exist_ok=True)
        dst_mrs.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(src, dst_yaml)
        cmd = [
            "mihomo", "convert-ruleset", behavior, "yaml",
            str(src), str(dst_mrs)
        ]
        print("+", " ".join(cmd), flush=True)
        subprocess.run(cmd, check=True)

    print(f"Built {len(sources)} rule sets successfully.")

if __name__ == "__main__":
    main()
