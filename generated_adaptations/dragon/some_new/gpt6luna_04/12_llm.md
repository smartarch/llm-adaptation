The main speed improvement is to use fed Farmers as attackers rather than reserving them to farm continuously. Farm only when wheat falls below the current population’s meal reserve, and use early Farmer pairs to spawn Warriors when the spawn cost can be paid without dipping into that reserve. All healthy villagers in the Cave attack; they return early enough to eat before starvation, and all groups are explicitly assigned on every call. This is a more aggressive strategy, so its success can still depend on the Dragon’s random attacks.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat
        population = len(environment.warriors) + len(environment.farmers)

        # Eat before leaving or taking another action that could put a villager
        # at risk of missing the six-step meal limit.
        eaters = [c for c in components if c.steps_since_meal >= 4]
        for c in eaters:
            self._assign(environment, c, "eat")

        available = [c for c in components if c.steps_since_meal < 4]

        if not dragon_alive:
            for c in available:
                self._assign(environment, c, "farm")
            return

        farmers = [c for c in available if c.role == "Farmer"]
        warriors = [c for c in available if c.role == "Warrior"]

        # Spawning is most valuable early, and especially when the population
        # is small. Preserve a one-meal-per-current-villager wheat reserve.
        can_spawn = step < 20 or population < 5
        spawn_pool = list(farmers) if can_spawn else []
        spawn_pairs = 0
        while len(spawn_pool) >= 2:
            if wheat - 12 * (spawn_pairs + 1) < population:
                break
            spawn_pairs += 1
            spawn_pool = spawn_pool[2:]

        spawned_count = spawn_pairs * 2
        for c in farmers[:spawned_count]:
            self._assign(environment, c, "spawn warrior")

        remaining_farmers = farmers[spawned_count:]

        # Keep wheat topped up when the reserve is low. Otherwise, send even
        # Farmers to fight rather than spending turns farming unnecessarily.
        if remaining_farmers and wheat < population:
            farmer_to_farm = max(remaining_farmers, key=lambda c: c.hp)
            self._assign(environment, farmer_to_farm, "farm")
            remaining_farmers.remove(farmer_to_farm)

        for c in remaining_farmers:
            self._assign(environment, c, "cave")

        for c in warriors:
            self._assign(environment, c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0

        for c in components:
            if not dragon_alive:
                self._assign(environment, c, "village")
            elif c.steps_since_meal >= 4:
                # Return early enough to reach the Village and eat safely.
                self._assign(environment, c, "village")
            else:
                self._assign(environment, c, "attack")
```