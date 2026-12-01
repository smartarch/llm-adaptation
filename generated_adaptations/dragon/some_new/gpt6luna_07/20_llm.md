The previous strategy could interrupt attacks by sending the entire Cave force home whenever no Warriors were alive. This version retreats Cave villagers only when they need food, so Farmers can still chip away at the Dragon and Warriors keep attacking. In the Village, it preserves a small farming workforce and uses spare villagers and wheat to spawn Warriors, especially when the Warrior count is low.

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
        dragon_hp = max(0, self._value(environment.dragon, "hp", 0))
        population = max(1, self._population(environment))
        warrior_count = len(self._living_warriors(environment))
        assignment = {}

        # Eat when a villager returns close to starvation. Feeding the most
        # overdue first helps ensure nobody reaches six steps without a meal.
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
        free_farmers = [i for i in free if self._role(components[i]) == "farmer"]

        # Keep one Farmer producing food. With no Warriors, prioritize the
        # first Warrior spawn as soon as a pair and its wheat are available.
        farm_keep = 1 if free_farmers else 0
        protected_farmers = set(free_farmers[:farm_keep])
        spawn_pool = [i for i in free if i not in protected_farmers]

        if dragon_hp > 0 and wheat >= 12 and len(spawn_pool) >= 2:
            # Spend aggressively when there are few Warriors, but retain a
            # small meal buffer for the population.
            if warrior_count == 0:
                spawn_pairs = min(len(spawn_pool) // 2, wheat // 12)
            else:
                reserve = min(4, population)
                spawn_pairs = min(
                    len(spawn_pool) // 2,
                    max(0, (wheat - reserve) // 12),
                )

            spawn_count = spawn_pairs * 2
            for i in spawn_pool[:spawn_count]:
                assignment[i] = "spawn warrior"

        # When the population is small and Warriors are established, grow the
        # Farmer workforce if wheat is abundant and a pair remains available.
        remaining = [i for i in range(len(components)) if i not in assignment]
        remaining_farmers = [
            i for i in remaining if self._role(components[i]) == "farmer"
        ]
        if (
            dragon_hp > 0
            and warrior_count >= 2
            and population < 5
            and len(remaining_farmers) >= 2
            and wheat >= 10 + population
        ):
            for i in remaining_farmers[:2]:
                assignment[i] = "spawn farmer"

        # Farm with available Farmers, using a second worker when food is low.
        remaining_farmers = [
            i for i in range(len(components))
            if i not in assignment and self._role(components[i]) == "farmer"
        ]
        farm_count = min(len(remaining_farmers), 1)
        if wheat < population and len(remaining_farmers) > 1:
            farm_count = 2
        for i in remaining_farmers[:farm_count]:
            assignment[i] = "farm"

        # Send every other villager to reinforce the Cave.
        for i in range(len(components)):
            if i not in assignment:
                assignment[i] = "cave"

        for i, component in enumerate(components):
            environment.assign_group(component, assignment[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for component in components:
            hp = self._value(component, "hp", 0)
            steps_since_meal = self._value(component, "steps_since_meal", 0)

            # Do not recall the whole force when Warriors are absent: Farmers
            # can still attack, and uninterrupted attacks prevent regeneration.
            # Retreat at age four so the villager can travel home and eat before
            # starvation disables attacks.
            if hp <= 0 or steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"

            environment.assign_group(component, group)
```