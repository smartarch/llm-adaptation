## Strategy description

The strategy balances economy and aggression:

- **Eating first**: any villager in the Village with `steps_since_meal >= 5` is sent to "eat" (this is the last safe moment — they starve at 6). In the Cave, villagers with `steps_since_meal >= 3` are sent back to the "village" group so they arrive and can eat before starving.
- **Warriors attack**: once we have a wheat buffer (≥ 25) warriors in the Village go to the "cave". Once the Dragon has been attacked (its HP drops below 100), we keep pushing warriors to the Cave whenever food supply is safe.
- **Spawning**: if wheat is plentiful (≥ 45) and we have fewer than 6 warriors total, two idle warriors are assigned to "spawn warrior" to grow the attack force.
- **Everyone else farms** (explicit re-assignment each step).
- In the Cave, healthy, fed villagers always re-attack; badly wounded ones (hp ≤ 1) retreat to the Village.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.attack_started = False

    def _check_attack_started(self, environment):
        if environment.dragon.hp < 100:
            self.attack_started = True

    def assign_in_village(self, components, environment, group_ids, step: int):
        self._check_attack_started(environment)
        wheat = environment.farm.wheat
        total_warriors = sum(1 for w in environment.warriors)

        spawned_pairs = 0
        for c in components:
            starving_soon = c.steps_since_meal >= 5
            if starving_soon:
                # last chance to eat before starving
                environment.assign_group(c, "eat")
                continue
            if c.role == "Warrior":
                if wheat >= 45 and total_warriors < 6 and spawned_pairs < 2:
                    environment.assign_group(c, "spawn warrior")
                    spawned_pairs += 1
                    continue
                if wheat >= 25 or self.attack_started:
                    environment.assign_group(c, "cave")
                    continue
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        self._check_attack_started(environment)
        for c in components:
            # hungry: head home so they can eat before starving (travel takes 1 step)
            if c.steps_since_meal >= 3:
                environment.assign_group(c, "village")
                continue
            # badly wounded: retreat
            if c.hp <= 1:
                environment.assign_group(c, "village")
                continue
            environment.assign_group(c, "attack")
```