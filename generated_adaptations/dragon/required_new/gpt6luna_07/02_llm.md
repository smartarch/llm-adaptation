The strategy keeps healthy warriors moving to the Cave, while farmers generally stay in the Village to sustain food and wheat production. Villagers in the Cave return before they risk starving; villagers in the Village eat when due. When wheat permits, pairs of villagers spawn warriors, with a reserve left for meals. Farmers join the attack when the Cave needs more damage or the Dragon is close to defeat. Every component is explicitly assigned on every call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _value(self, obj, name, default=0):
        return getattr(obj, name, default)

    def _assign_all(self, components, environment, group_ids, assignments, default_group):
        valid = set(group_ids)
        for component in components:
            group = assignments.get(id(component), default_group)
            if group not in valid:
                group = default_group
            environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_hp = self._value(environment.dragon, "hp", 100)
        wheat = self._value(environment.farm, "wheat", 0)
        all_villagers = list(self._value(environment, "warriors", [])) + list(
            self._value(environment, "farmers", [])
        )

        assignments = {}
        available = []

        # Feed villagers who are close to the starvation limit first.
        eaters = sorted(
            (c for c in components if self._value(c, "steps_since_meal", 0) >= 5),
            key=lambda c: self._value(c, "steps_since_meal", 0),
            reverse=True,
        )
        for c in eaters:
            assignments[id(c)] = "eat"

        # Send healthy warriors to the Cave as soon as possible.
        sent_power = 0
        for c in components:
            if id(c) in assignments:
                continue
            if (
                dragon_hp > 0
                and self._value(c, "role", "") == "Warrior"
                and self._value(c, "hp", 0) > 0
                and self._value(c, "steps_since_meal", 0) < 4
            ):
                assignments[id(c)] = "cave"
                sent_power += 3
            else:
                available.append(c)

        # Estimate Cave attack strength, including warriors sent this turn.
        cave_power = sent_power
        for c in all_villagers:
            if (
                self._value(c, "location", "") == "Cave"
                and self._value(c, "hp", 0) > 0
                and self._value(c, "steps_since_meal", 0) < 4
            ):
                cave_power += 3 if self._value(c, "role", "") == "Warrior" else 1

        # Farmers are valuable at home, but add some to the attack if it needs
        # damage or the Dragon is nearly defeated. Keep a small farming base
        # unless the fight is nearly over.
        farmers_at_home = [
            c for c in available if self._value(c, "role", "") == "Farmer"
        ]
        urgent_attack = dragon_hp <= 24
        while (
            dragon_hp > 0
            and farmers_at_home
            and (
                urgent_attack
                or cave_power < 6
            )
        ):
            if not urgent_attack and len(farmers_at_home) <= 2:
                break
            c = farmers_at_home.pop(0)
            if (
                self._value(c, "hp", 0) > 0
                and self._value(c, "steps_since_meal", 0) < 4
            ):
                assignments[id(c)] = "cave"
                available.remove(c)
                cave_power += 1

        # Use remaining villagers to spawn warriors when wheat allows, while
        # reserving food for current eaters and a modest future meal buffer.
        spawn_candidates = [
            c for c in available
            if self._value(c, "steps_since_meal", 0) < 4
            and self._value(c, "hp", 0) > 0
        ]
        # Prefer assigning warriors to spawning, leaving productive farmers
        # available to work the farm.
        spawn_candidates.sort(
            key=lambda c: (
                0 if self._value(c, "role", "") == "Warrior" else 1,
                self._value(c, "steps_since_meal", 0),
            )
        )

        meal_cost = len(eaters)
        reserve = max(2, len(all_villagers) // 8)
        affordable_pairs = max(0, int((wheat - meal_cost - reserve) // 12))
        pairs = min(affordable_pairs, len(spawn_candidates) // 2)

        for c in spawn_candidates[: 2 * pairs]:
            assignments[id(c)] = "spawn warrior"

        # Everyone not otherwise assigned stays to produce wheat.
        self._assign_all(
            components, environment, group_ids, assignments, "farm"
        )

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = self._value(environment.dragon, "hp", 100)
        assignments = {}

        for c in components:
            hunger = self._value(c, "steps_since_meal", 0)
            hp = self._value(c, "hp", 0)

            if dragon_hp <= 0:
                assignments[id(c)] = "cave"
            elif hp <= 0 or hunger >= 4:
                # Return early enough to travel home and eat before prolonged
                # starvation makes the villager ineffective.
                assignments[id(c)] = "village"
            else:
                assignments[id(c)] = "attack"

        self._assign_all(
            components, environment, group_ids, assignments, "cave"
        )
```