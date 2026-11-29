"""Helpers so a planner can price actions and pick one it can afford."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Iterable, Mapping, Optional, Sequence

from .amount import AmountLike
from .errors import SpendDenied
from .prices import PriceList
from .wallet import Wallet


@dataclass(frozen=True)
class Action:
    """A planned use of a good or service."""

    name: str
    good: str
    quantity: AmountLike = 1
    reason: str = ""
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class PricedAction:
    action: Action
    cost: Decimal
    affordable: bool


class PlannerBudget:
    """Price a set of candidate actions against a wallet and pick among them."""

    def __init__(self, wallet: Wallet, prices: Optional[PriceList] = None) -> None:
        self.wallet = wallet
        self.prices = prices

    def cost(self, action: Action) -> Decimal:
        return self.wallet.quote(action.good, action.quantity, prices=self.prices)

    def price_all(self, actions: Iterable[Action]) -> tuple[PricedAction, ...]:
        priced = []
        for action in actions:
            cost = self.cost(action)
            affordable = self.wallet.can_afford(action.good, action.quantity, prices=self.prices)
            priced.append(PricedAction(action=action, cost=cost, affordable=affordable))
        return tuple(priced)

    def affordable(self, actions: Iterable[Action]) -> tuple[PricedAction, ...]:
        return tuple(item for item in self.price_all(actions) if item.affordable)

    def cheapest(self, actions: Iterable[Action]) -> Optional[PricedAction]:
        items = self.price_all(actions)
        if not items:
            return None
        return min(items, key=lambda item: (item.cost, item.action.name))

    def cheapest_affordable(self, actions: Iterable[Action]) -> Optional[PricedAction]:
        items = self.affordable(actions)
        if not items:
            return None
        return min(items, key=lambda item: (item.cost, item.action.name))

    def pick(self, actions: Sequence[Action]) -> PricedAction:
        """Return the cheapest affordable action, or raise SpendDenied."""
        actions = tuple(actions)
        if not actions:
            raise SpendDenied("no actions to pick", code="no_actions")
        chosen = self.cheapest_affordable(actions)
        if chosen is not None:
            return chosen
        cheapest = self.cheapest(actions)
        if cheapest is None:
            raise SpendDenied("no affordable action", code="unaffordable")
        # Re-run check so the error carries balance and cap detail.
        try:
            self.wallet.check(
                cheapest.action.good,
                cheapest.action.quantity,
                prices=self.prices,
            )
        except SpendDenied as exc:
            raise SpendDenied(
                f"no affordable action; cheapest {cheapest.action.name!r} "
                f"costs {cheapest.cost}: {exc}",
                code=exc.code,
                good=exc.good,
                cost=exc.cost,
                balance=exc.balance,
                remaining_budget=exc.remaining_budget,
            ) from exc
        raise SpendDenied("no affordable action", code="unaffordable")

    def spend(self, action: Action) -> Decimal:
        return self.wallet.spend(
            action.good,
            action.quantity,
            prices=self.prices,
            reason=action.reason or action.name,
            metadata=action.metadata,
        )
