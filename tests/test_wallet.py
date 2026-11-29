from decimal import Decimal
from io import StringIO

import pytest

from robot_tokens import (
    InvalidAmount,
    Ledger,
    SpendDenied,
    Wallet,
)


def test_credit_and_spend_updates_balance_and_ledger():
    wallet = Wallet(balance=100)
    assert wallet.balance == Decimal("100")
    cost = wallet.spend("motion", 3, reason="walk")
    assert cost == Decimal("6")  # 2 tokens / m
    assert wallet.balance == Decimal("94")
    assert wallet.spent == Decimal("6")
    wallet.credit(10, reason="human refill")
    assert wallet.balance == Decimal("104")
    assert wallet.spent == Decimal("6")
    kinds = [entry.kind for entry in wallet.ledger]
    assert kinds == ["spend", "credit"]
    spend = wallet.ledger.entries()[0]
    assert spend.good == "motion"
    assert spend.quantity == Decimal("3")
    assert spend.reason == "walk"


def test_insufficient_balance_denies_spend():
    wallet = Wallet(balance=5)
    assert wallet.can_afford("motion", 2) is True  # 4 tokens
    assert wallet.can_afford("motion", 3) is False  # 6 tokens
    with pytest.raises(SpendDenied) as caught:
        wallet.spend("motion", 3)
    assert caught.value.code == "insufficient_balance"
    assert wallet.balance == Decimal("5")
    assert wallet.spent == Decimal("0")


def test_human_cap_blocks_spend_even_with_balance():
    wallet = Wallet(balance=100, cap=5)
    wallet.spend("motion", 2)  # 4 tokens
    with pytest.raises(SpendDenied) as caught:
        wallet.spend("motion", 1)  # would be 2 more, over cap
    assert caught.value.code == "cap_exceeded"
    assert wallet.balance == Decimal("96")


def test_zero_cap_cuts_spending():
    wallet = Wallet(balance=50, cap=0)
    assert wallet.remaining_budget() == Decimal("0")
    with pytest.raises(SpendDenied) as caught:
        wallet.spend("compute", "0.1")
    assert caught.value.code == "cap_exceeded"


def test_human_can_raise_and_clear_cap():
    wallet = Wallet(balance=20, cap=0)
    wallet.set_cap(10, reason="allow a short budget")
    wallet.spend("assist", "0.4")  # 10 tokens? assist is 25/request - 0.4 * 25 = 10
    assert wallet.spent == Decimal("10")
    wallet.set_cap(None, reason="no cap")
    wallet.spend("assist", "0.2")
    assert wallet.balance == Decimal("5")


def test_reset_spent_starts_new_budget_period():
    wallet = Wallet(balance=100, cap=10)
    wallet.spend("motion", 5)  # 10 tokens
    with pytest.raises(SpendDenied):
        wallet.spend("motion", 1)
    wallet.reset_spent()
    wallet.spend("motion", 5)
    assert wallet.spent == Decimal("10")
    assert wallet.balance == Decimal("80")


def test_rejects_negative_and_float_amounts():
    with pytest.raises(InvalidAmount):
        Wallet(balance=-1)
    with pytest.raises(InvalidAmount):
        Wallet(balance=1.0)  # type: ignore[arg-type]
    wallet = Wallet(10)
    with pytest.raises(InvalidAmount):
        wallet.credit(0)
    with pytest.raises(InvalidAmount):
        wallet.spend("motion", 0)


def test_wallet_json_round_trip():
    wallet = Wallet(balance="30.5", cap="20", name="bot-a")
    wallet.spend("delivery", "0.2", reason="short hop")  # 10 tokens
    clone = Wallet.loads(wallet.dumps())
    assert clone.name == "bot-a"
    assert clone.balance == wallet.balance
    assert clone.cap == wallet.cap
    assert clone.spent == wallet.spent
    assert len(clone.ledger) == 1
    assert clone.ledger.entries()[0].good == "delivery"


def test_ledger_jsonl_round_trip():
    wallet = Wallet(balance=10)
    wallet.spend("electricity", 2)
    buf = StringIO()
    wallet.ledger.to_jsonl(buf)
    buf.seek(0)
    clone = Ledger.from_jsonl(buf)
    assert clone.total_spent() == Decimal("2")
    assert Ledger.loads(clone.dumps()).total_spent() == Decimal("2")


def test_check_returns_cost_when_allowed():
    wallet = Wallet(balance=100)
    assert wallet.check("charging", 4) == Decimal("4")
