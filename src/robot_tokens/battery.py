"""Turn a stream of battery telemetry into token spends."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from .amount import ZERO, AmountLike, to_non_negative
from .energy import (
    delta_non_negative,
    joules_from_watts,
    watt_hours_from_joules,
    watt_hours_from_milliamp_hours,
    watt_hours_from_percent,
)
from .prices import PriceList
from .wallet import Wallet


@dataclass(frozen=True)
class BatterySample:
    """One battery reading. Any field may be omitted if the vehicle does not report it."""

    voltage_v: Optional[AmountLike] = None
    current_a: Optional[AmountLike] = None
    remaining_percent: Optional[AmountLike] = None
    consumed_mah: Optional[AmountLike] = None
    timestamp_s: Optional[AmountLike] = None


@dataclass(frozen=True)
class EnergyTick:
    """Energy accounted for between two samples, and the tokens spent for it."""

    watt_hours: Decimal
    tokens: Decimal
    method: str


class BatteryTokenBridge:
    """Compare incoming battery samples and spend tokens for energy that was used.

    Preference order for measuring a tick:

    1. An increase in ``consumed_mah`` at the current (or last known) voltage
    2. ``voltage * current * dt`` when a timestamp and current are present
    3. A drop in ``remaining_percent`` against a known pack capacity
    """

    def __init__(
        self,
        wallet: Wallet,
        *,
        capacity_wh: Optional[AmountLike] = None,
        good: str = "electricity",
        prices: Optional[PriceList] = None,
        reason: str = "battery energy",
    ) -> None:
        self.wallet = wallet
        self.capacity_wh = (
            None if capacity_wh is None else to_non_negative(capacity_wh, what="capacity_wh")
        )
        self.good = good
        self.prices = prices
        self.reason = reason
        self._previous: Optional[BatterySample] = None
        self._last_voltage: Optional[Decimal] = None

    def reset(self) -> None:
        self._previous = None

    def update(self, sample: BatterySample) -> Optional[EnergyTick]:
        previous = self._previous
        self._previous = sample
        if sample.voltage_v is not None:
            self._last_voltage = to_non_negative(sample.voltage_v, what="voltage_v")
        if previous is None:
            return None
        watt_hours, method = self._watt_hours_used(previous, sample)
        if watt_hours is None or watt_hours <= ZERO:
            return None
        tokens = self.wallet.spend(
            self.good,
            watt_hours,
            prices=self.prices,
            reason=self.reason,
            metadata={"method": method},
        )
        return EnergyTick(watt_hours=watt_hours, tokens=tokens, method=method)

    def _watt_hours_used(
        self, previous: BatterySample, current: BatterySample
    ) -> tuple[Optional[Decimal], str]:
        voltage = self._voltage(current) or self._voltage(previous) or self._last_voltage
        if current.consumed_mah is not None and previous.consumed_mah is not None:
            if voltage is None:
                return None, "consumed_mah_missing_voltage"
            delta = delta_non_negative(previous.consumed_mah, current.consumed_mah, what="mah")
            if delta > ZERO:
                return watt_hours_from_milliamp_hours(delta, voltage), "consumed_mah"
        if (
            current.timestamp_s is not None
            and previous.timestamp_s is not None
            and current.current_a is not None
            and voltage is not None
        ):
            dt = delta_non_negative(previous.timestamp_s, current.timestamp_s, what="timestamp")
            if dt > ZERO:
                current_a = to_non_negative(current.current_a, what="current_a")
                watts = voltage * current_a
                return watt_hours_from_joules(joules_from_watts(watts, dt)), "vi_dt"
        if (
            current.remaining_percent is not None
            and previous.remaining_percent is not None
            and self.capacity_wh is not None
        ):
            used = delta_non_negative(
                current.remaining_percent,
                previous.remaining_percent,
                what="percent",
            )
            # remaining_percent falling means energy was used: previous - current
            if used > ZERO:
                return watt_hours_from_percent(used, self.capacity_wh), "percent"
        return None, "none"

    def _voltage(self, sample: BatterySample) -> Optional[Decimal]:
        if sample.voltage_v is None:
            return None
        return to_non_negative(sample.voltage_v, what="voltage_v")
