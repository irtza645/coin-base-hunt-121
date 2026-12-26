#!/usr/bin/env python3
"""Archive verified contract sources for an explicit mainnet inventory.

Uses read-only official documentation and Sourcify verification records.
It does not compile, execute, scan, deploy, or transact with contracts.
"""
import concurrent.futures
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_DOC = "https://docs.base.org/specifications/reference/base-contracts"
PROGRAM = "https://cantina.xyz/bounties/55316f42-3c5e-4746-9bd0-0f18dcbc344b?assetGroup=0&overviewTab=1"
FIELDS = "sources,compilation,metadata,abi,deployment,proxyResolution"
NETWORKS = {1: "ethereum", 8453: "base", 42161: "arbitrum"}


def now():
    return datetime.now(timezone.utc).isoformat()


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "MainnetSourceArchive/1.0", "Accept": "application/json,text/html"})
    with urllib.request.urlopen(req, timeout=45) as response:
        return response.read()


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def safe_path(source_name):
    # Preserve ordinary compiler paths; map unsafe components explicitly.
    parts = source_name.replace("\\", "/").split("/")
    return Path(*[("__parent__" if x == ".." else "__root__" if not x else x) for x in parts if x != "."])


def collect(item):
    product, chain, address, label, role, parent = item
    network = NETWORKS[chain]
    directory = Path(product) / network / address.lower()
    target = ROOT / directory
    url = f"https://sourcify.dev/server/v2/contract/{chain}/{address}?fields={FIELDS}"
    row = {"product": product, "network": network, "chainId": chain, "address": address,
           "label": label, "role": role, "parentAddress": parent, "directory": directory.as_posix(),
           "sourceProvider": "Sourcify", "sourceUrl": url, "retrievedAt": now()}
    try:
        cache = target / "verification.json"
        if cache.exists():
            cached = json.loads(cache.read_text())
            if cached.get("status") == "verified_source_archived" and cached.get("sourcesArchived"):
                return cached
        payload = get(url)
        data = json.loads(payload)
        if not data.get("sources") or not data.get("match"):
            raise ValueError(f"No verified source: {str(data)[:250]}")
        row.update({k: data.get(k) for k in ("matchId", "match", "creationMatch", "runtimeMatch", "verifiedAt", "deployment", "compilation", "proxyResolution")})
        index = []
        for name, obj in data["sources"].items():
            content = obj.get("content")
            if not isinstance(content, str):
                raise ValueError(f"Missing source text for {name}")
            rel = Path("sources") / safe_path(name)
            p = target / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(content.encode("utf-8"))
            index.append({"compilerPath": name, "archivePath": rel.as_posix(), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        row["sourcesArchived"] = len(index)
        row["status"] = "verified_source_archived"
        row["providerPayloadSha256"] = hashlib.sha256(payload).hexdigest()
        write_json(target / "source-index.json", index)
        for key, filename in [("metadata", "metadata.json"), ("abi", "abi.json")]:
            if data.get(key) is not None:
                write_json(target / filename, data[key])
        write_json(cache, row)
        print(f"OK {product} {network} {label} {address} {row['match']} {len(index)} sources", flush=True)
    except Exception as exc:
        row.update({"status": "source_unavailable", "error": str(exc)[:500]})
        write_json(target / "verification.json", row)
        print(f"GAP {product} {network} {label} {address}: {exc}", flush=True)
    return row


def main():
    inventory = json.loads((ROOT / "scope" / "addresses.json").read_text())
    pending = [(x["product"], x["chainId"], x["address"], x["name"], "scope_address", None) for x in inventory if isinstance(x.get("chainId"), int)]
    seen = set()
    rows = []
    while pending:
        batch = []
        for item in pending:
            key = (item[0], item[1], item[2].lower())
            if key not in seen:
                seen.add(key)
                batch.append(item)
        pending = []
        if not batch:
            break
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            for row in pool.map(collect, batch):
                rows.append(row)
                proxy = row.get("proxyResolution") or {}
                for impl in proxy.get("implementations", []):
                    address = impl.get("address", "")
                    if re.fullmatch(r"0x[0-9A-Fa-f]{40}", address):
                        pending.append((row["product"], row["chainId"], address, impl.get("name") or "Implementation", "implementation", row["address"]))
        write_json(ROOT / "manifest.json", {"program": PROGRAM, "scopeTier": 0, "collectedAt": now(), "contracts": rows})
    solana = [x for x in inventory if x.get("network") == "solana"]
    for item in solana:
        write_json(ROOT / "cbBTC" / "solana" / item["address"] / "coverage.json", {
            **item, "status": "mint_identifier_recorded_no_custom_program_source_claimed",
            "note": "This address identifies an SPL token mint, not an executable Solana program. No custom Coinbase program source or verified build was established. Generic SPL Token source is not substituted for Coinbase source."
        })
    print("SUMMARY", json.dumps({"records": len(rows), "archived": sum(x["status"] == "verified_source_archived" for x in rows), "gaps": [x["address"] for x in rows if x["status"] != "verified_source_archived"]}), flush=True)


if __name__ == "__main__":
    main()
