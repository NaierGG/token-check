# CoinGecko Long Tail — Consumer Apps submission

## Form fields

**Project name**
```
Trade Check
```

**One-liner**
```
Type a token, pick an amount, get one plain sentence: what the buy costs over the price on screen, what getting back out costs, and how big your trade is next to the pool.
```

**Description**
```
You can see the price. You cannot see what the trade does to you. Trade Check answers that in one
sentence, for the person who just heard about a token in a group chat and is about to swap $50.

Type a name or symbol — SOL, BONK, BEAT — pick $50, $250 or $1,000, and the page prices the trade
against the deepest Solana pool that token actually has:

  "A $250 buy of BEAT costs about 0.56% in total — 0.31% price impact plus the pool's 0.25% fee.
   Getting back out of a $250 position would cost about 0.55% ($1.39). For this pool it is a small
   trade."

Three numbers, no jargon and no score: what the buy costs, what the exit costs, and how much money
sits in the pool. Below them, the facts a beginner should know in plain words — "the creator can
still mint more of this token", "the ten biggest wallets hold 61% of the supply", "only 214 wallets
hold it" — not a star rating.

The exit number is the one nobody shows a beginner. A buy that costs 0.8% to enter also costs money
to leave, and on a pool that trades $3,000 a day a $250 exit is already a tenth of a day's trading.
Buying and selling straight back would only cost the two fees (the price impact is recovered by the
same move that caused it), so that flattering figure is deliberately not what is printed.

The demo page carries its own data: 185 Solana tokens priced at all three sizes, baked into one
self-contained HTML file. It needs no server, no API key and no sign-up — which is also the point,
because a consumer will not have any of those. `python3 -m tradecheck serve` adds a live endpoint
(/api/check?q=&usd=) for any other token, with the key staying on the machine and never reaching the
browser. The CLI prices one token in the terminal.

The arithmetic is constant product, with the fee and the pool's own price move reported separately:
tokens = S(1-f)·Rb/(Rq + S(1-f)); impact = S/Rq; exit = 1 - (1-f)·Rq/(Rq + S(1-f)). Concentrated pools
(Orca, Raydium CLMM, Meteora) are priced as full-range, so their answer is labelled an estimate.

Data provided by CoinGecko (Onchain / GeckoTerminal).
```

**GitHub**
```
https://github.com/NaierGG/token-check
```

**Live app**
```
https://naiergg.github.io/token-check/         (GitHub Pages, /docs)
```

**Video**
```
https://youtu.be/M8YKd9E4EyA   (unlisted, 1:25, captions burned in; source file docs/demo-video.mp4)
```

**Track** — `Long Tail: Consumer Apps with Coingecko Data`

---

## Requirement checklist

| requirement | state |
|---|---|
| works end to end, README enough to run | ✅ page (no key), `check` CLI, `serve` live endpoint |
| CoinGecko API core | ✅ search, the deepest pool's reserves/volume, token info for the warnings, megafilter for the demo set |
| Solana used meaningfully | ✅ every price and reserve is a Solana pool's state; links to the exact pool and mint on GeckoTerminal/Solscan |
| simple interface, no jargon | ✅ one sentence + three numbers; warnings in plain words |
| attribution where shown | ✅ page footer and every result |
| demo video ≤3 min | ✅ 1:25 (unlisted, https://youtu.be/M8YKd9E4EyA) |
| one project, one track | ✅ separate repo; different question from the author's other entries |
