"""Energy unit conversions used by drone and motion adapters."""

from __future__ import annotations

from decimal import Decimal

from .amount import ZERO, AmountLike, quantize_up, to_non_negative
from .errors import InvalidAmount

JOULES_PER_WH = Decimal(3600)
MAH_PER_AH = Decimal(1000)


def joules_from_watts(watts: AmountLike, seconds: AmountLike) -> Decimal:
    """Electrical energy in joules from average power and duration."""
    power = to_non_negative(watts, what="watts")
    duration = to_non_negative(seconds, what="seconds")
    return power * duration


def watt_hours_from_joules(joules: AmountLike) -> Decimal:
    return to_non_negative(joules, what="joules") / JOULES_PER_WH


def joules_from_watt_hours(watt_hours: AmountLike) -> Decimal:
    return to_non_negative(watt_hours, what="watt_hours") * JOULES_PER_WH


def watt_hours_from_milliamp_hours(milliamp_hours: AmountLike, voltage_v: AmountLike) -> Decimal:
    """Energy in Wh from charge (mAh) and pack voltage.

    Wh = (mAh / 1000) * V
    """
    mah = to_non_negative(milliamp_hours, what="milliamp_hours")
    volts = to_non_negative(voltage_v, what="voltage_v")
    return (mah / MAH_PER_AH) * volts


def joules_from_milliamp_hours(milliamp_hours: AmountLike, voltage_v: AmountLike) -> Decimal:
    return joules_from_watt_hours(watt_hours_from_milliamp_hours(milliamp_hours, voltage_v))


def watt_hours_from_percent(used_percent: AmountLike, capacity_wh: AmountLike) -> Decimal:
    """Energy in Wh from a drop in remaining battery percent and a known capacity."""
    used = to_non_negative(used_percent, what="used_percent")
    capacity = to_non_negative(capacity_wh, what="capacity_wh")
    if used > Decimal(100):
        raise InvalidAmount(f"used_percent must be <= 100, got {used}")
    return capacity * (used / Decimal(100))


def delta_non_negative(previous: AmountLike, current: AmountLike, *, what: str) -> Decimal:
    """Return current - previous if it increased, otherwise zero (ignores resets/noise down)."""
    before = to_non_negative(previous, what=f"previous_{what}")
    after = to_non_negative(current, what=f"current_{what}")
    delta = after - before
    return delta if delta > ZERO else ZERO


def tokens_for_joules(joules: AmountLike, tokens_per_joule: AmountLike) -> Decimal:
    energy = to_non_negative(joules, what="joules")
    rate = to_non_negative(tokens_per_joule, what="tokens_per_joule")
    return quantize_up(energy * rate)
