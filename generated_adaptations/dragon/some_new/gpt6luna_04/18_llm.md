To improve kill time without repeating the previous zero-win strategy, I’d keep the proven food reserve and spawning safeguards, but let Farmers join the attack once wheat is comfortably above the population reserve. I’d also begin the final push earlier, when the Dragon is weakened or the deadline is nearer, and stop spawning then so effort goes to damage. This is a more aggressive adjustment; its win rate and speed would need simulation testing.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        population = len(environment.warriors) + len(environment.farmers)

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

        # Focus on damage sooner when the Dragon is weakened or the deadline
        # is approaching. Avoid spending villagers on spawns during this push.
        final_push = step >= 18 or dragon_hp <= 35
        spawn_phase = not final_push and step < 18

        spawn_candidates = list(farmers)
        # Keep a Farmer available for food production once the population grows.
        if population >= 5 and not final_push and spawn_candidates:
            spawn_candidates = spawn_candidates[1:]

        pairs = 0
        if spawn_phase:
            while len(spawn_candidates) >= 2:
                # Retain at least one meal per current villager after spawning.
                if wheat - 12 * (pairs + 1) < population:
                    break
                pairs += 1
                spawn_candidates = spawn_candidates[2:]

        spawned_count = pairs * 2
        for c in farmers[:spawned_count]:
            self._assign(environment, c, "spawn warrior")

        remaining_farmers = farmers[spawned_count:]
        # When food is plentiful, turn spare Farmers into attackers. Otherwise
        # keep one farming to replenish the supply.
        food_is_comfortable = wheat >= population + 5
        farmer_to_farm = None
        if remaining_farmers and not final_push and not food_is_comfortable:
            farmer_to_farm = max(remaining_farmers, key=lambda c: c.hp)

        for c in remaining_farmers:
            if c is farmer_to_farm:
                self._assign(environment, c, "farm")
            else:
                self._assign(environment, c, "cave")

        for c in warriors:
            self._assign(environment, c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        population = len(environment.warriors) + len(environment.farmers)
        wheat = environment.farm.wheat
        final_push = step >= 18 or dragon_hp <= 35
        food_is_comfortable = wheat >= population + 5

        for c in components:
            if dragon_hp <= 0:
                self._assign(environment, c, "village")
            elif c.steps_since_meal >= 4:
                # Return early enough to reach the Village and eat safely.
                self._assign(environment, c, "village")
            elif c.role == "Farmer" and not final_push and not food_is_comfortable:
                # Conserve Farmers for food when supplies are tight.
                self._assign(environment, c, "village")
            else:
                self._assign(environment, c, "attack")
```