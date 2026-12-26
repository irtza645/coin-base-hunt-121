#!/usr/bin/env python3
"""Verify archived file integrity and manifest coverage, without running contracts."""
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    scope = json.loads((ROOT / "scope" / "addresses.json").read_text())
    expected = {(r["product"], r["chainId"], r["address"].lower()) for r in scope if r.get("chainId")}
    actual = {(r["product"], r["chainId"], r["address"].lower()) for r in manifest["contracts"] if r["role"] == "scope_address"}
    assert expected == actual, "Scope address coverage mismatch"
    checked = 0
    for row in manifest["contracts"]:
        directory = ROOT / row["directory"]
        assert json.loads((directory / "verification.json").read_text()) == row, "Manifest/record mismatch"
        if row["status"] != "verified_source_archived":
            continue
        assert row["chainId"] in (1, 8453, 42161), "Unexpected chain"
        index = json.loads((directory / "source-index.json").read_text())
        assert len(index) == row["sourcesArchived"], "Source count mismatch"
        assert len({x["archivePath"] for x in index}) == len(index), "Source path collision"
        for source in index:
            path = (directory / source["archivePath"]).resolve()
            assert path.is_relative_to(directory.resolve()), "Unsafe source path"
            assert hashlib.sha256(path.read_bytes()).hexdigest() == source["sha256"], str(path)
            checked += 1
        assert isinstance(json.loads((directory / "abi.json").read_text()), list), "ABI must be a JSON array"
    print(json.dumps({"result": "PASS", "scopeEvmAddresses": len(expected), "contractRecords": len(manifest["contracts"]),
                      "sourceFilesChecked": checked, "statuses": dict(Counter(r["status"] for r in manifest["contracts"]))}, indent=2))


if __name__ == "__main__":
    main()
