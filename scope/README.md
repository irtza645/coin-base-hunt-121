# Scope references

Checked 26 December 2026. This collection follows the **Tier 0** products requested in this project: Base, cbBTC and cbETH.

| Reference | Use |
| --- | --- |
| [Coinbase Cantina Tier 0](https://cantina.xyz/bounties/55316f42-3c5e-4746-9bd0-0f18dcbc344b?assetGroup=0&overviewTab=1) | Product and network scope |
| [Base contract addresses](https://docs.base.org/specifications/reference/base-contracts) | 16 Base mainnet L2 entries and 22 Ethereum mainnet L1 entries |
| [Coinbase cbBTC](https://www.coinbase.com/cbbtc) | cbBTC addresses on Base, Ethereum, Arbitrum and Solana |
| [Coinbase cbETH](https://www.coinbase.com/price/coinbase-wrapped-staked-eth) | cbETH Ethereum address; other networks on the price page are not added because the Cantina Tier 0 row specifies Ethereum |

`addresses.json` contains the selected address inventory. Base entries were extracted from the two mainnet contract tables, excluding the admin-address and Sepolia tables. `references.json` includes a SHA-256 digest of the Base documentation response used for extraction.

An address appearing in these references does not override the program's exclusions. The program excludes test/dev deployments, internal-use contracts, and third-party dependencies/contracts, and also excludes LLM-generated submissions. This repository is a source collection, not a finding submission or eligibility determination.
