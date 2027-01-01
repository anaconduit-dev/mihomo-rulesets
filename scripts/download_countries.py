from pathlib import Path
import argparse
import ipaddress
import json
import hashlib
import urllib.request
import datetime

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "ru": {
        "ipv4": "https://www.ipdeny.com/ipblocks/data/aggregated/ru-aggregated.zone",
        "ipv6": "https://www.ipdeny.com/ipv6/ipaddresses/aggregated/ru-aggregated.zone",
    }
}

def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "mihomo-rulesets/1.0"})
    with urllib.request.urlopen(request, timeout=40) as response:
        return response.read().decode("utf-8")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--country", default="ru", choices=sorted(SOURCES))
    args = parser.parse_args()
    country = args.country
    report = {"country": country, "source": "IPdeny", "updated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "families": {}}

    for family, url in SOURCES[country].items():
        text = fetch(url)
        networks = []
        expected = 4 if family == "ipv4" else 6
        for raw in text.splitlines():
            raw = raw.strip()
            if not raw or raw.startswith("#"):
                continue
            network = ipaddress.ip_network(raw, strict=False)
            if network.version != expected:
                raise ValueError(f"{url}: unexpected address family: {raw}")
            networks.append(str(network))
        networks = sorted(set(networks), key=lambda n: (ipaddress.ip_network(n).network_address, ipaddress.ip_network(n).prefixlen))
        if not networks:
            raise ValueError(f"{url}: empty country list; keeping existing file")
        target = ROOT / "rules" / "countries" / country / f"{family}.yaml"
        target.parent.mkdir(parents=True, exist_ok=True)
        import yaml
        content = yaml.safe_dump({"payload": networks}, allow_unicode=True, sort_keys=False)
        tmp = target.with_suffix(".yaml.tmp")
        tmp.write_text(content, encoding="utf-8")
        tmp.replace(target)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        report["families"][family] = {"url": url, "count": len(networks), "sha256": digest}

    report_path = ROOT / "reports" / f"{country}-latest.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
