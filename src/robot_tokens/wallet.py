"""A robot token wallet: balance, human spending cap, ledger, and optional off switch."""

from __future__ import annotations

import json
import threading
from decimal import Decimal
from typing import Mapping, Optional

from .amount import (
    ZERO,
    AmountLike,
    format_amount,
    quantize_exact,
    to_non_negative,
    to_positive,
)
from .errors import InvalidAmount, SpendDenied
from .hook import SpendGuard, maybe_offswitch
from .ledger import Entry, Ledger
from .prices import PriceList


class Wallet:
    """Tokens the robot can spend, with a human-held cap and an optional kill hook.

    Spends require both enough balance *and* enough remaining budget under the
    cap. Credits (a human refill) do not count against the cap. Setting the cap
    to zero cuts spending without emptying the wallet. An optional spend guard,
    typically :class:`~robot_tokens.hook.OffSwitchHook`, can also refuse every
    spend while a human off switch is on.
    """

    def __init__(
        self,
        balance: AmountLike = 0,
        *,
        cap: Optional[AmountLike] = None,
        prices: Optional[PriceList] = None,
        ledger: Optional[Ledger] = None,
        guard: Optional[SpendGuard] = None,
        switch: Optional[object] = None,
        name: str = "default",
    ) -> None:
        if guard is not None and switch is not None:
            raise ValueError("pass guard= or switch=, not both")
        self.name = name
        self.prices = prices if prices is not None else PriceList.default()
        self.ledger = ledger if ledger is not None else Ledger()
        self._lock = threading.RLock()
        self._balance = quantize_exact(to_non_negative(balance, what="balance"))
        self._cap: Optional[Decimal] = (
            None if cap is None else quantize_exact(to_non_negative(cap, what="cap"))
        )
        self._spent = ZERO
        self._guard: Optional[SpendGuard] = guard if guard is not None else maybe_offswitch(switch)

    @property
    def balance(self) -> Decimal:
        with self._lock:
            return self._balance

    @property
    def cap(self) -> Optional[Decimal]:
        with self._lock:
            return self._cap

    @property
    def spent(self) -> Decimal:
        """Tokens spent under the current cap period (since the last spend reset)."""
        with self._lock:
            return self._spent

    @property
    def guard(self) -> Optional[SpendGuard]:
        return self._guard

    def set_guard(self, guard: Optional[SpendGuard]) -> None:
        self._guard = guard

    def remaining_budget(self) -> Decimal:
        """How many tokens may still be spent: min(balance, remaining cap)."""
        with self._lock:
            return self._remaining_budget_unlocked()

    def _remaining_budget_unlocked(self) -> Decimal:
        if self._cap is None:
            return self._balance
        under_cap = self._cap - self._spent
        if under_cap < ZERO:
            under_cap = ZERO
        return under_cap if under_cap < self._balance else self._balance

    def set_cap(self, limit: Optional[AmountLike], reason: str = "human cap") -> None:
        """Human control: set or clear the spending cap (``None`` means no cap)."""
        with self._lock:
            self._cap = (
                None if limit is None else quantize_exact(to_non_negative(limit, what="cap"))
            )
            self.ledger.append(
                Entry(
                    kind="cap_set",
                    amount=ZERO if self._cap is None else self._cap,
                    balance_after=self._balance,
                    reason=reason,
                    metadata={"cleared": self._cap is None},
                )
            )

    def reset_spent(self, reason: str = "human budget period reset") -> None:
        """Human control: start a new cap period without changing the cap or balance."""
        with self._lock:
            previous = self._spent
            self._spent = ZERO
            self.ledger.append(
                Entry(
                    kind="spent_reset",
                    amount=previous,
                    balance_after=self._balance,
                    reason=reason,
                )
            )

    def credit(self, amount: AmountLike, reason: str = "credit") -> Decimal:
        """Add tokens (a refill). Does not count against the spending cap."""
        added = quantize_exact(to_non_negative(amount, what="credit"))
        if added == ZERO:
            raise InvalidAmount("credit must be > 0")
        with self._lock:
            self._balance = quantize_exact(self._balance + added)
            self.ledger.append(
                Entry(
                    kind="credit",
                    amount=added,
                    balance_after=self._balance,
                    reason=reason,
                )
            )
            return self._balance

    def quote(
        self, good: str, quantity: AmountLike = 1, *, prices: Optional[PriceList] = None
    ) -> Decimal:
        catalog = prices if prices is not None else self.prices
        return catalog.quote(good, quantity)

    def can_afford(
        self, good: str, quantity: AmountLike = 1, *, prices: Optional[PriceList] = None
    ) -> bool:
        try:
            self.check(good, quantity, prices=prices)
        except SpendDenied:
            return False
        return True

    def check(
        self, good: str, quantity: AmountLike = 1, *, prices: Optional[PriceList] = None
    ) -> Decimal:
        """Return the cost if the spend would be allowed, otherwise raise SpendDenied."""
        catalog = prices if prices is not None else self.prices
        item = catalog.get(good)
        qty = to_positive(quantity, what="quantity")
        cost = item.quote(qty)
        with self._lock:
            self._deny_if_blocked(good=good, quantity=qty, cost=cost)
            return cost

    def spend(
        self,
        good: str,
        quantity: AmountLike = 1,
        *,
        prices: Optional[PriceList] = None,
        reason: str = "",
        metadata: Optional[Mapping[str, object]] = None,
    ) -> Decimal:
        """Debit the quoted cost. Raises SpendDenied if the spend is not allowed."""
        catalog = prices if prices is not None else self.prices
        item = catalog.get(good)
        qty = to_positive(quantity, what="quantity")
        cost = item.quote(qty)
        with self._lock:
            self._deny_if_blocked(good=good, quantity=qty, cost=cost)
            self._balance = quantize_exact(self._balance - cost)
            self._spent = quantize_exact(self._spent + cost)
            self.ledger.append(
                Entry(
                    kind="spend",
                    amount=cost,
                    balance_after=self._balance,
                    reason=reason,
                    good=good,
                    quantity=qty,
                    unit_price=item.tokens_per_unit,
                    metadata=dict(metadata or {}),
                )
            )
            return cost

    def _deny_if_blocked(self, *, good: str, quantity: Decimal, cost: Decimal) -> None:
        remaining = self._remaining_budget_unlocked()
        if self._guard is not None:
            self._guard.allow_spend(
                good=good,
                quantity=quantity,
                cost=cost,
                balance=self._balance,
                remaining_budget=remaining,
            )
        if cost > self._balance:
            raise SpendDenied(
                f"spend refused: insufficient balance for {good} "
                f"(cost {format_amount(cost)}, balance {format_amount(self._balance)})",
                code="insufficient_balance",
                good=good,
                cost=format_amount(cost),
                balance=format_amount(self._balance),
                remaining_budget=format_amount(remaining),
            )
        if self._cap is not None and self._spent + cost > self._cap:
            raise SpendDenied(
                f"spend refused: human spending cap exceeded for {good} "
                f"(cost {format_amount(cost)}, remaining budget {format_amount(remaining)})",
                code="cap_exceeded",
                good=good,
                cost=format_amount(cost),
                balance=format_amount(self._balance),
                remaining_budget=format_amount(remaining),
            )

    def to_dict(self) -> dict:
        with self._lock:
            return {
                "name": self.name,
                "balance": format_amount(self._balance),
                "cap": None if self._cap is None else format_amount(self._cap),
                "spent": format_amount(self._spent),
                "prices": self.prices.to_dict(),
                "ledger": [entry.to_dict() for entry in self.ledger.entries()],
            }

    def dumps(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n"

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> Wallet:
        prices_raw = data.get("prices")
        prices = (
            PriceList.from_dict(prices_raw)
            if isinstance(prices_raw, Mapping)
            else PriceList.default()
        )
        ledger_raw = data.get("ledger") or ()
        if not isinstance(ledger_raw, list):
            raise ValueError("ledger must be a list of entries")
        ledger = Ledger(Entry.from_dict(item) for item in ledger_raw)
        cap_raw = data.get("cap")
        wallet = cls(
            balance=str(data.get("balance") or "0"),
            cap=None if cap_raw is None else str(cap_raw),
            prices=prices,
            ledger=ledger,
            name=str(data.get("name") or "default"),
        )
        spent_raw = data.get("spent")
        if spent_raw is not None:
            wallet._spent = quantize_exact(to_non_negative(str(spent_raw), what="spent"))
        return wallet

    @classmethod
    def loads(cls, text: str) -> Wallet:
        data = json.loads(text)
        if not isinstance(data, Mapping):
            raise ValueError("wallet JSON must be an object")
        return cls.from_dict(data)
