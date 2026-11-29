"""Optional spend guards, including a hook for Joshua's offswitch library."""

from __future__ import annotations

from typing import Optional, Protocol, runtime_checkable

from .errors import SpendDenied


@runtime_checkable
class SwitchLike(Protocol):
    """The slice of offswitch.OffSwitch (or a test double) that this hook needs."""

    def killed(self) -> bool: ...


@runtime_checkable
class SpendGuard(Protocol):
    """Called just before a spend. Raise SpendDenied to refuse it."""

    def allow_spend(
        self,
        *,
        good: str,
        quantity: object,
        cost: object,
        balance: object,
        remaining_budget: object,
    ) -> None: ...


class OffSwitchHook:
    """Refuse every spend while an off switch is on.

    Pass any object with a ``killed() -> bool`` method, typically
    ``offswitch.OffSwitch``. The ``offswitch`` package is an optional
    dependency and is never imported here, so this library stays usable
    without it.

    This hook *cuts* spending. A numeric spending cap still lives on the
    wallet itself, and a human can tighten or zero that cap separately.
    """

    def __init__(self, switch: SwitchLike) -> None:
        if not hasattr(switch, "killed") or not callable(switch.killed):
            raise TypeError("switch must have a killed() method")
        self.switch = switch

    def allow_spend(
        self,
        *,
        good: str,
        quantity: object,
        cost: object,
        balance: object,
        remaining_budget: object,
    ) -> None:
        if self.switch.killed():
            raise SpendDenied(
                "spend refused: the human off switch is ON; only a human can reset it",
                code="offswitch",
                good=good,
                cost=str(cost),
                balance=str(balance),
                remaining_budget=str(remaining_budget),
            )


class CompositeGuard:
    """Run several guards in order; the first denial wins."""

    def __init__(self, *guards: SpendGuard) -> None:
        self.guards = guards

    def allow_spend(
        self,
        *,
        good: str,
        quantity: object,
        cost: object,
        balance: object,
        remaining_budget: object,
    ) -> None:
        for guard in self.guards:
            guard.allow_spend(
                good=good,
                quantity=quantity,
                cost=cost,
                balance=balance,
                remaining_budget=remaining_budget,
            )


def maybe_offswitch(switch: Optional[SwitchLike] = None) -> Optional[OffSwitchHook]:
    """Return an OffSwitchHook if a switch was provided, otherwise None."""
    if switch is None:
        return None
    return OffSwitchHook(switch)
