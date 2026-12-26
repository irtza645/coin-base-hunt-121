#!/usr/bin/env python3
"""Retrieve publicly verified Base implementation sources from Tenderly."""
import hashlib
import json
from pathlib import Path
from collect_sources import ROOT, get, now, safe_path, write_json


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    for row in manifest["contracts"]:
        if row["status"] == "verified_source_archived" or row["chainId"] != 8453:
            continue
        url = f"https://api.tenderly.co/api/v1/public-contracts/8453/{row['address']}"
        target = ROOT / row["directory"]
        try:
            raw = get(url)
            data = json.loads(raw)
            assert str(data.get("network_id")) == "8453", "Wrong network"
            assert data.get("address", "").lower() == row["address"].lower(), "Wrong address"
            assert data.get("verification_date"), "Missing verification date"
            sources = data.get("data", {}).get("contract_info")
            assert sources, "Missing source files"
            index = []
            for source in sources:
                rel = Path("sources") / safe_path(source["path"])
                path = target / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source["source"].encode("utf-8"))
                index.append({"compilerPath": source["path"], "archivePath": rel.as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
            meta = {k: v for k, v in data.items() if k not in ("data", "deployed_bytecode", "creation_bytecode", "src_map")}
            abi = data["data"].get("raw_abi") or data["data"].get("abi")
            if isinstance(abi, str):
                abi = json.loads(abi)
            row.update({"status": "verified_source_archived", "sourceProvider": "Tenderly", "sourceUrl": url,
                        "retrievedAt": now(), "sourcesArchived": len(index), "contractName": data["contract_name"],
                        "verificationLevel": "provider_published_verified_source", "verifiedAt": data["verification_date"],
                        "sourcifyError": row.pop("error", None), "providerPayloadSha256": hashlib.sha256(raw).hexdigest()})
            write_json(target / "source-index.json", index)
            write_json(target / "explorer-metadata.json", meta)
            write_json(target / "abi.json", abi)
            print("RECOVERED Tenderly", row["address"], len(index), "sources", flush=True)
        except Exception as exc:
            row.setdefault("alternativeProviderErrors", {})["Tenderly"] = str(exc)[:300]
            print("GAP Tenderly", row["address"], str(exc), flush=True)
        write_json(target / "verification.json", row)
    manifest["collectedAt"] = now()
    write_json(ROOT / "manifest.json", manifest)


if __name__ == "__main__":
    main()
