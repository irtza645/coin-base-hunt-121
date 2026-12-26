# Coinbase verified mainnet sources

Source archive assembled on 26 December 2026 for the **Tier 0** products in the [Coinbase Cantina bounty](https://cantina.xyz/bounties/55316f42-3c5e-4746-9bd0-0f18dcbc344b?assetGroup=0&overviewTab=1).

This archive contains **68 verified EVM source bundles and 899 source files**, collected by deployed network/address from Sourcify, Routescan and Tenderly. Proxy contracts and their provider-resolved implementations have separate directories. These are address-specific verification records, rather than unverified copies of upstream repository branches.

| Product | Listed EVM addresses with source | Additional implementation bundles | Location |
| --- | ---: | ---: | --- |
| Base | 37 of 38 | 23 | `base/base/`, `base/ethereum/` |
| cbBTC | 3 of 3 | 3 | `cbBTC/base/`, `cbBTC/ethereum/`, `cbBTC/arbitrum/` |
| cbETH | 1 of 1 | 1 | `cbETH/ethereum/` |

## Read the archive

The path for each EVM bundle is `<product>/<network>/<lowercase-address>/`.

- `sources/` contains the original source text and license notices.
- `source-index.json` maps compiler paths to archive paths and records each file's SHA-256 hash.
- `verification.json` records the source provider, retrieval URL/time, chain, address, verification result and proxy resolution where available.
- `metadata.json` contains Solidity compiler metadata for Sourcify bundles; `explorer-metadata.json` records the available compiler and verification information from other providers.
- `abi.json` contains the published ABI.

`manifest.json` indexes all 69 EVM address records, including the one unavailable source. `scope/addresses.json` records the 43 product/network entries from the linked official references, including the Solana mint.

Compiler filenames are preserved. Unsafe leading or parent path components are mapped to `__root__` or `__parent__` within the archive, with the original compiler path retained in `source-index.json`. Contract source text is not rewritten.

## Coverage gaps and limits

- **Base LegacyERC20ETH**, `0xDeadDeAddeAddEAddeadDEaDDEAdDeaDDeAD0000`: listed in the Base reference, but no verified source was obtainable from the providers used. The directory records the failed lookups; no upstream substitute is presented as verified deployment source.
- **cbBTC on Solana**, `cbbtcf3aa214zXHbiAZQwf4122FBYbraNdFqgw4iMij`: the official mint identifier is recorded. A token mint is not itself an executable program. No separate verified Coinbase program source was established, and generic SPL Token code is not substituted for it.
- Verification labels are the providers' attestations. Sourcify's `match` and `exact_match` labels are preserved as returned. This collection does not assert an independent reproducible build or a fresh bytecode comparison against a pinned block.
- Proxy implementations are the provider resolutions observed at collection time. Sources can change after upgrades; this archive is a dated snapshot.
- Dependency files needed by a verified compilation are retained. Their presence does not establish independent bounty eligibility. Mainnet admin EOAs, testnet deployments, and the separate Tier 1 scope are not included.

## Integrity and refresh

Run the local file-integrity and coverage check with Python 3.9 or newer:

```sh
python3 scripts/verify_archive.py
```

Collection scripts use only Python's standard library and read-only public source APIs. Their order is:

```sh
python3 scripts/collect_sources.py
python3 scripts/collect_explorer_gaps.py
python3 scripts/collect_tenderly_gaps.py
python3 scripts/verify_archive.py
```

The first collector resumes verified bundles already on disk. A genuinely fresh snapshot requires a fresh archive directory and a refreshed official address inventory. Provider availability and live proxy resolutions may differ on a later date.

No contract compilation, execution, transaction, local fork or vulnerability scan was performed. Integrity validation checks archive completeness and file hashes only.

## Scope and licenses

See [scope/README.md](scope/README.md) for the official scope references. Original source license notices remain in each file; no repository-wide license replaces third-party source licenses.
