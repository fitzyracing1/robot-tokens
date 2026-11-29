"""A catalog of goods and services and their token prices."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, Iterable, Iterator, Mapping, Optional

from .amount import (
    ZERO,
    AmountLike,
    format_amount,
    quantize_up,
    to_amount,
    to_non_negative,
)
from .errors import UnknownGood

# 1 watt-hour = 3600 joules. Default energy price is consistent with electricity.
_JOULES_PER_WH = 3600


@dataclass(frozen=True)
class Good:
    """One priced good or service."""

    name: str
    unit: str
    tokens_per_unit: Decimal
    description: str = ""

    def quote(self, quantity: AmountLike) -> Decimal:
        qty = to_non_negative(quantity, what="quantity")
        return quantize_up(self.tokens_per_unit * qty)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "unit": self.unit,
            "tokens_per_unit": format_amount(self.tokens_per_unit),
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> Good:
        return cls(
            name=str(data["name"]),
            unit=str(data["unit"]),
            tokens_per_unit=to_amount(str(data["tokens_per_unit"]), what="tokens_per_unit"),
            description=str(data.get("description") or ""),
        )


def _good(name: str, unit: str, tokens_per_unit: AmountLike, description: str) -> Good:
    return Good(
        name=name,
        unit=unit,
        tokens_per_unit=to_amount(tokens_per_unit, what="tokens_per_unit"),
        description=description,
    )


def default_goods() -> tuple[Good, ...]:
    """Illustrative starter prices, not a claim about real-world costs.

    Electricity is 1 token per watt-hour. Generic ``energy`` is the same rate
    expressed per joule (1/3600 token per J) so the two meters stay consistent.
    """
    electricity = _good(
        "electricity",
        "Wh",
        1,
        "Grid or dock electrical energy, in watt-hours.",
    )
    charging = _good(
        "charging",
        "Wh",
        1,
        "Battery charging energy, in watt-hours.",
    )
    compute = _good(
        "compute",
        "s",
        10,
        "Onboard or cloud compute time, in seconds.",
    )
    delivery = _good(
        "delivery",
        "trip",
        50,
        "A delivery or logistics trip.",
    )
    assist = _good(
        "assist",
        "request",
        25,
        "Another robot's help, per request.",
    )
    motion = _good(
        "motion",
        "m",
        2,
        "Locomotion distance, in meters.",
    )
    energy = _good(
        "energy",
        "J",
        Decimal(1) / Decimal(_JOULES_PER_WH),
        "Generic mechanical or electrical energy, in joules (matches electricity).",
    )
    return (electricity, charging, compute, delivery, assist, motion, energy)


class PriceList:
    """A mutable catalog of token prices for goods and services."""

    def __init__(self, goods: Optional[Iterable[Good]] = None) -> None:
        self._goods: Dict[str, Good] = {}
        if goods is not None:
            for good in goods:
                self.add(good)

    @classmethod
    def default(cls) -> PriceList:
        return cls(default_goods())

    def add(self, good: Good) -> None:
        if not good.name or not good.name.strip():
            raise ValueError("good name must be non-empty")
        if not good.unit or not good.unit.strip():
            raise ValueError(f"good {good.name!r} must have a unit")
        if good.tokens_per_unit < ZERO:
            raise ValueError(f"price for {good.name!r} must be >= 0")
        self._goods[good.name] = good

    def set(
        self,
        name: str,
        tokens_per_unit: AmountLike,
        unit: str,
        description: str = "",
    ) -> Good:
        good = _good(name, unit, tokens_per_unit, description)
        self.add(good)
        return good

    def get(self, name: str) -> Good:
        try:
            return self._goods[name]
        except KeyError as exc:
            raise UnknownGood(name) from exc

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and name in self._goods

    def __len__(self) -> int:
        return len(self._goods)

    def __iter__(self) -> Iterator[Good]:
        return iter(self._goods[name] for name in sorted(self._goods))

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._goods))

    def quote(self, name: str, quantity: AmountLike = 1) -> Decimal:
        return self.get(name).quote(quantity)

    def to_dict(self) -> dict:
        return {"goods": [good.to_dict() for good in self]}

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> PriceList:
        raw = data.get("goods", data.get("prices", ()))
        if not isinstance(raw, Iterable) or isinstance(raw, (str, bytes)):
            raise ValueError("price list dict must contain a list of goods")
        goods = []
        for item in raw:
            if not isinstance(item, Mapping):
                raise ValueError("each good must be a mapping")
            goods.append(Good.from_dict(item))
        return cls(goods)
