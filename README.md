# robot-tokens

A token wallet and price list for robots.

A robot has a **token budget**. Every good or service it uses — electricity
and charging, compute, a delivery, another robot's help, motion, energy — has
a token price. The planner spends tokens per action and has to choose what is
worth doing. A human-held **spending cap** can tighten or zero that budget, and
Joshua's [offswitch](https://github.com/fitzyracing1/offswitch) library can
**cut spending** entirely. The robot can read the cap and the switch. It cannot
reset them.

This is the core Python library. Sister packages (each in its own repository)
adapt the same wallet to specific robot stacks. None of those adapters is an
upstream contribution to the projects they wrap, and nothing here is submitted
to them.

* [robot-tokens-ros2](https://github.com/fitzyracing1/robot-tokens-ros2) — ROS 2 balance topic and pricing service
* [robot-tokens-nav2](https://github.com/fitzyracing1/robot-tokens-nav2) — Nav2 behavior-tree condition and token cost layer
* [robot-tokens-lerobot](https://github.com/fitzyracing1/robot-tokens-lerobot) — budget a LeRobot policy's actions
* [robot-tokens-moveit2](https://github.com/fitzyracing1/robot-tokens-moveit2) — weigh motion plans by token cost
* [robot-tokens-px4](https://github.com/fitzyracing1/robot-tokens-px4) — PX4 battery / energy as tokens
* [robot-tokens-ardupilot](https://github.com/fitzyracing1/robot-tokens-ardupilot) — ArduPilot battery / energy as tokens

Default prices are **illustrative**, not a claim about real-world costs.
Electricity is 1 token per watt-hour; generic energy uses the same rate per
joule so the two meters stay consistent.

## Install

```bash
pip install git+https://github.com/fitzyracing1/robot-tokens
# or from a checkout:
pip install .
# optional hook for the offswitch package:
pip install 'robot-tokens[offswitch] @ git+https://github.com/fitzyracing1/robot-tokens'
```

Until the first implementation is merged, install from the `feat/initial`
branch: `pip install git+https://github.com/fitzyracing1/robot-tokens.git@feat/initial`

Python 3.9+, no required dependencies.

## Usage

```python
from robot_tokens import Action, OffSwitchHook, PlannerBudget, Wallet

# A human sets the opening balance and a spending cap.
wallet = Wallet(balance=100, cap=60, name="dock-bot")

# Optional: cut all spending while a human off switch is on.
# from offswitch import OffSwitch
# wallet.set_guard(OffSwitchHook(OffSwitch()))

planner = PlannerBudget(wallet)
candidates = (
    Action("charge 10 Wh", "charging", 10, reason="dock"),
    Action("ask a neighbor robot", "assist", 1, reason="help"),
)
chosen = planner.pick(candidates)   # cheapest action the wallet can afford
planner.spend(chosen.action)

wallet.set_cap(0, reason="human cut-off")   # further spends are refused
```

The wallet also has `quote`, `can_afford`, `credit`, `remaining_budget`,
`reset_spent` (start a new cap period), and an append-only `ledger`. Amounts
are `Decimal` values (or ints / numeric strings — not floats) and spend costs
round up to a micro-token so the robot is never undercharged.

```bash
robot-tokens prices
robot-tokens quote motion 3
robot-tokens demo
```

## Human controls

* **Spending cap** — `Wallet.set_cap(limit)` and `reset_spent()`. A cap of `0`
  cuts spending without emptying the wallet. Clearing the cap (`None`) removes
  the limit. Credits (refills) do not count against the cap.
* **Off switch** — pass `switch=` or `guard=OffSwitchHook(switch)` where
  `switch` is an `offswitch.OffSwitch` or any object with `killed() -> bool`.
  While the switch is on, every spend raises `SpendDenied` with code
  `offswitch`. This library never resets the switch.

## License

MIT. Copyright (c) 2026 Joshua Almeida
