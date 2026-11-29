from decimal import Decimal

import pytest

from robot_tokens import Action, PlannerBudget, SpendDenied, Wallet


def test_planner_picks_cheapest_affordable_action():
    wallet = Wallet(balance=30)
    planner = PlannerBudget(wallet)
    walk = Action("walk", "motion", 4)  # 8
    help_call = Action("help", "assist", 1)  # 25
    deliver = Action("deliver", "delivery", 1)  # 50, unaffordable
    picked = planner.pick((help_call, deliver, walk))
    assert picked.action.name == "walk"
    assert picked.cost == Decimal("8")
    planner.spend(picked.action)
    assert wallet.balance == Decimal("22")


def test_planner_raises_when_nothing_is_affordable():
    wallet = Wallet(balance=1)
    planner = PlannerBudget(wallet)
    with pytest.raises(SpendDenied) as caught:
        planner.pick((Action("help", "assist", 1), Action("deliver", "delivery", 1)))
    assert caught.value.code == "insufficient_balance"


def test_planner_empty_action_list():
    planner = PlannerBudget(Wallet(10))
    with pytest.raises(SpendDenied) as caught:
        planner.pick(())
    assert caught.value.code == "no_actions"
    assert planner.cheapest(()) is None
