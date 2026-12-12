"""Turn a search — a symbol, a name or a mint — into one token's trade costs.

The user's input is whatever they typed, so this module is forgiving: it searches GeckoTerminal's
pool index, keeps the deepest pool for the token, and prices the trade against that pool. Everything
it reports is a fact about that pool at capture time, cached with its URL so the answer is
reproducible.
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from . import cost
from .cg import CoinGecko, CoinGeckoError

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
CACHE = ROOT / "data" / "cache"

SIZES = (50.0, 250.0, 1000.0)


def utc(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _f(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def client(offline: bool = False) -> CoinGecko:
    key = os.environ.get("COINGECKO_API_KEY", "").strip()
    tier = os.environ.get("COINGECKO_TIER", "analyst").strip() or "analyst"
    return CoinGecko(api_key=key or None, tier=tier, cache_dir=CACHE, offline=offline,
                     min_interval=float(os.environ.get("COINGECKO_MIN_INTERVAL", "0") or 0) or None)


def pools_for_query(c: CoinGecko, query: str, limit: int = 20) -> list[dict]:
    """GeckoTerminal's pool search: the pools whose name matches what the user typed."""
    payload = c.get("/onchain/search/pools", {"query": query, "network": "solana"}, label=f"search {query}")
    rows = payload.data.get("data") or []
    out = []
    for row in rows[:limit]:
        a = row.get("attributes") or {}
        dex = ((row.get("relationships") or {}).get("dex") or {}).get("data") or {}
        out.append({
            "address": a.get("address"),
            "name": a.get("name"),
            "reserve_usd": _f(a.get("reserve_in_usd")),
            "volume_24h_usd": _f((a.get("volume_usd") or {}).get("h24")),
            "price_usd": _f(a.get("base_token_price_usd")),
            "market_cap_usd": _f(a.get("market_cap_usd") or a.get("fdv_usd")),
            "dex": dex.get("id"),
            "base_mint": (((row.get("relationships") or {}).get("base_token") or {}).get("data") or {}).get("id", "").split("_", 1)[-1],
            "transactions": a.get("transactions") or {},
        })
    return out


def deepest(pools: list[dict]) -> dict | None:
    if not pools:
        return None
    return max(pools, key=lambda p: p["reserve_usd"])


def token_info(c: CoinGecko, mint: str) -> dict | None:
    try:
        payload = c.token_info("solana", mint)
        return payload.data.get("data") or {}
    except CoinGeckoError:
        return None


def check(c: CoinGecko, query: str, usd: float = 250.0) -> dict:
    """Everything the page needs for one token: identity, the three costs, the plain sentence."""
    pools = pools_for_query(c, query)
    pool = deepest(pools)
    if not pool:
        return {"query": query, "found": False}
    info = token_info(c, pool["base_mint"]) if pool["base_mint"] else None
    attributes = (info or {}).get("attributes") or {}
    symbol = attributes.get("symbol") or (pool["name"] or "").split("/")[0].strip()
    name = attributes.get("name") or pool["name"]
    venue = pool["dex"]
    fee = cost.fee_of(venue)
    reserve = pool["reserve_usd"]
    spot = pool["price_usd"]
    # 50/50 pool: the quote side is half the reserves.
    quote_reserve = reserve / 2.0
    base_reserve = (reserve / 2.0) / spot if spot > 0 else 0.0
    costs = {}
    for size in SIZES:
        trade = cost.trade_cost(size, quote_reserve, base_reserve, spot, fee, venue)
        if trade:
            costs[str(int(size))] = {
                "usd": size,
                "impact_pct": trade.impact_pct,
                "fee_pct": trade.fee_pct,
                "dollars_lost": trade.dollars_lost,
                "exit_pct": trade.exit_pct,
                "approximate": trade.approximate,
            }
    trade = cost.trade_cost(usd, quote_reserve, base_reserve, spot, fee, venue)
    sentence = cost.plain_sentence(symbol, trade, pool["volume_24h_usd"], reserve) if trade else ""
    tx = (pool["transactions"] or {}).get("h24") or {}
    return {
        "query": query,
        "found": True,
        "symbol": symbol,
        "name": name,
        "mint": pool["base_mint"],
        "pool": pool["address"],
        "venue": venue,
        "price_usd": spot,
        "market_cap_usd": pool["market_cap_usd"],
        "reserve_usd": reserve,
        "volume_24h_usd": pool["volume_24h_usd"],
        "traders_24h": tx.get("buyers", 0) + tx.get("sellers", 0),
        "buys_24h": tx.get("buys", 0),
        "sells_24h": tx.get("sells", 0),
        "holders": ((attributes.get("holders") or {}).get("count")),
        "mint_authority_live": bool(attributes.get("mint_authority")),
        "freeze_authority_live": bool(attributes.get("freeze_authority")),
        "costs": costs,
        "usd": usd,
        "sentence": sentence,
        "warnings": cost.risk_lines(info, pool),
        "days_of_volume": (reserve / pool["volume_24h_usd"]) if pool["volume_24h_usd"] > 0 else None,
        "captured_at": utc(int(time.time())),
        "links": {
            "geckoterminal": f"https://www.geckoterminal.com/solana/pools/{pool['address']}",
            "solscan": f"https://solscan.io/token/{pool['base_mint']}",
        },
    }


