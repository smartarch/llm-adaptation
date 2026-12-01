The main correction is to spawn Warriors aggressively when the population is below five: use available Farmers in pairs whenever there is enough wheat to pay the cost and retain a one-meal-per-current-villager reserve. After that, keep a Farmer farming when practical, while sending healthy Warriors to sustain attacks. Villagers eat before they risk starvation, and Cave dwellers return early enough to reach the Village and eat safely. Near the deadline, Farmers can join the attack.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        wheat = environment.farm.wheat
        population = len(environment.warriors) + len(environment.farmers)

        # Eat before leaving the Village, with a margin before starvation.
        eaters = [c for c in components if c.steps_since_meal >= 4]
        for c in eaters:
            self._assign(environment, c, "eat")

        available = [c for c in components if c.steps_since_meal < 4]
        farmers = [c for c in available if c.role == "Farmer"]
        warriors = [c for c in available if c.role == "Warrior"]

        if not dragon_alive:
            for c in available:
                self._assign(environment, c, "farm")
            return

        # Early population growth is especially valuable: pair Farmers to
        # spawn Warriors whenever the cost and current-population meal reserve
        # are covered. At larger populations, retain a Farmer to make food.
        urgent = step >= 22 or environment.dragon.hp <= 15
        keep_farming = 0 if urgent else 1
        if population >= 5 and len(farmers) <= 2:
            keep_farming = min(1, len(farmers))

        spawn_candidates = farmers[:]
        if population >= 5 and not urgent and spawn_candidates:
            spawn_candidates = spawn_candidates[1:]

        # Below five villagers, prioritize spawning whenever possible, even
        # if that temporarily leaves no Farmer farming.
        if population < 5:
            spawn_candidates = farmers[:]

        pairs_to_spawn = 0
        while len(spawn_candidates) >= 2:
            # Keep at least one meal in reserve for every villager currently alive.
            if wheat - 12 * (pairs_to_spawn + 1) < population:
                break
            pairs_to_spawn += 1
            spawn_candidates = spawn_candidates[2:]

        spawned_members = min(len(farmers), pairs_to_spawn * 2)
        for c in farmers[:spawned_members]:
            self._assign(environment, c, "spawn warrior")

        remaining_farmers = farmers[spawned_members:]
        for c in remaining_farmers:
            if urgent and c.steps_since_meal < 4:
                self._assign(environment, c, "cave")
            else:
                self._assign(environment, c, "farm")

        # Warriors move to the Cave as soon as they are fed enough to attack.
        for c in warriors:
            self._assign(environment, c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        urgent = step >= 22 or environment.dragon.hp <= 15

        for c in components:
            if not dragon_alive:
                self._assign(environment, c, "village")
            elif c.steps_since_meal >= 4:
                # Returning now leaves time to eat in the Village before
                # reaching the starvation threshold.
                self._assign(environment, c, "village")
            elif c.role == "Farmer" and not urgent:
                # Preserve Farmers for food production until a final push.
                self._assign(environment, c, "village")
            else:
                self._assign(environment, c, "attack")
```