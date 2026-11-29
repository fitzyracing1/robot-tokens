"""Errors raised by robot-tokens."""

from __future__ import annotations

from typing import Optional


class RobotTokensError(Exception):
    """Base error for the robot-tokens library."""


class InvalidAmount(RobotTokensError, ValueError):
    """A quantity, price, balance, or cap is not a finite non-negative number."""


class UnknownGood(RobotTokensError, KeyError):
    """The named good or service is not on the price list."""

    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"unknown good or service: {name!r}")


class SpendDenied(RobotTokensError):
    """A spend was refused: insufficient balance, cap exceeded, or the off switch is on."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        good: Optional[str] = None,
        cost: Optional[str] = None,
        balance: Optional[str] = None,
        remaining_budget: Optional[str] = None,
    ) -> None:
        self.code = code
        self.good = good
        self.cost = cost
        self.balance = balance
        self.remaining_budget = remaining_budget
        super().__init__(message)
