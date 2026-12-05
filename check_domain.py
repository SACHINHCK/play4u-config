import json, requests, sys
from datetime import datetime, timedelta

CONFIG_FILE = "config.json"
TIMEOUT = 10
HEADERS = {"User-Agent": "Mozilla/5.0 (Linux; Android 10; Mobile) AppleWebKit/537.36"}

def load_config():
    with open(CONFIG_FILE) as f:
        return json.load(f)

def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)
    print(f"config.json updated: domain = {config['domain']}")

def is_alive(domain):
    try:
        r = requests.get(f"{domain}/", headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
        return r.status_code == 200 and len(r.text) > 1000
    except:
        return False

def find_domains_from_crt():
    try:
        r = requests.get(
            "https://crt.sh/?q=%.play4u.%&output=json",
            timeout=30, headers=HEADERS
        )
        certs = r.json()
        cutoff = datetime.now() - timedelta(days=90)
        domains = set()
        for cert in certs:
            try:
                d = datetime.strptime(cert.get("not_before","")[:10], "%Y-%m-%d")
                if d < cutoff:
                    continue
            except:
                pass
            for name in cert.get("name_value","").split("\n"):
                name = name.strip().lstrip("*.").lower()
                if "play4u" in name and name.count(".") >= 1:
                    domains.add(f"https://{name}")
        return list(domains)
    except Exception as e:
        print(f"crt.sh error: {e}")
        return []

def main():
    config = load_config()
    current = config["domain"]
    print(f"Checking: {current}")

    if is_alive(current):
        print(f"OK - {current} is alive")
        sys.exit(0)

    print(f"DOWN - {current} not responding")

    # Try backup_domains from config first
    for d in config.get("backup_domains", []):
        print(f"Trying backup: {d}")
        if is_alive(d):
            config["domain"] = d
            save_config(config)
            sys.exit(0)

    # Query crt.sh for any new play4u.* domains
    print("Querying crt.sh...")
    for d in find_domains_from_crt():
        if d == current:
            continue
        print(f"Testing: {d}")
        if is_alive(d):
            config["domain"] = d
            save_config(config)
            sys.exit(0)

    print("No working domain found - manual update needed")
    sys.exit(1)

if __name__ == "__main__":
    main()
