"""Credit a wallet, price two actions, and spend the cheaper one."""

from robot_tokens import Action, OffSwitchHook, PlannerBudget, Wallet


class LiveSwitch:
    def killed(self) -> bool:
        return False


def main() -> None:
    wallet = Wallet(balance=100, cap=60, switch=LiveSwitch(), name="example")
    planner = PlannerBudget(wallet)
    candidates = (
        Action("charge 10 Wh", "charging", 10, reason="dock"),
        Action("ask a neighbor robot", "assist", 1, reason="help"),
    )
    chosen = planner.pick(candidates)
    planner.spend(chosen.action)
    print(f"spent {chosen.cost} on {chosen.action.name}")
    print(f"remaining budget: {wallet.remaining_budget()}")
    # A human can also attach OffSwitchHook(OffSwitch()) to cut spending later.
    _ = OffSwitchHook


if __name__ == "__main__":
    main()
