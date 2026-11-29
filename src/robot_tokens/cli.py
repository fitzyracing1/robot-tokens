"""Small CLI for quoting prices and inspecting a default catalog."""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from . import __version__
from .amount import format_amount
from .errors import InvalidAmount, RobotTokensError, SpendDenied, UnknownGood
from .planner import Action, PlannerBudget
from .prices import PriceList
from .wallet import Wallet


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="robot-tokens",
        description="Quote token prices and inspect a robot token wallet.",
    )
    parser.add_argument("--version", action="version", version=f"robot-tokens {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("prices", help="list the default price catalog")

    quote = sub.add_parser("quote", help="quote the token cost of a good and quantity")
    quote.add_argument("good")
    quote.add_argument("quantity")

    demo = sub.add_parser("demo", help="run a short credit / spend / cap demonstration")
    demo.add_argument("--balance", default="100")
    demo.add_argument("--cap", default="80")
    return parser


def _cmd_prices() -> int:
    catalog = PriceList.default()
    for good in catalog:
        print(
            f"{good.name:12} {format_amount(good.tokens_per_unit):>12} tokens / {good.unit}"
            f"    {good.description}"
        )
    return 0


def _cmd_quote(good: str, quantity: str) -> int:
    catalog = PriceList.default()
    cost = catalog.quote(good, quantity)
    item = catalog.get(good)
    print(f"{quantity} {item.unit} of {good} = {format_amount(cost)} tokens")
    return 0


def _cmd_demo(balance: str, cap: str) -> int:
    wallet = Wallet(balance=balance, cap=cap, name="demo")
    planner = PlannerBudget(wallet)
    print(f"balance={format_amount(wallet.balance)} cap={format_amount(wallet.cap)} ")
    walk = Action(name="walk 3m", good="motion", quantity="3", reason="demo walk")
    help_call = Action(name="ask for help", good="assist", quantity="1", reason="demo assist")
    chosen = planner.pick((walk, help_call))
    cost = planner.spend(chosen.action)
    print(
        f"picked {chosen.action.name} for {format_amount(cost)} tokens; "
        f"remaining budget={format_amount(wallet.remaining_budget())}"
    )
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "prices":
            return _cmd_prices()
        if args.command == "quote":
            return _cmd_quote(args.good, args.quantity)
        if args.command == "demo":
            return _cmd_demo(args.balance, args.cap)
    except (UnknownGood, InvalidAmount, SpendDenied, RobotTokensError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    parser.error(f"unknown command {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
