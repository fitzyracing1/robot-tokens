"""Decimal helpers: parse, reject non-finite values, and round costs up."""

from __future__ import annotations

from decimal import ROUND_UP, Decimal, InvalidOperation
from typing import Union

from .errors import InvalidAmount

AmountLike = Union[Decimal, int, str]

# Costs and balances are stored at micro-token resolution.
QUANTUM = Decimal("0.000001")
ZERO = Decimal("0")


def to_amount(value: AmountLike, *, what: str = "amount") -> Decimal:
    """Parse a finite Decimal. Strings and ints are accepted; floats are not.

    Floats are rejected because binary floating point is a poor fit for prices.
    """
    if isinstance(value, float):
        raise InvalidAmount(
            f"{what} must be a Decimal, int, or numeric string, not a float: {value!r}"
        )
    if isinstance(value, Decimal):
        amount = value
    else:
        try:
            amount = Decimal(value)
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise InvalidAmount(f"{what} is not a valid number: {value!r}") from exc
    if not amount.is_finite():
        raise InvalidAmount(f"{what} must be finite, got {amount}")
    return amount


def to_non_negative(value: AmountLike, *, what: str = "amount") -> Decimal:
    amount = to_amount(value, what=what)
    if amount < ZERO:
        raise InvalidAmount(f"{what} must be >= 0, got {amount}")
    return amount


def to_positive(value: AmountLike, *, what: str = "amount") -> Decimal:
    amount = to_amount(value, what=what)
    if amount <= ZERO:
        raise InvalidAmount(f"{what} must be > 0, got {amount}")
    return amount


def quantize_up(value: Decimal) -> Decimal:
    """Round toward +infinity to the token quantum so a spend is never undercharged."""
    return value.quantize(QUANTUM, rounding=ROUND_UP)


def quantize_exact(value: Decimal) -> Decimal:
    """Normalize a stored balance to the token quantum (already-quantized values)."""
    return value.quantize(QUANTUM)


def format_amount(value: Decimal) -> str:
    quantized = quantize_exact(value) if value == value.quantize(QUANTUM) else quantize_up(value)
    text = format(quantized, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"
