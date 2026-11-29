from decimal import Decimal

from robot_tokens import Wallet
from robot_tokens.battery import BatterySample, BatteryTokenBridge


def test_consumed_mah_spend():
    wallet = Wallet(balance=100)
    bridge = BatteryTokenBridge(wallet, reason="hover")
    assert bridge.update(BatterySample(voltage_v=12, consumed_mah=1000)) is None
    tick = bridge.update(BatterySample(voltage_v=12, consumed_mah=2000))
    assert tick is not None
    assert tick.method == "consumed_mah"
    # 1000 mAh at 12 V = 12 Wh = 12 tokens at the default electricity price
    assert tick.watt_hours == Decimal(12)
    assert tick.tokens == Decimal(12)
    assert wallet.balance == Decimal(88)


def test_vi_dt_spend_and_mah_reset_is_ignored():
    wallet = Wallet(balance=100)
    bridge = BatteryTokenBridge(wallet)
    bridge.update(BatterySample(voltage_v=10, current_a=2, timestamp_s=0, consumed_mah=500))
    # Pack swapped: consumed_mah went down, but 2 seconds at 10 V * 2 A = 40 J = 40/3600 Wh
    tick = bridge.update(BatterySample(voltage_v=10, current_a=2, timestamp_s=2, consumed_mah=0))
    assert tick is not None
    assert tick.method == "vi_dt"
    assert tick.watt_hours == Decimal(40) / Decimal(3600)
    assert wallet.spent == tick.tokens


def test_percent_drop_uses_capacity():
    wallet = Wallet(balance=100)
    bridge = BatteryTokenBridge(wallet, capacity_wh=40)
    bridge.update(BatterySample(remaining_percent=80))
    tick = bridge.update(BatterySample(remaining_percent=70))
    assert tick is not None
    assert tick.method == "percent"
    assert tick.watt_hours == Decimal(4)  # 10% of 40 Wh
    assert tick.tokens == Decimal(4)


def test_no_spend_when_nothing_changes():
    wallet = Wallet(balance=100)
    bridge = BatteryTokenBridge(wallet, capacity_wh=40)
    bridge.update(BatterySample(voltage_v=12, consumed_mah=100, remaining_percent=50))
    same = BatterySample(voltage_v=12, consumed_mah=100, remaining_percent=50)
    assert bridge.update(same) is None
    assert wallet.spent == 0
    bridge.reset()
    assert bridge.update(BatterySample(voltage_v=12, consumed_mah=200)) is None
