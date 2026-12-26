#!/usr/bin/env python3
"""Fill missing verification records from public explorer source APIs."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
from collect_sources import ROOT, collect, get, now, safe_path, write_json


def fill(row):
    chain, address = row["chainId"], row["address"]
    if chain == 1:
        url = f"https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api?module=contract&action=getsourcecode&address={address}"
        provider = "Routescan"
    elif chain == 8453:
        url = f"https://base.blockscout.com/api/v2/smart-contracts/{address}"
        provider = "Blockscout"
    else:
        return row
    target = ROOT / row["directory"]
    try:
        raw = get(url)
        data = json.loads(raw)
        compiler_input = None
        if provider == "Routescan":
            result = data.get("result")
            if data.get("status") != "1" or not isinstance(result, list) or not result:
                raise ValueError(str(data)[:180])
            entry = result[0]
            code = entry.get("SourceCode", "")
            if not code or entry.get("ABI", "").startswith("Contract source code not verified"):
                raise ValueError("No verified source published")
            if code.startswith("{{"):
                compiler_input = json.loads(code[1:-1])
            elif code.startswith("{"):
                parsed = json.loads(code)
                compiler_input = parsed if "sources" in parsed else {"sources": parsed}
            sources = compiler_input["sources"] if compiler_input else {entry.get("ContractName", "Contract") + ".sol": {"content": code}}
            abi = json.loads(entry["ABI"])
            meta = {k: v for k, v in entry.items() if k not in ("SourceCode", "ABI")}
            implementations = [{"address": entry["Implementation"]}] if entry.get("Implementation") else []
            proxy = {"isProxy": entry.get("Proxy") == "1", "implementations": implementations}
            name = entry.get("ContractName")
        else:
            if not data.get("is_verified") or not data.get("source_code"):
                raise ValueError("No verified source published")
            sources = {data.get("file_path") or data.get("name", "Contract") + ".sol": {"content": data["source_code"]}}
            for source in data.get("additional_sources") or []:
                sources[source["file_path"]] = {"content": source["source_code"]}
            abi = data.get("abi")
            meta = {k: v for k, v in data.items() if k not in ("source_code", "additional_sources", "abi")}
            proxy = {"isProxy": bool(data.get("implementations")), "implementations": data.get("implementations") or []}
            name = data.get("name")
        index = []
        for name_path, obj in sources.items():
            content = obj["content"] if isinstance(obj, dict) else obj
            # Routescan sometimes returns one extra JSON string escaping layer.
            # Decode it only when there are no real line breaks and escaped quotes
            # and escaped newlines make it unambiguously serialized source text.
            if "\n" not in content and "\\n" in content and '\\"' in content:
                content = json.loads('"' + content + '"')
            rel = Path("sources") / safe_path(name_path)
            path = target / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8"))
            index.append({"compilerPath": name_path, "archivePath": rel.as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        row.update({"status": "verified_source_archived", "sourceProvider": provider, "sourceUrl": url,
                    "retrievedAt": now(), "sourcesArchived": len(index), "verificationLevel": "explorer_published_verified_source",
                    "providerPayloadSha256": hashlib.sha256(raw).hexdigest(), "proxyResolution": proxy,
                    "contractName": name, "sourcifyError": row.pop("error", None)})
        write_json(target / "source-index.json", index)
        write_json(target / "explorer-metadata.json", meta)
        write_json(target / "abi.json", abi)
        write_json(target / "verification.json", row)
        print(f"RECOVERED {provider} {chain} {address} {len(index)} sources", flush=True)
    except Exception as exc:
        row.setdefault("alternativeProviderErrors", {})[provider] = str(exc)[:300]
        write_json(target / "verification.json", row)
        print(f"GAP {provider} {chain} {address}: {exc}", flush=True)
    return row


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    rows = manifest["contracts"]
    gaps = [x for x in rows if x["status"] != "verified_source_archived"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        replacements = {(x["chainId"], x["address"].lower()): x for x in pool.map(fill, gaps)}
    rows = [replacements.get((x["chainId"], x["address"].lower()), x) for x in rows]
    seen = {(x["chainId"], x["address"].lower()) for x in rows}
    for row in rows[:]:
        for impl in (row.get("proxyResolution") or {}).get("implementations", []):
            address = impl.get("address", "")
            key = (row["chainId"], address.lower())
            if address and key not in seen:
                seen.add(key)
                new = collect((row["product"], row["chainId"], address, impl.get("name") or "Implementation", "implementation", row["address"]))
                rows.append(fill(new) if new["status"] != "verified_source_archived" else new)
    manifest["contracts"] = rows
    manifest["collectedAt"] = now()
    write_json(ROOT / "manifest.json", manifest)
    print("SUMMARY", json.dumps({"records": len(rows), "archived": sum(x["status"] == "verified_source_archived" for x in rows), "gaps": [x["address"] for x in rows if x["status"] != "verified_source_archived"]}), flush=True)


if __name__ == "__main__":
    main()
