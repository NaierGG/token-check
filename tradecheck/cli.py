"""CLI: build the demo set, check any token from the terminal, or serve the page."""

from __future__ import annotations

import argparse
import sys

from . import cost, export, snapshot


def fmt_pct(v, d=2):
    return "—" if v is None else f"{v * 100:.{d}f}%"


def cmd_snapshot(args):
    c = snapshot.client()
    data = snapshot.snapshot(c, pages=args.pages)
    path = snapshot.save(data)
    export.write(data)
    print(f"{len(data['tokens'])} tokens · written {path} and docs/index.html")
    return 0


def cmd_check(args):
    c = snapshot.client()
    result = snapshot.check(c, args.query, usd=args.usd)
    if not result.get("found"):
        print(f"nothing found for {args.query!r}")
        return 1
    print(f"{result['name']} ({result['symbol']}) — {result['venue']}")
    print(f"  ${result['price_usd']:.6g} · pool {result['reserve_usd']:,.0f} USD · 24h {result['volume_24h_usd']:,.0f} USD")
    print()
    print(result["sentence"])
    print()
    for size, entry in result["costs"].items():
        print(f"  ${size:>5} buy: pay {fmt_pct(entry['impact_pct'])} over the screen price, round trip {fmt_pct(abs(entry['exit_pct']))}")
    print()
    for line in result["warnings"]:
        print(f"  ! {line}")
    return 0


def cmd_serve(args):
    from . import server

    server.serve(args.host, args.port)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tradecheck")
    sub = parser.add_subparsers(dest="command", required=True)

    s = sub.add_parser("snapshot", help="rebuild the demo set and the page")
    s.add_argument("--pages", type=int, default=6)
    s.set_defaults(func=cmd_snapshot)

    ch = sub.add_parser("check", help="price a trade in one token")
    ch.add_argument("query")
    ch.add_argument("--usd", type=float, default=250.0)
    ch.set_defaults(func=cmd_check)

    sv = sub.add_parser("serve", help="serve the page with live lookups")
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--port", type=int, default=8790)
    sv.set_defaults(func=cmd_serve)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
