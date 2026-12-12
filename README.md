# TON Quant

Analytics for the TON ecosystem: markets, screener, token deep-dives, smart-money
wallets, paper bots, momentum forward-test and deterministic risk (veto) factors.

- Site: SvelteKit static build in `app/` (deployed to GitHub Pages by `deploy.yml`)
- Data: daily GitHub Actions collectors (`scripts/*.py` → `data/*.json`), an intraday
  slice at 15:10 UTC; the daily run also recalibrates and revalidates `data/desk/`
  factors (the old Mac LLM desk worker was removed in Dec 2026: its verdicts had no signal)
- Live layer: pages overlay live TONAPI prices every 60s on top of the baked
  snapshots; percent-changes are re-based so price and change always agree
- APIs: [TONAPI.io](https://tonapi.io), DexScreener, [STON.fi](https://api.ston.fi),
  GeckoTerminal — public endpoints, fetched client-side

Not financial advice.
