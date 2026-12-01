The repeated failures suggest the strategy must not spend the wheat needed for a first Warrior on non-urgent meals, but it also cannot leave villagers in the Cave until starvation disables their attacks. This version prioritizes feeding villagers who are about to starve, reserves the first 12 wheat for a Warrior spawn when possible, and sends the rest of the healthy population to attack. It keeps a Farmer working to replenish food once Warriors exist, and assigns every villager on every call.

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

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        if not components:
            return

        wheat = max(0, int(self._value(environment.farm, "wheat", 0)))
        warrior_count = len(self._living_warriors(environment))
        dragon_hp = max(0, self._value(environment.dragon, "hp", 0))
        assignments = {}

        # Feed villagers at the last safe opportunity. In particular, a
        # villager returning from the Cave at age five must eat now.
        urgent = sorted(
            [
                i for i, c in enumerate(components)
                if self._value(c, "steps_since_meal", 0) >= 5
            ],
            key=lambda i: self._value(
                components[i], "steps_since_meal", 0
            ),
            reverse=True,
        )
        for i in urgent[:wheat]:
            assignments[i] = "eat"
        wheat -= min(wheat, len(urgent))

        # When no Warriors exist, do not spend the initial spawn's wheat on
        # non-urgent meals. At age four there is still time for a later meal.
        reserve = 12 if warrior_count == 0 and dragon_hp > 0 else 0
        hungry = sorted(
            [
                i for i, c in enumerate(components)
                if i not in assignments
                and self._value(c, "steps_since_meal", 0) >= 4
            ],
            key=lambda i: self._value(
                components[i], "steps_since_meal", 0
            ),
            reverse=True,
        )
        for i in hungry:
            if wheat > reserve:
                assignments[i] = "eat"
                wheat -= 1

        free = [i for i in range(len(components)) if i not in assignments]
        free_farmers = [i for i in free if self._is_farmer(components[i])]

        # Spawn as soon as a valid pair and the required wheat are available.
        # If there are no Warriors yet, this takes priority over farming.
        if dragon_hp > 0 and len(free) >= 2 and wheat >= 12:
            if warrior_count == 0:
                spawn_pair = free[:2]
            else:
                # Prefer spare non-Farmers so a Farmer can remain productive.
                nonfarmers = [i for i in free if not self._is_farmer(components[i])]
                if len(nonfarmers) >= 2:
                    spawn_pair = nonfarmers[:2]
                elif len(free_farmers) >= 3:
                    spawn_pair = free_farmers[1:3]
                else:
                    spawn_pair = []

            for i in spawn_pair:
                assignments[i] = "spawn warrior"

        # Keep at least one Farmer working once the initial Warrior force has
        # been established. Before that, the remaining villagers farm to build
        # the wheat supply needed for the first spawn.
        remaining_farmers = [
            i for i in range(len(components))
            if i not in assignments and self._is_farmer(components[i])
        ]
        if warrior_count == 0:
            farm_indices = remaining_farmers
        else:
            farm_indices = remaining_farmers[:1]

        for i in farm_indices:
            assignments[i] = "farm"

        # Reinforce the Cave with everyone not eating, spawning, or farming.
        for i in range(len(components)):
            if i not in assignments:
                assignments[i] = "cave"

        for i, component in enumerate(components):
            environment.assign_group(component, assignments[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for component in components:
            hp = self._value(component, "hp", 0)
            since_meal = self._value(component, "steps_since_meal", 0)

            # Returning at age four gives the villager a step to travel home
            # and then eat at age five, before starvation disables attacks.
            if hp <= 1 or since_meal >= 4:
                group = "village"
            else:
                group = "attack"

            environment.assign_group(component, group)
```