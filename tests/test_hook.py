import pytest

from robot_tokens import OffSwitchHook, SpendDenied, Wallet


class FakeSwitch:
    def __init__(self, killed: bool = False) -> None:
        self._killed = killed

    def killed(self) -> bool:
        return self._killed

    def kill(self) -> None:
        self._killed = True


def test_offswitch_hook_cuts_spending_when_killed():
    switch = FakeSwitch(killed=True)
    wallet = Wallet(balance=100, switch=switch)
    with pytest.raises(SpendDenied) as caught:
        wallet.spend("compute", 1)
    assert caught.value.code == "offswitch"
    assert wallet.balance == 100


def test_offswitch_hook_allows_spend_when_alive():
    switch = FakeSwitch(killed=False)
    wallet = Wallet(balance=100, switch=switch)
    wallet.spend("compute", 1)
    assert wallet.balance == 90
    switch.kill()
    with pytest.raises(SpendDenied):
        wallet.spend("compute", 1)
    assert wallet.balance == 90


def test_cap_and_offswitch_work_together():
    switch = FakeSwitch(killed=False)
    wallet = Wallet(balance=100, cap=15, switch=switch)
    wallet.spend("compute", 1)  # 10
    switch.kill()
    with pytest.raises(SpendDenied) as caught:
        wallet.spend("compute", "0.1")
    assert caught.value.code == "offswitch"


def test_hook_rejects_objects_without_killed():
    with pytest.raises(TypeError):
        OffSwitchHook(object())


def test_real_offswitch_if_installed(tmp_path, monkeypatch):
    pytest.importorskip("offswitch")
    from offswitch import OffSwitch

    monkeypatch.chdir(tmp_path)
    switch = OffSwitch(kill_file=str(tmp_path / "KILLED"), audit_log=None)
    wallet = Wallet(balance=50, switch=switch)
    wallet.spend("motion", 1)
    switch.kill("test stop")
    with pytest.raises(SpendDenied) as caught:
        wallet.spend("motion", 1)
    assert caught.value.code == "offswitch"
