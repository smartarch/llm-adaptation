The strategy keeps enough villagers farming to sustain the population, uses spare villagers in pairs to spawn Warriors when wheat is available, and sends available combatants to attack as soon as possible. It sends Cave villagers back before they are close to starving and feeds hungry villagers in the Village. Every component is explicitly assigned on each call.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        wheat = max(0, getattr(environment.farm, "wheat", 0))
        population = len(environment.farmers) + len(environment.warriors)

        # Feed villagers early enough to allow for the one-step trip back
        # from the Cave.
        hungry = [
            c for c in components
            if getattr(c, "steps_since_meal", 0) >= 4
        ]
        for c in hungry:
            self._assign(environment, c, "eat")

        available = [c for c in components if c not in hungry]

        # Keep a modest farming workforce. One Farmer's production can
        # support roughly 25 villagers' meals at a six-step meal interval.
        target_farmers = max(1, math.ceil(population / 25))
        food_reserve = max(2, math.ceil(population / 5))
        if wheat < 12 + food_reserve:
            target_farmers += 1

        farmers = [c for c in available if getattr(c, "role", "") == "Farmer"]
        warriors = [c for c in available if getattr(c, "role", "") == "Warrior"]

        farm_workers = farmers[:target_farmers]
        remaining = [c for c in available if c not in farm_workers]

        # If no Farmer is available locally, keep one villager farming so
        # the food supply does not stop entirely.
        if not farm_workers and remaining:
            farm_workers = [remaining.pop(0)]

        for c in farm_workers:
            self._assign(environment, c, "farm")

        # Spawn at most one Warrior per step, while preserving a meal reserve.
        # Prefer spare Farmers as spawners; send Warriors to fight when possible.
        spawn_candidates = sorted(
            remaining,
            key=lambda c: (
                0 if getattr(c, "role", "") == "Farmer" else 1,
                getattr(c, "hp", 0),
            ),
        )
        can_spawn = wheat >= 12 + food_reserve and len(spawn_candidates) >= 2
        spawners = spawn_candidates[:2] if can_spawn else []

        for c in spawners:
            self._assign(environment, c, "spawn warrior")

        spawner_set = set(spawners)
        for c in remaining:
            if c not in spawner_set:
                self._assign(environment, c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            hunger = getattr(c, "steps_since_meal", 0)
            hp = getattr(c, "hp", 0)

            # Return early enough to travel to the Village and eat before
            # six consecutive steps pass without a meal.
            if hunger >= 3 or hp <= 1:
                self._assign(environment, c, "village")
            else:
                self._assign(environment, c, "attack")
```