The previous approach could send nearly every villager to the Cave before a Warrior existed, leaving too few people in the Village to farm and form a spawn pair. This version keeps the force in the Village farming until it can spawn its first Warrior, then sends Warriors to attack while Farmers sustain food production. It feeds villagers returning from the Cave promptly and uses spare villagers for further Warrior spawns when wheat allows.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _value(component, name, default=0):
        value = getattr(component, name, default)
        return default if value is None else value

    @staticmethod
    def _is_farmer(component):
        return str(getattr(component, "role", "")).lower() == "farmer"

    @staticmethod
    def _alive_warriors(environment):
        return [
            warrior
            for warrior in (getattr(environment, "warriors", []) or [])
            if getattr(warrior, "hp", 0) > 0
        ]

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        if not components:
            return

        wheat = max(0, int(self._value(environment.farm, "wheat", 0)))
        warriors = self._alive_warriors(environment)
        assignment = {}

        # Feed anyone who has missed four meals' worth of steps. Villagers
        # returning from the Cave are fed before they are sent out again.
        hungry = sorted(
            (
                i for i, villager in enumerate(components)
                if self._value(villager, "steps_since_meal", 0) >= 4
            ),
            key=lambda i: self._value(
                components[i], "steps_since_meal", 0
            ),
            reverse=True,
        )
        for i in hungry[:wheat]:
            assignment[i] = "eat"
        wheat -= min(wheat, len(hungry))

        available = [i for i in range(len(components)) if i not in assignment]
        farmers = [i for i in available if self._is_farmer(components[i])]

        if not warriors:
            # Build the first Warrior force before sending villagers away.
            # Farmers stay home and produce the wheat needed for the spawn.
            if wheat >= 12 and len(available) >= 2:
                for i in available[:2]:
                    assignment[i] = "spawn warrior"

            # Keep all remaining villagers home during the initial build-up.
            for i in range(len(components)):
                if i not in assignment:
                    assignment[i] = "farm"
        else:
            # Preserve one Farmer for ongoing food production when possible.
            farm_workers = farmers[:1]
            for i in farm_workers:
                assignment[i] = "farm"

            available = [
                i for i in range(len(components)) if i not in assignment
            ]

            # Spend surplus wheat on Warrior spawns. Assign only complete
            # pairs; the first Warrior is not delayed by an extra reserve.
            spawn_pairs = min(
                wheat // 12,
                len(available) // 2,
            )
            spawn_count = spawn_pairs * 2
            for i in available[:spawn_count]:
                assignment[i] = "spawn warrior"

            # Send the remaining villagers to reinforce the Cave.
            for i in range(len(components)):
                if i not in assignment:
                    assignment[i] = "cave"

        for i, component in enumerate(components):
            environment.assign_group(component, assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for component in components:
            hp = self._value(component, "hp", 0)
            steps_since_meal = self._value(component, "steps_since_meal", 0)

            # Return early enough to travel home and eat before starvation.
            # Otherwise keep the attack force on the Dragon to prevent
            # regeneration between attacks.
            if hp <= 1 or steps_since_meal >= 3:
                group = "village"
            else:
                group = "attack"

            environment.assign_group(component, group)
```