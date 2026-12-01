The strategy feeds villagers before they approach starvation, keeps enough farmers working to sustain the population, and uses surplus villagers to spawn Warriors when wheat permits and current attack power is low. Villagers in the Cave attack while healthy and fed; those with low health or an approaching meal deadline return to the Village. Every component is explicitly assigned on every call.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _value(component, name, default=0):
        value = getattr(component, name, default)
        return default if value is None else value

    @staticmethod
    def _damage(role):
        return 3 if str(role).lower() == "warrior" else 1

    def _population(self, environment):
        return len(getattr(environment, "warriors", []) or []) + len(
            getattr(environment, "farmers", []) or []
        )

    def _cave_damage(self, environment):
        damage = 0
        for villager in (
            list(getattr(environment, "warriors", []) or [])
            + list(getattr(environment, "farmers", []) or [])
        ):
            if (
                getattr(villager, "location", None) == "Cave"
                and self._value(villager, "hp", 0) > 0
                and self._value(villager, "steps_since_meal", 0) < 5
            ):
                damage += self._damage(getattr(villager, "role", "Farmer"))
        return damage

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        wheat = max(0, self._value(environment.farm, "wheat", 0))
        population = max(1, self._population(environment))
        dragon_hp = max(0, self._value(environment.dragon, "hp", 0))

        # Track assignments by index so every component is assigned exactly once.
        assigned = {}

        # Eat the most urgent villagers first, within the available wheat budget.
        urgent = [
            i for i, c in enumerate(components)
            if self._value(c, "steps_since_meal", 0) >= 4
        ]
        urgent.sort(
            key=lambda i: (
                self._value(components[i], "steps_since_meal", 0),
                -self._value(components[i], "hp", 0),
            ),
            reverse=True,
        )
        meals = min(len(urgent), int(wheat))
        for i in urgent[:meals]:
            assigned[i] = "eat"

        wheat_after_meals = max(0, wheat - meals)

        # If food is unavailable, keep villagers close to the farm so they can
        # produce food rather than sending starving villagers to the Cave.
        for i in urgent[meals:]:
            assigned[i] = "farm"

        farmers = [
            i for i, c in enumerate(components)
            if i not in assigned
            and str(getattr(c, "role", "")).lower() == "farmer"
        ]

        # Maintain a modest farming workforce, increasing it when supplies or
        # population make food production more important.
        farm_target = max(1, math.ceil(population / 20))
        if wheat_after_meals < 20:
            farm_target = max(farm_target, 2)
        farm_target = min(farm_target, len(farmers))

        for i in farmers[:farm_target]:
            assigned[i] = "farm"

        # Estimate whether the current Cave force plus ready villagers can
        # already deliver enough damage for a quick kill.
        mobile = [
            i for i in range(len(components))
            if i not in assigned
            and self._value(components[i], "hp", 0) > 0
            and self._value(components[i], "steps_since_meal", 0) < 5
        ]
        mobile_damage = sum(
            self._damage(getattr(components[i], "role", "Farmer"))
            for i in mobile
        )
        target_damage = min(30, max(9, dragon_hp / 3)) if dragon_hp > 0 else 0
        current_and_mobile_damage = self._cave_damage(environment) + mobile_damage

        # Use two surplus villagers to spawn a Warrior when food is available
        # and the attack force is still below the desired level.
        spawn_candidates = sorted(
            mobile,
            key=lambda i: (
                self._damage(getattr(components[i], "role", "Farmer")),
                -self._value(components[i], "hp", 0),
            ),
        )
        reserve = min(10, max(2, math.ceil(population / 5)))
        can_spawn = (
            len(spawn_candidates) >= 2
            and wheat_after_meals >= 12 + reserve
            and current_and_mobile_damage < target_damage
        )
        if can_spawn:
            for i in spawn_candidates[:2]:
                assigned[i] = "spawn warrior"

        # Send all other villagers to reinforce the Cave.
        for i in range(len(components)):
            if i not in assigned:
                assigned[i] = "cave"

        for i, component in enumerate(components):
            environment.assign_group(component, assigned[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for component in components:
            hp = self._value(component, "hp", 0)
            steps_since_meal = self._value(component, "steps_since_meal", 0)

            # Leave time to travel home and eat before starvation makes the
            # villager unable to deal damage; retreat nearly-dead villagers too.
            if hp <= 2 or steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"

            environment.assign_group(component, group)
```