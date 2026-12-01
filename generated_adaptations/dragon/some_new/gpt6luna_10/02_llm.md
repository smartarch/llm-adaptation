The strategy keeps the Dragon under continuous attack while building a small warrior force when there are spare villagers and enough wheat. It prioritizes meals before starvation, sends cave villagers back to the Village early enough to eat, and explicitly assigns every component on every call. It avoids spawning when doing so would leave no one able to attack.

```py
import abc
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))

        # Eat before villagers risk starvation, prioritizing those who have
        # gone the longest without a meal. A meal is assigned only if wheat
        # is currently available.
        meal_candidates = sorted(
            (c for c in components if getattr(c, "steps_since_meal", 0) >= 4),
            key=lambda c: getattr(c, "steps_since_meal", 0),
            reverse=True,
        )
        eating = set()
        for component in meal_candidates[:wheat]:
            self._assign(environment, component, "eat")
            eating.add(component)

        remaining = [c for c in components if c not in eating]
        wheat_after_meals = max(0, wheat - len(eating))

        # Aim for enough warriors to kill the Dragon in roughly four attack
        # steps. Recruit only when the force is below that target and there
        # is enough time for a spawned warrior to reach the Cave.
        remaining_steps = max(0, 30 - step)
        target_warriors = math.ceil(dragon_hp / 12) if dragon_hp > 0 else 0
        active_warriors = sum(
            1
            for villager in list(environment.warriors)
            if getattr(villager, "hp", 0) > 0
            and getattr(villager, "steps_since_meal", 0) < 6
        )

        cave_attackers_ready = sum(
            1
            for villager in list(environment.warriors) + list(environment.farmers)
            if getattr(villager, "location", None) == "Cave"
            and getattr(villager, "hp", 0) > 0
            and getattr(villager, "steps_since_meal", 0) < 4
        )
        local_attackers_ready = sum(
            1
            for c in remaining
            if getattr(c, "hp", 0) > 0
            and getattr(c, "steps_since_meal", 0) < 4
        )

        spawn_pair = []
        if (
            dragon_hp > 0
            and remaining_steps > 1
            and active_warriors < target_warriors
            and wheat_after_meals >= 12
            and len(remaining) >= 2
            and (cave_attackers_ready > 0 or local_attackers_ready >= 3)
        ):
            # Use warriors as spawn workers first, preserving farmers for
            # wheat production where possible.
            eligible = [
                c for c in remaining
                if getattr(c, "hp", 0) > 0
                and getattr(c, "steps_since_meal", 0) < 4
            ]
            eligible.sort(
                key=lambda c: (
                    0 if getattr(c, "role", "") == "Warrior" else 1,
                    getattr(c, "steps_since_meal", 0),
                )
            )
            if len(eligible) >= 2:
                spawn_pair = eligible[:2]
                for component in spawn_pair:
                    self._assign(environment, component, "spawn warrior")

        spawn_set = set(spawn_pair)
        for component in remaining:
            if component in spawn_set:
                continue

            # Avoid sending a villager to the Cave when they will need to
            # turn around to eat almost immediately.
            if getattr(component, "steps_since_meal", 0) >= 4:
                self._assign(environment, component, "farm")
            else:
                self._assign(environment, component, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for component in components:
            # A Cave villager cannot eat there. Return early enough to make
            # the trip to the Village and eat before reaching the starvation
            # threshold.
            if getattr(component, "steps_since_meal", 0) >= 4:
                self._assign(environment, component, "village")
            elif getattr(component, "hp", 0) > 0:
                self._assign(environment, component, "attack")
            else:
                self._assign(environment, component, "cave")
```