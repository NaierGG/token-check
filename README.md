# Trade Check

**What a trade actually costs — before you buy, not after.**

Paste a token, pick an amount, get one plain sentence: what the buy costs over the price on the
screen, what getting back out would cost, and how big your trade is next to the pool it is going
through. No score, no verdict, no chart to read — three numbers and a caveat.

Built for the person who has just heard about a token in a group chat and is about to swap $50.

| | |
|---|---|
| Track | Long Tail: Consumer Apps with CoinGecko Data |
| Demo set | 185 Solana tokens, priced at $50 / $250 / $1,000 |
| Runtime | Python 3.10+ standard library only. No dependencies |
| Data | CoinGecko API (Onchain / GeckoTerminal) |
| Live | https://naiergg.github.io/token-check/ (self-contained: no server, no key, no network) |
| Demo video | https://youtu.be/M8YKd9E4EyA (unlisted, 1:25) |

---

## What it answers

> **A $250 buy of BEAT costs about 0.81% in total — 0.56% price impact plus the pool's 0.25% fee.
> Getting back out of a $250 position would cost about 0.55% ($1.39). For this pool it is a small trade.**

And, in plain warnings rather than a risk score:

- "The creator can still mint more of this token — new supply can be created at any time."
- "The ten biggest wallets hold 61% of the supply, so one seller can move the price."
- "Only 214 wallets hold this token."

The number nobody shows a beginner is the **exit**: a $250 buy that costs 0.8% to enter also costs
money to leave, and if the pool trades $3,000 a day, a $250 exit is already a tenth of a day's
trading.

## Quickstart

```bash
python3 -m tradecheck check BONK --usd 250    # one token, in the terminal (needs a key)
python3 -m tradecheck snapshot                # rebuild the demo set and the page
python3 -m tradecheck serve                   # the page + live lookups at http://127.0.0.1:8790
```

`docs/index.html` is the whole app with its data baked in: open the file (or the Pages URL), type a
token, pick an amount. It needs no server and no API key — which is also the point: an app a
consumer can be handed without a sign-up or a key.

`serve` adds `/api/check?q=<token>&usd=<amount>` for anything outside the demo set, so the key stays
on the machine and never reaches the browser.

## How CoinGecko API is used

| endpoint | what the product does with it |
|---|---|
| `GET /onchain/search/pools?query=` | turns what the user typed — a symbol, a name, half a word — into Solana pools |
| `GET /onchain/pools/megafilter` | builds the demo set from what is actually trading today (`h24_volume_usd_desc`, transaction counts, trending), so the examples are tokens people will really search |
| `GET /onchain/networks/solana/pools/{address}` | the deepest pool for the token: reserves, price, 24h volume — the denominators of every cost |
| `GET /onchain/networks/solana/tokens/{mint}/info` | the plain warnings: mint authority, top-10 concentration, holder count, plus the token's symbol and name |

## How Solana is used

Every price, reserve and trade here is a Solana pool's own state, read by pool address — the two
links on each result go to GeckoTerminal and Solscan for that exact pool and mint. The app prices the
trade against the deepest pool the token actually has on Solana, which is the pool a wallet would
route through.

## The arithmetic

A constant-product pool holding reserves `Rq` (quote) and `Rb` (base) charges `f` and fills a buy of
`S` as:

```
tokens = S(1-f)·Rb / (Rq + S(1-f))        price paid = S / tokens
impact = price paid / spot − 1
exit   = 1 − (1-f)·Rq / (Rq + S(1-f))
```

The exit number is a sale of the same dollar size into the pool as it stands — what a holder faces
later. Buying and selling straight back would only cost the two fees (the price impact is recovered
by the same move that caused it), so that flattering number is deliberately not what is printed.

**Limits.** Concentrated pools (Orca, Raydium CLMM, Meteora) are priced as full-range
constant-product, so the estimate is conservative near the current price and optimistic at the edges;
those rows say "estimate". The fee per venue is a published schedule, not a per-pool measurement.
The demo set is a snapshot; the live endpoint prices anything.

## Repository layout

```
tradecheck/
  cg.py         CoinGecko client (tiers, pacing, cache)
  cost.py       the arithmetic, the plain sentence, the warnings
  snapshot.py   search → pools → deepest pool → costs; and the demo set builder
  server.py     the page + /api/check (key never reaches the browser)
  export.py     the page as one self-contained file
  cli.py        check | snapshot | serve
web/index.html  the interface
out/snapshot.json  every demo token with its costs
docs/index.html    the app, deployable as-is
tests/          the arithmetic and the wording
```

## Screenshots

| | |
|---|---|
| ![A $1,000 buy of Punch](screenshots/01-card.png) | ![The demo set](screenshots/02-table.png) |
| A $1,000 buy into a $109k pool — the sentence, the three numbers, the token's own settings | All 185 tokens at the size you pick, sortable by what the buy costs |
| ![A $50 buy of DUBS](screenshots/03-thin-pool.png) | ![Attribution](screenshots/04-attribution.png) |
| $50 into a $1.6k pool costs 6.67% — the pool is too thin for the trade | Attribution on the page and full text of how the number is produced |

Live: https://naiergg.github.io/token-check/ · Video: https://youtu.be/M8YKd9E4EyA

## Tests

```bash
python3 -m unittest discover -s tests
```

## Attribution

Data provided by [CoinGecko](https://www.coingecko.com/en/api). On-chain data provided by
[GeckoTerminal](https://www.geckoterminal.com). The page and every result carry this line.

## What was built during the hackathon

Everything here was written during the hackathon (2026-12-13). It shares the CoinGecko client with
the author's other entries and nothing else; the question — what does *this trade* cost *me* — is
not asked anywhere else in them.

## License

MIT — see [LICENSE](LICENSE).
