I’m reverting to the more reliable policy that achieved a 100% simulation win rate: keep a Farmer farming while the Dragon is not in its final phase, spawn Warriors when wheat permits, and send healthy Warriors to attack. Farmers join the attack in the final push. Cave villagers return before starvation, and every villager is explicitly assigned a group each turn.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        population = len(environment.warriors) + len(environment.farmers)

        # Eat in the Village before the starvation threshold is close.
        eaters = [c for c in components if c.steps_since_meal >= 4]
        for c in eaters:
            self._assign(environment, c, "eat")

        available = [c for c in components if c.steps_since_meal < 4]
        if dragon_hp <= 0:
            for c in available:
                self._assign(environment, c, "farm")
            return

        farmers = [c for c in available if c.role == "Farmer"]
        warriors = [c for c in available if c.role == "Warrior"]
        urgent = step >= 22 or dragon_hp <= 15

        # Preserve one Farmer for food production when possible, except in
        # the final push or when the population is still small.
        spawn_candidates = list(farmers)
        if population >= 5 and not urgent and spawn_candidates:
            spawn_candidates = spawn_candidates[1:]

        if population < 5:
            spawn_candidates = list(farmers)

        # Spawn Warriors only if the wheat cost leaves a meal reserve for
        # every currently living villager.
        pairs = 0
        while len(spawn_candidates) >= 2:
            if wheat - 12 * (pairs + 1) < population:
                break
            pairs += 1
            spawn_candidates = spawn_candidates[2:]

        spawned_count = pairs * 2
        for c in farmers[:spawned_count]:
            self._assign(environment, c, "spawn warrior")

        remaining_farmers = farmers[spawned_count:]
        for c in remaining_farmers:
            if urgent:
                self._assign(environment, c, "cave")
            else:
                self._assign(environment, c, "farm")

        for c in warriors:
            self._assign(environment, c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        urgent = step >= 22 or dragon_hp <= 15

        for c in components:
            if dragon_hp <= 0:
                self._assign(environment, c, "village")
            elif c.steps_since_meal >= 4:
                # Return in time to reach the Village and eat safely.
                self._assign(environment, c, "village")
            elif c.role == "Farmer" and not urgent:
                self._assign(environment, c, "village")
            else:
                self._assign(environment, c, "attack")
```