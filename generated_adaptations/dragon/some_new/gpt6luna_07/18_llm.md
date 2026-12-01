I’d change the policy to avoid an all-or-nothing response when Warriors are absent: villagers stranded in the Cave return so they can form spawn pairs, while those already in the Village prioritize a Warrior spawn over optional Farmer growth. When Warriors are present, the strategy keeps a small food-producing workforce and spends surplus wheat on additional spawns. It also avoids retreating critically injured Cave villagers, since retreating does not restore their health and costs attack turns.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _value(obj, name, default=0):
        value = getattr(obj, name, default)
        return default if value is None else value

    @staticmethod
    def _role(obj):
        return str(getattr(obj, "role", "")).lower()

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
        population = max(1, self._population(environment))
        warriors = self._living_warriors(environment)
        dragon_hp = max(0, self._value(environment.dragon, "hp", 0))
        assignment = {}

        # Feed villagers just before starvation. Those returning from the Cave
        # need to eat immediately once they reach the Village.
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

        # When there are no living Warriors, prioritize creating them. If
        # there is not yet enough wheat, keep villagers farming in the Village
        # rather than sending everyone away from potential spawn pairs.
        if dragon_hp > 0 and not warriors:
            if len(free) >= 2 and wheat >= 12:
                pair_count = min(len(free) // 2, wheat // 12)
                for i in free[:2 * pair_count]:
                    assignment[i] = "spawn warrior"
                wheat -= 12 * pair_count

            for i in range(len(components)):
                if i not in assignment:
                    assignment[i] = "farm"

            for i, component in enumerate(components):
                environment.assign_group(component, assignment[i])
            return

        # For a small population, grow the workforce with Farmers when the
        # wheat stock can cover both the spawn and a meal reserve.
        if dragon_hp > 0 and population < 5:
            free_farmers = [
                i for i in free
                if self._role(components[i]) == "farmer"
            ]
            if len(free_farmers) >= 2 and wheat >= 10 + population:
                assignment[free_farmers[0]] = "spawn farmer"
                assignment[free_farmers[1]] = "spawn farmer"
                wheat -= 10
                free = [i for i in free if i not in assignment]

        # Maintain one Farmer for food, but use extra villagers for Warrior
        # spawns whenever wheat allows.
        free_farmers = [
            i for i in free if self._role(components[i]) == "farmer"
        ]
        protected_farmers = set(free_farmers[:1])
        spawn_pool = [i for i in free if i not in protected_farmers]

        if dragon_hp > 0:
            meal_reserve = min(population, 4)
            spawn_pairs = min(
                max(0, (wheat - meal_reserve) // 12),
                len(spawn_pool) // 2,
            )
            for i in spawn_pool[:2 * spawn_pairs]:
                assignment[i] = "spawn warrior"

        remaining_farmers = [
            i for i in range(len(components))
            if i not in assignment and self._role(components[i]) == "farmer"
        ]
        for i in remaining_farmers[:1]:
            assignment[i] = "farm"

        # All remaining villagers travel to the Cave and reinforce the attack.
        for i in range(len(components)):
            if i not in assignment:
                assignment[i] = "cave"

        for i, component in enumerate(components):
            environment.assign_group(component, assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        components = list(components)
        warriors = self._living_warriors(environment)

        for component in components:
            hp = self._value(component, "hp", 0)
            since_meal = self._value(component, "steps_since_meal", 0)

            if hp <= 0:
                group = "village"
            elif not warriors:
                # Return as a group so villagers can form the pair needed to
                # replace a wiped-out Warrior force.
                group = "village"
            elif since_meal >= 4:
                # Return in time to travel home and eat before starvation
                # disables attacks.
                group = "village"
            else:
                # Even a badly injured villager can contribute damage; retreat
                # does not heal them, so avoid unnecessary attack downtime.
                group = "attack"

            environment.assign_group(component, group)
```