from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import yaml
import sys

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
release = ROOT / "release"

def main():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "validate.py")], check=True)
    if not shutil.which("mihomo"):
        raise SystemExit("mihomo binary not found in PATH; install Mihomo to generate MRS files")

    with tempfile.TemporaryDirectory(prefix=".mihomo-rulesets-", dir=ROOT) as tmp_name:
        tmp = Path(tmp_name)
        yaml_dir, mrs_dir = tmp / "yaml", tmp / "mrs"
        yaml_dir.mkdir()
        mrs_dir.mkdir()

        for item in manifest["providers"]:
            source = ROOT / item["source"]
            yaml_out = yaml_dir / f"{item['name']}.yaml"
            shutil.copy2(source, yaml_out)
            if item.get("build_mrs", False):
                mrs_out = mrs_dir / f"{item['name']}.mrs"
                subprocess.run([
                    "mihomo", "convert-ruleset", item["behavior"], "yaml",
                    str(source), str(mrs_out)
                ], check=True)

        # Replace release only after all providers have converted successfully.
        staged = tmp / "release"
        staged.mkdir()
        shutil.copy2(ROOT / "index.html", staged / "index.html")
        shutil.copytree(yaml_dir, staged / "yaml")
        shutil.copytree(mrs_dir, staged / "mrs")
        backup = ROOT / "release.previous"
        if backup.exists():
            shutil.rmtree(backup)
        if release.exists():
            release.rename(backup)
        staged.rename(release)
        if backup.exists():
            shutil.rmtree(backup)

    print(f"Built {len(manifest['providers'])} providers into {release}")

if __name__ == "__main__":
    main()
