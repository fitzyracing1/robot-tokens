"""robot-tokens: a token wallet and price list for robots."""

from .amount import QUANTUM, AmountLike, format_amount
from .battery import BatterySample, BatteryTokenBridge, EnergyTick
from .energy import (
    joules_from_milliamp_hours,
    joules_from_watt_hours,
    joules_from_watts,
    watt_hours_from_joules,
    watt_hours_from_milliamp_hours,
    watt_hours_from_percent,
)
from .errors import InvalidAmount, RobotTokensError, SpendDenied, UnknownGood
from .hook import CompositeGuard, OffSwitchHook, SpendGuard, SwitchLike
from .ledger import Entry, Ledger
from .planner import Action, PlannerBudget, PricedAction
from .prices import Good, PriceList, default_goods
from .wallet import Wallet

__version__ = "0.1.0"

__all__ = [
    "QUANTUM",
    "Action",
    "AmountLike",
    "BatterySample",
    "BatteryTokenBridge",
    "EnergyTick",
    "CompositeGuard",
    "Entry",
    "Good",
    "InvalidAmount",
    "Ledger",
    "OffSwitchHook",
    "PlannerBudget",
    "PriceList",
    "PricedAction",
    "RobotTokensError",
    "SpendDenied",
    "SpendGuard",
    "SwitchLike",
    "UnknownGood",
    "Wallet",
    "__version__",
    "default_goods",
    "format_amount",
    "joules_from_milliamp_hours",
    "joules_from_watt_hours",
    "joules_from_watts",
    "watt_hours_from_joules",
    "watt_hours_from_milliamp_hours",
    "watt_hours_from_percent",
]