def snapshot(c: CoinGecko, pages: int = 8, sizes=(50.0, 250.0, 1000.0)) -> dict:
    """The demo set: the deepest pools trading right now, one record per token."""
    rows = []
    # Several orderings, because one ordering only surfaces the same handful of majors: the demo
    # set should cover what a beginner would actually search for.
    for sort in ("h24_volume_usd_desc", "h24_tx_count_desc", "h24_trending", "m5_trending"):
      for page in range(1, pages + 1):
        payload = c.megafilter({"networks": "solana", "sort": sort, "page": page, "include": "base_token,dex"},
                               label=f"snapshot {sort} p{page}")
        for row in payload.data.get("data") or []:
            a = row.get("attributes") or {}
            dex = ((row.get("relationships") or {}).get("dex") or {}).get("data") or {}
            rows.append({
                "address": a.get("address"),
                "name": a.get("name"),
                "reserve_usd": _f(a.get("reserve_in_usd")),
                "volume_24h_usd": _f((a.get("volume_usd") or {}).get("h24")),
                "price_usd": _f(a.get("base_token_price_usd")),
                "market_cap_usd": _f(a.get("market_cap_usd") or a.get("fdv_usd")),
                "dex": dex.get("id"),
                "base_mint": (((row.get("relationships") or {}).get("base_token") or {}).get("data") or {}).get("id", "").split("_", 1)[-1],
                "transactions": a.get("transactions") or {},
            })
    # one record per token: its deepest pool
    by_token: dict[str, dict] = {}
    for row in rows:
        key = row["base_mint"] or row["address"]
        current = by_token.get(key)
        if current is None or row["reserve_usd"] > current["reserve_usd"]:
            by_token[key] = row
    records = []
    for pool in by_token.values():
        if pool["reserve_usd"] <= 0 or pool["price_usd"] <= 0:
            # The list endpoint does not always carry a reserve; the pool endpoint does.
            try:
                payload = c.pool("solana", pool["address"])
                a = (payload.data.get("data") or {}).get("attributes") or {}
                pool["reserve_usd"] = _f(a.get("reserve_in_usd"))
                pool["price_usd"] = _f(a.get("base_token_price_usd")) or pool["price_usd"]
                pool["volume_24h_usd"] = _f((a.get("volume_usd") or {}).get("h24")) or pool["volume_24h_usd"]
            except Exception:
                continue
        if pool["reserve_usd"] < 500:
            continue
        info = token_info(c, pool["base_mint"]) if pool["base_mint"] else None
        attributes = (info or {}).get("attributes") or {}
        symbol = attributes.get("symbol") or (pool["name"] or "").split("/")[0].strip()
        if not symbol:
            continue
        fee = cost.fee_of(pool["dex"])
        quote_reserve = pool["reserve_usd"] / 2.0
        base_reserve = quote_reserve / pool["price_usd"] if pool["price_usd"] > 0 else 0.0
        entry = {
            "symbol": symbol,
            "name": attributes.get("name") or pool["name"],
            "mint": pool["base_mint"],
            "pool": pool["address"],
            "venue": pool["dex"],
            "price_usd": pool["price_usd"],
            "market_cap_usd": pool["market_cap_usd"],
            "reserve_usd": pool["reserve_usd"],
            "volume_24h_usd": pool["volume_24h_usd"],
            "holders": ((attributes.get("holders") or {}).get("count")),
            "mint_authority_live": bool(attributes.get("mint_authority")),
            "traders_24h": ((pool["transactions"] or {}).get("h24") or {}).get("buyers", 0)
                           + ((pool["transactions"] or {}).get("h24") or {}).get("sellers", 0),
            "warnings": cost.risk_lines(info, pool),
            "links": {
                "geckoterminal": f"https://www.geckoterminal.com/solana/pools/{pool['address']}",
                "solscan": f"https://solscan.io/token/{pool['base_mint']}",
            },
        }
        costs = {}
        for size in sizes:
            trade = cost.trade_cost(size, quote_reserve, base_reserve, pool["price_usd"], fee, pool["dex"])
            if trade:
                entry_sentence = cost.plain_sentence(symbol, trade, pool["volume_24h_usd"], pool["reserve_usd"])
                costs[str(int(size))] = {
                    "usd": size,
                    "impact_pct": trade.impact_pct,
                    "fee_pct": trade.fee_pct,
                    "dollars_lost": trade.dollars_lost,
                    "exit_pct": trade.exit_pct,
                    "approximate": trade.approximate,
                    "sentence": entry_sentence,
                }
        entry["costs"] = costs
        entry["sentence"] = costs.get("250", {}).get("sentence", "")
        records.append(entry)
    records.sort(key=lambda r: -r["volume_24h_usd"])
    # one row per symbol for the demo list: a beginner searching "BEAT" wants one answer, the
    # deepest pool; the live check can still price any mint.
    seen, unique = set(), []
    for record in records:
        key = record["symbol"].upper()
        if key in seen:
            continue
        seen.add(key)
        unique.append(record)
    return {"captured_at": utc(int(time.time())), "tokens": unique, "sizes": list(sizes)}


def save(result: dict, name: str = "snapshot.json") -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def load(path=None) -> dict:
    return json.loads(Path(path or OUT / "snapshot.json").read_text(encoding="utf-8"))
