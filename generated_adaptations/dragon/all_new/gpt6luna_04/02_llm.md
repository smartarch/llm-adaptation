The strategy keeps villagers fed by returning cave dwellers before they reach the starvation threshold and prioritizing meals when wheat is available. It sends healthy warriors to attack, preserves a modest farming workforce when food stocks are low, and only spawns a warrior when there are spare villagers, enough wheat, and an established group of cave warriors. Every component is explicitly assigned to a group on every call.

```py
import math
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    @staticmethod
    def _role(component):
        return str(getattr(component, "role", "")).lower()

    @staticmethod
    def _age(component):
        return int(getattr(component, "steps_since_meal", 0))

    @staticmethod
    def _hp(component):
        return int(getattr(component, "hp", 1))

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if not villagers:
            return

        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        dragon_hp = max(0, int(getattr(environment.dragon, "hp", 0)))
        total_population = (
            len(getattr(environment.warriors, "items", lambda: [])())
            + len(getattr(environment.farmers, "items", lambda: [])())
        )
        # Fall back to the visible villagers if those collections are ordinary lists.
        if total_population == 0:
            total_population = len(villagers)

        remaining = set(range(len(villagers)))

        # Feed the hungriest first. If food is unavailable, leave some villagers
        # available to farm so food can be produced for the next step.
        hungry = sorted(
            (i for i, c in enumerate(villagers) if self._age(c) >= 4),
            key=lambda i: (-self._age(villagers[i]), self._hp(villagers[i])),
        )
        meals_available = wheat
        for i in hungry:
            if meals_available <= 0:
                break
            self._assign(environment, villagers[i], "eat")
            remaining.discard(i)
            meals_available -= 1

        # Keep enough farming capacity to replenish low food stocks.
        farmer_indices = [
            i for i in remaining if self._role(villagers[i]) == "farmer"
        ]
        farmer_indices.sort(key=lambda i: (self._hp(villagers[i]), -self._age(villagers[i])))

        farm_target = 0
        if farmer_indices:
            if wheat < 3 * total_population:
                farm_target = max(1, math.ceil(total_population / 25))
            if wheat < total_population:
                farm_target = max(farm_target, math.ceil(total_population / 12))
            farm_target = min(farm_target, len(farmer_indices))

        for i in farmer_indices[:farm_target]:
            self._assign(environment, villagers[i], "farm")
            remaining.discard(i)

        cave_warriors = sum(
            1 for w in getattr(environment, "warriors", [])
            if str(getattr(w, "location", "")).lower() == "cave"
            and self._hp(w) > 0
            and self._age(w) < 4
        )

        # Spawn only when food is comfortably stocked, there is time to benefit,
        # and cave warriors are already maintaining pressure on the Dragon.
        if (
            dragon_hp > 15
            and step < 19
            and cave_warriors >= 2
            and wheat >= 12 + 2 * total_population
        ):
            spare = sorted(
                remaining,
                key=lambda i: (
                    self._role(villagers[i]) != "farmer",
                    self._age(villagers[i]),
                ),
            )
            if len(spare) >= 2:
                for i in spare[:2]:
                    self._assign(environment, villagers[i], "spawn warrior")
                    remaining.discard(i)

        available_warriors = sum(
            1 for w in getattr(environment, "warriors", [])
            if self._hp(w) > 0 and self._age(w) < 4
        )

        for i in sorted(remaining):
            villager = villagers[i]
            role = self._role(villager)

            if role == "warrior" and dragon_hp > 0 and self._age(villager) < 4:
                self._assign(environment, villager, "cave")
            elif (
                role == "farmer"
                and dragon_hp > 0
                and available_warriors == 0
                and wheat >= total_population
                and self._age(villager) < 4
            ):
                # If there are no healthy warriors available, a farmer can still
                # contribute damage while leaving the farming reserve in place.
                self._assign(environment, villager, "cave")
            else:
                self._assign(environment, villager, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = max(0, int(getattr(environment.dragon, "hp", 0)))

        for villager in components:
            if dragon_hp <= 0:
                self._assign(environment, villager, "cave")
            elif self._age(villager) >= 4 or self._hp(villager) <= 0:
                # One step back to the Village, then eat as soon as possible.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```