"""What a trade actually costs — the arithmetic, in plain terms.

A buyer does not care about liquidity in dollars; they care what happens when they press buy. So the
unit here is a trade of a given size, and the answer is the three things it costs: the price you get
against the price on screen (price impact), the fee the pool takes, and — the number nobody shows a
beginner — what the same position costs to get out of tomorrow.

Constant-product pools have closed-form answers for all three:

    buying $S in:      tokens = S(1-f)·Rb / (Rq + S(1-f))            price paid = S / tokens
    selling back:      out    = Qb(1-f)·Rq2 / (Rb2 + Qb(1-f))         (pool now at its post-trade state)
    impact             ≈ S / (Rq + S)  for a small trade, before the fee

Concentrated-liquidity venues (Orca, Raydium CLMM, Meteora) are not constant product in the middle of
their range: near active liquidity they behave *better* than this model and worse at the edges. The
result says which venue it priced, and the page calls a CLMM estimate an estimate.
"""

from __future__ import annotations

from dataclasses import dataclass

#: Pool fee as a share of the trade, per venue family. Published schedules, not measurements.
FEES = {
    "pumpswap": 0.0025,
    "raydium": 0.0025,
    "raydium-clmm": 0.0025,
    "raydium-launchlab": 0.0025,
    "orca": 0.0030,
    "meteora": 0.0025,
    "meteora-damm-v2": 0.0025,
    "meteora-dlmm": 0.0025,
    "saros-amm": 0.0025,
    "saros-dlmm": 0.0025,
    "fluxbeam": 0.0025,
    "pancakeswap-v3-solana": 0.0025,
    "byreal": 0.0025,
}
DEFAULT_FEE = 0.0025
#: Venues whose middle-of-range behaviour is not constant product.
CLMM = {"orca", "raydium-clmm", "meteora", "meteora-dlmm", "meteora-damm-v2", "saros-dlmm", "pancakeswap-v3-solana"}


def fee_of(dex: str | None) -> float:
    return FEES.get(dex or "", DEFAULT_FEE)


@dataclass
class Trade:
    """The cost of buying `usd` of a token and selling it straight back."""

    usd: float
    spot: float
    tokens: float
    price_paid: float
    impact_pct: float        # how far the fill price is from the screen price
    fee_pct: float
    total_cost_pct: float    # impact + fee on the way in
    dollars_lost: float      # on the round trip, in dollars
    exit_pct: float          # cost of selling the same size back out
    venue: str | None
    approximate: bool        # priced from a concentrated pool with a constant-product model


def trade_cost(usd: float, reserve_quote_usd: float, reserve_base: float, spot: float, fee: float, venue: str | None) -> Trade | None:
    """Buy `usd` from a pool, then sell the same tokens back into the pool it just moved."""
    if usd <= 0 or reserve_quote_usd <= 0 or reserve_base <= 0 or spot <= 0:
        return None
    net = usd * (1 - fee)
    tokens = (net * reserve_base) / (reserve_quote_usd + net)
    if tokens <= 0:
        return None
    price_paid = usd / tokens
    # The pool's own price move, with the fee taken out of it: a buy of S against a quote reserve Rq
    # lifts the mid price by S/Rq. The fee is reported next to it, not folded into it.
    impact = usd / reserve_quote_usd

    # What it costs to get out again *later*: a sale of the same dollar size into the pool as it
    # stands. (Buying and selling straight back would only cost the two fees — the price impact is
    # recovered by the same move that caused it — so that is not the number a holder needs.)
    sale_net = usd * (1 - fee)
    out = (sale_net * reserve_quote_usd) / (reserve_quote_usd + sale_net)
    exit_pct = out / usd - 1.0

    return Trade(
        usd=usd,
        spot=spot,
        tokens=tokens,
        price_paid=price_paid,
        impact_pct=impact,
        fee_pct=fee,
        total_cost_pct=(price_paid / spot - 1.0) if spot > 0 else 0.0,
        dollars_lost=usd * abs(exit_pct),
        exit_pct=exit_pct,
        venue=venue,
        approximate=(venue in CLMM),
    )


def plain_sentence(token: str, trade: Trade, volume_24h: float, pool_usd: float) -> str:
    """One sentence a first-time buyer can act on, with the caveat that matters."""
    impact = abs(trade.impact_pct) * 100
    fee = trade.fee_pct * 100
    total = impact + fee
    out = abs(trade.exit_pct) * 100
    lost = abs(trade.dollars_lost)
    def fmt(value: float) -> str:
        return f"{value:.3f}%" if value < 0.1 else f"{value:.2f}%"

    text = (f"A ${trade.usd:,.0f} buy of {token} costs about {fmt(total)} in total — {fmt(impact)} price impact "
            f"plus the pool's {fmt(fee)} fee. Getting back out of a ${trade.usd:,.0f} position would cost about "
            f"{fmt(out)} (${lost:,.2f}).")
    if volume_24h <= 0:
        return text + " The pool has not traded today."
    share = trade.usd / volume_24h * 100
    # A trade is not "small" if the buy itself moves the price, however little of the day it is.
    if impact >= 1.0:
        if share >= 0.5:
            return text + f" It is {share:.0f}% of what this pool traded today, and the pool is small enough that the buy itself moves the price."
        return text + " The pool is small enough that the buy itself moves the price."
    if share < 0.5:
        return text + " For this pool it is a small trade."
    if share < 20:
        return text + f" It is {share:.0f}% of what this pool traded today."
    return text + f" It is {share:.0f}% of everything this pool traded today, so getting out could take a while."


def risk_lines(token_info: dict | None, pool: dict) -> list[str]:
    """Plain warnings a beginner should see before a buy. Facts, not a score."""
    lines = []
    info = (token_info or {}).get("attributes") or {}
    holders = (info.get("holders") or {})
    # A token in a hundred thousand wallets is not the thing that can hurt a beginner here; the
    # warnings are for the thin, deployer-controlled ones.
    if (holders.get("count") or 0) >= 100_000:
        return ["A large, widely held token — the risk in a trade here is price, not the token's settings."]
    if info.get("mint_authority"):
        lines.append("The creator can still mint more of this token — new supply can be created at any time.")
    top10 = (info.get("holders") or {}).get("distribution_percentage") or {}
    top10_pct = top10.get("top_10")
    try:
        top10_value = float(str(top10_pct).replace("%", "")) if top10_pct is not None else None
    except ValueError:
        top10_value = None
    if top10_value is not None and top10_value >= 50:
        lines.append(f"The ten biggest wallets hold {top10_value:.0f}% of the supply, so one seller can move the price.")
    if (holders.get("count") or 0) < 500:
        lines.append(f"Only {holders.get('count', 0)} wallets hold this token.")
    if not lines:
        lines.append("Nothing alarming in the token's own settings — the risk here is the size of the pool, not the token.")
    return lines
