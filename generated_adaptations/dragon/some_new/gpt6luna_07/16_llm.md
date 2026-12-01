The main weakness was that when Warriors died, the remaining villagers could stay in the Cave, where they cannot form a spawn group. This version sends Cave villagers back when there are no living Warriors, spawns promptly once two villagers and 12 wheat are available, and maintains a small farming workforce. Healthy Cave villagers keep attacking; hungry villagers return early enough to eat before starvation disables them.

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
    def _living_warriors(environment):
        return [
            w for w in (getattr(environment, "warriors", []) or [])
            if getattr(w, "hp", 0) > 0
        ]

    @staticmethod
    def _population(environment):
        return len(getattr(environment, "warriors", []) or []) + len(
            getattr(environment, "farmers", []) or []
        )

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        if not components:
            return

        wheat = max(0, int(self._value(environment.farm, "wheat", 0)))
        warriors = self._living_warriors(environment)
        dragon_hp = max(0, self._value(environment.dragon, "hp", 0))
        population = max(1, self._population(environment))
        assignment = {}

        # Feed only when needed; villagers returning from the Cave at meal age
        # five must eat now to avoid starving on the following step.
        hungry = sorted(
            (
                i for i, c in enumerate(components)
                if self._value(c, "steps_since_meal", 0) >= 5
            ),
            key=lambda i: self._value(
                components[i], "steps_since_meal", 0
            ),
            reverse=True,
        )
        for i in hungry[:wheat]:
            assignment[i] = "eat"
        wheat -= min(wheat, len(hungry))

        free = [i for i in range(len(components)) if i not in assignment]

        # If no Warrior is alive, make the first Warrior spawn the priority.
        # This avoids leaving the entire force in the Cave unable to spawn.
        if dragon_hp > 0 and not warriors and wheat >= 12 and len(free) >= 2:
            for i in free[:2]:
                assignment[i] = "spawn warrior"
            wheat -= 12

        free = [i for i in range(len(components)) if i not in assignment]

        # When Warriors exist, use surplus wheat for additional Warrior spawns,
        # while reserving food for the population and preserving one Farmer
        # whenever possible.
        farmers = [i for i in free if self._is_farmer(components[i])]
        farm_target = min(1, len(farmers))
        protected_farmers = set(farmers[:farm_target])

        spawn_pool = [i for i in free if i not in protected_farmers]
        if warriors and dragon_hp > 0:
            reserve = min(population, max(2, population // 2))
            spawn_pairs = min(
                max(0, (wheat - reserve) // 12),
                len(spawn_pool) // 2,
            )
            for i in spawn_pool[:2 * spawn_pairs]:
                assignment[i] = "spawn warrior"

        # Farm with at least one available Farmer; use more if food is low.
        remaining_farmers = [
            i for i in range(len(components))
            if i not in assignment and self._is_farmer(components[i])
        ]
        farm_count = 1 if remaining_farmers else 0
        if wheat < population and len(remaining_farmers) > 1:
            farm_count = 2
        for i in remaining_farmers[:farm_count]:
            assignment[i] = "farm"

        # Send all other villagers to attack.
        for i in range(len(components)):
            if i not in assignment:
                assignment[i] = "cave"

        for i, component in enumerate(components):
            environment.assign_group(component, assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        components = list(components)
        living_warriors = self._living_warriors(environment)

        for component in components:
            hp = self._value(component, "hp", 0)
            since_meal = self._value(component, "steps_since_meal", 0)

            if hp <= 0:
                group = "village"
            elif not living_warriors:
                # Regroup in the Village so a pair can spawn a replacement
                # Warrior rather than leaving the force stranded in the Cave.
                group = "village"
            elif since_meal >= 4 or hp <= 1:
                # Return by meal age four so there is time to travel and eat
                # before starvation makes the villager unable to deal damage.
                group = "village"
            else:
                group = "attack"

            environment.assign_group(component, group)
```