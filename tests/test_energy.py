from decimal import Decimal

import pytest

from robot_tokens import (
    InvalidAmount,
    PriceList,
    joules_from_milliamp_hours,
    joules_from_watt_hours,
    joules_from_watts,
    watt_hours_from_joules,
    watt_hours_from_milliamp_hours,
    watt_hours_from_percent,
)
from robot_tokens.energy import delta_non_negative, tokens_for_joules


def test_watt_hour_and_joule_round_trip():
    assert joules_from_watt_hours(1) == Decimal(3600)
    assert watt_hours_from_joules(3600) == Decimal(1)
    assert joules_from_watts(10, 2) == Decimal(20)


def test_milliamp_hours_at_voltage():
    # 1000 mAh at 12 V = 12 Wh
    assert watt_hours_from_milliamp_hours(1000, 12) == Decimal(12)
    assert joules_from_milliamp_hours(1000, 12) == Decimal(12) * Decimal(3600)


def test_percent_of_capacity():
    assert watt_hours_from_percent(25, 40) == Decimal(10)
    with pytest.raises(InvalidAmount):
        watt_hours_from_percent(101, 40)


def test_delta_ignores_downward_resets():
    assert delta_non_negative(10, 15, what="mah") == Decimal(5)
    assert delta_non_negative(15, 10, what="mah") == Decimal(0)


def test_tokens_for_joules_matches_default_energy_price():
    catalog = PriceList.default()
    rate = catalog.get("energy").tokens_per_unit
    assert tokens_for_joules(3600, rate) == catalog.quote("energy", 3600)
