from decimal import Decimal

import pytest

from robot_tokens import InvalidAmount, PriceList, UnknownGood, default_goods
from robot_tokens.amount import format_amount


def test_default_catalog_contains_expected_goods():
    catalog = PriceList.default()
    assert catalog.names() == (
        "assist",
        "charging",
        "compute",
        "delivery",
        "electricity",
        "energy",
        "motion",
    )
    assert len(catalog) == 7
    assert "motion" in catalog
    assert "snacks" not in catalog


def test_electricity_and_energy_are_consistent():
    catalog = PriceList.default()
    one_wh = catalog.quote("electricity", 1)
    joules = catalog.quote("energy", 3600)
    assert one_wh == Decimal("1")
    assert joules == one_wh


def test_quote_rounds_up_partial_tokens():
    catalog = PriceList.default()
    # 1 J at 1/3600 token/J is 0.000277... and must not undercharge.
    cost = catalog.quote("energy", 1)
    assert cost >= Decimal("1") / Decimal(3600)
    assert cost == Decimal("0.000278")  # 6 dp, rounded up


def test_unknown_good_raises():
    catalog = PriceList.default()
    with pytest.raises(UnknownGood):
        catalog.quote("warp-drive", 1)


def test_set_and_serialize_round_trip():
    catalog = PriceList()
    catalog.set("dock", "3.5", "session", "charging dock session")
    clone = PriceList.from_dict(catalog.to_dict())
    assert clone.quote("dock", 2) == Decimal("7")
    assert format_amount(clone.get("dock").tokens_per_unit) == "3.5"


def test_rejects_float_prices():
    catalog = PriceList()
    with pytest.raises(InvalidAmount):
        catalog.set("dock", 1.5, "session")  # type: ignore[arg-type]


def test_default_goods_are_frozen_copies():
    first = default_goods()
    second = default_goods()
    assert first == second
    assert first is not second
